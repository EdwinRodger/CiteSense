"""
config.py — Centralized configuration for CiteSense.

Loads environment variables from a `.env` file using python-dotenv and provides
simple, readable constants for paths, Groq API settings, text chunking,
embeddings, similarity search, and upload constraints.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base project directory (d:/Rishi/Programs/Python/CiteSense)
BASE_DIR = Path(__file__).resolve().parent

# Load variables from .env in the project root (if it exists)
load_dotenv(dotenv_path=BASE_DIR / ".env")


# ---------------------------------------------------------------------------
# Folder Paths
# ---------------------------------------------------------------------------
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
DATABASE_DIR = DATA_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "citesense.db"


def ensure_directories() -> None:
    """Create required data directories if they do not already exist."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Groq API Settings
# ---------------------------------------------------------------------------
DEFAULT_GROQ_MODEL: str = "openai/gpt-oss-120b"
SUPPORTED_GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]

GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL: str = os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL
GROQ_TEMPERATURE: float = 0.1  # Low temperature for consistent, factual JSON output
GROQ_MAX_TOKENS: int = 2048


# ---------------------------------------------------------------------------
# Upload Limits & Text Chunking Settings
# ---------------------------------------------------------------------------
MIN_PAPERS: int = 2
MAX_PAPERS: int = 5
MAX_FILE_SIZE_MB: int = 25

# Simple fixed-size character chunking with small overlap
CHUNK_SIZE: int = 1500
CHUNK_OVERLAP: int = 200


# ---------------------------------------------------------------------------
# Embedding & Similarity Search Settings
# ---------------------------------------------------------------------------
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2").strip()

# Minimum cosine similarity score (0.0 to 1.0) required to consider two
# claims from different papers as semantically related enough to compare.
try:
    SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.55"))
except ValueError:
    SIMILARITY_THRESHOLD = 0.55

TOP_K_SIMILAR_CLAIMS: int = 3


# ---------------------------------------------------------------------------
# Helper Validation
# ---------------------------------------------------------------------------
def is_groq_configured() -> bool:
    """Return True if a non-placeholder Groq API key is configured."""
    return bool(GROQ_API_KEY) and GROQ_API_KEY != "your_groq_api_key_here"
