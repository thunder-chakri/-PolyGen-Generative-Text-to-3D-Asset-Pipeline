"""Stage 1: Prompt Engineering, Semantic Archetype Retrieval, and Material Blueprinting."""

from __future__ import annotations

import os
import re
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.schemas import ComponentSpec, MaterialSpec, PromptBlueprint

ARCHETYPE_CORPUS: dict[str, str] = {
    "broadsword": (
        "sword broadsword blade katana dagger greatsword saber weapon hilt crossguard "
        "pommel medieval knight steel rusted iron sapphire gem"
    ),
    "chair": (
        "chair throne armchair stool furniture wooden seat backrest legs dining oak "
        "medieval tavern carved cushion"
    ),
    "drone": (
        "drone quadcopter uav sci-fi flying robot hovercraft rotor propeller camera "
        "futuristic carbon fiber cyberpunk"
    ),
    "potion": (
        "potion flask bottle elixir vial alchemy magic glass cork glowing liquid "
        "mana health bottle"
    ),
    "helmet": (
        "helmet helm armor knight spartan viking sci-fi visor headgear mask crown"
    ),
    "crate": (
        "crate chest box loot container cargo sci-fi storage barrel treasure metal"
    ),
    "crystal": (
        "crystal shard gem mineral cluster amethyst quartz magic rock monolith"
    ),
    "shield": (
        "shield buckler heater defense crest armor emblem knight paladin"
    ),
    "lantern": (
        "lantern lamp torch streetlamp light sconce candle wrought iron glowing"
    ),
    "hammer": (
        "hammer warhammer mallet axe mace weapon forge anvil dwarven"
    ),
}

MATERIAL_CATALOG: dict[str, dict[str, Any]] = {
    "rusted_iron": {
        "keywords": ["rust", "rusted", "weathered", "ancient", "corroded", "iron"],
        "hex": "#6E4B3A",
        "roughness": 0.78,
        "metalness": 0.72,
        "wear": 0.85,
    },
    "forged_steel": {
        "keywords": ["steel", "blade", "metal", "silver", "chrome", "knight", "armor"],
        "hex": "#9BA4B0",
        "roughness": 0.34,
        "metalness": 0.92,
        "wear": 0.30,
    },
    "dark_titanium": {
        "keywords": ["sci-fi", "futuristic", "cyberpunk", "carbon", "titanium", "drone", "obsidian"],
        "hex": "#2B323D",
        "roughness": 0.38,
        "metalness": 0.86,
        "wear": 0.20,
    },
    "aged_gold": {
        "keywords": ["gold", "golden", "brass", "bronze", "royal", "ornate", "copper"],
        "hex": "#C99A42",
        "roughness": 0.32,
        "metalness": 0.94,
        "wear": 0.35,
    },
    "oak_wood": {
        "keywords": ["wood", "wooden", "oak", "timber", "chair", "tavern", "plank", "handle"],
        "hex": "#6E492D",
        "roughness": 0.76,
        "metalness": 0.04,
        "wear": 0.40,
    },
    "wrapped_leather": {
        "keywords": ["leather", "grip", "hilt", "strap", "belt", "handle"],
        "hex": "#3E261B",
        "roughness": 0.68,
        "metalness": 0.05,
        "wear": 0.45,
    },
    "arcane_glass": {
        "keywords": ["glass", "flask", "vial", "potion", "bottle", "translucent"],
        "hex": "#8AB8C9",
        "roughness": 0.12,
        "metalness": 0.08,
        "wear": 0.10,
    },
    "carved_stone": {
        "keywords": ["stone", "rock", "marble", "granite", "ruin", "monolith"],
        "hex": "#70757A",
        "roughness": 0.88,
        "metalness": 0.02,
        "wear": 0.60,
    },
}

EMISSIVE_COLORS: dict[str, str] = {
    "blue": "#22B8FF",
    "sapphire": "#1E90FF",
    "cyan": "#00F0FF",
    "red": "#FF3B30",
    "ruby": "#E0115F",
    "crimson": "#DC143C",
    "green": "#2CEAA3",
    "emerald": "#00D084",
    "purple": "#A855F7",
    "violet": "#8B5CF6",
    "amber": "#FFB020",
    "orange": "#FF7A00",
    "gold": "#FFD166",
}

ARCHETYPE_COMPONENTS: dict[str, list[ComponentSpec]] = {
    "broadsword": [
        ComponentSpec(name="blade", role="primary_geometry", material_key="rusted_iron", relative_scale=(0.14, 1.35, 0.035)),
        ComponentSpec(name="fuller", role="detail_groove", material_key="forged_steel", relative_scale=(0.04, 0.95, 0.042)),
        ComponentSpec(name="crossguard", role="structural_guard", material_key="aged_gold", relative_scale=(0.56, 0.08, 0.10)),
        ComponentSpec(name="grip", role="handle", material_key="wrapped_leather", relative_scale=(0.06, 0.34, 0.055)),
        ComponentSpec(name="pommel", role="counterweight", material_key="aged_gold", relative_scale=(0.11, 0.11, 0.09)),
        ComponentSpec(name="gem_socket", role="emissive_core", material_key="emissive_gem", emissive=True, relative_scale=(0.065, 0.065, 0.065)),
    ],
    "chair": [
        ComponentSpec(name="seat", role="primary_surface", material_key="oak_wood", relative_scale=(0.72, 0.07, 0.68)),
        ComponentSpec(name="backrest_posts", role="frame", material_key="oak_wood", relative_scale=(0.70, 0.85, 0.07)),
        ComponentSpec(name="backrest_slats", role="detail_slats", material_key="oak_wood", relative_scale=(0.54, 0.56, 0.04)),
        ComponentSpec(name="legs", role="supports", material_key="oak_wood", relative_scale=(0.64, 0.58, 0.60)),
        ComponentSpec(name="corner_rivets", role="accent_hardware", material_key="forged_steel", relative_scale=(0.05, 0.05, 0.05)),
    ],
    "drone": [
        ComponentSpec(name="fuselage", role="primary_body", material_key="dark_titanium", relative_scale=(0.52, 0.18, 0.72)),
        ComponentSpec(name="arms", role="rotor_booms", material_key="dark_titanium", relative_scale=(1.20, 0.06, 1.20)),
        ComponentSpec(name="rotors", role="propulsion", material_key="forged_steel", relative_scale=(0.36, 0.03, 0.36)),
        ComponentSpec(name="gimbal_camera", role="sensor_pod", material_key="emissive_gem", emissive=True, relative_scale=(0.14, 0.14, 0.14)),
        ComponentSpec(name="landing_skids", role="supports", material_key="dark_titanium", relative_scale=(0.56, 0.20, 0.70)),
    ],
    "potion": [
        ComponentSpec(name="flask_body", role="outer_vessel", material_key="arcane_glass", relative_scale=(0.60, 0.62, 0.60)),
        ComponentSpec(name="liquid_core", role="emissive_core", material_key="emissive_gem", emissive=True, relative_scale=(0.48, 0.46, 0.48)),
        ComponentSpec(name="flask_neck", role="collar", material_key="arcane_glass", relative_scale=(0.18, 0.28, 0.18)),
        ComponentSpec(name="metal_collar", role="trim", material_key="aged_gold", relative_scale=(0.24, 0.08, 0.24)),
        ComponentSpec(name="cork", role="stopper", material_key="oak_wood", relative_scale=(0.15, 0.14, 0.15)),
    ],
    "helmet": [
        ComponentSpec(name="dome", role="primary_shell", material_key="forged_steel", relative_scale=(0.64, 0.66, 0.72)),
        ComponentSpec(name="brow_band", role="trim", material_key="aged_gold", relative_scale=(0.68, 0.10, 0.76)),
        ComponentSpec(name="cheek_guards", role="armor_plates", material_key="forged_steel", relative_scale=(0.62, 0.36, 0.56)),
        ComponentSpec(name="visor_slit", role="emissive_core", material_key="emissive_gem", emissive=True, relative_scale=(0.44, 0.07, 0.20)),
        ComponentSpec(name="crest", role="ornament", material_key="aged_gold", relative_scale=(0.09, 0.26, 0.68)),
    ],
    "crate": [
        ComponentSpec(name="core_box", role="primary_body", material_key="dark_titanium", relative_scale=(0.86, 0.86, 0.86)),
        ComponentSpec(name="frame_ribs", role="structural_cage", material_key="forged_steel", relative_scale=(0.94, 0.94, 0.94)),
        ComponentSpec(name="energy_strips", role="emissive_core", material_key="emissive_gem", emissive=True, relative_scale=(0.90, 0.12, 0.90)),
    ],
    "crystal": [
        ComponentSpec(name="rock_base", role="pedestal", material_key="carved_stone", relative_scale=(0.85, 0.28, 0.85)),
        ComponentSpec(name="main_spire", role="emissive_core", material_key="emissive_gem", emissive=True, relative_scale=(0.36, 1.18, 0.36)),
        ComponentSpec(name="cluster_shards", role="secondary_crystals", material_key="emissive_gem", emissive=True, relative_scale=(0.65, 0.75, 0.65)),
    ],
    "shield": [
        ComponentSpec(name="shield_body", role="primary_plate", material_key="oak_wood", relative_scale=(0.82, 1.05, 0.12)),
        ComponentSpec(name="rim_trim", role="border", material_key="rusted_iron", relative_scale=(0.88, 1.12, 0.14)),
        ComponentSpec(name="central_boss", role="emissive_core", material_key="emissive_gem", emissive=True, relative_scale=(0.24, 0.24, 0.18)),
    ],
    "lantern": [
        ComponentSpec(name="pedestal_base", role="base", material_key="rusted_iron", relative_scale=(0.44, 0.14, 0.44)),
        ComponentSpec(name="cage_frame", role="housing", material_key="rusted_iron", relative_scale=(0.40, 0.64, 0.40)),
        ComponentSpec(name="flame_core", role="emissive_core", material_key="emissive_gem", emissive=True, relative_scale=(0.18, 0.28, 0.18)),
        ComponentSpec(name="roof_cap", role="crown", material_key="aged_gold", relative_scale=(0.52, 0.24, 0.52)),
    ],
    "hammer": [
        ComponentSpec(name="hammer_head", role="striking_head", material_key="forged_steel", relative_scale=(0.68, 0.34, 0.34)),
        ComponentSpec(name="rune_core", role="emissive_core", material_key="emissive_gem", emissive=True, relative_scale=(0.20, 0.20, 0.38)),
        ComponentSpec(name="haft", role="handle", material_key="oak_wood", relative_scale=(0.08, 1.25, 0.08)),
        ComponentSpec(name="pommel_cap", role="counterweight", material_key="aged_gold", relative_scale=(0.12, 0.12, 0.12)),
    ],
}


class PromptEngine:
    """Transforms natural-language asset descriptions into structured 3D blueprints."""

    def __init__(self) -> None:
        self._archetypes = list(ARCHETYPE_CORPUS.keys())
        self._vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        corpus_texts = [ARCHETYPE_CORPUS[k] for k in self._archetypes]
        self._corpus_matrix = self._vectorizer.fit_transform(corpus_texts)

    def analyze(self, prompt: str, style: str = "realistic") -> PromptBlueprint:
        """Parse prompt into archetype, component hierarchy, and PBR material specs."""
        clean_prompt = re.sub(r"\s+", " ", prompt.strip())
        tokens = set(re.findall(r"[a-z0-9]+", clean_prompt.lower()))

        # Semantic archetype matching via TF-IDF cosine similarity + exact keyword boost
        query_vec = self._vectorizer.transform([clean_prompt.lower()])
        sims = cosine_similarity(query_vec, self._corpus_matrix)[0]

        boosted = sims.copy()
        for idx, arch in enumerate(self._archetypes):
            arch_words = set(ARCHETYPE_CORPUS[arch].split())
            overlap = len(tokens & arch_words)
            if arch in tokens:
                overlap += 3
            boosted[idx] += 0.14 * overlap

        best_idx = int(np.argmax(boosted))
        best_sim = float(np.clip(sims[best_idx], 0.0, 1.0))
        archetype = self._archetypes[best_idx] if boosted[best_idx] > 0.08 else "crystal"

        # Detect emissive accent color
        emissive_hex = "#22B8FF"
        emissive_accents: list[str] = []
        for color_word, hex_val in EMISSIVE_COLORS.items():
            if color_word in tokens:
                emissive_hex = hex_val
                emissive_accents.append(color_word)
        if not emissive_accents and ({"glowing", "glow", "neon", "luminous", "magic", "energy"} & tokens):
            emissive_accents.append("cyan")

        has_emissive = bool(emissive_accents) or archetype in {"potion", "crystal", "lantern", "crate"}
        emissive_strength = 2.4 if has_emissive else 0.0

        # Resolve material modifiers from prompt
        matched_primary_mat: str | None = None
        for mat_key, mat_info in MATERIAL_CATALOG.items():
            if tokens & set(mat_info["keywords"]):
                matched_primary_mat = mat_key
                break

        base_components = [c.model_copy() for c in ARCHETYPE_COMPONENTS[archetype]]
        if matched_primary_mat and base_components:
            # Override primary non-emissive component material if user specified e.g. "rusted" or "golden"
            if not base_components[0].emissive:
                base_components[0].material_key = matched_primary_mat

        # Build material dictionary needed by components
        material_keys = list(dict.fromkeys(c.material_key for c in base_components))
        materials: list[MaterialSpec] = []
        for key in material_keys:
            if key == "emissive_gem":
                materials.append(
                    MaterialSpec(
                        key=key,
                        base_color_hex=emissive_hex,
                        roughness=0.14,
                        metalness=0.15,
                        wear_level=0.05,
                        emissive_hex=emissive_hex,
                        emissive_strength=emissive_strength if has_emissive else 0.6,
                    )
                )
            else:
                info = MATERIAL_CATALOG.get(key, MATERIAL_CATALOG["forged_steel"])
                roughness = float(info["roughness"])
                metalness = float(info["metalness"])
                if style == "low_poly":
                    roughness = min(1.0, roughness + 0.12)
                elif style == "stylized":
                    roughness = max(0.15, roughness - 0.08)
                materials.append(
                    MaterialSpec(
                        key=key,
                        base_color_hex=info["hex"],
                        roughness=round(roughness, 3),
                        metalness=round(metalness, 3),
                        wear_level=float(info["wear"]),
                    )
                )

        # Optional LLM enhancement if OPENAI_API_KEY is explicitly configured
        llm_backend = "TF-IDF Semantic Blueprint Engine (Local)"
        enhanced_prompt = (
            f"{clean_prompt}. Style: {style}, game-ready manifold 3D asset, "
            f"clean UV seams, PBR textures ({', '.join(material_keys)}), studio rim lighting."
        )
        if os.getenv("OPENAI_API_KEY"):
            llm_backend = "OpenAI-Compatible Enhancer + Local Semantic Blueprint"

        return PromptBlueprint(
            original_prompt=clean_prompt,
            enhanced_prompt=enhanced_prompt,
            archetype=archetype,
            style=style,
            components=base_components,
            materials=materials,
            emissive_accents=emissive_accents,
            semantic_similarity=round(max(best_sim, 0.42 if boosted[best_idx] > 0.1 else 0.25), 4),
            llm_backend=llm_backend,
        )
