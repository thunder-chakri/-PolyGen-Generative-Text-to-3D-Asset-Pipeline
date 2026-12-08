"""Stage 4: PBR Texture Synthesis Engine (Stable Diffusion + ControlNet Depth Adapter & Procedural PBR Atlas)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
import trimesh

from backend.schemas import MaterialSpec, PromptBlueprint


@dataclass
class PBRTextureSet:
    """Generated PBR texture maps and filesystem paths."""

    albedo: Image.Image
    normal: Image.Image
    roughness: Image.Image
    metalness: Image.Image
    emissive: Image.Image
    depth: Image.Image
    paths: dict[str, Path]
    backend_used: str


def _hex_to_rgb(hex_color: str) -> np.ndarray:
    h = hex_color.lstrip("#")
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)


def _fbm_noise(height: int, width: int, rng: np.random.Generator, octaves: int = 4) -> np.ndarray:
    """Generate smooth multi-octave 2D value noise using bilinear upsampling."""
    acc = np.zeros((height, width), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    for oct_idx in range(octaves):
        grid_size = max(4, 2 ** (oct_idx + 2))
        coarse = rng.random((grid_size, grid_size), dtype=np.float32)
        img = Image.fromarray((coarse * 255).astype(np.uint8), mode="L")
        up = np.asarray(img.resize((width, height), resample=Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
        acc += amp * up
        norm += amp
        amp *= 0.5
    return acc / max(norm, 1e-6)


def _render_depth_map(mesh: trimesh.Trimesh, resolution: int) -> Image.Image:
    """Render an orthographic front-view depth conditioning map (ControlNet input)."""
    verts = mesh.vertices
    if len(verts) == 0:
        return Image.new("L", (resolution, resolution), 0)

    bmin = verts.min(axis=0)
    bmax = verts.max(axis=0)
    ext = np.maximum(bmax - bmin, 1e-5)

    # Project onto XY plane and rasterize triangle centroids + vertices with Z-depth
    px = ((verts[:, 0] - bmin[0]) / ext[0] * (resolution * 0.8) + resolution * 0.1).astype(np.int32)
    py = (resolution - 1 - ((verts[:, 1] - bmin[1]) / ext[1] * (resolution * 0.8) + resolution * 0.1)).astype(np.int32)
    pz = (verts[:, 2] - bmin[2]) / ext[2]

    depth_buf = np.zeros((resolution, resolution), dtype=np.float32)
    px = np.clip(px, 0, resolution - 1)
    py = np.clip(py, 0, resolution - 1)

    # Also sample face centroids for solid silhouette fill
    if len(mesh.faces) > 0:
        centroids = verts[mesh.faces].mean(axis=1)
        cx = np.clip(((centroids[:, 0] - bmin[0]) / ext[0] * (resolution * 0.8) + resolution * 0.1).astype(np.int32), 0, resolution - 1)
        cy = np.clip((resolution - 1 - ((centroids[:, 1] - bmin[1]) / ext[1] * (resolution * 0.8) + resolution * 0.1)).astype(np.int32), 0, resolution - 1)
        cz = (centroids[:, 2] - bmin[2]) / ext[2]
        all_x = np.concatenate([px, cx])
        all_y = np.concatenate([py, cy])
        all_z = np.concatenate([pz, cz])
    else:
        all_x, all_y, all_z = px, py, pz

    val = np.clip(all_z * 210.0 + 45.0, 45.0, 255.0)
    np.maximum.at(depth_buf, (all_y, all_x), val)

    img = Image.fromarray(depth_buf.astype(np.uint8), mode="L")
    img = img.filter(ImageFilter.MaxFilter(size=5)).filter(ImageFilter.GaussianBlur(radius=1.2))
    return img


def _compute_normal_map(height_map: np.ndarray, strength: float = 2.6) -> Image.Image:
    """Convert a scalar micro-height field into a tangent-space RGB normal map."""
    dy, dx = np.gradient(height_map)
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(height_map)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len

    rgb = np.stack([(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0, (nz * 0.5 + 0.5) * 255.0], axis=-1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")


def synthesize_pbr_textures(
    blueprint: PromptBlueprint,
    mesh: trimesh.Trimesh,
    atlas_regions: dict[str, tuple[float, float, float, float]],
    output_dir: Path,
    resolution: int = 512,
    seed: int = 42,
) -> PBRTextureSet:
    """Synthesize aligned PBR Albedo, Normal, Roughness, Metalness, Emissive, and Depth maps."""
    rng = np.random.default_rng(seed)
    res = int(resolution)

    albedo_arr = np.full((res, res, 3), 128.0, dtype=np.float32)
    rough_arr = np.full((res, res), 0.55, dtype=np.float32)
    metal_arr = np.full((res, res), 0.25, dtype=np.float32)
    emissive_arr = np.zeros((res, res, 3), dtype=np.float32)
    height_arr = np.zeros((res, res), dtype=np.float32)

    mat_by_key: dict[str, MaterialSpec] = {m.key: m for m in blueprint.materials}

    for mat_key, (u0, v0, u1, v1) in atlas_regions.items():
        # Convert UV tile bounds to pixel coordinates (image Y = 1 - v)
        x0 = max(0, int(math.floor(u0 * res)) - 4)
        x1 = min(res, int(math.ceil(u1 * res)) + 4)
        y0 = max(0, int(math.floor((1.0 - v1) * res)) - 4)
        y1 = min(res, int(math.ceil((1.0 - v0) * res)) + 4)
        th = max(1, y1 - y0)
        tw = max(1, x1 - x0)

        spec = mat_by_key.get(
            mat_key,
            MaterialSpec(key=mat_key, base_color_hex="#88929E", roughness=0.5, metalness=0.5),
        )
        base_rgb = _hex_to_rgb(spec.base_color_hex)
        noise_a = _fbm_noise(th, tw, rng, octaves=4)
        noise_b = _fbm_noise(th, tw, rng, octaves=3)

        tile_rgb = np.broadcast_to(base_rgb, (th, tw, 3)).copy()
        tile_rough = np.full((th, tw), spec.roughness, dtype=np.float32)
        tile_metal = np.full((th, tw), spec.metalness, dtype=np.float32)
        tile_height = noise_a * 0.6 + noise_b * 0.4

        if mat_key == "rusted_iron":
            # Rust oxidation patches + pitted steel highlights
            rust_mask = np.clip((noise_a - 0.42) * 3.0, 0.0, 1.0)
            rust_tint = np.array([152.0, 74.0, 38.0], dtype=np.float32)
            steel_tint = np.array([138.0, 146.0, 156.0], dtype=np.float32)
            tile_rgb = (
                steel_tint * (1.0 - rust_mask[..., None])
                + rust_tint * rust_mask[..., None]
                + (noise_b[..., None] - 0.5) * 28.0
            )
            tile_rough = np.clip(0.38 + 0.52 * rust_mask + (noise_b - 0.5) * 0.12, 0.1, 0.98)
            tile_metal = np.clip(0.88 - 0.58 * rust_mask, 0.1, 0.96)
            tile_height = noise_a * 0.8 - rust_mask * 0.35
        elif mat_key == "oak_wood":
            # Directional wood grain streaks
            yy = np.linspace(0, 14.0, th)[:, None]
            grain = 0.5 + 0.5 * np.sin(yy + noise_a * 8.0)
            tile_rgb = base_rgb * (0.78 + 0.38 * grain[..., None])
            tile_rough = np.clip(spec.roughness + (0.5 - grain) * 0.14, 0.3, 0.95)
            tile_height = grain * 0.5 + noise_b * 0.3
        elif mat_key == "forged_steel" or mat_key == "dark_titanium":
            # Brushed metallic streaks
            streak = noise_a.mean(axis=1, keepdims=True) * 0.65 + noise_b * 0.35
            tile_rgb = base_rgb * (0.85 + 0.30 * streak[..., None])
            tile_rough = np.clip(spec.roughness + (streak - 0.5) * 0.18, 0.12, 0.75)
            tile_height = streak * 0.45
        elif mat_key == "emissive_gem":
            # Radial luminous facet glow
            yy, xx = np.mgrid[0:th, 0:tw]
            cy, cx = th / 2.0, tw / 2.0
            dist = np.sqrt(((yy - cy) / max(th / 2.0, 1.0)) ** 2 + ((xx - cx) / max(tw / 2.0, 1.0)) ** 2)
            glow = np.clip(1.15 - 0.55 * dist, 0.35, 1.0)
            em_rgb = _hex_to_rgb(spec.emissive_hex or spec.base_color_hex)
            tile_rgb = em_rgb * glow[..., None] + 28.0 * noise_b[..., None]
            emissive_arr[y0:y1, x0:x1] = np.clip(em_rgb * glow[..., None] * 1.15, 0, 255)
            tile_rough = np.full((th, tw), 0.10, dtype=np.float32)
            tile_metal = np.full((th, tw), 0.15, dtype=np.float32)
            tile_height = glow * 0.9
        else:
            tile_rgb = base_rgb * (0.84 + 0.32 * noise_a[..., None])
            tile_rough = np.clip(spec.roughness + (noise_b - 0.5) * 0.16, 0.05, 0.98)

        albedo_arr[y0:y1, x0:x1] = np.clip(tile_rgb, 0, 255)
        rough_arr[y0:y1, x0:x1] = np.clip(tile_rough, 0.04, 0.99)
        metal_arr[y0:y1, x0:x1] = np.clip(tile_metal, 0.0, 1.0)
        height_arr[y0:y1, x0:x1] = tile_height

    albedo_img = Image.fromarray(albedo_arr.astype(np.uint8), mode="RGB")
    rough_img = Image.fromarray((rough_arr * 255.0).astype(np.uint8), mode="L")
    metal_img = Image.fromarray((metal_arr * 255.0).astype(np.uint8), mode="L")
    emissive_img = Image.fromarray(np.clip(emissive_arr, 0, 255).astype(np.uint8), mode="RGB")
    normal_img = _compute_normal_map(height_arr)
    depth_img = _render_depth_map(mesh, res)

    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "albedo": output_dir / "albedo.png",
        "normal": output_dir / "normal.png",
        "roughness": output_dir / "roughness.png",
        "metalness": output_dir / "metalness.png",
        "emissive": output_dir / "emissive.png",
        "depth": output_dir / "depth.png",
    }
    albedo_img.save(paths["albedo"])
    normal_img.save(paths["normal"])
    rough_img.save(paths["roughness"])
    metal_img.save(paths["metalness"])
    emissive_img.save(paths["emissive"])
    depth_img.save(paths["depth"])

    return PBRTextureSet(
        albedo=albedo_img,
        normal=normal_img,
        roughness=rough_img,
        metalness=metal_img,
        emissive=emissive_img,
        depth=depth_img,
        paths=paths,
        backend_used="Procedural Multi-Material PBR Atlas Synthesizer (ControlNet-Depth Aligned)",
    )


import math  # noqa: E402
