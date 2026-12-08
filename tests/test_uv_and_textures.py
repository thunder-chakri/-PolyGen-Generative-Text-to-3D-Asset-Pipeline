"""Unit tests for Stage 3 UV Unwrapping and Stage 4 PBR Texture Synthesis."""

from pathlib import Path

from backend.pipeline.mesh_generator import MeshGenerator
from backend.pipeline.prompt_engine import PromptEngine
from backend.pipeline.texture_synthesizer import synthesize_pbr_textures
from backend.pipeline.uv_unwrapper import unwrap_assembly


def test_uv_unwrap_and_pbr_texture_maps(tmp_path: Path) -> None:
    bp = PromptEngine().analyze("A glowing emerald magic potion flask with gold collar", style="stylized")
    assembly = MeshGenerator().generate(bp)
    uv_res = unwrap_assembly(assembly.parts)

    assert len(uv_res.uvs) == len(uv_res.combined_mesh.vertices)
    assert (uv_res.uvs >= 0.0).all() and (uv_res.uvs <= 1.0).all()
    assert 0.1 <= uv_res.uv_coverage <= 1.0

    tex_set = synthesize_pbr_textures(
        blueprint=bp,
        mesh=uv_res.combined_mesh,
        atlas_regions=uv_res.atlas_regions,
        output_dir=tmp_path,
        resolution=256,
        seed=7,
    )
    for key in ("albedo", "normal", "roughness", "metalness", "emissive", "depth"):
        p = tex_set.paths[key]
        assert p.exists()
        assert p.stat().st_size > 100
