"""FastAPI server providing REST + WebSocket streaming endpoints for PolyGen."""

from __future__ import annotations

import json
import mimetypes
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.config import EVALUATION_DIR, OUTPUT_DIR, settings
from backend.pipeline.orchestrator import PolyGenOrchestrator, list_saved_jobs
from backend.schemas import GenerateRequest, GenerationResult, StageEvent

app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Multi-stage Generative Text-to-3D Asset Pipeline with QEM Decimation & PBR glTF 2.0 Export.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = PolyGenOrchestrator()

CURATED_PRESETS = [
    {
        "title": "Medieval Sapphire Broadsword",
        "prompt": "A rusted, medieval broadsword with a glowing blue sapphire in the hilt",
        "style": "medieval",
        "target_polycount": 4500,
    },
    {
        "title": "Tavern Oak Chair",
        "prompt": "A carved wooden medieval tavern chair with forged iron corner rivets",
        "style": "medieval",
        "target_polycount": 3200,
    },
    {
        "title": "Cyberpunk Recon Drone",
        "prompt": "A futuristic stealth titanium quadcopter drone with glowing cyan optical sensor",
        "style": "sci_fi",
        "target_polycount": 5000,
    },
    {
        "title": "Arcane Emerald Elixir",
        "prompt": "A glowing emerald magic potion flask with ornate gold collar and oak cork",
        "style": "stylized",
        "target_polycount": 3800,
    },
    {
        "title": "Paladin War Helmet",
        "prompt": "A knight forged steel helmet with golden crest and glowing amber visor",
        "style": "medieval",
        "target_polycount": 4200,
    },
    {
        "title": "Quantum Supply Crate",
        "prompt": "A sci-fi dark titanium cargo crate with glowing purple energy strips",
        "style": "sci_fi",
        "target_polycount": 3000,
    },
]


@app.get("/api/health")
def health() -> dict:
    """Return service status and runtime capabilities."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.version,
        "backend_mode": settings.backend_mode,
        "hf_configured": bool(settings.hf_token),
        "openai_configured": bool(settings.openai_api_key),
    }


@app.get("/api/presets")
def get_presets() -> dict:
    """Return curated prompt examples for rapid evaluation and demonstration."""
    return {"presets": CURATED_PRESETS}


@app.post("/api/generate", response_model=GenerationResult)
async def generate_asset(request: GenerateRequest) -> GenerationResult:
    """Run the full 6-stage Text-to-3D pipeline synchronously over HTTP."""
    return await orchestrator.run(request)


@app.websocket("/ws/generate")
async def generate_asset_ws(websocket: WebSocket) -> None:
    """Stream real-time stage telemetry while running the Text-to-3D pipeline."""
    await websocket.accept()
    try:
        raw_payload = await websocket.receive_json()
        req = GenerateRequest(**raw_payload)

        async def emit_event(evt: StageEvent) -> None:
            await websocket.send_json({"type": "stage", "data": evt.model_dump()})

        result = await orchestrator.run(req, progress_cb=emit_event)
        await websocket.send_json({"type": "result", "data": result.model_dump()})
    except WebSocketDisconnect:
        return
    except Exception as exc:
        await websocket.send_json({"type": "error", "message": str(exc)})
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@app.get("/api/jobs")
def get_recent_jobs() -> dict:
    """Return recently generated 3D asset jobs."""
    return {"jobs": list_saved_jobs(OUTPUT_DIR)}


@app.get("/api/jobs/{job_id}", response_model=GenerationResult)
def get_job(job_id: str) -> GenerationResult:
    """Retrieve stored generation metadata for a specific job."""
    result_path = OUTPUT_DIR / job_id / "result.json"
    if not result_path.exists():
        raise HTTPException(status_code=404, detail="Job not found")
    return GenerationResult(**json.loads(result_path.read_text(encoding="utf-8")))


@app.get("/api/assets/{job_id}/{filename}")
def download_asset(job_id: str, filename: str) -> FileResponse:
    """Serve generated 3D models (.glb/.gltf/.obj/.mtl) and PBR textures (.png)."""
    safe_job = Path(job_id).name
    safe_file = Path(filename).name
    target = (OUTPUT_DIR / safe_job / safe_file).resolve()
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Asset file not found")

    ext = target.suffix.lower()
    media_map = {
        ".glb": "model/gltf-binary",
        ".gltf": "model/gltf+json",
        ".obj": "text/plain",
        ".mtl": "text/plain",
        ".png": "image/png",
        ".bin": "application/octet-stream",
    }
    media_type = media_map.get(ext) or mimetypes.guess_type(str(target))[0] or "application/octet-stream"
    return FileResponse(path=target, media_type=media_type, filename=safe_file)


@app.get("/api/evaluation")
def get_evaluation_results() -> dict:
    """Serve quantitative benchmark results generated by backend.evaluate."""
    eval_file = EVALUATION_DIR / "evaluation_results.json"
    if not eval_file.exists():
        raise HTTPException(status_code=404, detail="Evaluation results not generated yet")
    return json.loads(eval_file.read_text(encoding="utf-8"))
