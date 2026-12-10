"""
tests/evaluate_contradiction_detection.py — Quantitative evaluation script.

Evaluates CiteSense's 4-class contradiction detector on the manually verified
evaluation dataset (`tests/evaluation_dataset.json`) using Precision, Recall,
and F1-score from scikit-learn.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

from sklearn.metrics import classification_report, precision_recall_fscore_support

import config
from modules.contradiction_detector import detect_contradictions
from prompts.comparison_prompt import VALID_CLASSIFICATIONS


DATASET_PATH = Path(__file__).resolve().parent / "evaluation_dataset.json"


def load_evaluation_pairs(dataset_path: Path = DATASET_PATH) -> List[Dict]:
    """Load manually verified evaluation examples and convert to candidate pairs."""
    raw_items = json.loads(dataset_path.read_text(encoding="utf-8"))
    pairs: List[Dict] = []
    for idx, item in enumerate(raw_items, start=1):
        pairs.append(
            {
                "pair_id": item["id"],
                "expected": item["expected"],
                "similarity_score": 0.85,
                "claim_a": {
                    "claim_id": f"EV-A-{idx:02d}",
                    "paper_name": item["paper_a"],
                    "page_number": item["page_a"],
                    "claim_text": item["claim_a"],
                    "claim_category": "Result",
                    "dataset": item["dataset_a"],
                    "evaluation_metric": item["metric_a"],
                    "experimental_conditions": item["conditions_a"],
                },
                "claim_b": {
                    "claim_id": f"EV-B-{idx:02d}",
                    "paper_name": item["paper_b"],
                    "page_number": item["page_b"],
                    "claim_text": item["claim_b"],
                    "claim_category": "Result",
                    "dataset": item["dataset_b"],
                    "evaluation_metric": item["metric_b"],
                    "experimental_conditions": item["conditions_b"],
                },
            }
        )
    return pairs


def compute_evaluation_metrics(y_true: List[str], y_pred: List[str]) -> Dict:
    """Compute macro and per-class Precision, Recall, and F1-score."""
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true,
        y_pred,
        labels=VALID_CLASSIFICATIONS,
        average="macro",
        zero_division=0,
    )
    report_dict = classification_report(
        y_true,
        y_pred,
        labels=VALID_CLASSIFICATIONS,
        output_dict=True,
        zero_division=0,
    )
    accuracy = sum(1 for t, p in zip(y_true, y_pred) if t == p) / max(1, len(y_true))
    return {
        "total_samples": len(y_true),
        "accuracy": round(float(accuracy), 4),
        "macro_precision": round(float(precision), 4),
        "macro_recall": round(float(recall), 4),
        "macro_f1": round(float(f1), 4),
        "per_class": {
            label: {
                "precision": round(float(report_dict[label]["precision"]), 4),
                "recall": round(float(report_dict[label]["recall"]), 4),
                "f1_score": round(float(report_dict[label]["f1-score"]), 4),
                "support": int(report_dict[label]["support"]),
            }
            for label in VALID_CLASSIFICATIONS
        },
    }


def run_live_evaluation(model: Optional[str] = None) -> Dict:
    """Run contradiction detection via Groq on the evaluation dataset and score it."""
    pairs = load_evaluation_pairs()
    active_model = model or (
        config.GROQ_MODEL
        if config.GROQ_MODEL in config.SUPPORTED_GROQ_MODELS
        else config.DEFAULT_GROQ_MODEL
    )
    res = detect_contradictions(pairs, model=active_model)
    if res["errors"]:
        return {
            "success": False,
            "errors": res["errors"],
            "model": active_model,
            "metrics": None,
            "predictions": [],
        }

    expected_by_id = {p["pair_id"]: p["expected"] for p in pairs}
    y_true: List[str] = []
    y_pred: List[str] = []
    details: List[Dict] = []

    for comp in res["comparisons"]:
        pid = comp["pair_id"]
        true_label = expected_by_id[pid]
        pred_label = comp["classification"]
        y_true.append(true_label)
        y_pred.append(pred_label)
        details.append(
            {
                "id": pid,
                "expected": true_label,
                "predicted": pred_label,
                "match": true_label == pred_label,
                "explanation": comp["explanation"],
            }
        )

    metrics = compute_evaluation_metrics(y_true, y_pred)
    return {
        "success": True,
        "errors": [],
        "model": active_model,
        "metrics": metrics,
        "predictions": details,
    }


if __name__ == "__main__":
    outcome = run_live_evaluation(model="openai/gpt-oss-20b")
    print(json.dumps(outcome, indent=2))
