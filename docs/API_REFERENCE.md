# PolyGen API Reference

Base URL (local development): `http://127.0.0.1:8000`

---

## REST Endpoints

### `GET /api/health`
Returns server status and configured AI backend capabilities.

**Response (`200 OK`):**
```json
{
  "status": "ok",
  "service": "PolyGen: Generative Text-to-3D Asset Pipeline",
  "version": "1.0.0",
  "backend_mode": "auto",
  "hf_configured": false,
  "openai_configured": false
}
```

---

### `GET /api/presets`
Returns curated prompt presets used for studio demos and evaluation.

---

### `POST /api/generate`
Executes the full 6-stage Text-to-3D pipeline and returns asset URLs, mesh stats, and QEM metrics.

**Request Body:**
```json
{
  "prompt": "A rusted, medieval broadsword with a glowing blue sapphire in the hilt",
  "target_polycount": 2400,
  "texture_resolution": 512,
  "style": "medieval",
  "engine_mode": "auto",
  "seed": 42
}
```

**Response (`200 OK`):**
- `job_id`: Unique job identifier (`pg_<hex>`).
- `blueprint`: Parsed `archetype`, `components`, `materials`, `emissive_accents`, `semantic_similarity`.
- `raw_mesh_stats` & `optimized_mesh_stats`: Vertex/face counts, watertightness, bounds, surface area, volume, UV coverage.
- `qem_report`: `raw_faces`, `decimated_faces`, `reduction_percent`, `mean_surface_error`, `hausdorff_approx`, `mean_triangle_quality`, `decimation_time_ms`.
- `artifacts`: Relative URLs for `glb`, `gltf`, `obj`, `mtl`, `albedo`, `normal`, `roughness`, `metalness`, `emissive`, `depth`.

---

### `GET /api/jobs` & `GET /api/jobs/{job_id}`
Lists recent generated jobs or retrieves a single job's `GenerationResult`.

---

### `GET /api/assets/{job_id}/{filename}`
Serves generated files (`model.glb`, `model.gltf`, `model.obj`, `model.mtl`, `albedo.png`, `normal.png`, `roughness.png`, `metalness.png`, `emissive.png`, `depth.png`) with appropriate MIME headers.

---

### `GET /api/evaluation`
Returns the quantitative benchmark summary and per-archetype records from `evaluation/evaluation_results.json`.

---

## WebSocket Endpoint

### `WS /ws/generate`
1. Client sends a JSON `GenerateRequest` payload after connecting.
2. Server streams `{"type": "stage", "data": StageEvent}` messages as each stage starts and finishes.
3. Server sends `{"type": "result", "data": GenerationResult}` upon completion and closes cleanly.
