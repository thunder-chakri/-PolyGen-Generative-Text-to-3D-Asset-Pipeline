import React from "react";

export const PRESET_PROMPTS = [
  {
    title: "Medieval Sapphire Broadsword",
    prompt: "A rusted, medieval broadsword with a glowing blue sapphire in the hilt",
    style: "medieval",
    target_polycount: 4500,
  },
  {
    title: "Tavern Oak Chair",
    prompt: "A carved wooden medieval tavern chair with forged iron corner rivets",
    style: "medieval",
    target_polycount: 3200,
  },
  {
    title: "Cyberpunk Recon Drone",
    prompt: "A futuristic stealth titanium quadcopter drone with glowing cyan optical sensor",
    style: "sci_fi",
    target_polycount: 5000,
  },
  {
    title: "Arcane Emerald Potion",
    prompt: "A glowing emerald magic potion flask with ornate gold collar and oak cork",
    style: "stylized",
    target_polycount: 3800,
  },
  {
    title: "Paladin War Helmet",
    prompt: "A knight forged steel helmet with golden crest and glowing amber visor",
    style: "medieval",
    target_polycount: 4200,
  },
  {
    title: "Quantum Supply Crate",
    prompt: "A sci-fi dark titanium cargo crate with glowing purple energy strips",
    style: "sci_fi",
    target_polycount: 3000,
  },
];

export default function PromptGallery({ onSelect }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.45rem" }}>
      {PRESET_PROMPTS.map((item) => (
        <button key={item.title} type="button" className="preset-chip" onClick={() => onSelect(item)}>
          <strong>{item.title}</strong>
          <span>{item.prompt}</span>
        </button>
      ))}
    </div>
  );
}
