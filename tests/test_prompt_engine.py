"""Unit tests for Stage 1 PromptEngine."""

from backend.pipeline.prompt_engine import PromptEngine


def test_broadsword_blueprint_extraction() -> None:
    engine = PromptEngine()
    bp = engine.analyze(
        "A rusted, medieval broadsword with a glowing blue sapphire in the hilt",
        style="medieval",
    )
    assert bp.archetype == "broadsword"
    assert bp.style == "medieval"
    assert "blue" in bp.emissive_accents or "sapphire" in bp.emissive_accents
    part_names = {c.name for c in bp.components}
    assert {"blade", "crossguard", "grip", "pommel", "gem_socket"}.issubset(part_names)
    mat_keys = {m.key for m in bp.materials}
    assert "rusted_iron" in mat_keys
    assert "emissive_gem" in mat_keys


def test_diverse_archetype_classification() -> None:
    engine = PromptEngine()
    cases = {
        "A carved wooden medieval tavern chair": "chair",
        "A futuristic titanium quadcopter drone with cyan camera": "drone",
        "A glowing emerald magic potion flask with cork": "potion",
        "A knight steel helmet with golden crest": "helmet",
        "A sci-fi cargo crate with glowing energy strips": "crate",
    }
    for prompt, expected_arch in cases.items():
        bp = engine.analyze(prompt)
        assert bp.archetype == expected_arch, f"Expected {expected_arch} for '{prompt}', got {bp.archetype}"
