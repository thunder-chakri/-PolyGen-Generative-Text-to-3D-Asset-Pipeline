# PolyGen: Generative Text-to-3D Asset Pipeline

> **Infotact Solutions — Associate L1. Intern Project (Generative AI)**  
> **Assignment Ref.:** `ITS/GAI/1318` | **Intern:** G Jnana Chaitanya Reddy | **Team:** Group No 14

[![CI & GitHub Pages Deploy](https://github.com/thunder-chakri/-PolyGen-Generative-Text-to-3D-Asset-Pipeline/actions/workflows/deploy.yml/badge.svg)](https://github.com/thunder-chakri/-PolyGen-Generative-Text-to-3D-Asset-Pipeline/actions/workflows/deploy.yml)

**PolyGen** is an end-to-end multi-stage generative AI pipeline that transforms natural-language text prompts into game-ready, UV-unwrapped, PBR-textured `.glb` / `.gltf` / `.obj` 3D assets—complete with real-time WebSocket stage telemetry, Garland-Heckbert Quadric Error Metrics (QEM) polygon decimation, and an interactive Three.js (`react-three-fiber`) WebGL Studio.

---

## Live Demo & Deployment

- **Live Web Studio (GitHub Pages):** `https://thunder-chakri.github.io/-PolyGen-Generative-Text-to-3D-Asset-Pipeline/`
- **Hybrid Execution Architecture:**
  - **Full Python Pipeline Mode:** Connects to the local FastAPI + WebSocket backend (`http://127.0.0.1:8000`) for `trimesh` geometry processing, QEM edge-collapse decimation, ControlNet/Stable Diffusion or high-res PBR texture synthesis, and binary `.glb` packaging.
  - **Standalone Browser Studio Mode:** Runs directly on GitHub Pages with an integrated Three.js geometry synthesizer, procedural PBR canvas map generator, and client-side `GLTFExporter` when no local backend is active.

---

## Architecture Overview

```text
Text Prompt ("A rusted, medieval broadsword with a glowing blue sapphire in the hilt")
   │
   ▼
[Stage 1] Prompt Enhancement & Semantic 3D Blueprint (LLM / Prompt Engine + Vector Cache)
   │  └─ Decomposes prompt into structural sub-meshes, materials, & polycount targets
   ▼
[Stage 2] 3D Geometry Synthesis (TripoSR / Shap-E Adapter + Multi-Part 3D Composer)
   │  └─ Produces raw high-density .obj mesh with clean multi-part topology
   ▼
[Stage 3] Automatic UV Unwrapping & Atlas Packing (trimesh + Chart Projection)
   │  └─ Generates seam-free UV coordinates and depth/normal maps
   ▼
[Stage 4] PBR Texture Synthesis (Stable Diffusion + ControlNet Depth / Procedural PBR Engine)
   │  └─ Synthesizes 1024x1024 Albedo, Normal, Roughness, Metalness, Emissive & Depth maps
   ▼
[Stage 5] Quadric Error Metrics (QEM) Decimation (Garland-Heckbert Edge Collapse)
   │  └─ Reduces dense meshes (e.g., 15k–500k faces) to game-ready polycounts (~2k–10k faces)
   ▼
[Stage 6] Game-Engine Export & WebGL Viewer (.glb / .gltf / .obj + React Three Fiber)
      └─ Interactive HDRI-lit 3D inspection & Unreal/Unity-ready .glb download
```

---

## Project Structure

```text
PolyGen/
├── backend/
│   ├── main.py                     # FastAPI REST + WebSocket streaming server
│   ├── config.py                   # Runtime & optional GPU model configuration
│   ├── schemas.py                  # Pydantic v2 data models
│   ├── evaluate.py                 # Quantitative benchmark & chart generator
│   ├── requirements.txt
│   └── pipeline/
│       ├── prompt_engine.py        # Semantic 3D blueprint & material parser
│       ├── mesh_generator.py       # TripoSR/Shap-E adapter + Multi-part 3D synthesizer
│       ├── uv_unwrapper.py         # Automated UV chart unwrapping
│       ├── texture_synthesizer.py  # ControlNet/SD adapter + PBR texture atlas generator
│       ├── mesh_optimizer.py       # Mesh cleanup + QEM polygon decimation
│       ├── exporter.py             # glTF 2.0 (.glb / .gltf) & .obj/.mtl packager
│       └── orchestrator.py         # Real-time streaming pipeline coordinator
├── frontend/
│   ├── src/
│   │   ├── App.jsx                 # PolyGen Studio workspace
│   │   ├── components/
│   │   │   ├── SceneViewer.jsx     # react-three-fiber WebGL canvas + HDRI lighting
│   │   │   ├── PipelineStepper.jsx # Live WebSocket pipeline progress
│   │   │   ├── PBRInspector.jsx    # PBR map inspector (Albedo/Normal/Rough/Metal/Emissive)
│   │   │   ├── EvaluationPanel.jsx # QEM decimation & benchmark metrics dashboard
│   │   │   └── PromptGallery.jsx   # Curated 3D asset prompt presets
│   │   └── utils/
│   │       └── clientPolyGen.js    # Browser-native fallback synthesizer & GLTFExporter
│   ├── package.json
│   └── vite.config.js
├── tests/                          # Automated pytest suite
├── evaluation/                     # Benchmark JSON, Markdown report & matplotlib charts
├── docs/                           # Architecture, API Reference, User Guide, Report (MD & PDF), PPTX
└── .github/workflows/deploy.yml    # Automated CI tests & GitHub Pages deployment
```

---

## Quick Start (Local Full-Stack)

### 1. Backend Setup (Python 3.10+)
```bash
cd backend
python -m pip install -r requirements.txt
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
*(Run `uvicorn` from the repository root `PolyGen/`.)*

### 2. Frontend Setup (Node.js 20+)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 3. Run Automated Tests & Evaluation Benchmarks
```bash
# Run unit & integration tests
pytest -v

# Run full QEM & pipeline evaluation benchmark
python -m backend.evaluate
```

---

## Deliverables Included

| Deliverable | Location |
|---|---|
| **Source Code (Backend + Frontend + Tests)** | [`backend/`](backend/), [`frontend/`](frontend/), [`tests/`](tests/) |
| **Project Documentation** | [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md), [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) |
| **Project Report (Markdown & PDF)** | [`docs/PROJECT_REPORT.md`](docs/PROJECT_REPORT.md), [`docs/PolyGen_Project_Report.pdf`](docs/PolyGen_Project_Report.pdf) |
| **Presentation Deck (PPTX)** | [`docs/PolyGen_Presentation.pptx`](docs/PolyGen_Presentation.pptx) |
| **Model Evaluation Results & Charts** | [`evaluation/evaluation_results.json`](evaluation/evaluation_results.json), [`evaluation/evaluation_report.md`](evaluation/evaluation_report.md), [`evaluation/charts/`](evaluation/charts/) |
| **Demo Walkthrough Guide** | [`docs/DEMO_GUIDE.md`](docs/DEMO_GUIDE.md) |

---

## Optional Neural Model Acceleration

PolyGen runs out-of-the-box on CPU/GPU via its deterministic multi-part 3D synthesizer and procedural PBR engine. When deployed on a CUDA GPU environment with Hugging Face weights or API access, set environment variables in `.env`:

```env
POLYGEN_BACKEND_MODE=auto          # auto | local_procedural | neural_hf
HF_TOKEN=hf_your_token_here        # Optional: enables Hugging Face Inference / TripoSR / SDXL
OPENAI_API_KEY=sk_your_key_here    # Optional: enables LLM prompt blueprint expansion
```
