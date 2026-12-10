"""
tests/test_phase1_setup.py — Verification tests for Phase 1 project setup.
"""

import importlib
import config


def test_required_packages_import():
    """Verify that all core third-party libraries import cleanly."""
    modules = [
        "streamlit",
        "fitz",  # PyMuPDF
        "groq",
        "sentence_transformers",
        "numpy",
        "sklearn",
        "reportlab",
        "dotenv",
    ]
    for mod in modules:
        imported = importlib.import_module(mod)
        assert imported is not None, f"Failed to import {mod}"


def test_config_defaults_and_directories():
    """Verify configuration values and directory creation."""
    config.ensure_directories()
    assert config.UPLOAD_DIR.exists()
    assert config.DATABASE_DIR.exists()
    assert config.MIN_PAPERS == 2
    assert config.MAX_PAPERS == 5
    assert 0.0 <= config.SIMILARITY_THRESHOLD <= 1.0
    assert config.EMBEDDING_MODEL == "all-MiniLM-L6-v2"
    assert bool(config.GROQ_MODEL)
