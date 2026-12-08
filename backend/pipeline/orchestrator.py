"""Multi-stage streaming orchestrator for the PolyGen Text-to-3D pipeline."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Awaitable, Callable
import uuid

import numpy as np
import trimesh

from backend.config import OUTPUT_DIR
from backend.pipeline.exporter import export_assets
from backend.pipeline.mesh_generator import MeshGenerator
from backend.pipeline.mesh_optimizer import optimize_and_decimate
from backend.pipeline.prompt_engine import PromptEngine
from backend.pipeline.texture_synthesizer import synthesize_pbr_textures
from backend.pipeline.uv_unwrapper import unwrap_assembly
from backend.schemas import (
    ArtifactURLs,
    GenerateRequest,
    GenerationResult,
    MeshStats,
    StageEvent,
)

ProgressCallback = Callable[[StageEvent], Awaitable[None]]

STAGES = [
    ("prompt_analysis", "Prompt Enhancement & Semantic 3D Blueprint"),
    ("mesh_generation", "3D Geometry Synthesis (Multi-Part Mesh)"),
    ("uv_unwrapping", "Automatic UV Unwrapping & Atlas Packing"),
    ("texture_synthesis", "PBR Texture Atlas & Depth Map Synthesis"),
    ("qem_decimation", "Quadric Error Metrics (QEM) Decimation"),
    ("glb_export", "glTF 2.0 (.glb / .gltf) & Wavefront (.obj) Export"),
]


def compute_mesh_stats(mesh: trimesh.Trimesh, has_uvs: bool, uv_coverage: float) -> MeshStats:
    """Compute geometric & topological metrics for a trimesh object."""
    bounds = mesh.bounds if len(mesh.vertices) > 0 else np.zeros((2, 3))
    extents = bounds[1] - bounds[0]
    try:
        vol = float(abs(mesh.volume)) if mesh.is_watertight else float(np.prod(np.maximum(extents, 1e-4)) * 0.35)
    except Exception:
        vol = 0.0

    return MeshStats(
        vertices=int(len(mesh.vertices)),
        faces=int(len(mesh.faces)),
        watertight=bool(mesh.is_watertight),
        bounding_box_min=[round(float(x), 4) for x in bounds[0]],
        bounding_box_max=[round(float(x), 4) for x in bounds[1]],
        extents=[round(float(x), 4) for x in extents],
        surface_area=round(float(mesh.area), 4),
        volume=round(vol, 4),
        has_uvs=has_uvs,
        uv_coverage=round(uv_coverage, 4),
    )


class PolyGenOrchestrator:
    """Runs all 6 Text-to-3D stages sequentially and streams telemetry events."""

    def __init__(self, output_root: Path = OUTPUT_DIR) -> None:
        self.output_root = output_root
        self.output_root.mkdir(parents=True, exist_ok=True)
        self.prompt_engine = PromptEngine()
        self.mesh_generator = MeshGenerator()

    async def _emit(
        self,
        callback: ProgressCallback | None,
        job_id: str,
        stage_idx: int,
        status: str,
        message: str,
        elapsed_ms: float,
        metrics: dict | None = None,
    ) -> None:
        if callback is None:
            return
        stage_key, _ = STAGES[stage_idx]
        total = len(STAGES)
        pct = round(((stage_idx + (1.0 if status == "completed" else 0.25)) / total) * 100.0, 1)
        event = StageEvent(
            job_id=job_id,
            stage=stage_key,
            stage_index=stage_idx + 1,
            total_stages=total,
            status=status,  # type: ignore[arg-type]
            message=message,
            progress_pct=min(100.0, pct),
            elapsed_ms=round(elapsed_ms, 2),
            metrics=metrics or {},
        )
        await callback(event)

    async def run(
        self,
        request: GenerateRequest,
        job_id: str | None = None,
        progress_cb: ProgressCallback | None = None,
    ) -> GenerationResult:
        """Execute the full Text-to-3D pipeline asynchronously."""
        jid = job_id or f"pg_{uuid.uuid4().hex[:10]}"
        job_dir = self.output_root / jid
        job_dir.mkdir(parents=True, exist_ok=True)

        total_t0 = time.perf_counter()
        timings: dict[str, float] = {}
        seed = request.seed if request.seed is not None else abs(hash(request.prompt)) % 100_000

        # Stage 1: Prompt Analysis
        t0 = time.perf_counter()
        await self._emit(progress_cb, jid, 0, "running", "Parsing prompt & constructing semantic 3D blueprint...", 0.0)
        blueprint = await asyncio.to_thread(self.prompt_engine.analyze, request.prompt, request.style)
        dt = (time.perf_counter() - t0) * 1000.0
        timings["prompt_analysis"] = round(dt, 2)
        await self._emit(
            progress_cb,
            jid,
            0,
            "completed",
            f"Matched archetype '{blueprint.archetype}' with {len(blueprint.components)} parts",
            dt,
            {"archetype": blueprint.archetype, "similarity": blueprint.semantic_similarity},
        )

        # Stage 2: 3D Mesh Generation
        t0 = time.perf_counter()
        await self._emit(progress_cb, jid, 1, "running", "Synthesizing multi-part 3D geometry...", 0.0)
        assembly = await asyncio.to_thread(self.mesh_generator.generate, blueprint, request.engine_mode, seed)
        dt = (time.perf_counter() - t0) * 1000.0
        timings["mesh_generation"] = round(dt, 2)
        await self._emit(
            progress_cb,
            jid,
            1,
            "completed",
            f"Generated raw mesh ({len(assembly.mesh.faces):,} faces) via {assembly.generator_backend}",
            dt,
            {"raw_faces": len(assembly.mesh.faces), "raw_vertices": len(assembly.mesh.vertices)},
        )

        # Stage 3: Automatic UV Unwrapping
        t0 = time.perf_counter()
        await self._emit(progress_cb, jid, 2, "running", "Unwrapping UVs & packing material atlas charts...", 0.0)
        uv_res = await asyncio.to_thread(unwrap_assembly, assembly.parts)
        raw_stats = compute_mesh_stats(uv_res.combined_mesh, has_uvs=True, uv_coverage=uv_res.uv_coverage)
        dt = (time.perf_counter() - t0) * 1000.0
        timings["uv_unwrapping"] = round(dt, 2)
        await self._emit(
            progress_cb,
            jid,
            2,
            "completed",
            f"Packed {len(uv_res.atlas_regions)} material charts ({uv_res.uv_coverage * 100:.1f}% atlas utilization)",
            dt,
            {"uv_coverage": uv_res.uv_coverage, "charts": len(uv_res.atlas_regions)},
        )

        # Stage 4: PBR Texture Synthesis
        t0 = time.perf_counter()
        await self._emit(
            progress_cb,
            jid,
            3,
            "running",
            f"Synthesizing {request.texture_resolution}px PBR textures & ControlNet depth map...",
            0.0,
        )
        textures = await asyncio.to_thread(
            synthesize_pbr_textures,
            blueprint,
            uv_res.combined_mesh,
            uv_res.atlas_regions,
            job_dir,
            request.texture_resolution,
            seed,
        )
        dt = (time.perf_counter() - t0) * 1000.0
        timings["texture_synthesis"] = round(dt, 2)
        await self._emit(
            progress_cb,
            jid,
            3,
            "completed",
            f"Synthesized 6 PBR & depth maps ({request.texture_resolution}x{request.texture_resolution})",
            dt,
            {"resolution": request.texture_resolution},
        )

        # Stage 5: QEM Decimation
        t0 = time.perf_counter()
        await self._emit(
            progress_cb,
            jid,
            4,
            "running",
            f"Running Quadric Error Metrics (QEM) decimation toward {request.target_polycount:,} faces...",
            0.0,
        )
        opt_res = await asyncio.to_thread(
            optimize_and_decimate,
            uv_res.parts,
            assembly.mesh,
            request.target_polycount,
        )
        opt_stats = compute_mesh_stats(opt_res.combined_mesh, has_uvs=True, uv_coverage=opt_res.uv_coverage)
        dt = (time.perf_counter() - t0) * 1000.0
        timings["qem_decimation"] = round(dt, 2)
        await self._emit(
            progress_cb,
            jid,
            4,
            "completed",
            f"Decimated {opt_res.qem_report.raw_faces:,} -> {opt_res.qem_report.decimated_faces:,} faces "
            f"(-{opt_res.qem_report.reduction_percent:.1f}%)",
            dt,
            opt_res.qem_report.model_dump(),
        )

        # Stage 6: Game-Engine Export (.glb / .gltf / .obj)
        t0 = time.perf_counter()
        await self._emit(progress_cb, jid, 5, "running", "Packaging binary .glb, .gltf, and .obj/.mtl exports...", 0.0)
        await asyncio.to_thread(
            export_assets,
            opt_res.combined_mesh,
            opt_res.uvs,
            textures,
            job_dir,
            f"polygen_{blueprint.archetype}",
        )
        dt = (time.perf_counter() - t0) * 1000.0
        timings["glb_export"] = round(dt, 2)
        await self._emit(progress_cb, jid, 5, "completed", "Exported game-ready .glb, .gltf, and .obj assets", dt)

        base_url = f"/api/assets/{jid}"
        artifacts = ArtifactURLs(
            glb=f"{base_url}/model.glb",
            gltf=f"{base_url}/model.gltf",
            obj=f"{base_url}/model.obj",
            mtl=f"{base_url}/model.mtl",
            albedo=f"{base_url}/albedo.png",
            normal=f"{base_url}/normal.png",
            roughness=f"{base_url}/roughness.png",
            metalness=f"{base_url}/metalness.png",
            emissive=f"{base_url}/emissive.png",
            depth=f"{base_url}/depth.png",
        )

        total_ms = round((time.perf_counter() - total_t0) * 1000.0, 2)
        result = GenerationResult(
            job_id=jid,
            status="completed",
            blueprint=blueprint,
            raw_mesh_stats=raw_stats,
            optimized_mesh_stats=opt_stats,
            qem_report=opt_res.qem_report,
            artifacts=artifacts,
            stage_timings_ms=timings,
            total_time_ms=total_ms,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        (job_dir / "result.json").write_text(result.model_dump_json(indent=2), encoding="utf-8")
        return result


def list_saved_jobs(output_root: Path = OUTPUT_DIR, limit: int = 12) -> list[dict]:
    """Load metadata for recently generated assets."""
    if not output_root.exists():
        return []
    items = []
    for p in sorted(output_root.glob("pg_*/result.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:limit]:
        try:
            items.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue
    return items
