"""
tests/test_contradiction_detector.py — Unit and integration tests for Phase 6.
"""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import groq
import httpx
import pytest
from streamlit.testing.v1 import AppTest

import config
from modules.contradiction_detector import (
    compare_claim_pair,
    detect_contradictions,
    parse_and_validate_comparison_json,
)


def _mock_groq_response(payload: dict):
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
    )


def _make_pair(
    pair_id: str,
    paper_a: str,
    page_a: int,
    text_a: str,
    paper_b: str,
    page_b: int,
    text_b: str,
    dataset_a: str = "Dataset A",
    dataset_b: str = "Dataset A",
    metric_a: str = "Accuracy",
    metric_b: str = "Accuracy",
    cond_a: str = "5-fold cross-validation",
    cond_b: str = "5-fold cross-validation",
    sim: float = 0.85,
):
    return {
        "pair_id": pair_id,
        "similarity_score": sim,
        "claim_a": {
            "claim_id": "CLM-001",
            "paper_name": paper_a,
            "page_number": page_a,
            "claim_text": text_a,
            "claim_category": "Result",
            "dataset": dataset_a,
            "evaluation_metric": metric_a,
            "experimental_conditions": cond_a,
            "evidence_quote": text_a,
            "source_text": text_a,
        },
        "claim_b": {
            "claim_id": "CLM-002",
            "paper_name": paper_b,
            "page_number": page_b,
            "claim_text": text_b,
            "claim_category": "Result",
            "dataset": dataset_b,
            "evaluation_metric": metric_b,
            "experimental_conditions": cond_b,
            "evidence_quote": text_b,
            "source_text": text_b,
        },
    }


def test_parse_and_validate_comparison_json_normalizes_and_preserves_sources():
    pair = _make_pair(
        "PAIR-001",
        "paper_a.pdf",
        4,
        "Algorithm X beats Y.",
        "paper_b.pdf",
        9,
        "Algorithm Y beats X.",
    )

    raw = json.dumps(
        {
            "classification": "contradiction",
            "explanation": "Both evaluated on Dataset A under identical CV and reached opposite rankings.",
            "relevant_experimental_conditions": "Dataset A, Accuracy, 5-fold CV",
            "confidence_score": 1.4,
        }
    )

    rec, err = parse_and_validate_comparison_json(raw, pair)
    assert err is None
    assert rec["classification"] == "CONTRADICTION"
    assert rec["confidence_score"] == 1.0
    assert rec["paper_a"] == "paper_a.pdf"
    assert rec["page_a"] == 4
    assert rec["paper_b"] == "paper_b.pdf"
    assert rec["page_b"] == 9

    # Unknown classification & invalid JSON checks
    raw_unknown = json.dumps(
        {
            "classification": "UNKNOWN_LABEL",
            "explanation": "Unclear relationship.",
            "confidence_score": "not-a-number",
        }
    )
    rec2, err2 = parse_and_validate_comparison_json(raw_unknown, pair)
    assert err2 is None
    assert rec2["classification"] == "NEUTRAL"
    assert rec2["confidence_score"] == 0.5

    bad_rec, bad_err = parse_and_validate_comparison_json("{bad json", pair)
    assert bad_rec is None
    assert "Invalid JSON" in bad_err


def test_compare_claim_pair_rejects_same_paper_and_handles_rate_limit():
    same_paper_pair = _make_pair(
        "PAIR-001",
        "same.pdf",
        1,
        "Claim 1",
        "same.pdf",
        2,
        "Claim 2",
    )
    res_same = compare_claim_pair(same_paper_pair, client=MagicMock())
    assert res_same["success"] is False
    assert "same paper" in res_same["error"]

    diff_pair = _make_pair("PAIR-002", "a.pdf", 1, "Claim A", "b.pdf", 2, "Claim B")
    mock_client = MagicMock()
    dummy_req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    dummy_resp = httpx.Response(429, request=dummy_req)
    mock_client.chat.completions.create.side_effect = groq.RateLimitError(
        message="rate limit", response=dummy_resp, body=None
    )

    res_rate = compare_claim_pair(
        diff_pair,
        client=mock_client,
        max_retries=1,
        retry_delay_seconds=0.01,
    )
    assert res_rate["success"] is False
    assert res_rate["rate_limited"] is True


def test_detect_contradictions_batch_assigns_ids_and_caps_pairs():
    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = [
        _mock_groq_response(
            {
                "classification": "SUPPORT",
                "explanation": "Both find RF outperforms logistic regression.",
                "relevant_experimental_conditions": "UCI datasets, Accuracy",
                "confidence_score": 0.9,
            }
        ),
        _mock_groq_response(
            {
                "classification": "POTENTIAL_CONFLICT",
                "explanation": "Different datasets used (Dataset A vs Dataset B).",
                "relevant_experimental_conditions": "Dataset A vs Dataset B",
                "confidence_score": 0.78,
            }
        ),
    ]

    pairs = [
        _make_pair("PAIR-001", "a.pdf", 1, "RF > LR", "b.pdf", 2, "RF beats LR"),
        _make_pair("PAIR-002", "a.pdf", 3, "X 95% on A", "b.pdf", 4, "X 82% on B"),
        _make_pair("PAIR-003", "a.pdf", 5, "Extra", "b.pdf", 6, "Extra"),
    ]

    progress_events = []
    res = detect_contradictions(
        pairs,
        client=mock_client,
        max_pairs=2,
        progress_callback=lambda c, t, label: progress_events.append((c, t, label)),
    )

    assert res["success"] is True
    assert len(res["comparisons"]) == 2
    assert res["comparisons"][0]["comparison_id"] == "CMP-001"
    assert res["comparisons"][0]["classification"] == "SUPPORT"
    assert res["comparisons"][1]["comparison_id"] == "CMP-002"
    assert res["comparisons"][1]["classification"] == "POTENTIAL_CONFLICT"
    assert progress_events == [(1, 2, "PAIR-001"), (2, 2, "PAIR-002")]
    assert any("top 2 of 3" in w for w in res["warnings"])


@pytest.mark.skipif(not config.is_groq_configured(), reason="GROQ_API_KEY not configured")
def test_live_groq_four_class_contradiction_detection():
    """Verify real Groq comparison handles SUPPORT, CONTRADICTION, POTENTIAL_CONFLICT, and NEUTRAL."""
    active_model = (
        config.GROQ_MODEL
        if config.GROQ_MODEL in config.SUPPORTED_GROQ_MODELS
        else config.DEFAULT_GROQ_MODEL
    )

    pairs = [
        _make_pair(
            "PAIR-SUPPORT",
            "p1.pdf",
            2,
            "Random Forest consistently outperformed Logistic Regression across 100 UCI tabular datasets.",
            "p2.pdf",
            5,
            "Empirical evaluation on 100 UCI benchmarks confirms Random Forest achieves higher accuracy than Logistic Regression.",
            dataset_a="100 UCI datasets",
            dataset_b="100 UCI datasets",
        ),
        _make_pair(
            "PAIR-CONTRA",
            "p1.pdf",
            3,
            "Under 5-fold cross-validation on Dataset A, Algorithm X strictly outperforms Algorithm Y (92% vs 84% accuracy).",
            "p2.pdf",
            4,
            "Under identical 5-fold cross-validation on Dataset A, Algorithm Y strictly outperforms Algorithm X (91% vs 83% accuracy).",
            dataset_a="Dataset A",
            dataset_b="Dataset A",
        ),
        _make_pair(
            "PAIR-COND",
            "p1.pdf",
            6,
            "Algorithm X achieves 95% accuracy on Dataset A.",
            "p2.pdf",
            7,
            "Algorithm X achieves 82% accuracy on Dataset B.",
            dataset_a="Dataset A",
            dataset_b="Dataset B",
            cond_a="Evaluated on clean Dataset A",
            cond_b="Evaluated on noisy Dataset B",
        ),
        _make_pair(
            "PAIR-NEUTRAL",
            "p1.pdf",
            8,
            "Random Forest achieved 82% average accuracy on tabular UCI tasks.",
            "p2.pdf",
            9,
            "3D medical MRI segmentation benefits from gradient checkpointing to reduce GPU memory.",
            dataset_a="UCI tabular",
            dataset_b="BraTS MRI",
            metric_a="Accuracy",
            metric_b="GPU Memory (GB)",
        ),
    ]

    active_model = config.DEFAULT_GROQ_MODEL
    res = detect_contradictions(pairs, model=active_model)
    assert res["success"] is True, f"Comparison failed: {res['errors']}"
    assert len(res["comparisons"]) == 4

    by_pair = {c["pair_id"]: c for c in res["comparisons"]}
    assert by_pair["PAIR-SUPPORT"]["classification"] == "SUPPORT"
    assert by_pair["PAIR-CONTRA"]["classification"] == "CONTRADICTION"
    # Different datasets (Dataset A vs Dataset B) must NOT be declared direct CONTRADICTION
    assert by_pair["PAIR-COND"]["classification"] in {"POTENTIAL_CONFLICT", "NEUTRAL"}
    assert by_pair["PAIR-NEUTRAL"]["classification"] == "NEUTRAL"


def test_app_contradiction_analysis_classifies_pairs():
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    pair = _make_pair(
        "PAIR-001",
        "paper_a.pdf",
        2,
        "Algorithm X beats Algorithm Y on Dataset A.",
        "paper_b.pdf",
        5,
        "Algorithm Y beats Algorithm X on Dataset A.",
    )
    mocked_comp_res = {
        "success": True,
        "comparisons": [
            {
                "comparison_id": "CMP-001",
                "pair_id": "PAIR-001",
                "claim_a": pair["claim_a"],
                "claim_b": pair["claim_b"],
                "claim_a_id": "CLM-001",
                "claim_b_id": "CLM-002",
                "paper_a": "paper_a.pdf",
                "paper_b": "paper_b.pdf",
                "page_a": 2,
                "page_b": 5,
                "similarity_score": 0.85,
                "classification": "CONTRADICTION",
                "explanation": "Opposing winners reported on Dataset A under 5-fold CV.",
                "relevant_experimental_conditions": "Dataset A, Accuracy, 5-fold CV",
                "confidence_score": 0.92,
            }
        ],
        "processed_pairs": 1,
        "total_pairs": 1,
        "errors": [],
        "warnings": [],
    }

    with patch("config.is_groq_configured", return_value=True), patch(
        "modules.contradiction_detector.detect_contradictions", return_value=mocked_comp_res
    ):
        at = AppTest.from_file(app_path, default_timeout=15)
        at.run()
        at.session_state["extracted_claims"] = [pair["claim_a"], pair["claim_b"]]
        at.session_state["candidate_pairs"] = [pair]
        at.sidebar.radio(key="nav_section").set_value("Contradiction Analysis").run()

        analyze_btn = [b for b in at.button if b.label == "Analyze Pairs with Groq"][0]
        analyze_btn.click().run()

        assert not at.exception
        assert len(at.session_state["comparisons"]) == 1
        assert at.session_state["comparisons"][0]["classification"] == "CONTRADICTION"
        assert any("Classified 1" in s.value for s in at.success)
