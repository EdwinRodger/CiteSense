"""
tests/conftest.py — Shared pytest fixtures to isolate test database state.
"""

from pathlib import Path
from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def isolate_test_database(tmp_path: Path):
    """Ensure no test reads from or overwrites the user's local SQLite database."""
    test_db_path = tmp_path / "test_citesense.db"
    with patch("config.DATABASE_PATH", test_db_path):
        yield test_db_path
