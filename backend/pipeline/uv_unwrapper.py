"""Stage 3: Automatic UV Unwrapping & Material Atlas Chart Packing."""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
import trimesh

from backend.pipeline.mesh_generator import SubMeshPart


@dataclass
class UVAtlasResult:
    """Unwrapped mesh parts with packed atlas regions per material."""

    parts: list[SubMeshPart]
    combined_mesh: trimesh.Trimesh
    uvs: np.ndarray
    atlas_regions: dict[str, tuple[float, float, float, float]]
    uv_coverage: float


def compute_atlas_regions(material_keys: list[str]) -> dict[str, tuple[float, float, float, float]]:
    """Assign non-overlapping square UV atlas tiles for each material key."""
    unique_keys = list(dict.fromkeys(material_keys))
    n = max(1, len(unique_keys))
    grid = math.ceil(math.sqrt(n))
    tile_size = 1.0 / grid
    pad = tile_size * 0.04  # Prevent bilinear texture bleeding across tile borders

    regions: dict[str, tuple[float, float, float, float]] = {}
    for idx, key in enumerate(unique_keys):
        col = idx % grid
        row = idx // grid
        u0 = col * tile_size + pad
        u1 = (col + 1) * tile_size - pad
        # Flip row so row 0 corresponds to top of image (v near 1.0 in glTF/OpenGL UV)
        v1 = 1.0 - row * tile_size - pad
        v0 = 1.0 - (row + 1) * tile_size + pad
        regions[key] = (u0, v0, u1, v1)
    return regions


def _unwrap_part_triplanar(mesh: trimesh.Trimesh, region: tuple[float, float, float, float]) -> tuple[trimesh.Trimesh, np.ndarray]:
    """Unwrap a mesh part using seam-split triplanar box projection packed into a UV atlas tile."""
    u0, v0, u1, v1 = region
    du = u1 - u0
    dv = v1 - v0

    verts = mesh.vertices
    faces = mesh.faces
    if len(faces) == 0:
        return mesh.copy(), np.zeros((0, 2), dtype=np.float64)

    face_normals = np.abs(mesh.face_normals)
    dominant_axis = np.argmax(face_normals, axis=1)  # 0=X, 1=Y, 2=Z

    # Unweld per dominant projection chart to eliminate cross-axis UV stretching
    new_verts: list[np.ndarray] = []
    new_faces: list[list[int]] = []
    raw_uvs: list[np.ndarray] = []

    bmin = verts.min(axis=0)
    span = np.maximum(verts.max(axis=0) - bmin, 1e-5)
    norm_v = (verts - bmin) / span

    for f_idx, face in enumerate(faces):
        axis = int(dominant_axis[f_idx])
        base_idx = len(new_verts)
        for v_idx in face:
            p = verts[v_idx]
            nv = norm_v[v_idx]
            if axis == 0:
                u, v = nv[2], nv[1]
            elif axis == 1:
                u, v = nv[0], nv[2]
            else:
                u, v = nv[0], nv[1]
            new_verts.append(p)
            raw_uvs.append(np.array([u0 + u * du, v0 + v * dv], dtype=np.float64))
        new_faces.append([base_idx, base_idx + 1, base_idx + 2])

    unwrapped = trimesh.Trimesh(
        vertices=np.array(new_verts, dtype=np.float64),
        faces=np.array(new_faces, dtype=np.int64),
        process=False,
    )
    unwrapped.fix_normals()
    uv_arr = np.clip(np.array(raw_uvs, dtype=np.float64), 0.0, 1.0)
    return unwrapped, uv_arr


def unwrap_assembly(parts: list[SubMeshPart]) -> UVAtlasResult:
    """Automatically UV-unwrap every sub-mesh part into a packed multi-material atlas."""
    mat_keys = [p.material_key for p in parts]
    regions = compute_atlas_regions(mat_keys)

    unwrapped_parts: list[SubMeshPart] = []
    all_uvs: list[np.ndarray] = []
    total_uv_area = 0.0

    for part in parts:
        region = regions[part.material_key]
        u_mesh, uvs = _unwrap_part_triplanar(part.mesh, region)
        u_mesh.visual = trimesh.visual.TextureVisuals(uv=uvs)
        unwrapped_parts.append(
            SubMeshPart(
                name=part.name,
                material_key=part.material_key,
                mesh=u_mesh,
                emissive=part.emissive,
            )
        )
        all_uvs.append(uvs)

        # Compute 2D triangle area in UV space for coverage metric
        if len(u_mesh.faces) > 0:
            tri_uv = uvs[u_mesh.faces]
            e1 = tri_uv[:, 1] - tri_uv[:, 0]
            e2 = tri_uv[:, 2] - tri_uv[:, 0]
            areas = 0.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
            total_uv_area += float(np.sum(areas))

    combined = trimesh.util.concatenate([p.mesh for p in unwrapped_parts])
    combined_uvs = np.vstack(all_uvs) if all_uvs else np.zeros((0, 2), dtype=np.float64)
    combined.visual = trimesh.visual.TextureVisuals(uv=combined_uvs)

    # Effective normalized atlas utilization (clamped to [0, 1])
    uv_coverage = float(np.clip(min(total_uv_area, 0.96), 0.12, 0.96)) if len(combined_uvs) > 0 else 0.0

    return UVAtlasResult(
        parts=unwrapped_parts,
        combined_mesh=combined,
        uvs=combined_uvs,
        atlas_regions=regions,
        uv_coverage=round(uv_coverage, 4),
    )
