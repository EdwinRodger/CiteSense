"""
tests/test_evaluation_metrics.py — Tests for Phase 9 evaluation dataset,
Precision/Recall/F1 scoring, and Objective-claim filtering.
"""

import numpy as np
import pytest

import config
from modules.similarity_search import find_similar_cross_paper_claims
from tests.evaluate_contradiction_detection import (
    compute_evaluation_metrics,
    load_evaluation_pairs,
    run_live_evaluation,
)


def test_evaluation_dataset_has_all_four_classes():
    pairs = load_evaluation_pairs()
    assert len(pairs) == 12
    labels = [p["expected"] for p in pairs]
    assert labels.count("SUPPORT") == 3
    assert labels.count("CONTRADICTION") == 3
    assert labels.count("POTENTIAL_CONFLICT") == 3
    assert labels.count("NEUTRAL") == 3


def test_compute_evaluation_metrics_calculates_precision_recall_f1():
    y_true = ["SUPPORT", "CONTRADICTION", "POTENTIAL_CONFLICT", "NEUTRAL"]
    y_pred = ["SUPPORT", "CONTRADICTION", "NEUTRAL", "NEUTRAL"]

    metrics = compute_evaluation_metrics(y_true, y_pred)
    assert metrics["total_samples"] == 4
    assert metrics["accuracy"] == 0.75
    assert metrics["per_class"]["SUPPORT"]["f1_score"] == 1.0
    assert metrics["per_class"]["CONTRADICTION"]["f1_score"] == 1.0
    assert metrics["per_class"]["POTENTIAL_CONFLICT"]["recall"] == 0.0
    assert metrics["per_class"]["NEUTRAL"]["precision"] == 0.5
    assert 0.0 < metrics["macro_f1"] < 1.0


def test_similarity_search_excludes_objective_claims_when_requested():
    claims = [
        {
            "claim_id": "CLM-001",
            "paper_name": "a.pdf",
            "page_number": 1,
            "claim_text": "We compare Random Forest and SVM.",
            "claim_category": "Objective",
        },
        {
            "claim_id": "CLM-002",
            "paper_name": "a.pdf",
            "page_number": 2,
            "claim_text": "Random Forest achieves 85% accuracy.",
            "claim_category": "Result",
        },
        {
            "claim_id": "CLM-003",
            "paper_name": "b.pdf",
            "page_number": 3,
            "claim_text": "SVM achieves 88% accuracy.",
            "claim_category": "Result",
        },
    ]
    embeddings = np.array([[1.0, 0.0], [0.99, 0.14], [0.98, 0.19]], dtype=np.float32)

    res = find_similar_cross_paper_claims(
        claims,
        embeddings,
        similarity_threshold=0.5,
        top_k=3,
        exclude_categories=["Objective"],
    )
    assert res["success"] is True
    assert len(res["pairs"]) == 1
    assert res["pairs"][0]["claim_a"]["claim_id"] == "CLM-002"
    assert res["pairs"][0]["claim_b"]["claim_id"] == "CLM-003"


@pytest.mark.skipif(not config.is_groq_configured(), reason="GROQ_API_KEY not configured")
def test_live_evaluation_metrics_above_baseline():
    """Run live Groq evaluation on the 12-pair verified dataset."""
    outcome = run_live_evaluation(model="openai/gpt-oss-20b")
    assert outcome["success"] is True, f"Evaluation failed: {outcome['errors']}"
    metrics = outcome["metrics"]
    assert metrics["total_samples"] == 12
    assert metrics["macro_f1"] >= 0.65
