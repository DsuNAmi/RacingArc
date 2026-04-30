from __future__ import annotations

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
TASKS_DIR = DATA_DIR / "tasks"
OUTPUTS_DIR = DATA_DIR / "outputs"

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
MIN_IMAGE_DIMENSION = 256
CANVAS_SIZE = 1200
CANVAS_MARGIN = 120
API_PREFIX = "/api"


def ensure_directories() -> None:
    for directory in (UPLOADS_DIR, TASKS_DIR, OUTPUTS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
