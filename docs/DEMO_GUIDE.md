# PolyGen Final Project Demonstration Guide

**Project:** `"PolyGen": Generative Text-to-3D Asset Pipeline`  
**Intern:** G Jnana Chaitanya Reddy (`ITS/GAI/1318`)

---

## Live Demonstration Walkthrough (5 Minutes)

1. **System Overview (30s)**
   - Open the PolyGen Studio (locally at `http://localhost:5173` or via GitHub Pages).
   - Point out the 6-stage architecture: Prompt Blueprinting → 3D Geometry → UV Unwrapping → PBR Texture Synthesis → QEM Decimation → glTF 2.0 Export.

2. **Hero Prompt Generation — Broadsword (90s)**
   - Enter: `"A rusted, medieval broadsword with a glowing blue sapphire in the hilt"`.
   - Set QEM target polycount to `2,400 tris` and click **Generate 3D Asset**.
   - Show the live stage progression and verify the resulting 3D geometry in the WebGL viewport (blade, fuller, crossguard, leather grip, pommel, glowing blue sapphire).

3. **Geometry Audit & Wireframe Inspection (60s)**
   - Toggle **Wireframe** on/off to show clean QEM-decimated topology.
   - Switch environment presets (`studio`, `sunset`, `night`) to demonstrate PBR metallic/roughness response and emissive sapphire glow.
   - Inspect the 6 synthesized PBR & ControlNet depth maps in the right panel.

4. **Multi-Archetype Validation (60s)**
   - Click **Tavern Oak Chair** and **Cyberpunk Recon Drone** presets to prove recognizable multi-part 3D structures across distinct domains.

5. **Quantitative Evaluation & Engine Export (60s)**
   - Switch to the **Model Evaluation** tab to review polygon reduction %, surface deviation, triangle quality, and UV atlas utilization across 8 benchmarks.
   - Click **Export .GLB** to download the game-ready binary glTF asset.
