# PolyGen Weekly Write-Ups & Final Submission Templates

**Project:** `"PolyGen": Generative Text-to-3D Asset Pipeline` (`ITS/GAI/1318`)  
**Repository:** `https://github.com/thunder-chakri/-PolyGen-Generative-Text-to-3D-Asset-Pipeline`  
**Live Studio URL:** `https://thunder-chakri.github.io/-PolyGen-Generative-Text-to-3D-Asset-Pipeline/`

---

## Week 1 Write-Up *(Submitted on Infotact)*
Designed the PolyGen system architecture and semantic 3D blueprint engine (`PromptEngine`) using TF-IDF cosine similarity and material/emissive parsing across 10 3D archetypes. Implemented multi-part 3D geometry synthesis (`MeshGenerator`) with `trimesh` to produce recognizable non-blob `.obj` meshes (e.g., medieval broadsword, chair, drone, potion, helmet). Scaffolded the React + Vite + Three.js (`@react-three/fiber` & `@react-three/drei`) 3D Asset Studio with interactive WebGL rendering, lighting, and FastAPI backend endpoints.

---

## Week 2 Write-Up *(Submitted on Infotact)*
Implemented automatic seam-split triplanar UV unwrapping and atlas packing (`uv_unwrapper.py`), ControlNet-compatible orthographic depth map & multi-material PBR texture synthesis (Albedo, Normal, Roughness, Metalness, Emissive in `texture_synthesizer.py`), and interactive PBR texture previews in the studio UI.

---

## Week 3 Write-Up *(Ready to paste when FINAL Weeks 3–4 unlocks)*
Implemented Garland-Heckbert Quadric Error Metrics (QEM) polygon decimation (`mesh_optimizer.py`) using $4\times 4$ fundamental error quadrics and priority-queue edge collapses to reduce dense meshes down to game-ready triangle budgets while preserving focal emissive geometry. Added `scipy.spatial.cKDTree` surface deviation, 98th-percentile Hausdorff approximation, and triangle quality metrics, plus full PBR MetallicRoughness/Normal/Emissive shader support in the React Three Fiber WebGL viewport.

---

## Week 4 Write-Up *(Ready to paste when FINAL Weeks 3–4 unlocks)*
Completed game-engine export pipeline (`exporter.py`) packaging glTF 2.0 `.glb` / `.gltf` (with packed G=roughness, B=metalness textures) and `.obj` / `.mtl` files streamed over WebSockets (`/ws/generate`). Added procedural PMREM `RoomEnvironment` lighting presets (`studio`, `sunset`, `night`), ran 8-archetype quantitative evaluation benchmarks (`backend/evaluate.py` + matplotlib charts), compiled `docs/PolyGen_Project_Report.pdf` and `docs/PolyGen_Presentation.pptx`, verified `7/7` pytest cases, and deployed the hybrid WebGL Studio live to GitHub Pages via GitHub Actions.

---

## Daily Commit Plan (To Satisfy Infotact 10-Day MID / 20-Day FINAL Rules)
Infotact requires **commits on separate calendar days** with **50+ changed characters** per commit:
- **Day 2–3:** Add new 3D archetype presets (e.g., `axe`, `goblet`, `statue`) and unit tests in `tests/`.
- **Day 4–5:** Add wireframe color customization & camera bookmark buttons in `SceneViewer.jsx`.
- **Day 6–7:** Expand `backend/evaluate.py` with additional polycount sweep points and regenerate charts.
- **Day 8–10:** Add Unreal Engine 5 & Unity `.glb` import instructions to `docs/USER_GUIDE.md` and refine `DEMO_GUIDE.md`.
