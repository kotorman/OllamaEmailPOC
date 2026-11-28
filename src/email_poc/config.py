"""Központi beállítások: elérési utak, Ollama kapcsolat és modellprofilok.

Modellváltás (prioritási sorrendben):
  1. parancssori kapcsoló:   uv run email-poc --model gemma3:12b
  2. környezeti változó:     OLLAMA_MODEL=gemma3:12b
  3. alapértelmezés:         DEFAULT_MODEL
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

# --- Elérési utak -----------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_DIR = PROJECT_ROOT / "data" / "input"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
SCHEMA_PATH = PROJECT_ROOT / "schemas" / "complaint_schema.json"
INPUT_GLOB = "*.txt"

# --- Ollama kapcsolat -------------------------------------------------------
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# --- Feldolgozás ------------------------------------------------------------
MAX_RETRIES = 1  # ennyiszer próbálja újra, ha az LLM válasza nem valid


@dataclass(frozen=True)
class ModelProfile:
    """Egy Ollama modell futtatási beállításai.

    think: True/False -> explicit beállítás; None -> automatikus
           (ha a modell támogatja a "thinking"-et, kikapcsoljuk a gyorsaság miatt,
           ha nem támogatja, a paramétert el sem küldjük).
    """

    name: str
    think: bool | None = None
    options: dict = field(default_factory=lambda: {"temperature": 0.0, "num_ctx": 8192})


# Ismert modellek profiljai. Új modellhez elég egy új sort felvenni.
# Nem listázott modellnév esetén az alapértelmezett profil (ModelProfile(name)) érvényes.
MODEL_PROFILES: dict[str, ModelProfile] = {
    "qwen3:14b": ModelProfile("qwen3:14b", think=False),
    "gemma3:12b": ModelProfile("gemma3:12b"),
    "gemma4": ModelProfile("gemma4"),
}

DEFAULT_MODEL = "qwen3:14b"


def get_model_profile(model_name: str | None = None) -> ModelProfile:
    """Visszaadja a kiválasztott modell profilját (CLI > env > alapértelmezés)."""
    name = model_name or os.getenv("OLLAMA_MODEL") or DEFAULT_MODEL
    return MODEL_PROFILES.get(name, ModelProfile(name))
