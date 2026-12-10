"""
tests/test_claim_extraction.py — Unit and integration tests for Groq claim extraction.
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
from modules.claim_extractor import (
    extract_claims_from_chunk,
    extract_claims_from_chunks,
    get_groq_client,
    parse_and_validate_claims_json,
)


def _mock_groq_response(payload_str: str):
    """Build a minimal fake Groq chat completion response object."""
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=payload_str))]
    )


def test_get_groq_client_rejects_missing_key():
    with pytest.raises(ValueError, match="missing or not configured"):
        get_groq_client("")
    with pytest.raises(ValueError, match="missing or not configured"):
        get_groq_client("your_groq_api_key_here")


def test_parse_and_validate_claims_json_valid_and_preserves_metadata():
    raw = json.dumps(
        {
            "claims": [
                {
                    "claim_text": "Random Forest achieved 94.2% accuracy on UCI datasets.",
                    "claim_category": "Numerical Result",
                    "dataset": "UCI Benchmark",
                    "evaluation_metric": "Accuracy",
                    "experimental_conditions": "10-fold cross-validation",
                    "evidence_quote": "Random Forest achieved 94.2% accuracy across 121 UCI datasets.",
                },
                {
                    "claim_text": "SVM is sensitive to hyperparameter scaling.",
                    "claim_category": "Unknown Category",
                    "dataset": "",
                    "evaluation_metric": None,
                },
                {"claim_text": ""},  # Should be skipped
            ]
        }
    )

    claims, err = parse_and_validate_claims_json(
        raw_response=raw,
        paper_name="fernandez_2014.pdf",
        page_number=7,
        source_text="Original chunk text from page 7.",
    )

    assert err is None
    assert len(claims) == 2

    assert claims[0]["paper_name"] == "fernandez_2014.pdf"
    assert claims[0]["page_number"] == 7
    assert claims[0]["claim_category"] == "Numerical Result"
    assert claims[0]["dataset"] == "UCI Benchmark"
    assert claims[0]["evaluation_metric"] == "Accuracy"
    assert claims[0]["experimental_conditions"] == "10-fold cross-validation"
    assert claims[0]["source_text"] == "Original chunk text from page 7."

    # Unknown category normalizes cleanly and missing fields become 'Not specified'
    assert claims[1]["claim_category"] == "Experimental Finding"
    assert claims[1]["dataset"] == "Not specified"
    assert claims[1]["evaluation_metric"] == "Not specified"
    assert claims[1]["experimental_conditions"] == "Not specified"


def test_parse_and_validate_claims_json_handles_invalid_json_and_fences():
    fenced = '```json\n{"claims": [{"claim_text": "Valid claim."}]}\n```'
    claims, err = parse_and_validate_claims_json(fenced, "p.pdf", 2, "Valid claim.")
    assert err is None
    assert len(claims) == 1

    bad_claims, bad_err = parse_and_validate_claims_json("{not json", "p.pdf", 2, "txt")
    assert bad_claims == []
    assert "Invalid JSON" in bad_err

    no_key_claims, no_key_err = parse_and_validate_claims_json("{}", "p.pdf", 2, "txt")
    assert no_key_claims == []
    assert "missing 'claims'" in no_key_err


def test_extract_claims_from_chunk_skips_short_text_and_handles_errors():
    mock_client = MagicMock()
    short_chunk = {"paper_name": "a.pdf", "page_number": 1, "text": "Too short."}
    res_short = extract_claims_from_chunk(short_chunk, client=mock_client)
    assert res_short["success"] is True
    assert res_short["claims"] == []
    mock_client.chat.completions.create.assert_not_called()

    # Simulate RateLimitError
    dummy_request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    dummy_response = httpx.Response(429, request=dummy_request)
    mock_client.chat.completions.create.side_effect = groq.RateLimitError(
        message="rate limit",
        response=dummy_response,
        body=None,
    )
    long_chunk = {
        "paper_name": "a.pdf",
        "page_number": 3,
        "text": "Random Forest outperforms baseline classifiers on 80% of tested benchmarks.",
    }
    res_rate = extract_claims_from_chunk(
        long_chunk,
        client=mock_client,
        max_retries=1,
        retry_delay_seconds=0.01,
    )
    assert res_rate["success"] is False
    assert res_rate["rate_limited"] is True
    assert "rate limit" in res_rate["error"].lower()


def test_extract_claims_from_chunks_assigns_ids_and_deduplicates():
    mock_client = MagicMock()
    mock_client.chat.completions.create.side_effect = [
        _mock_groq_response(
            json.dumps(
                {
                    "claims": [
                        {"claim_text": "Random Forest achieves 95% accuracy on Dataset A."},
                        {"claim_text": "Random Forest achieves 95% accuracy on Dataset A."},
                    ]
                }
            )
        ),
        _mock_groq_response(
            json.dumps(
                {
                    "claims": [
                        {"claim_text": "SVM achieves 88% accuracy on Dataset A."}
                    ]
                }
            )
        ),
    ]

    chunks = [
        {
            "paper_name": "paper1.pdf",
            "page_number": 2,
            "text": "In our experiments on Dataset A, Random Forest achieves 95% accuracy under 5-fold CV.",
        },
        {
            "paper_name": "paper2.pdf",
            "page_number": 4,
            "text": "Across Dataset A benchmarks, SVM achieves 88% accuracy with RBF kernel.",
        },
    ]

    progress_calls = []
    detailed_calls = []
    res = extract_claims_from_chunks(
        chunks,
        client=mock_client,
        progress_callback=lambda cur, tot, name: progress_calls.append((cur, tot, name)),
        detailed_progress_callback=lambda cur, tot, name, p_cur, p_tot: detailed_calls.append(
            (cur, tot, name, p_cur, p_tot)
        ),
    )

    assert res["success"] is True
    assert len(res["claims"]) == 2
    assert res["claims"][0]["claim_id"] == "CLM-001"
    assert res["claims"][0]["page_number"] == 2
    assert res["claims"][1]["claim_id"] == "CLM-002"
    assert res["claims"][1]["page_number"] == 4
    assert progress_calls == [(1, 2, "paper1.pdf"), (2, 2, "paper2.pdf")]
    assert detailed_calls == [
        (1, 2, "paper1.pdf", 1, 1),
        (2, 2, "paper2.pdf", 1, 1),
    ]


def test_extract_claims_from_chunk_handles_not_found_model():
    mock_client = MagicMock()
    dummy_request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    dummy_response = httpx.Response(404, request=dummy_request)
    mock_client.chat.completions.create.side_effect = groq.NotFoundError(
        message="model not found",
        response=dummy_response,
        body=None,
    )
    chunk = {
        "paper_name": "a.pdf",
        "page_number": 1,
        "text": "Random Forest outperforms baseline classifiers on 80% of tested benchmarks.",
    }
    res = extract_claims_from_chunk(chunk, client=mock_client, model="deprecated-model")
    assert res["success"] is False
    assert res["auth_error"] is True
    assert "unavailable or deprecated" in res["error"]


@pytest.mark.skipif(not config.is_groq_configured(), reason="GROQ_API_KEY not configured")
def test_live_groq_claim_extraction():
    """Verify real Groq API call extracts structured JSON claims accurately."""
    chunk = {
        "paper_name": "sample_rf_study.pdf",
        "page_number": 5,
        "text": (
            "Experiments across 121 UCI classification datasets show that Random Forest "
            "achieves an average accuracy of 82.0%, outperforming linear SVM (76.4%) under "
            "4-fold cross-validation."
        ),
    }

    active_model = (
        config.GROQ_MODEL
        if config.GROQ_MODEL in config.SUPPORTED_GROQ_MODELS
        else config.DEFAULT_GROQ_MODEL
    )
    res = extract_claims_from_chunk(chunk, model=active_model)
    assert res["success"] is True, f"Groq call failed: {res['error']}"
    assert len(res["claims"]) >= 1
    first = res["claims"][0]
    assert first["paper_name"] == "sample_rf_study.pdf"
    assert first["page_number"] == 5
    assert "Random Forest" in first["claim_text"] or "82" in first["claim_text"]


def test_app_extracted_claims_view_renders_claims():
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    mocked_result = {
        "success": True,
        "claims": [
            {
                "claim_id": "CLM-001",
                "paper_name": "paper_a.pdf",
                "page_number": 3,
                "claim_text": "Random Forest achieves 94% accuracy on Dataset A.",
                "claim_category": "Numerical Result",
                "dataset": "Dataset A",
                "evaluation_metric": "Accuracy",
                "experimental_conditions": "5-fold CV",
                "evidence_quote": "Random Forest achieves 94% accuracy",
                "source_text": "Page 3 text: Random Forest achieves 94% accuracy on Dataset A.",
            }
        ],
        "processed_chunks": 1,
        "total_chunks": 1,
        "errors": [],
        "warnings": [],
    }

    with patch("config.is_groq_configured", return_value=True), patch(
        "modules.claim_extractor.extract_claims_from_chunks", return_value=mocked_result
    ):
        at = AppTest.from_file(app_path, default_timeout=10)
        at.run()
        at.session_state["uploaded_papers"] = [
            {"filename": "paper_a.pdf", "size_bytes": 1000, "file_hash": "abc", "path": "p.pdf"}
        ]
        at.session_state["text_chunks"] = [
            {"chunk_id": "c1", "paper_name": "paper_a.pdf", "page_number": 3, "text": "Sample text" * 10}
        ]
        at.sidebar.radio(key="nav_section").set_value("Extracted Claims").run()

        extract_btn = [b for b in at.button if b.label == "Extract Research Claims"][0]
        extract_btn.click().run()

        assert not at.exception
        assert len(at.session_state["extracted_claims"]) == 1
        assert at.session_state["extracted_claims"][0]["page_number"] == 3
        assert any("Extracted 1 claim(s)" in s.value for s in at.success)
