# PolyGen System Architecture

**Project:** `"PolyGen": Generative Text-to-3D Asset Pipeline`  
**Assignment Reference:** `ITS/GAI/1318` — Infotact Solutions (Generative AI Domain)

---

## 1. High-Level Multi-Stage Pipeline

PolyGen orchestrates six distinct computational stages in an asynchronous streaming pipeline (`backend/pipeline/orchestrator.py`), transforming a natural-language description into a UV-unwrapped, PBR-textured, QEM-decimated `.glb` asset:

```text
[User Prompt]
      │
      ▼
1. PromptEngine (backend/pipeline/prompt_engine.py)
   ├─ TF-IDF + Cosine Similarity Archetype Retrieval (10 core archetypes)
   ├─ Material & Emissive Accent Parsing (rusted_iron, forged_steel, oak_wood, emissive_gem, ...)
   └─ Optional LLM Blueprint Expansion (OPENAI_API_KEY)
      │
      ▼
2. MeshGenerator (backend/pipeline/mesh_generator.py)
   ├─ TripoSR / Shap-E Neural Adapter Hook (GPU / HF_TOKEN when available)
   └─ Multi-Part Semantic 3D Composer (trimesh + NumPy) -> Raw Multi-Part Assembly
      │
      ▼
3. UV Unwrapper (backend/pipeline/uv_unwrapper.py)
   ├─ Material Atlas Chart Allocation (non-overlapping padded [0, 1]^2 tiles)
   └─ Seam-Split Triplanar Box Projection -> Unwrapped UVs + Coverage Metric
      │
      ▼
4. PBR Texture Synthesizer (backend/pipeline/texture_synthesizer.py)
   ├─ Orthographic Depth Conditioning Map (ControlNet-compatible Z-buffer)
   └─ Multi-Material 256/512/1024px Maps: Albedo, Normal (Sobel), Roughness, Metalness, Emissive
      │
      ▼
5. Mesh Optimizer & QEM Decimation (backend/pipeline/mesh_optimizer.py)
   ├─ Proportional Per-Part Garland-Heckbert Quadric Error Metrics (QEM) Edge Collapse
   ├─ UV Re-Projection onto Decimated Topology
   └─ cKDTree Surface Deviation, 98th-Percentile Hausdorff Approx & Triangle Quality
      │
      ▼
6. Exporter & WebGL Studio (backend/pipeline/exporter.py + frontend/src/components/SceneViewer.jsx)
   ├─ glTF 2.0 (.glb / .gltf) with Packed MetallicRoughness (G=Roughness, B=Metalness)
   ├─ Wavefront (.obj + .mtl)
   └─ Interactive React Three Fiber WebGL Canvas + Procedural PMREM Studio Lighting
```

---

## 2. Streaming Telemetry Architecture

Long-running 3D synthesis benefits from real-time feedback rather than opaque HTTP blocking:

- **WebSocket Endpoint (`/ws/generate`)**: Accepts a `GenerateRequest` JSON payload, executes each stage in worker threads (`asyncio.to_thread`), and streams `StageEvent` JSON packets (`stage`, `stage_index`, `status`, `progress_pct`, `elapsed_ms`, `metrics`) immediately upon stage start and completion.
- **Synchronous REST Endpoint (`/api/generate`)**: Runs the identical orchestrator for automated testing, CI pipelines, and batch evaluation.

---

## 3. Hybrid Deployment Architecture (Local + GitHub Pages)

To ensure reliable access for both local GPU/CPU development and static web demonstration on GitHub Pages:

1. **Connected Mode**: When `GET /api/health` succeeds, the React frontend streams generation via FastAPI WebSockets and loads server-exported `.glb` files via Three.js `GLTFLoader`.
2. **Standalone Browser Studio Mode**: When hosted statically (e.g., GitHub Pages) without a running Python server, `frontend/src/utils/clientPolyGen.js` synthesizes the multi-part Three.js geometry, HTML5 Canvas PBR maps, and binary `.glb` download via `GLTFExporter` directly in the browser.
