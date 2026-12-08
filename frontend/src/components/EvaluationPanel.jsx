import React from "react";
import { BarChart3 } from "lucide-react";

export default function EvaluationPanel({ evaluationData }) {
  if (!evaluationData) {
    return (
      <div className="eval-container">
        <div className="panel">No evaluation dataset loaded yet. Run <code>python -m backend.evaluate</code>.</div>
      </div>
    );
  }

  const { summary, records, qem_sweep } = evaluationData;

  return (
    <div className="eval-container">
      <div className="panel">
        <h2 className="panel-title">
          <BarChart3 size={16} /> Quantitative Pipeline & QEM Benchmark Summary
        </h2>
        <div className="metric-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))" }}>
          <div className="metric-card">
            <span>Assets Evaluated</span>
            <strong>{summary.assets_evaluated}</strong>
          </div>
          <div className="metric-card">
            <span>Avg Raw Faces</span>
            <strong>{Math.round(summary.avg_raw_faces).toLocaleString()}</strong>
          </div>
          <div className="metric-card">
            <span>Avg QEM Decimated Faces</span>
            <strong>{Math.round(summary.avg_decimated_faces).toLocaleString()}</strong>
          </div>
          <div className="metric-card">
            <span>Avg Polygon Reduction</span>
            <strong style={{ color: "#34d399" }}>{summary.avg_reduction_percent}%</strong>
          </div>
          <div className="metric-card">
            <span>Mean Surface Deviation</span>
            <strong>{summary.avg_surface_error}</strong>
          </div>
          <div className="metric-card">
            <span>Mean Triangle Quality</span>
            <strong>{summary.avg_triangle_quality}</strong>
          </div>
          <div className="metric-card">
            <span>Mean UV Atlas Coverage</span>
            <strong>{(summary.avg_uv_coverage * 100).toFixed(1)}%</strong>
          </div>
          <div className="metric-card">
            <span>Avg End-to-End Latency</span>
            <strong>{summary.avg_total_time_ms.toFixed(0)} ms</strong>
          </div>
        </div>
      </div>

      <div className="panel" style={{ overflowX: "auto" }}>
        <h2 className="panel-title">Per-Archetype Geometry & Latency Benchmark</h2>
        <table className="data-table">
          <thead>
            <tr>
              <th>Asset</th>
              <th>Archetype</th>
              <th>Raw Faces</th>
              <th>QEM Faces</th>
              <th>Reduction</th>
              <th>Surface Error</th>
              <th>Tri Quality</th>
              <th>UV Coverage</th>
              <th>Total Time</th>
            </tr>
          </thead>
          <tbody>
            {records.map((r) => (
              <tr key={r.label}>
                <td><strong>{r.label}</strong></td>
                <td><code>{r.archetype}</code></td>
                <td>{r.raw_faces.toLocaleString()}</td>
                <td>{r.decimated_faces.toLocaleString()}</td>
                <td style={{ color: "#34d399" }}>{r.reduction_percent}%</td>
                <td>{r.mean_surface_error}</td>
                <td>{r.mean_triangle_quality}</td>
                <td>{(r.uv_coverage * 100).toFixed(1)}%</td>
                <td>{r.total_time_ms.toFixed(0)} ms</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {qem_sweep && (
        <div className="panel" style={{ overflowX: "auto" }}>
          <h2 className="panel-title">QEM Rate-Distortion Sweep (Medieval Sapphire Broadsword)</h2>
          <table className="data-table">
            <thead>
              <tr>
                <th>Target Faces</th>
                <th>Decimated Faces</th>
                <th>Reduction %</th>
                <th>Mean Surface Error</th>
                <th>98th-Pct Hausdorff</th>
                <th>Triangle Quality</th>
              </tr>
            </thead>
            <tbody>
              {qem_sweep.map((row) => (
                <tr key={row.target_faces}>
                  <td>{row.target_faces.toLocaleString()}</td>
                  <td>{row.decimated_faces.toLocaleString()}</td>
                  <td>{row.reduction_percent}%</td>
                  <td>{row.mean_surface_error}</td>
                  <td>{row.hausdorff_approx}</td>
                  <td>{row.mean_triangle_quality}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
