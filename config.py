"""Application configuration and local storage locations."""
from pathlib import Path
import os
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

DATA_DIR = ROOT_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
VECTOR_DIR = DATA_DIR / "vector_store"
DATABASE_PATH = DATA_DIR / "knowly.db"
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def ensure_directories() -> None:
    for path in (DATA_DIR, UPLOAD_DIR, VECTOR_DIR):
        path.mkdir(parents=True, exist_ok=True)
ensure_directories()
