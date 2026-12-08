import React from "react";
import { CheckCircle2, Circle, Loader2 } from "lucide-react";

const DEFAULT_STAGES = [
  { stage: "prompt_analysis", label: "1. Prompt Enhancement & Blueprint" },
  { stage: "mesh_generation", label: "2. 3D Mesh Synthesis" },
  { stage: "uv_unwrapping", label: "3. Automatic UV Unwrapping" },
  { stage: "texture_synthesis", label: "4. PBR & Depth Map Synthesis" },
  { stage: "qem_decimation", label: "5. QEM Polygon Decimation" },
  { stage: "glb_export", label: "6. glTF 2.0 (.glb) Export" },
];

export default function PipelineStepper({ stageMap }) {
  return (
    <div className="stage-list">
      {DEFAULT_STAGES.map((item) => {
        const info = stageMap[item.stage];
        const status = info?.status || "idle";
        return (
          <div key={item.stage} className={`stage-item ${status}`}>
            <div style={{ marginTop: 2 }}>
              {status === "completed" ? (
                <CheckCircle2 size={16} color="#34d399" />
              ) : status === "running" ? (
                <Loader2 size={16} color="#38bdf8" className="spin" />
              ) : (
                <Circle size={16} color="#64748b" />
              )}
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 600, color: "#f1f5f9", display: "flex", justifyContent: "space-between" }}>
                <span>{item.label}</span>
                {info?.elapsed_ms != null && (
                  <span style={{ fontSize: "0.7rem", color: "#94a3b8" }}>{info.elapsed_ms.toFixed(0)} ms</span>
                )}
              </div>
              {info?.message && (
                <div style={{ fontSize: "0.72rem", color: "#94a3b8", marginTop: 2 }}>{info.message}</div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
