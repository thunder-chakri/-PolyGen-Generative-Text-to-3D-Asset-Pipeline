# Project Report: "PolyGen" — Generative Text-to-3D Asset Pipeline

**Organization:** Infotact Solutions (Electronic City, Bengaluru)  
**Assignment Ref. No.:** `ITS/GAI/1318`  
**Intern:** G Jnana Chaitanya Reddy (`jnanachaitanyareddygollapalli@gmail.com`)  
**Role:** Associate L1. Intern — Generative AI Domain  
**Batch / Team:** Batch-22.1 · Team Group No 14  

---

## 1. Abstract

**"PolyGen"** is an end-to-end generative AI pipeline designed for rapid 3D asset synthesis from natural language descriptions. Addressing the high manual overhead of sculpting meshes, unwrapping UVs, and authoring Physically Based Rendering (PBR) textures in traditional digital content creation tools, PolyGen orchestrates six modular stages: semantic prompt blueprinting, multi-part 3D geometry synthesis, seam-split triplanar UV atlas packing, PBR + depth map synthesis, Garland-Heckbert Quadric Error Metrics (QEM) polygon decimation, and game-engine-ready glTF 2.0 (`.glb` / `.gltf`) and Wavefront (`.obj` / `.mtl`) export. An interactive WebGL studio built with React and Three.js (`@react-three/fiber`) provides real-time WebSocket progress streaming, HDRI/PMREM lighting inspection, PBR map previews, and standalone GitHub Pages deployment.

---

## 2. Problem Statement & Objectives

Video game studios, virtual reality teams, and spatial computing developers require large volumes of custom 3D assets. Manual modeling pipelines require specialized artists to spend hours modeling topology, unwrapping UV islands, and painting diffuse, normal, roughness, metalness, and emissive textures.

PolyGen's core objectives are:
1. **Multi-Model Orchestration:** Chain prompt analysis, 3D geometry synthesis, UV unwrapping, texture synthesis, and QEM mesh optimization instead of relying on single-turn LLM calls.
2. **Recognizable Topology:** Generate coherent multi-part 3D structures (blades, guards, grips, chairs, drones, flasks, helmets) rather than amorphous blobs.
3. **Real-Time Streaming Feedback:** Stream live stage telemetry and metrics over WebSockets (`/ws/generate`).
4. **Game-Ready Optimization:** Decimate dense raw meshes down to target triangle budgets using Quadric Error Metrics while preserving geometric fidelity and UVs.
5. **Industry Standard Export:** Package assets into binary `.glb` and `.gltf` formats ready for Unreal Engine, Unity, and Blender.

---

## 3. System Architecture & Module Design

### 3.1 Stage 1 — Prompt Enhancement & Semantic Blueprint (`prompt_engine.py`)
- Uses `scikit-learn` TF-IDF vectorization (`ngram_range=(1, 2)`) and cosine similarity combined with domain token matching to classify prompts across 10 core 3D archetypes.
- Extracts PBR material presets (`rusted_iron`, `forged_steel`, `dark_titanium`, `aged_gold`, `oak_wood`, `wrapped_leather`, `arcane_glass`, `carved_stone`) and emissive accents (`sapphire`, `cyan`, `emerald`, `crimson`, `violet`, `amber`).
- Supports optional `OPENAI_API_KEY` LLM prompt expansion while remaining 100% functional offline.

### 3.2 Stage 2 — 3D Geometry Synthesis (`mesh_generator.py`)
- Provides neural backend adapter hooks (`TripoSR` / `Shap-E`) alongside a deterministic **Multi-Part Semantic 3D Composer** powered by `trimesh` and `numpy`.
- Each part (e.g., `blade`, `fuller`, `crossguard`, `grip`, `pommel`, `gem_socket`) is constructed with clean surface subdivisions, normalized to a centered unit bounding box, and tagged with its target material key.

### 3.3 Stage 3 — Automatic UV Unwrapping (`uv_unwrapper.py`)
- Allocates non-overlapping, 4%-padded square UV atlas tiles in `[0, 1]^2` for each material key.
- Unwraps every sub-mesh via seam-split triplanar box projection along each triangle's dominant normal axis, eliminating cross-axis UV stretching and computing UV atlas utilization.

### 3.4 Stage 4 — PBR Texture & Depth Map Synthesis (`texture_synthesizer.py`)
- Renders an orthographic Z-buffer depth map (`depth.png`) suitable for ControlNet depth conditioning.
- Synthesizes aligned `albedo.png`, `normal.png` (Sobel gradient of multi-octave fBM height fields), `roughness.png`, `metalness.png`, and `emissive.png` maps tailored to each material's physical properties.

### 3.5 Stage 5 — Garland-Heckbert QEM Decimation (`mesh_optimizer.py`)
- Computes per-vertex symmetric $4\times 4$ fundamental error quadrics $Q_v = \sum p p^T$ from incident triangle planes $p = [a, b, c, d]^T$.
- Iteratively collapses minimum-cost edges in a priority min-heap solving $Q_{12}\bar{v}$ for optimal vertex placement until reaching proportional per-part polygon budgets.
- Evaluates surface deviation (`mean_surface_error` and 98th-percentile `hausdorff_approx`) via `scipy.spatial.cKDTree` and mean triangle equilateral quality.

### 3.6 Stage 6 — Engine Export & WebGL Studio (`exporter.py` & `frontend/`)
- Packs `metallicRoughnessTexture` per the glTF 2.0 specification (`G = roughness`, `B = metalness`) and exports `model.glb`, `model.gltf`, `model.obj`, and `model.mtl`.
- Renders interactive assets in `@react-three/fiber` with procedural `RoomEnvironment` PMREM lighting, wireframe toggle, grid, orbit controls, and PBR map inspection.

---

## 4. Verification, Testing & Benchmark Results

- **Automated Test Suite (`pytest -v`):** Covers prompt blueprinting, archetype classification, multi-part mesh generation, QEM polygon reduction, UV bounds, PBR map generation, `.glb`/`.obj` export validation, and WebSocket streaming telemetry.
- **Quantitative Benchmark (`python -m backend.evaluate`):** Evaluates 8 diverse 3D prompts plus a 5-point QEM rate-distortion sweep on the Medieval Sapphire Broadsword. Exact measured metrics and charts are stored in `evaluation/evaluation_results.json`, `evaluation/evaluation_report.md`, and `evaluation/charts/`.

---

## 5. Conclusion & Future Scope

PolyGen delivers a complete, reproducible Text-to-3D asset engineering platform suitable for indie game development and XR prototyping. Future enhancements include direct local CUDA execution of TripoSR/InstantMesh and Stable Diffusion XL ControlNet depth pipelines when deployed on dedicated GPU servers, multi-view normal-map baking, and skeletal auto-rigging for animated character props.
