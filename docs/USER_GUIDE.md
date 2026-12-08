# PolyGen User Guide

## 1. Launching Locally

### Start the Python Backend
From the `PolyGen/` repository root:
```bash
python -m pip install -r backend/requirements.txt
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### Start the React + Three.js Studio
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. The top-right indicator will show **Python FastAPI + QEM Engine** when connected to the backend.

---

## 2. Generating & Inspecting a 3D Asset

1. **Enter a Prompt** (or click one of the **Curated Evaluation Prompts** such as *Medieval Sapphire Broadsword*).
2. **Select Art Style & Texture Resolution**: Choose between `Realistic PBR`, `Medieval Fantasy`, `Sci-Fi Hard Surface`, `Stylized Arcane`, or `Low Poly Game`, and `256px` / `512px` / `1024px`.
3. **Adjust QEM Target Polycount**: Slide between `800` and `12,000` triangles to balance silhouette detail vs. game-engine budget.
4. **Click Generate 3D Asset**: Watch the 6-stage telemetry panel update live.
5. **Inspect in WebGL**:
   - Drag to orbit, scroll to zoom, right-drag to pan.
   - Toggle **Wireframe**, **Spin**, **Grid**, and **Studio / Sunset / Night** environment lighting.
   - Inspect **Albedo, Normal, Roughness, Metalness, Emissive, and Depth** maps in the right panel.
6. **Export**: Click **Export .GLB** or **.OBJ** to import directly into Blender, Unreal Engine 5, or Unity.
