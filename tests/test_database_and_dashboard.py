"""
tests/test_database_and_dashboard.py — Unit and AppTest tests for Phase 7.
"""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from modules.database import (
    clear_analysis_session,
    init_database,
    load_analysis_session,
    save_analysis_session,
)


def _sample_session_data():
    papers = [
        {
            "filename": "paper_a.pdf",
            "file_hash": "hash_a",
            "size_bytes": 1024,
            "total_pages": 2,
            "path": "data/uploads/paper_a.pdf",
            "status": "Extracted 2/2 page(s)",
            "pages": [
                {"paper_name": "paper_a.pdf", "page_number": 1, "text": "Intro A.", "char_count": 8},
                {"paper_name": "paper_a.pdf", "page_number": 2, "text": "Result A.", "char_count": 9},
            ],
            "warnings": [],
        },
        {
            "filename": "paper_b.pdf",
            "file_hash": "hash_b",
            "size_bytes": 2048,
            "total_pages": 2,
            "path": "data/uploads/paper_b.pdf",
            "status": "Extracted 2/2 page(s)",
            "pages": [
                {"paper_name": "paper_b.pdf", "page_number": 1, "text": "Intro B.", "char_count": 8},
                {"paper_name": "paper_b.pdf", "page_number": 2, "text": "Result B.", "char_count": 9},
            ],
            "warnings": [],
        },
    ]

    claims = [
        {
            "claim_id": "CLM-001",
            "paper_name": "paper_a.pdf",
            "page_number": 2,
            "claim_text": "Algorithm X beats Y on Dataset A.",
            "claim_category": "Result",
            "dataset": "Dataset A",
            "evaluation_metric": "Accuracy",
            "experimental_conditions": "5-fold CV",
            "evidence_quote": "Algorithm X beats Y",
            "source_text": "Result A.",
        },
        {
            "claim_id": "CLM-002",
            "paper_name": "paper_b.pdf",
            "page_number": 2,
            "claim_text": "Algorithm Y beats X on Dataset A.",
            "claim_category": "Result",
            "dataset": "Dataset A",
            "evaluation_metric": "Accuracy",
            "experimental_conditions": "5-fold CV",
            "evidence_quote": "Algorithm Y beats X",
            "source_text": "Result B.",
        },
        {
            "claim_id": "CLM-003",
            "paper_name": "paper_a.pdf",
            "page_number": 1,
            "claim_text": "Random Forest is robust to noisy features.",
            "claim_category": "Conclusion",
            "dataset": "UCI",
            "evaluation_metric": "Accuracy",
            "experimental_conditions": "Tabular data",
            "evidence_quote": "robust to noisy features",
            "source_text": "Intro A.",
        },
        {
            "claim_id": "CLM-004",
            "paper_name": "paper_b.pdf",
            "page_number": 1,
            "claim_text": "Ensemble trees tolerate noisy tabular inputs well.",
            "claim_category": "Conclusion",
            "dataset": "UCI",
            "evaluation_metric": "Accuracy",
            "experimental_conditions": "Tabular data",
            "evidence_quote": "tolerate noisy tabular inputs",
            "source_text": "Intro B.",
        },
    ]

    comparisons = [
        {
            "comparison_id": "CMP-001",
            "pair_id": "PAIR-001",
            "claim_a": claims[0],
            "claim_b": claims[1],
            "claim_a_id": "CLM-001",
            "claim_b_id": "CLM-002",
            "paper_a": "paper_a.pdf",
            "paper_b": "paper_b.pdf",
            "page_a": 2,
            "page_b": 2,
            "similarity_score": 0.91,
            "classification": "CONTRADICTION",
            "explanation": "Opposing ranking on Dataset A under identical CV.",
            "relevant_experimental_conditions": "Dataset A, 5-fold CV",
            "confidence_score": 0.9,
        },
        {
            "comparison_id": "CMP-002",
            "pair_id": "PAIR-002",
            "claim_a": claims[2],
            "claim_b": claims[3],
            "claim_a_id": "CLM-003",
            "claim_b_id": "CLM-004",
            "paper_a": "paper_a.pdf",
            "paper_b": "paper_b.pdf",
            "page_a": 1,
            "page_b": 1,
            "similarity_score": 0.84,
            "classification": "SUPPORT",
            "explanation": "Both agree tree ensembles handle noisy tabular features well.",
            "relevant_experimental_conditions": "UCI tabular datasets",
            "confidence_score": 0.88,
        },
    ]
    return papers, claims, comparisons


def test_sqlite_save_load_and_clear_roundtrip(tmp_path: Path):
    db_file = tmp_path / "roundtrip.db"
    init_database(db_file)

    empty = load_analysis_session(db_file)
    assert empty["papers"] == []
    assert empty["claims"] == []
    assert empty["comparisons"] == []

    papers, claims, comparisons = _sample_session_data()
    saved_at = save_analysis_session(papers, claims, comparisons, db_path=db_file)
    assert saved_at is not None

    loaded = load_analysis_session(db_file)
    assert loaded["saved_at"] == saved_at
    assert len(loaded["papers"]) == 2
    assert len(loaded["claims"]) == 4
    assert len(loaded["comparisons"]) == 2
    assert loaded["comparisons"][0]["classification"] == "CONTRADICTION"
    assert loaded["comparisons"][0]["page_a"] == 2
    assert loaded["comparisons"][1]["classification"] == "SUPPORT"

    clear_analysis_session(db_file)
    cleared = load_analysis_session(db_file)
    assert cleared["papers"] == []
    assert cleared["claims"] == []
    assert cleared["comparisons"] == []


def test_app_dashboard_filters_and_sqlite_reload(isolate_test_database: Path):
    papers, claims, comparisons = _sample_session_data()
    save_analysis_session(papers, claims, comparisons, db_path=isolate_test_database)

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path, default_timeout=15)
    at.run()

    assert not at.exception
    # Restored automatically from SQLite into session state
    assert len(at.session_state["uploaded_papers"]) == 2
    assert len(at.session_state["extracted_claims"]) == 4
    assert len(at.session_state["comparisons"]) == 2

    # Home / Dashboard renders all 7 comparison/overview metrics in main area
    metric_labels = {m.label: m.value for m in at.main.metric}
    assert metric_labels["Uploaded Papers"] == "2"
    assert metric_labels["Extracted Claims"] == "4"
    assert metric_labels["Claim Comparisons"] == "2"
    assert metric_labels["Supporting (Green)"] == "1"
    assert metric_labels["Contradictions (Red)"] == "1"
    assert metric_labels["Potential Conflicts (Orange)"] == "0"
    assert metric_labels["Neutral (Grey)"] == "0"

    # Navigate to Contradiction Analysis and filter by Relationship Type
    at.sidebar.radio(key="nav_section").set_value("Contradiction Analysis").run()
    assert not at.exception
    at.selectbox(key="comparison_rel_filter").set_value("CONTRADICTION").run()
    assert not at.exception
    assert any("Showing 1 of 2" in c.value for c in at.caption)

    # Navigate to Supporting Findings and filter by paper
    at.sidebar.radio(key="nav_section").set_value("Supporting Findings").run()
    assert not at.exception
    assert any(m.label == "Supporting Relationships Found" and m.value == "1" for m in at.metric)
