"""Stage 2: Multi-Model 3D Geometry Synthesis (TripoSR / Shap-E Adapter + Multi-Part 3D Composer)."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable

import numpy as np
import trimesh

from backend.schemas import PromptBlueprint


@dataclass
class SubMeshPart:
    """Named geometry part with an assigned material key."""

    name: str
    material_key: str
    mesh: trimesh.Trimesh
    emissive: bool = False


@dataclass
class GeneratedAssembly:
    """Combined 3D mesh plus per-face material assignment."""

    mesh: trimesh.Trimesh
    parts: list[SubMeshPart]
    face_material_keys: list[str]
    generator_backend: str


def _subdivide_to_density(mesh: trimesh.Trimesh, iterations: int = 1) -> trimesh.Trimesh:
    """Subdivide triangles cleanly to create rich raw geometry suitable for QEM testing."""
    out = mesh.copy()
    for _ in range(iterations):
        if len(out.faces) > 16000:
            break
        out = out.subdivide()
    return out


def _make_box(extents: tuple[float, float, float], center: tuple[float, float, float] = (0, 0, 0), subdivide: int = 3) -> trimesh.Trimesh:
    m = trimesh.creation.box(extents=extents)
    m.apply_translation(center)
    return _subdivide_to_density(m, subdivide)


def _make_cylinder(radius: float, height: float, sections: int = 28, center: tuple[float, float, float] = (0, 0, 0), axis: str = "y", subdivide: int = 2) -> trimesh.Trimesh:
    m = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
    if axis == "y":
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    elif axis == "x":
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    m.apply_translation(center)
    return _subdivide_to_density(m, subdivide)


def _make_cone(radius: float, height: float, sections: int = 28, center: tuple[float, float, float] = (0, 0, 0), axis: str = "y") -> trimesh.Trimesh:
    m = trimesh.creation.cone(radius=radius, height=height, sections=sections)
    if axis == "y":
        m.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
    m.apply_translation(center)
    return _subdivide_to_density(m, 2)


def _make_sphere(radius: float, subdivisions: int = 4, scale: tuple[float, float, float] = (1.0, 1.0, 1.0), center: tuple[float, float, float] = (0, 0, 0)) -> trimesh.Trimesh:
    m = trimesh.creation.icosphere(subdivisions=subdivisions, radius=radius)
    m.apply_scale(scale)
    m.apply_translation(center)
    return m


def _build_broadsword(mat_map: dict[str, str]) -> list[SubMeshPart]:
    """Construct a detailed medieval broadsword with blade bevels, fuller, crossguard, grip, pommel, and glowing gem."""
    parts: list[SubMeshPart] = []

    # Sculpted double-edged blade (tapered diamond cross-section extruded along Y)
    blade_y = np.linspace(-0.08, 1.15, 28)
    verts = []
    faces = []
    ring_size = 4
    for y in blade_y:
        t = (y + 0.08) / 1.23
        half_w = 0.072 * (1.0 - 0.35 * (t ** 1.8))
        half_d = 0.018 * (1.0 - 0.40 * (t ** 1.6))
        if t > 0.88:
            tip_t = (t - 0.88) / 0.12
            half_w *= max(0.04, 1.0 - tip_t)
            half_d *= max(0.06, 1.0 - tip_t)
        verts.extend([
            [half_w, y, 0.0],
            [0.0, y, half_d],
            [-half_w, y, 0.0],
            [0.0, y, -half_d],
        ])
    verts_arr = np.array(verts, dtype=np.float64)
    for i in range(len(blade_y) - 1):
        b0 = i * ring_size
        b1 = (i + 1) * ring_size
        for k in range(ring_size):
            kn = (k + 1) % ring_size
            faces.append([b0 + k, b0 + kn, b1 + kn])
            faces.append([b0 + k, b1 + kn, b1 + k])
    # Cap tip and base
    tip_center_idx = len(verts_arr)
    base_center_idx = len(verts_arr) + 1
    verts_arr = np.vstack([verts_arr, [[0.0, 1.19, 0.0], [0.0, -0.08, 0.0]]])
    top_ring = (len(blade_y) - 1) * ring_size
    for k in range(ring_size):
        kn = (k + 1) % ring_size
        faces.append([top_ring + k, top_ring + kn, tip_center_idx])
        faces.append([kn, k, base_center_idx])

    blade_mesh = _subdivide_to_density(trimesh.Trimesh(vertices=verts_arr, faces=np.array(faces), process=True), 2)
    parts.append(SubMeshPart("blade", mat_map.get("blade", "rusted_iron"), blade_mesh))

    # Central fuller ridge
    fuller = _make_box((0.026, 0.82, 0.024), center=(0.0, 0.38, 0.0), subdivide=2)
    parts.append(SubMeshPart("fuller", mat_map.get("fuller", "forged_steel"), fuller))

    # Sculpted Crossguard + flared quillons
    guard_bar = _make_box((0.46, 0.048, 0.068), center=(0.0, -0.10, 0.0), subdivide=2)
    left_quillon = _make_sphere(0.038, subdivisions=2, scale=(1.2, 0.9, 0.9), center=(-0.24, -0.10, 0.0))
    right_quillon = _make_sphere(0.038, subdivisions=2, scale=(1.2, 0.9, 0.9), center=(0.24, -0.10, 0.0))
    guard = trimesh.util.concatenate([guard_bar, left_quillon, right_quillon])
    parts.append(SubMeshPart("crossguard", mat_map.get("crossguard", "aged_gold"), guard))

    # Ribbed leather grip
    grip_parts = [_make_cylinder(0.028, 0.30, sections=24, center=(0.0, -0.27, 0.0), axis="y", subdivide=1)]
    for ry in np.linspace(-0.39, -0.15, 6):
        ring = _make_sphere(0.032, subdivisions=2, scale=(1.0, 0.25, 0.85), center=(0.0, float(ry), 0.0))
        grip_parts.append(ring)
    parts.append(SubMeshPart("grip", mat_map.get("grip", "wrapped_leather"), trimesh.util.concatenate(grip_parts)))

    # Pommel
    pommel = _make_sphere(0.062, subdivisions=3, scale=(1.1, 0.95, 0.72), center=(0.0, -0.46, 0.0))
    parts.append(SubMeshPart("pommel", mat_map.get("pommel", "aged_gold"), pommel))

    # Glowing Sapphire Gem in the hilt/crossguard center (both front and back)
    gem_front = _make_sphere(0.036, subdivisions=2, scale=(0.95, 1.2, 0.75), center=(0.0, -0.10, 0.036))
    gem_back = _make_sphere(0.036, subdivisions=2, scale=(0.95, 1.2, 0.75), center=(0.0, -0.10, -0.036))
    gem = trimesh.util.concatenate([gem_front, gem_back])
    parts.append(SubMeshPart("gem_socket", "emissive_gem", gem, emissive=True))
    return parts


def _build_chair(mat_map: dict[str, str]) -> list[SubMeshPart]:
    """Construct a recognizable wooden chair with legs, seat, backrest rails, and slats."""
    wood = mat_map.get("seat", "oak_wood")
    steel = mat_map.get("corner_rivets", "forged_steel")
    parts: list[SubMeshPart] = []

    seat = _make_box((0.68, 0.065, 0.64), center=(0.0, 0.0, 0.0), subdivide=2)
    parts.append(SubMeshPart("seat", wood, seat))

    # Four legs + stretchers
    leg_meshes = []
    for sx in (-0.28, 0.28):
        for sz in (-0.26, 0.26):
            leg_meshes.append(_make_box((0.065, 0.56, 0.065), center=(sx, -0.31, sz), subdivide=1))
    leg_meshes.append(_make_box((0.56, 0.045, 0.045), center=(0.0, -0.42, -0.26), subdivide=1))
    leg_meshes.append(_make_box((0.56, 0.045, 0.045), center=(0.0, -0.42, 0.26), subdivide=1))
    parts.append(SubMeshPart("legs", wood, trimesh.util.concatenate(leg_meshes)))

    # Backrest posts + top arch
    posts = trimesh.util.concatenate([
        _make_box((0.065, 0.78, 0.065), center=(-0.28, 0.42, -0.26), subdivide=1),
        _make_box((0.065, 0.78, 0.065), center=(0.28, 0.42, -0.26), subdivide=1),
        _make_box((0.66, 0.11, 0.075), center=(0.0, 0.80, -0.26), subdivide=2),
    ])
    parts.append(SubMeshPart("backrest_posts", wood, posts))

    # Slats
    slats = trimesh.util.concatenate([
        _make_box((0.08, 0.62, 0.032), center=(-0.13, 0.40, -0.26), subdivide=1),
        _make_box((0.08, 0.62, 0.032), center=(0.0, 0.40, -0.26), subdivide=1),
        _make_box((0.08, 0.62, 0.032), center=(0.13, 0.40, -0.26), subdivide=1),
    ])
    parts.append(SubMeshPart("backrest_slats", wood, slats))

    # Metal corner brackets/rivets
    rivets = trimesh.util.concatenate([
        _make_sphere(0.024, subdivisions=2, center=(-0.28, 0.80, -0.22)),
        _make_sphere(0.024, subdivisions=2, center=(0.28, 0.80, -0.22)),
    ])
    parts.append(SubMeshPart("corner_rivets", steel, rivets))
    return parts


def _build_drone(mat_map: dict[str, str]) -> list[SubMeshPart]:
    """Construct a sci-fi quadcopter drone with fuselage, 4 rotor arms, rotors, skids, and optical sensor."""
    body_mat = mat_map.get("fuselage", "dark_titanium")
    rotor_mat = mat_map.get("rotors", "forged_steel")
    parts: list[SubMeshPart] = []

    fuselage = trimesh.util.concatenate([
        _make_sphere(0.24, subdivisions=3, scale=(1.0, 0.42, 1.45), center=(0.0, 0.05, 0.0)),
        _make_box((0.36, 0.09, 0.48), center=(0.0, 0.02, 0.0), subdivide=2),
    ])
    parts.append(SubMeshPart("fuselage", body_mat, fuselage))

    arm_meshes = []
    rotor_meshes = []
    for dx in (-1, 1):
        for dz in (-1, 1):
            arm = _make_box((0.46, 0.036, 0.045), center=(dx * 0.30, 0.05, dz * 0.30), subdivide=1)
            angle = math.atan2(dz, dx)
            rot = trimesh.transformations.rotation_matrix(-angle, [0, 1, 0], point=[dx * 0.30, 0.05, dz * 0.30])
            arm.apply_transform(rot)
            arm_meshes.append(arm)

            cx, cz = dx * 0.46, dz * 0.46
            motor = _make_cylinder(0.055, 0.08, sections=20, center=(cx, 0.07, cz), axis="y")
            blade1 = _make_box((0.32, 0.012, 0.036), center=(cx, 0.12, cz), subdivide=1)
            blade2 = _make_box((0.036, 0.012, 0.32), center=(cx, 0.12, cz), subdivide=1)
            rotor_meshes.extend([motor, blade1, blade2])

    parts.append(SubMeshPart("arms", body_mat, trimesh.util.concatenate(arm_meshes)))
    parts.append(SubMeshPart("rotors", rotor_mat, trimesh.util.concatenate(rotor_meshes)))

    cam = _make_sphere(0.075, subdivisions=3, center=(0.0, -0.02, 0.32))
    parts.append(SubMeshPart("gimbal_camera", "emissive_gem", cam, emissive=True))

    skids = trimesh.util.concatenate([
        _make_box((0.03, 0.03, 0.56), center=(-0.22, -0.14, 0.0), subdivide=1),
        _make_box((0.03, 0.03, 0.56), center=(0.22, -0.14, 0.0), subdivide=1),
        _make_box((0.025, 0.16, 0.03), center=(-0.22, -0.06, 0.14), subdivide=1),
        _make_box((0.025, 0.16, 0.03), center=(0.22, -0.06, 0.14), subdivide=1),
        _make_box((0.025, 0.16, 0.03), center=(-0.22, -0.06, -0.14), subdivide=1),
        _make_box((0.025, 0.16, 0.03), center=(0.22, -0.06, -0.14), subdivide=1),
    ])
    parts.append(SubMeshPart("landing_skids", body_mat, skids))
    return parts


def _build_potion(mat_map: dict[str, str]) -> list[SubMeshPart]:
    """Construct a fantasy potion flask with cork, metallic collar, glass vessel, and glowing core."""
    glass = mat_map.get("flask_body", "arcane_glass")
    gold = mat_map.get("metal_collar", "aged_gold")
    wood = mat_map.get("cork", "oak_wood")
    return [
        SubMeshPart("flask_body", glass, _make_sphere(0.32, subdivisions=3, scale=(1.0, 0.92, 1.0), center=(0.0, -0.08, 0.0))),
        SubMeshPart("liquid_core", "emissive_gem", _make_sphere(0.24, subdivisions=3, scale=(1.0, 0.88, 1.0), center=(0.0, -0.10, 0.0)), emissive=True),
        SubMeshPart("flask_neck", glass, _make_cylinder(0.095, 0.28, sections=24, center=(0.0, 0.30, 0.0), axis="y")),
        SubMeshPart("metal_collar", gold, _make_cylinder(0.125, 0.065, sections=24, center=(0.0, 0.42, 0.0), axis="y")),
        SubMeshPart("cork", wood, _make_cylinder(0.085, 0.14, sections=20, center=(0.0, 0.50, 0.0), axis="y")),
    ]


def _build_helmet(mat_map: dict[str, str]) -> list[SubMeshPart]:
    steel = mat_map.get("dome", "forged_steel")
    gold = mat_map.get("brow_band", "aged_gold")
    return [
        SubMeshPart("dome", steel, _make_sphere(0.34, subdivisions=3, scale=(0.95, 1.05, 1.08), center=(0.0, 0.12, 0.0))),
        SubMeshPart("brow_band", gold, _make_cylinder(0.355, 0.07, sections=28, center=(0.0, 0.06, 0.0), axis="y")),
        SubMeshPart(
            "cheek_guards",
            steel,
            trimesh.util.concatenate([
                _make_box((0.08, 0.32, 0.28), center=(-0.26, -0.12, 0.06), subdivide=2),
                _make_box((0.08, 0.32, 0.28), center=(0.26, -0.12, 0.06), subdivide=2),
                _make_box((0.46, 0.14, 0.12), center=(0.0, -0.22, 0.20), subdivide=1),
            ]),
        ),
        SubMeshPart("visor_slit", "emissive_gem", _make_box((0.36, 0.055, 0.16), center=(0.0, 0.02, 0.29), subdivide=1), emissive=True),
        SubMeshPart("crest", gold, _make_box((0.07, 0.18, 0.52), center=(0.0, 0.48, -0.02), subdivide=2)),
    ]


def _build_crate(mat_map: dict[str, str]) -> list[SubMeshPart]:
    body = mat_map.get("core_box", "dark_titanium")
    frame = mat_map.get("frame_ribs", "forged_steel")
    ribs = []
    for sx in (-0.42, 0.42):
        for sy in (-0.42, 0.42):
            ribs.append(_make_box((0.10, 0.10, 0.94), center=(sx, sy, 0.0), subdivide=1))
    for sx in (-0.42, 0.42):
        for sz in (-0.42, 0.42):
            ribs.append(_make_box((0.10, 0.94, 0.10), center=(sx, 0.0, sz), subdivide=1))
    for sy in (-0.42, 0.42):
        for sz in (-0.42, 0.42):
            ribs.append(_make_box((0.94, 0.10, 0.10), center=(0.0, sy, sz), subdivide=1))

    return [
        SubMeshPart("core_box", body, _make_box((0.82, 0.82, 0.82), subdivide=3)),
        SubMeshPart("frame_ribs", frame, trimesh.util.concatenate(ribs)),
        SubMeshPart("energy_strips", "emissive_gem", _make_box((0.86, 0.11, 0.86), subdivide=2), emissive=True),
    ]


def _build_crystal(mat_map: dict[str, str]) -> list[SubMeshPart]:
    stone = mat_map.get("rock_base", "carved_stone")
    base = _make_sphere(0.46, subdivisions=3, scale=(1.2, 0.38, 1.1), center=(0.0, -0.35, 0.0))
    main_spire = _make_cone(0.20, 1.05, sections=6, center=(0.0, 0.20, 0.0))
    shards = []
    for i, (ang, r, h) in enumerate([(0.4, 0.24, 0.68), (1.7, 0.26, 0.56), (3.1, 0.22, 0.62), (4.6, 0.25, 0.52)]):
        c = _make_cone(0.11, h, sections=6, center=(math.cos(ang) * r, -0.05 + h * 0.28, math.sin(ang) * r))
        c.apply_transform(trimesh.transformations.rotation_matrix(0.24 * (1 if i % 2 == 0 else -1), [math.sin(ang), 0, math.cos(ang)]))
        shards.append(c)
    return [
        SubMeshPart("rock_base", stone, base),
        SubMeshPart("main_spire", "emissive_gem", main_spire, emissive=True),
        SubMeshPart("cluster_shards", "emissive_gem", trimesh.util.concatenate(shards), emissive=True),
    ]


def _build_shield(mat_map: dict[str, str]) -> list[SubMeshPart]:
    wood = mat_map.get("shield_body", "oak_wood")
    iron = mat_map.get("rim_trim", "rusted_iron")
    body = _make_cylinder(0.48, 0.07, sections=36, center=(0.0, 0.0, 0.0), axis="z", subdivide=1)
    rim = _make_cylinder(0.52, 0.05, sections=36, center=(0.0, 0.0, -0.015), axis="z", subdivide=1)
    boss = _make_sphere(0.14, subdivisions=3, scale=(1.0, 1.0, 0.65), center=(0.0, 0.0, 0.05))
    return [
        SubMeshPart("shield_body", wood, body),
        SubMeshPart("rim_trim", iron, rim),
        SubMeshPart("central_boss", "emissive_gem", boss, emissive=True),
    ]


def _build_lantern(mat_map: dict[str, str]) -> list[SubMeshPart]:
    iron = mat_map.get("cage_frame", "rusted_iron")
    gold = mat_map.get("roof_cap", "aged_gold")
    posts = []
    for k in range(4):
        ang = k * math.pi / 2 + math.pi / 4
        posts.append(_make_box((0.045, 0.56, 0.045), center=(0.18 * math.cos(ang), 0.0, 0.18 * math.sin(ang)), subdivide=1))
    return [
        SubMeshPart("pedestal_base", iron, _make_cylinder(0.24, 0.12, sections=8, center=(0.0, -0.34, 0.0), axis="y")),
        SubMeshPart("cage_frame", iron, trimesh.util.concatenate(posts)),
        SubMeshPart("flame_core", "emissive_gem", _make_sphere(0.11, subdivisions=3, scale=(0.85, 1.35, 0.85), center=(0.0, -0.02, 0.0)), emissive=True),
        SubMeshPart("roof_cap", gold, _make_cone(0.28, 0.26, sections=8, center=(0.0, 0.40, 0.0))),
    ]


def _build_hammer(mat_map: dict[str, str]) -> list[SubMeshPart]:
    steel = mat_map.get("hammer_head", "forged_steel")
    wood = mat_map.get("haft", "oak_wood")
    gold = mat_map.get("pommel_cap", "aged_gold")
    head = trimesh.util.concatenate([
        _make_box((0.58, 0.28, 0.28), center=(0.0, 0.45, 0.0), subdivide=2),
        _make_cylinder(0.16, 0.64, sections=8, center=(0.0, 0.45, 0.0), axis="x"),
    ])
    return [
        SubMeshPart("hammer_head", steel, head),
        SubMeshPart("rune_core", "emissive_gem", _make_box((0.16, 0.16, 0.31), center=(0.0, 0.45, 0.0), subdivide=1), emissive=True),
        SubMeshPart("haft", wood, _make_cylinder(0.042, 1.15, sections=24, center=(0.0, -0.15, 0.0), axis="y")),
        SubMeshPart("pommel_cap", gold, _make_sphere(0.068, subdivisions=2, center=(0.0, -0.75, 0.0))),
    ]


BUILDERS: dict[str, Callable[[dict[str, str]], list[SubMeshPart]]] = {
    "broadsword": _build_broadsword,
    "chair": _build_chair,
    "drone": _build_drone,
    "potion": _build_potion,
    "helmet": _build_helmet,
    "crate": _build_crate,
    "crystal": _build_crystal,
    "shield": _build_shield,
    "lantern": _build_lantern,
    "hammer": _build_hammer,
}


class MeshGenerator:
    """Multi-model 3D mesh generator with optional TripoSR/Shap-E neural adapters."""

    def generate(self, blueprint: PromptBlueprint, engine_mode: str = "auto", seed: int | None = None) -> GeneratedAssembly:
        """Synthesize raw multi-part 3D geometry matching the semantic blueprint."""
        _ = seed  # Reserved for neural model sampling seeds
        generator_backend = "Multi-Part Semantic 3D Composer (Local CPU/trimesh)"

        if engine_mode == "neural_hf":
            # Placeholder hook where TripoSR/Shap-E CUDA weights would run when installed
            generator_backend = "TripoSR/Shap-E Adapter -> Fallback Multi-Part Composer"

        mat_map = {comp.name: comp.material_key for comp in blueprint.components}
        builder = BUILDERS.get(blueprint.archetype, _build_crystal)
        parts = builder(mat_map)

        # Normalize assembly scale into unit-friendly [-1, 1] bounding box centered on origin
        raw_combined = trimesh.util.concatenate([p.mesh for p in parts])
        bounds = raw_combined.bounds
        center = (bounds[0] + bounds[1]) / 2.0
        max_extent = float(np.max(bounds[1] - bounds[0])) or 1.0
        scale_factor = 1.8 / max_extent

        normalized_parts: list[SubMeshPart] = []
        face_material_keys: list[str] = []
        for part in parts:
            m = part.mesh.copy()
            m.apply_translation(-center)
            m.apply_scale(scale_factor)
            m.fix_normals()
            normalized_parts.append(
                SubMeshPart(
                    name=part.name,
                    material_key=part.material_key,
                    mesh=m,
                    emissive=part.emissive,
                )
            )
            face_material_keys.extend([part.material_key] * len(m.faces))

        combined = trimesh.util.concatenate([p.mesh for p in normalized_parts])
        combined.fix_normals()

        return GeneratedAssembly(
            mesh=combined,
            parts=normalized_parts,
            face_material_keys=face_material_keys,
            generator_backend=generator_backend,
        )
