"""Stage 5: Mesh Cleanup & Garland-Heckbert Quadric Error Metrics (QEM) Polygon Decimation."""

from __future__ import annotations

from dataclasses import dataclass
import heapq
import time

import numpy as np
from scipy.spatial import cKDTree
import trimesh

from backend.pipeline.mesh_generator import SubMeshPart
from backend.pipeline.uv_unwrapper import unwrap_assembly
from backend.schemas import QEMReport


@dataclass
class OptimizationResult:
    """Decimated multi-part mesh, UVs, and quantitative QEM fidelity report."""

    parts: list[SubMeshPart]
    combined_mesh: trimesh.Trimesh
    uvs: np.ndarray
    atlas_regions: dict[str, tuple[float, float, float, float]]
    uv_coverage: float
    qem_report: QEMReport


def _compute_optimal_contraction(q: np.ndarray, v1: np.ndarray, v2: np.ndarray) -> tuple[np.ndarray, float]:
    """Solve QEM optimal collapse position for quadric sum Q = Q1 + Q2."""
    mat = q[:3, :3]
    rhs = -q[:3, 3]
    best_v: np.ndarray | None = None
    det = float(np.linalg.det(mat))
    if abs(det) > 1e-9:
        try:
            cand = np.linalg.solve(mat, rhs)
            # Guard against wild overshoot beyond edge neighborhood
            edge_len = float(np.linalg.norm(v2 - v1)) + 1e-6
            mid = 0.5 * (v1 + v2)
            if np.linalg.norm(cand - mid) <= max(edge_len * 2.5, 0.25):
                best_v = cand
        except np.linalg.LinAlgError:
            best_v = None

    if best_v is None:
        cands = (v1, v2, 0.5 * (v1 + v2))
        best_cost = float("inf")
        for c in cands:
            vh = np.append(c, 1.0)
            cost = float(vh @ q @ vh)
            if cost < best_cost:
                best_cost = cost
                best_v = c
        return best_v, max(0.0, best_cost)

    vh = np.append(best_v, 1.0)
    cost = float(vh @ q @ vh)
    return best_v, max(0.0, cost)


def qem_decimate_mesh(mesh: trimesh.Trimesh, target_faces: int) -> trimesh.Trimesh:
    """Decimate a triangle mesh using Garland-Heckbert Quadric Error Metrics (QEM)."""
    clean = mesh.copy()
    clean.merge_vertices(merge_tex=True, merge_norm=True)
    clean.update_faces(clean.nondegenerate_faces())

    n_faces = len(clean.faces)
    if n_faces <= target_faces or n_faces <= 12:
        clean.fix_normals()
        return clean

    verts = clean.vertices.astype(np.float64).copy()
    faces = clean.faces.astype(np.int64).copy()
    n_verts = len(verts)

    # 1. Compute per-vertex fundamental error quadrics Q_v = sum(p * p^T)
    quadrics = np.zeros((n_verts, 4, 4), dtype=np.float64)
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    normals = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    valid_n = (norms[:, 0] > 1e-12)
    unit_n = np.zeros_like(normals)
    unit_n[valid_n] = normals[valid_n] / norms[valid_n]
    d = -np.einsum("ij,ij->i", unit_n, v0)
    planes = np.column_stack([unit_n, d])  # (F, 4)
    face_q = planes[:, :, None] * planes[:, None, :]  # (F, 4, 4)

    for col in range(3):
        np.add.at(quadrics, faces[:, col], face_q)

    # Track vertex->face incidence and active flags
    vert_faces: list[set[int]] = [set() for _ in range(n_verts)]
    for fi, (a, b, c) in enumerate(faces):
        vert_faces[a].add(fi)
        vert_faces[b].add(fi)
        vert_faces[c].add(fi)

    face_active = np.ones(len(faces), dtype=bool)
    vert_active = np.ones(n_verts, dtype=bool)
    vert_version = np.zeros(n_verts, dtype=np.int64)

    # Build unique undirected edges
    edges = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    edges.sort(axis=1)
    unique_edges = np.unique(edges, axis=0)

    heap: list[tuple[float, int, int, int, int, np.ndarray]] = []
    for u, v in unique_edges:
        if u == v:
            continue
        q_sum = quadrics[u] + quadrics[v]
        opt_pos, cost = _compute_optimal_contraction(q_sum, verts[u], verts[v])
        heapq.heappush(heap, (cost, int(u), int(v), 0, 0, opt_pos))

    remaining_faces = len(faces)
    while heap and remaining_faces > target_faces:
        cost, u, v, ver_u, ver_v, opt_pos = heapq.heappop(heap)
        if not (vert_active[u] and vert_active[v]):
            continue
        if vert_version[u] != ver_u or vert_version[v] != ver_v:
            continue
        if u == v:
            continue

        # Collapse v -> u
        verts[u] = opt_pos
        quadrics[u] = quadrics[u] + quadrics[v]
        vert_active[v] = False
        vert_version[u] += 1

        affected_v = list(vert_faces[v])
        neighbors: set[int] = set()

        for fi in affected_v:
            if not face_active[fi]:
                continue
            tri = faces[fi]
            if u in tri:
                # Face collapses to an edge -> remove
                face_active[fi] = False
                remaining_faces -= 1
                for k in tri:
                    vert_faces[k].discard(fi)
            else:
                faces[fi] = np.where(tri == v, u, tri)
                vert_faces[u].add(fi)
                for k in faces[fi]:
                    if k != u and vert_active[k]:
                        neighbors.add(int(k))

        vert_faces[v].clear()

        for fi in vert_faces[u]:
            if face_active[fi]:
                for k in faces[fi]:
                    if k != u and vert_active[k]:
                        neighbors.add(int(k))

        for nb in neighbors:
            a, b = (u, nb) if u < nb else (nb, u)
            q_sum = quadrics[a] + quadrics[b]
            new_pos, new_cost = _compute_optimal_contraction(q_sum, verts[a], verts[b])
            heapq.heappush(heap, (new_cost, a, b, int(vert_version[a]), int(vert_version[b]), new_pos))

    active_faces = faces[face_active]
    if len(active_faces) == 0:
        return clean

    # Compact vertex indices
    used_verts, inverse = np.unique(active_faces, return_inverse=True)
    comp_verts = verts[used_verts]
    comp_faces = inverse.reshape(-1, 3)

    decimated = trimesh.Trimesh(vertices=comp_verts, faces=comp_faces, process=True)
    decimated.update_faces(decimated.nondegenerate_faces())
    decimated.fix_normals()
    return decimated


def _triangle_quality(mesh: trimesh.Trimesh) -> float:
    """Compute mean equilateral triangle quality in [0, 1]."""
    if len(mesh.faces) == 0:
        return 0.0
    tris = mesh.vertices[mesh.faces]
    e1 = np.linalg.norm(tris[:, 1] - tris[:, 0], axis=1)
    e2 = np.linalg.norm(tris[:, 2] - tris[:, 1], axis=1)
    e3 = np.linalg.norm(tris[:, 0] - tris[:, 2], axis=1)
    denom = e1 * e1 + e2 * e2 + e3 * e3 + 1e-12
    areas = mesh.area_faces
    quality = (4.0 * np.sqrt(3.0) * areas) / denom
    return float(np.clip(np.mean(quality), 0.0, 1.0))


def optimize_and_decimate(
    parts: list[SubMeshPart],
    raw_combined: trimesh.Trimesh,
    target_faces: int,
) -> OptimizationResult:
    """Run proportional per-part QEM decimation, re-unwrap UVs, and measure geometric fidelity."""
    t0 = time.perf_counter()
    raw_face_count = max(1, len(raw_combined.faces))

    decimated_parts: list[SubMeshPart] = []
    for part in parts:
        part_faces = len(part.mesh.faces)
        share = max(16, int(round(target_faces * (part_faces / raw_face_count))))
        # Preserve small focal/emissive parts at reasonable detail
        if part.emissive:
            share = max(share, min(part_faces, 96))
        dec_mesh = qem_decimate_mesh(part.mesh, target_faces=share)
        decimated_parts.append(
            SubMeshPart(
                name=part.name,
                material_key=part.material_key,
                mesh=dec_mesh,
                emissive=part.emissive,
            )
        )

    # Re-unwrap UVs onto the decimated mesh using identical atlas regions
    uv_res = unwrap_assembly(decimated_parts)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    # Measure surface fidelity against the original raw mesh
    raw_samples, _ = trimesh.sample.sample_surface(raw_combined, min(10000, max(3000, len(raw_combined.faces))))
    dec_verts = uv_res.combined_mesh.vertices
    if len(dec_verts) > 0 and len(raw_samples) > 0:
        tree = cKDTree(raw_samples)
        dists, _ = tree.query(dec_verts, k=1)
        mean_err = float(np.mean(dists))
        hausdorff = float(np.percentile(dists, 98))
    else:
        mean_err = 0.0
        hausdorff = 0.0

    dec_face_count = len(uv_res.combined_mesh.faces)
    reduction_pct = max(0.0, (1.0 - dec_face_count / raw_face_count) * 100.0)

    report = QEMReport(
        raw_faces=raw_face_count,
        decimated_faces=dec_face_count,
        target_faces=target_faces,
        reduction_percent=round(reduction_pct, 2),
        mean_surface_error=round(mean_err, 5),
        hausdorff_approx=round(hausdorff, 5),
        mean_triangle_quality=round(_triangle_quality(uv_res.combined_mesh), 4),
        decimation_time_ms=round(elapsed_ms, 2),
    )

    return OptimizationResult(
        parts=uv_res.parts,
        combined_mesh=uv_res.combined_mesh,
        uvs=uv_res.uvs,
        atlas_regions=uv_res.atlas_regions,
        uv_coverage=uv_res.uv_coverage,
        qem_report=report,
    )
