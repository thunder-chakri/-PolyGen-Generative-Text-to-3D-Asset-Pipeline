"""Configuration settings for the PolyGen Text-to-3D pipeline."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
OUTPUT_DIR = BACKEND_DIR / "outputs"
EVALUATION_DIR = BASE_DIR / "evaluation"
DOCS_DIR = BASE_DIR / "docs"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings loaded from environment variables."""

    app_name: str = "PolyGen: Generative Text-to-3D Asset Pipeline"
    version: str = "1.0.0"
    backend_mode: str = os.getenv("POLYGEN_BACKEND_MODE", "auto")
    hf_token: str | None = os.getenv("HF_TOKEN")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    default_texture_res: int = int(os.getenv("POLYGEN_TEXTURE_RES", "512"))
    default_target_faces: int = int(os.getenv("POLYGEN_TARGET_FACES", "4500"))
    cors_origins: tuple[str, ...] = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "https://thunder-chakri.github.io",
        "*",
    )


settings = Settings()
