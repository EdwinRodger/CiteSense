"""
tests/test_report_generator.py — Unit and AppTest tests for Phase 8 PDF reports.
"""

from pathlib import Path

import pymupdf
from streamlit.testing.v1 import AppTest

from modules.database import save_analysis_session
from modules.report_generator import (
    PROJECT_TITLE,
    build_default_summary,
    generate_comparison_report_pdf,
)


def _sample_report_inputs():
    papers = [
        {"filename": "paper_alpha.pdf", "total_pages": 6, "status": "Extracted 6/6 page(s)"},
        {"filename": "paper_beta.pdf", "total_pages": 8, "status": "Extracted 8/8 page(s)"},
    ]
    claims = [
        {
            "claim_id": "CLM-001",
            "paper_name": "paper_alpha.pdf",
            "page_number": 2,
            "claim_text": "Algorithm X < 500ms latency & outperforms Y (92% accuracy).",
            "claim_category": "Result",
            "dataset": "Dataset A",
            "evaluation_metric": "Accuracy",
            "experimental_conditions": "5-fold CV",
            "evidence_quote": "Algorithm X outperforms Y",
        },
        {
            "claim_id": "CLM-002",
            "paper_name": "paper_beta.pdf",
            "page_number": 5,
            "claim_text": "Algorithm Y > Algorithm X on Dataset A (94% accuracy).",
            "claim_category": "Result",
            "dataset": "Dataset A",
            "evaluation_metric": "Accuracy",
            "experimental_conditions": "5-fold CV",
            "evidence_quote": "Algorithm Y > Algorithm X",
        },
        {
            "claim_id": "CLM-003",
            "paper_name": "paper_alpha.pdf",
            "page_number": 4,
            "claim_text": "Random Forest handles missing values reliably.",
            "claim_category": "Conclusion",
            "dataset": "UCI",
            "evaluation_metric": "F1-score",
            "experimental_conditions": "Default split",
            "evidence_quote": "handles missing values reliably",
        },
        {
            "claim_id": "CLM-004",
            "paper_name": "paper_beta.pdf",
            "page_number": 7,
            "claim_text": "Tree ensembles remain stable with missing values.",
            "claim_category": "Conclusion",
            "dataset": "UCI",
            "evaluation_metric": "F1-score",
            "experimental_conditions": "Default split",
            "evidence_quote": "stable with missing values",
        },
    ]
    comparisons = [
        {
            "comparison_id": "CMP-001",
            "pair_id": "PAIR-001",
            "claim_a": claims[0],
            "claim_b": claims[1],
            "paper_a": "paper_alpha.pdf",
            "paper_b": "paper_beta.pdf",
            "page_a": 2,
            "page_b": 5,
            "similarity_score": 0.91,
            "classification": "CONTRADICTION",
            "explanation": "Direct disagreement on Dataset A under identical 5-fold CV.",
            "relevant_experimental_conditions": "Dataset A, Accuracy, 5-fold CV",
            "confidence_score": 0.9,
        },
        {
            "comparison_id": "CMP-002",
            "pair_id": "PAIR-002",
            "claim_a": claims[2],
            "claim_b": claims[3],
            "paper_a": "paper_alpha.pdf",
            "paper_b": "paper_beta.pdf",
            "page_a": 4,
            "page_b": 7,
            "similarity_score": 0.85,
            "classification": "SUPPORT",
            "explanation": "Both studies confirm robustness to missing values.",
            "relevant_experimental_conditions": "UCI dataset, Default split",
            "confidence_score": 0.88,
        },
    ]
    return papers, claims, comparisons


def test_generate_report_rejects_empty_input():
    res = generate_comparison_report_pdf([], [], [])
    assert res["success"] is False
    assert "No uploaded papers" in res["error"]


def test_generate_report_pdf_contains_traceable_evidence_and_escapes_xml(tmp_path: Path):
    papers, claims, comparisons = _sample_report_inputs()
    out_file = tmp_path / "report.pdf"

    res = generate_comparison_report_pdf(
        papers=papers,
        claims=claims,
        comparisons=comparisons,
        output_path=out_file,
        analysis_date="2026-12-10 18:25 UTC",
    )

    assert res["success"] is True, res["error"]
    assert res["pdf_bytes"].startswith(b"%PDF-")
    assert out_file.exists()

    # Parse generated PDF with PyMuPDF to verify all required content & page numbers
    doc = pymupdf.open(out_file)
    full_text = "\n".join(page.get_text("text") for page in doc)
    doc.close()

    assert "CiteSense" in full_text
    assert "2026-12-10 18:25 UTC" in full_text
    assert "paper_alpha.pdf" in full_text
    assert "paper_beta.pdf" in full_text
    assert "Contradictory Relationships (1)" in full_text
    assert "Supporting Relationships (1)" in full_text
    assert "Potential Conflicts (0)" in full_text
    assert "Neutral Relationships (0)" in full_text
    assert "Page 2" in full_text
    assert "Page 5" in full_text
    assert "Direct disagreement on Dataset A" in full_text
    assert "< 500ms latency & outperforms Y" in full_text
    assert "Algorithm Y > Algorithm X" in full_text


def test_generate_report_normalizes_unicode_hyphens_and_ligatures(tmp_path: Path):
    papers, claims, comparisons = _sample_report_inputs()
    out_file = tmp_path / "unicode_report.pdf"
    res = generate_comparison_report_pdf(
        papers=papers,
        claims=claims,
        comparisons=comparisons,
        overall_summary="Evaluated with 5\u2011fold cross\u2011validation across di\ufb00erent datasets (\u2265 80%).",
        output_path=out_file,
    )
    assert res["success"] is True
    doc = pymupdf.open(out_file)
    page_text = doc[0].get_text("text")
    doc.close()
    assert "5-fold cross-validation" in page_text
    assert "different datasets (>= 80%)" in page_text


def test_build_default_summary():
    papers, claims, comparisons = _sample_report_inputs()
    summary = build_default_summary(papers, claims, comparisons)
    assert "2 research paper(s)" in summary
    assert "4 structured claim(s)" in summary
    assert "1 direct contradiction(s)" in summary
    assert "1 supporting relationship(s)" in summary


def test_app_report_page_generates_downloadable_pdf(isolate_test_database: Path):
    papers, claims, comparisons = _sample_report_inputs()
    # Add fields required by database.save_analysis_session
    for i, p in enumerate(papers):
        p["file_hash"] = f"hash_{i}"
        p["size_bytes"] = 1024
        p["path"] = f"data/uploads/{p['filename']}"
        p["pages"] = []
        p["warnings"] = []
    for c in claims:
        c["source_text"] = c["claim_text"]
    for comp in comparisons:
        comp["claim_a_id"] = comp["claim_a"]["claim_id"]
        comp["claim_b_id"] = comp["claim_b"]["claim_id"]

    save_analysis_session(papers, claims, comparisons, db_path=isolate_test_database)

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path, default_timeout=15)
    at.run()
    at.sidebar.radio(key="nav_section").set_value("Research Comparison Report").run()

    gen_btn = [b for b in at.button if b.label == "Generate PDF Comparison Report"][0]
    gen_btn.click().run()

    assert not at.exception
    ready = at.session_state["generated_report_pdf"]
    assert ready is not None
    assert ready["bytes"].startswith(b"%PDF-")
    assert ready["filename"].endswith(".pdf")
    assert any("PDF report generated" in s.value for s in at.success)
