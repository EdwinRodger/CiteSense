"""
modules/database.py — Lightweight SQLite persistence using Python's sqlite3.

Stores the active analysis session (uploaded papers, extracted claims, and
classified comparisons) locally so results survive browser refreshes without
requiring any external database server or ORM framework.
"""

from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Dict, List, Optional

import config


def _resolve_db_path(db_path: Optional[Path] = None) -> Path:
    """Return the target SQLite file path and ensure its parent folder exists."""
    target = Path(db_path) if db_path is not None else config.DATABASE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def init_database(db_path: Optional[Path] = None) -> Path:
    """Create SQLite tables if they do not already exist and return the DB path."""
    target = _resolve_db_path(db_path)
    with closing(sqlite3.connect(target)) as conn:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS papers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    file_hash TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    total_pages INTEGER NOT NULL,
                    path TEXT NOT NULL,
                    status TEXT NOT NULL,
                    pages_json TEXT NOT NULL,
                    warnings_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS claims (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    claim_id TEXT NOT NULL,
                    paper_name TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    claim_text TEXT NOT NULL,
                    claim_category TEXT NOT NULL,
                    dataset TEXT NOT NULL,
                    evaluation_metric TEXT NOT NULL,
                    experimental_conditions TEXT NOT NULL,
                    evidence_quote TEXT NOT NULL,
                    source_text TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS comparisons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    comparison_id TEXT NOT NULL,
                    pair_id TEXT NOT NULL,
                    claim_a_id TEXT NOT NULL,
                    claim_b_id TEXT NOT NULL,
                    paper_a TEXT NOT NULL,
                    paper_b TEXT NOT NULL,
                    page_a INTEGER NOT NULL,
                    page_b INTEGER NOT NULL,
                    similarity_score REAL NOT NULL,
                    classification TEXT NOT NULL,
                    explanation TEXT NOT NULL,
                    relevant_experimental_conditions TEXT NOT NULL,
                    confidence_score REAL NOT NULL,
                    claim_a_json TEXT NOT NULL,
                    claim_b_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS app_meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
    return target


def save_analysis_session(
    papers: List[Dict],
    claims: List[Dict],
    comparisons: List[Dict],
    db_path: Optional[Path] = None,
) -> str:
    """
    Persist the current papers, extracted claims, and comparisons to SQLite.

    Replaces the previous session snapshot atomically inside one transaction.
    Returns the ISO UTC timestamp when the snapshot was saved.
    """
    target = init_database(db_path)
    saved_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    with closing(sqlite3.connect(target)) as conn:
        with conn:
            conn.execute("DELETE FROM papers")
            conn.execute("DELETE FROM claims")
            conn.execute("DELETE FROM comparisons")

            for p in papers:
                conn.execute(
                    """
                    INSERT INTO papers (
                        filename, file_hash, size_bytes, total_pages,
                        path, status, pages_json, warnings_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        p["filename"],
                        p["file_hash"],
                        int(p.get("size_bytes", 0)),
                        int(p.get("total_pages", 0)),
                        str(p.get("path", "")),
                        p.get("status", "Extracted"),
                        json.dumps(p.get("pages", [])),
                        json.dumps(p.get("warnings", [])),
                    ),
                )

            for c in claims:
                conn.execute(
                    """
                    INSERT INTO claims (
                        claim_id, paper_name, page_number, claim_text,
                        claim_category, dataset, evaluation_metric,
                        experimental_conditions, evidence_quote, source_text
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        c.get("claim_id", ""),
                        c["paper_name"],
                        int(c["page_number"]),
                        c["claim_text"],
                        c.get("claim_category", "Experimental Finding"),
                        c.get("dataset", "Not specified"),
                        c.get("evaluation_metric", "Not specified"),
                        c.get("experimental_conditions", "Not specified"),
                        c.get("evidence_quote", ""),
                        c.get("source_text", ""),
                    ),
                )

            for comp in comparisons:
                conn.execute(
                    """
                    INSERT INTO comparisons (
                        comparison_id, pair_id, claim_a_id, claim_b_id,
                        paper_a, paper_b, page_a, page_b,
                        similarity_score, classification, explanation,
                        relevant_experimental_conditions, confidence_score,
                        claim_a_json, claim_b_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        comp.get("comparison_id", ""),
                        comp.get("pair_id", ""),
                        comp.get("claim_a_id", ""),
                        comp.get("claim_b_id", ""),
                        comp["paper_a"],
                        comp["paper_b"],
                        int(comp["page_a"]),
                        int(comp["page_b"]),
                        float(comp.get("similarity_score", 0.0)),
                        comp["classification"],
                        comp["explanation"],
                        comp.get("relevant_experimental_conditions", "Not specified"),
                        float(comp.get("confidence_score", 0.5)),
                        json.dumps(comp.get("claim_a", {})),
                        json.dumps(comp.get("claim_b", {})),
                    ),
                )

            conn.execute(
                """
                INSERT INTO app_meta (key, value) VALUES ('saved_at', ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (saved_at,),
            )

    return saved_at


def load_analysis_session(db_path: Optional[Path] = None) -> Dict:
    """
    Load the latest saved papers, claims, and comparisons from SQLite.

    Returns empty lists if the database does not exist yet.
    """
    target = Path(db_path) if db_path is not None else config.DATABASE_PATH
    if not target.exists():
        return {"papers": [], "claims": [], "comparisons": [], "saved_at": None}

    init_database(target)
    with closing(sqlite3.connect(target)) as conn:
        conn.row_factory = sqlite3.Row

        paper_rows = conn.execute("SELECT * FROM papers ORDER BY id ASC").fetchall()
        papers: List[Dict] = [
            {
                "filename": row["filename"],
                "file_hash": row["file_hash"],
                "size_bytes": row["size_bytes"],
                "total_pages": row["total_pages"],
                "path": row["path"],
                "status": row["status"],
                "pages": json.loads(row["pages_json"]),
                "warnings": json.loads(row["warnings_json"]),
            }
            for row in paper_rows
        ]

        claim_rows = conn.execute("SELECT * FROM claims ORDER BY id ASC").fetchall()
        claims: List[Dict] = [
            {
                "claim_id": row["claim_id"],
                "paper_name": row["paper_name"],
                "page_number": row["page_number"],
                "claim_text": row["claim_text"],
                "claim_category": row["claim_category"],
                "dataset": row["dataset"],
                "evaluation_metric": row["evaluation_metric"],
                "experimental_conditions": row["experimental_conditions"],
                "evidence_quote": row["evidence_quote"],
                "source_text": row["source_text"],
            }
            for row in claim_rows
        ]

        comp_rows = conn.execute("SELECT * FROM comparisons ORDER BY id ASC").fetchall()
        comparisons: List[Dict] = [
            {
                "comparison_id": row["comparison_id"],
                "pair_id": row["pair_id"],
                "claim_a_id": row["claim_a_id"],
                "claim_b_id": row["claim_b_id"],
                "paper_a": row["paper_a"],
                "paper_b": row["paper_b"],
                "page_a": row["page_a"],
                "page_b": row["page_b"],
                "similarity_score": row["similarity_score"],
                "classification": row["classification"],
                "explanation": row["explanation"],
                "relevant_experimental_conditions": row["relevant_experimental_conditions"],
                "confidence_score": row["confidence_score"],
                "claim_a": json.loads(row["claim_a_json"]),
                "claim_b": json.loads(row["claim_b_json"]),
            }
            for row in comp_rows
        ]

        meta_row = conn.execute(
            "SELECT value FROM app_meta WHERE key = 'saved_at'"
        ).fetchone()
        saved_at = meta_row["value"] if meta_row else None

    return {
        "papers": papers,
        "claims": claims,
        "comparisons": comparisons,
        "saved_at": saved_at,
    }


def clear_analysis_session(db_path: Optional[Path] = None) -> None:
    """Delete all saved papers, claims, and comparisons from SQLite."""
    target = Path(db_path) if db_path is not None else config.DATABASE_PATH
    if not target.exists():
        return
    init_database(target)
    with closing(sqlite3.connect(target)) as conn:
        with conn:
            conn.execute("DELETE FROM papers")
            conn.execute("DELETE FROM claims")
            conn.execute("DELETE FROM comparisons")
            conn.execute("DELETE FROM app_meta WHERE key = 'saved_at'")
