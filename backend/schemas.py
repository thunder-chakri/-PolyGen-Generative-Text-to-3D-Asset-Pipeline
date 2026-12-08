"""Pydantic schemas for PolyGen API requests, streaming telemetry, and asset outputs."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """Input payload for generating a 3D asset from text."""

    prompt: str = Field(
        ...,
        min_length=3,
        max_length=600,
        description="Natural language description of the 3D asset to generate.",
        examples=["A rusted, medieval broadsword with a glowing blue sapphire in the hilt"],
    )
    target_polycount: int = Field(
        default=4500,
        ge=400,
        le=50000,
        description="Target polygon face count after Quadric Error Metrics (QEM) decimation.",
    )
    texture_resolution: Literal[256, 512, 1024] = Field(
        default=512,
        description="Square pixel dimension for synthesized PBR texture maps.",
    )
    style: Literal["realistic", "stylized", "low_poly", "sci_fi", "medieval"] = Field(
        default="realistic",
        description="Visual art direction preset applied during prompt & PBR synthesis.",
    )
    engine_mode: Literal["auto", "procedural", "neural_hf"] = Field(
        default="auto",
        description="3D generation backend selection.",
    )
    seed: int | None = Field(
        default=None,
        ge=0,
        le=2_147_483_647,
        description="Optional deterministic random seed for reproducible generation.",
    )


class ComponentSpec(BaseModel):
    """Semantic sub-part extracted from a prompt blueprint."""

    name: str
    role: str
    material_key: str
    emissive: bool = False
    relative_scale: tuple[float, float, float] = (1.0, 1.0, 1.0)


class MaterialSpec(BaseModel):
    """Target PBR properties inferred for a surface material."""

    key: str
    base_color_hex: str
    roughness: float = Field(ge=0.0, le=1.0)
    metalness: float = Field(ge=0.0, le=1.0)
    wear_level: float = Field(ge=0.0, le=1.0, default=0.25)
    emissive_hex: str | None = None
    emissive_strength: float = Field(ge=0.0, le=5.0, default=0.0)


class PromptBlueprint(BaseModel):
    """Structured semantic blueprint produced by Stage 1 Prompt Engine."""

    original_prompt: str
    enhanced_prompt: str
    archetype: str
    style: str
    components: list[ComponentSpec]
    materials: list[MaterialSpec]
    emissive_accents: list[str]
    semantic_similarity: float = Field(ge=0.0, le=1.0)
    llm_backend: str


class MeshStats(BaseModel):
    """Geometric quality and topology metrics for a 3D mesh."""

    vertices: int
    faces: int
    watertight: bool
    bounding_box_min: list[float]
    bounding_box_max: list[float]
    extents: list[float]
    surface_area: float
    volume: float
    has_uvs: bool
    uv_coverage: float = Field(ge=0.0, le=1.0)


class QEMReport(BaseModel):
    """Quantitative Quadric Error Metrics decimation report."""

    raw_faces: int
    decimated_faces: int
    target_faces: int
    reduction_percent: float
    mean_surface_error: float
    hausdorff_approx: float
    mean_triangle_quality: float
    decimation_time_ms: float
    algorithm: str = "Garland-Heckbert Quadric Error Metrics (QEM)"


class ArtifactURLs(BaseModel):
    """Downloadable artifact endpoints for a generated 3D asset."""

    glb: str
    gltf: str
    obj: str
    mtl: str
    albedo: str
    normal: str
    roughness: str
    metalness: str
    emissive: str
    depth: str


class StageEvent(BaseModel):
    """Real-time WebSocket progress message emitted by the pipeline."""

    job_id: str
    stage: str
    stage_index: int
    total_stages: int
    status: Literal["running", "completed", "failed"]
    message: str
    progress_pct: float
    elapsed_ms: float
    metrics: dict[str, Any] = Field(default_factory=dict)


class GenerationResult(BaseModel):
    """Complete output returned after all 6 pipeline stages finish."""

    job_id: str
    status: Literal["completed", "failed"]
    blueprint: PromptBlueprint
    raw_mesh_stats: MeshStats
    optimized_mesh_stats: MeshStats
    qem_report: QEMReport
    artifacts: ArtifactURLs
    stage_timings_ms: dict[str, float]
    total_time_ms: float
    created_at: str
