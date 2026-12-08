import React, { useEffect, useState } from "react";
import {
  Box,
  Cpu,
  Download,
  Eye,
  Grid as GridIcon,
  Layers,
  RotateCw,
  Sparkles,
  Sun,
  Wand2,
} from "lucide-react";
import SceneViewer from "./components/SceneViewer.jsx";
import PipelineStepper from "./components/PipelineStepper.jsx";
import PBRInspector from "./components/PBRInspector.jsx";
import PromptGallery, { PRESET_PROMPTS } from "./components/PromptGallery.jsx";
import EvaluationPanel from "./components/EvaluationPanel.jsx";
import { runBrowserFallbackPipeline } from "./utils/clientPolyGen.js";

const API_BASE = import.meta.env.VITE_API_BASE || "";

export default function App() {
  const [activeTab, setActiveTab] = useState("studio");
  const [backendOnline, setBackendOnline] = useState(false);

  const [prompt, setPrompt] = useState(PRESET_PROMPTS[0].prompt);
  const [style, setStyle] = useState(PRESET_PROMPTS[0].style);
  const [targetPolycount, setTargetPolycount] = useState(PRESET_PROMPTS[0].target_polycount);
  const [textureRes, setTextureRes] = useState(512);

  const [isGenerating, setIsGenerating] = useState(false);
  const [stageMap, setStageMap] = useState({});
  const [result, setResult] = useState(null);
  const [threeGroup, setThreeGroup] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  const [wireframe, setWireframe] = useState(false);
  const [autoRotate, setAutoRotate] = useState(true);
  const [showGrid, setShowGrid] = useState(true);
  const [envPreset, setEnvPreset] = useState("studio");

  const [evaluationData, setEvaluationData] = useState(null);

  useEffect(() => {
    let active = true;
    const checkHealth = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/health`);
        if (res.ok && active) {
          const data = await res.json();
          if (data.status === "ok") {
            setBackendOnline(true);
          }
        }
      } catch {
        if (active) setBackendOnline(false);
      }
    };
    checkHealth();

    const loadEval = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/evaluation`);
        if (res.ok && active) {
          setEvaluationData(await res.json());
          return;
        }
      } catch {
        // Fallback to static evaluation JSON bundled in public/
      }
      try {
        const fallback = await fetch("./evaluation_results.json");
        if (fallback.ok && active) {
          setEvaluationData(await fallback.json());
        }
      } catch {
        // Ignore if not present yet
      }
    };
    loadEval();

    // Generate initial hero asset automatically so viewport is alive on load
    handleGenerate(PRESET_PROMPTS[0].prompt, PRESET_PROMPTS[0].style, PRESET_PROMPTS[0].target_polycount);

    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const runViaBackendWS = (payload) =>
    new Promise((resolve, reject) => {
      const wsProto = window.location.protocol === "https:" ? "wss:" : "ws:";
      const wsUrl = API_BASE
        ? `${API_BASE.replace(/^http/, "ws")}/ws/generate`
        : `${wsProto}//${window.location.host}/ws/generate`;

      const ws = new WebSocket(wsUrl);
      const timer = setTimeout(() => {
        ws.close();
        reject(new Error("WebSocket timeout"));
      }, 20000);

      ws.onopen = () => ws.send(JSON.stringify(payload));
      ws.onmessage = (evt) => {
        const msg = JSON.parse(evt.data);
        if (msg.type === "stage") {
          setStageMap((prev) => ({ ...prev, [msg.data.stage]: msg.data }));
        } else if (msg.type === "result") {
          clearTimeout(timer);
          resolve(msg.data);
          ws.close();
        } else if (msg.type === "error") {
          clearTimeout(timer);
          reject(new Error(msg.message));
        }
      };
      ws.onerror = () => {
        clearTimeout(timer);
        reject(new Error("WebSocket unavailable"));
      };
    });

  const handleGenerate = async (overridePrompt, overrideStyle, overridePoly) => {
    const pText = (overridePrompt ?? prompt).trim();
    if (!pText) return;

    const payload = {
      prompt: pText,
      style: overrideStyle ?? style,
      target_polycount: Number(overridePoly ?? targetPolycount),
      texture_resolution: Number(textureRes),
    };

    setIsGenerating(true);
    setErrorMsg("");
    setStageMap({});

    try {
      if (backendOnline) {
        try {
          const data = await runViaBackendWS(payload);
          setThreeGroup(null);
          setResult(data);
          setIsGenerating(false);
          return;
        } catch {
          // Fall back cleanly to REST or Browser Engine
          const restRes = await fetch(`${API_BASE}/api/generate`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          });
          if (restRes.ok) {
            const data = await restRes.json();
            setThreeGroup(null);
            setResult(data);
            setIsGenerating(false);
            return;
          }
        }
      }

      const webOut = await runBrowserFallbackPipeline(payload, (evt) => {
        setStageMap((prev) => ({ ...prev, [evt.stage]: evt }));
      });
      setThreeGroup(webOut.threeGroup);
      setResult(webOut.result);
    } catch (err) {
      setErrorMsg(err?.message || "Generation failed");
    } finally {
      setIsGenerating(false);
    }
  };

  const handleSelectPreset = (preset) => {
    setPrompt(preset.prompt);
    setStyle(preset.style);
    setTargetPolycount(preset.target_polycount);
    handleGenerate(preset.prompt, preset.style, preset.target_polycount);
  };

  const resolveArtifact = (u) => {
    if (!u) return "";
    if (u.startsWith("data:") || u.startsWith("blob:") || u.startsWith("http")) return u;
    return `${API_BASE}${u}`;
  };

  const glbUrl = result?.artifacts?.glb ? resolveArtifact(result.artifacts.glb) : "";

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <Box size={20} color="#fff" />
          </div>
          <div>
            <h1>PolyGen Studio</h1>
            <p>Generative Text-to-3D Asset Pipeline · Infotact Solutions (ITS/GAI/1318)</p>
          </div>
        </div>

        <nav className="nav-tabs">
          <button
            type="button"
            className={`nav-tab ${activeTab === "studio" ? "active" : ""}`}
            onClick={() => setActiveTab("studio")}
          >
            <Sparkles size={15} /> 3D Asset Studio
          </button>
          <button
            type="button"
            className={`nav-tab ${activeTab === "evaluation" ? "active" : ""}`}
            onClick={() => setActiveTab("evaluation")}
          >
            <Cpu size={15} /> Model Evaluation
          </button>
        </nav>

        <div className="status-pill" title="Runtime synthesis engine">
          <span className={`status-dot ${backendOnline ? "online" : "hybrid"}`} />
          <span>{backendOnline ? "Python FastAPI + QEM Engine" : "Browser WebGL Studio Engine"}</span>
        </div>
      </header>

      {activeTab === "evaluation" ? (
        <EvaluationPanel evaluationData={evaluationData} />
      ) : (
        <main className="workspace-grid">
          {/* Left Panel: Prompt & Pipeline Controls */}
          <section className="panel">
            <h2 className="panel-title">
              <Wand2 size={15} /> Prompt & Geometry Controls
            </h2>

            <div>
              <label className="field-label" htmlFor="prompt-input">
                <span>3D Asset Prompt</span>
                <span>{prompt.length}/600</span>
              </label>
              <textarea
                id="prompt-input"
                className="prompt-textarea"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Describe a 3D asset (e.g., A rusted, medieval broadsword with a glowing blue sapphire in the hilt)..."
              />
            </div>

            <div className="control-row">
              <div>
                <label className="field-label" htmlFor="style-select">
                  <span>Art Style</span>
                </label>
                <select
                  id="style-select"
                  className="select-input"
                  value={style}
                  onChange={(e) => setStyle(e.target.value)}
                >
                  <option value="realistic">Realistic PBR</option>
                  <option value="medieval">Medieval Fantasy</option>
                  <option value="sci_fi">Sci-Fi Hard Surface</option>
                  <option value="stylized">Stylized Arcane</option>
                  <option value="low_poly">Low Poly Game</option>
                </select>
              </div>
              <div>
                <label className="field-label" htmlFor="res-select">
                  <span>Texture Atlas</span>
                </label>
                <select
                  id="res-select"
                  className="select-input"
                  value={textureRes}
                  onChange={(e) => setTextureRes(Number(e.target.value))}
                >
                  <option value={256}>256 × 256 px</option>
                  <option value={512}>512 × 512 px</option>
                  <option value={1024}>1024 × 1024 px</option>
                </select>
              </div>
            </div>

            <div>
              <label className="field-label" htmlFor="poly-range">
                <span>QEM Target Polycount</span>
                <strong>{targetPolycount.toLocaleString()} tris</strong>
              </label>
              <input
                id="poly-range"
                type="range"
                className="range-input"
                min={800}
                max={12000}
                step={200}
                value={targetPolycount}
                onChange={(e) => setTargetPolycount(Number(e.target.value))}
              />
            </div>

            <button
              type="button"
              className="primary-btn"
              disabled={isGenerating}
              onClick={() => handleGenerate()}
            >
              <Sparkles size={17} />
              {isGenerating ? "Synthesizing 3D Asset..." : "Generate 3D Asset"}
            </button>

            {errorMsg && (
              <div style={{ color: "#f87171", fontSize: "0.8rem" }}>{errorMsg}</div>
            )}

            <h2 className="panel-title" style={{ marginTop: "0.4rem" }}>
              <Layers size={15} /> Curated Evaluation Prompts
            </h2>
            <PromptGallery onSelect={handleSelectPreset} />
          </section>

          {/* Center Panel: Interactive WebGL Three.js Canvas */}
          <section className="panel viewport-panel">
            <div className="viewport-toolbar">
              <div className="viewport-toolbar-group">
                <button
                  type="button"
                  className={`tool-pill ${wireframe ? "active" : ""}`}
                  onClick={() => setWireframe((w) => !w)}
                >
                  <Eye size={14} /> Wireframe
                </button>
                <button
                  type="button"
                  className={`tool-pill ${autoRotate ? "active" : ""}`}
                  onClick={() => setAutoRotate((a) => !a)}
                >
                  <RotateCw size={14} /> Spin
                </button>
                <button
                  type="button"
                  className={`tool-pill ${showGrid ? "active" : ""}`}
                  onClick={() => setShowGrid((g) => !g)}
                >
                  <GridIcon size={14} /> Grid
                </button>
              </div>

              <div className="viewport-toolbar-group">
                {["studio", "sunset", "night"].map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    className={`tool-pill ${envPreset === preset ? "active" : ""}`}
                    onClick={() => setEnvPreset(preset)}
                  >
                    <Sun size={13} /> {preset}
                  </button>
                ))}
              </div>
            </div>

            <SceneViewer
              glbUrl={glbUrl}
              threeGroup={threeGroup}
              wireframe={wireframe}
              autoRotate={autoRotate}
              showGrid={showGrid}
              envPreset={envPreset}
            />

            <div className="viewport-footer">
              <div className="hud-badge">
                <span>
                  Archetype: <strong>{result?.blueprint?.archetype || "—"}</strong>
                </span>
                <span>
                  Faces: <strong>{result?.optimized_mesh_stats?.faces?.toLocaleString() || "—"}</strong>
                </span>
                <span>
                  QEM Saved: <strong>{result?.qem_report ? `${result.qem_report.reduction_percent}%` : "—"}</strong>
                </span>
              </div>

              <div className="viewport-toolbar-group">
                {glbUrl && (
                  <a className="secondary-btn" href={glbUrl} download={`polygen_${result?.blueprint?.archetype || "asset"}.glb`}>
                    <Download size={14} /> Export .GLB
                  </a>
                )}
                {result?.artifacts?.obj && (
                  <a className="secondary-btn" href={resolveArtifact(result.artifacts.obj)} download="polygen_asset.obj">
                    <Download size={14} /> .OBJ
                  </a>
                )}
              </div>
            </div>
          </section>

          {/* Right Panel: Real-time Telemetry, QEM Metrics & PBR Atlas */}
          <section className="panel right-column">
            <h2 className="panel-title">6-Stage Pipeline Telemetry</h2>
            <PipelineStepper stageMap={stageMap} />

            {result && (
              <>
                <h2 className="panel-title" style={{ marginTop: "0.35rem" }}>
                  QEM Optimization Metrics
                </h2>
                <div className="metric-grid">
                  <div className="metric-card">
                    <span>Raw Polygons</span>
                    <strong>{result.qem_report.raw_faces.toLocaleString()}</strong>
                  </div>
                  <div className="metric-card">
                    <span>Game-Ready Faces</span>
                    <strong style={{ color: "#34d399" }}>
                      {result.qem_report.decimated_faces.toLocaleString()}
                    </strong>
                  </div>
                  <div className="metric-card">
                    <span>Surface Deviation</span>
                    <strong>{result.qem_report.mean_surface_error}</strong>
                  </div>
                  <div className="metric-card">
                    <span>UV Atlas Coverage</span>
                    <strong>{(result.optimized_mesh_stats.uv_coverage * 100).toFixed(1)}%</strong>
                  </div>
                </div>
              </>
            )}

            <h2 className="panel-title" style={{ marginTop: "0.35rem" }}>
              PBR Texture Maps & Depth
            </h2>
            <PBRInspector artifacts={result?.artifacts} apiBase={API_BASE} />
          </section>
        </main>
      )}
    </div>
  );
}
