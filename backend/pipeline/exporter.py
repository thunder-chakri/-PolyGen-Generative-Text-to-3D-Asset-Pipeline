"""Stage 6: Game-Engine Ready glTF 2.0 (.glb / .gltf) & Wavefront (.obj / .mtl) Exporter."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from backend.pipeline.texture_synthesizer import PBRTextureSet


def _pack_metallic_roughness(roughness_img: Image.Image, metalness_img: Image.Image) -> Image.Image:
    """Pack glTF 2.0 metallicRoughnessTexture (G = roughness, B = metalness, R = 255)."""
    r_arr = np.asarray(roughness_img.convert("L"), dtype=np.uint8)
    m_arr = np.asarray(metalness_img.convert("L"), dtype=np.uint8)
    ones = np.full_like(r_arr, 255, dtype=np.uint8)
    packed = np.stack([ones, r_arr, m_arr], axis=-1)
    return Image.fromarray(packed, mode="RGB")


def export_assets(
    mesh: trimesh.Trimesh,
    uvs: np.ndarray,
    textures: PBRTextureSet,
    output_dir: Path,
    asset_name: str = "polygen_asset",
) -> dict[str, Path]:
    """Export optimized mesh + PBR textures to .glb, .gltf, .obj, and .mtl."""
    output_dir.mkdir(parents=True, exist_ok=True)

    packed_mr = _pack_metallic_roughness(textures.roughness, textures.metalness)

    material = trimesh.visual.material.PBRMaterial(
        name=f"{asset_name}_pbr",
        baseColorTexture=textures.albedo,
        metallicRoughnessTexture=packed_mr,
        normalTexture=textures.normal,
        emissiveTexture=textures.emissive,
        emissiveFactor=[1.0, 1.0, 1.0],
        metallicFactor=1.0,
        roughnessFactor=1.0,
        doubleSided=True,
    )

    export_mesh = mesh.copy()
    export_mesh.visual = trimesh.visual.TextureVisuals(uv=uvs, material=material)

    scene = trimesh.Scene({asset_name: export_mesh})

    glb_path = output_dir / "model.glb"
    glb_bytes = scene.export(file_type="glb")
    glb_path.write_bytes(glb_bytes)

    gltf_path = output_dir / "model.gltf"
    gltf_data = scene.export(file_type="gltf")
    if isinstance(gltf_data, dict):
        # Embed or write companion files + main gltf JSON
        for fname, content in gltf_data.items():
            target = output_dir / ("model.gltf" if fname == "model.gltf" else fname)
            if isinstance(content, (bytes, bytearray)):
                target.write_bytes(content)
            else:
                target.write_text(str(content), encoding="utf-8")
    elif isinstance(gltf_data, (bytes, bytearray)):
        gltf_path.write_bytes(gltf_data)
    else:
        gltf_path.write_text(str(gltf_data), encoding="utf-8")

    # Export Wavefront .obj + companion .mtl referencing albedo/normal/roughness maps
    obj_path = output_dir / "model.obj"
    mtl_path = output_dir / "model.mtl"
    obj_str = trimesh.exchange.obj.export_obj(export_mesh, include_normals=True, include_texture=True, mtl_name="model.mtl")
    obj_path.write_text(obj_str, encoding="utf-8")

    mtl_content = (
        "# PolyGen PBR Material Definition\n"
        f"newmtl {asset_name}_pbr\n"
        "Ka 0.150 0.150 0.150\n"
        "Kd 1.000 1.000 1.000\n"
        "Ks 0.500 0.500 0.500\n"
        "Ns 64.0\n"
        "d 1.0\n"
        "illum 2\n"
        "map_Kd albedo.png\n"
        "map_Bump normal.png\n"
        "map_Ns roughness.png\n"
        "map_Ke emissive.png\n"
    )
    mtl_path.write_text(mtl_content, encoding="utf-8")

    return {
        "glb": glb_path,
        "gltf": gltf_path,
        "obj": obj_path,
        "mtl": mtl_path,
    }
