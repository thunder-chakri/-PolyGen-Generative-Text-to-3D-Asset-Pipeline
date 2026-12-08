"""Unit tests for Stage 2 MeshGenerator and Stage 5 QEM decimation."""

from backend.pipeline.mesh_generator import MeshGenerator
from backend.pipeline.mesh_optimizer import optimize_and_decimate
from backend.pipeline.prompt_engine import PromptEngine


def test_mesh_generation_and_qem_decimation() -> None:
    engine = PromptEngine()
    gen = MeshGenerator()

    bp = engine.analyze("A rusted, medieval broadsword with a glowing blue sapphire in the hilt", style="medieval")
    assembly = gen.generate(bp)

    assert len(assembly.parts) >= 5
    assert len(assembly.mesh.faces) > 2000

    opt = optimize_and_decimate(assembly.parts, assembly.mesh, target_faces=1800)
    assert opt.qem_report.decimated_faces < opt.qem_report.raw_faces
    assert opt.qem_report.reduction_percent > 20.0
    assert opt.qem_report.mean_surface_error < 0.05
    assert 0.0 < opt.qem_report.mean_triangle_quality <= 1.0
    assert len(opt.uvs) == len(opt.combined_mesh.vertices)
