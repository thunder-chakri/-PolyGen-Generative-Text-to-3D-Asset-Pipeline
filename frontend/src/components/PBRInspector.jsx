import React from "react";

const MAPS = [
  ["albedo", "Albedo"],
  ["normal", "Normal"],
  ["roughness", "Roughness"],
  ["metalness", "Metalness"],
  ["emissive", "Emissive"],
  ["depth", "Depth"],
];

export default function PBRInspector({ artifacts, apiBase }) {
  if (!artifacts) {
    return (
      <div style={{ fontSize: "0.8rem", color: "#94a3b8" }}>
        Generate a 3D asset to inspect its synthesized PBR texture atlas and ControlNet depth map.
      </div>
    );
  }

  const resolveUrl = (u) => {
    if (!u) return "";
    if (u.startsWith("data:") || u.startsWith("blob:") || u.startsWith("http")) return u;
    return `${apiBase}${u}`;
  };

  return (
    <div className="pbr-grid">
      {MAPS.map(([key, label]) => {
        const src = resolveUrl(artifacts[key]);
        if (!src) return null;
        return (
          <div key={key} className="pbr-tile">
            <img src={src} alt={`${label} map`} />
            <span>{label}</span>
          </div>
        );
      })}
    </div>
  );
}
