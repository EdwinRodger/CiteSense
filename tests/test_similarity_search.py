"""
tests/test_similarity_search.py — Unit and integration tests for Phase 5 RAG retrieval.
"""

from pathlib import Path
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from modules.embedding_generator import (
    build_claim_embedding_text,
    generate_claim_embeddings,
)
from modules.similarity_search import (
    compute_similarity_matrix,
    find_similar_cross_paper_claims,
)


def _make_claim(
    claim_id: str,
    paper_name: str,
    page_number: int,
    claim_text: str,
    dataset: str = "Not specified",
    metric: str = "Not specified",
):
    return {
        "claim_id": claim_id,
        "paper_name": paper_name,
        "page_number": page_number,
        "claim_text": claim_text,
        "claim_category": "Result",
        "dataset": dataset,
        "evaluation_metric": metric,
        "experimental_conditions": "Not specified",
        "evidence_quote": claim_text,
        "source_text": claim_text,
    }


def test_build_claim_embedding_text():
    c1 = _make_claim("CLM-001", "a.pdf", 1, "RF gets 95% accuracy.", "UCI", "Accuracy")
    assert build_claim_embedding_text(c1) == "RF gets 95% accuracy. (Dataset: UCI; Metric: Accuracy)"

    c2 = _make_claim("CLM-002", "a.pdf", 2, "RF is robust to noise.")
    assert build_claim_embedding_text(c2) == "RF is robust to noise."


def test_generate_claim_embeddings_handles_invalid_inputs():
    res_empty = generate_claim_embeddings([])
    assert res_empty["success"] is False
    assert "No extracted claims" in res_empty["error"]

    bad_claims = [_make_claim("CLM-001", "a.pdf", 1, "")]
    res_blank = generate_claim_embeddings(bad_claims)
    assert res_blank["success"] is False
    assert "empty claim_text" in res_blank["error"]


def test_find_similar_cross_paper_claims_excludes_same_paper_and_deduplicates():
    claims = [
        _make_claim("CLM-001", "paper_a.pdf", 1, "Claim A1"),
        _make_claim("CLM-002", "paper_a.pdf", 2, "Claim A2 identical topic"),
        _make_claim("CLM-003", "paper_b.pdf", 3, "Claim B1 related"),
        _make_claim("CLM-004", "paper_b.pdf", 4, "Claim B2 unrelated"),
    ]
    # Identical vectors for CLM-001, CLM-002, CLM-003; orthogonal vector for CLM-004
    embeddings = np.array(
        [
            [1.0, 0.0],
            [1.0, 0.0],
            [0.9, 0.4358899],
            [0.0, 1.0],
        ],
        dtype=np.float32,
    )

    res = find_similar_cross_paper_claims(
        claims,
        embeddings,
        similarity_threshold=0.75,
        top_k=3,
    )

    assert res["success"] is True
    pairs = res["pairs"]
    # Only (CLM-001, CLM-003) and (CLM-002, CLM-003) should pass:
    # (CLM-001, CLM-002) is same paper -> excluded!
    # CLM-004 has sim 0.0 with A1/A2 -> excluded by threshold 0.75!
    assert len(pairs) == 2
    for p in pairs:
        assert p["claim_a"]["paper_name"] != p["claim_b"]["paper_name"]
        assert p["similarity_score"] >= 0.75
        assert p["pair_id"].startswith("PAIR-")


def test_find_similar_cross_paper_claims_validation_errors():
    single_paper = [
        _make_claim("CLM-001", "only_one.pdf", 1, "Claim 1"),
        _make_claim("CLM-002", "only_one.pdf", 2, "Claim 2"),
    ]
    emb = np.array([[1.0, 0.0], [0.9, 0.1]], dtype=np.float32)
    res_single = find_similar_cross_paper_claims(single_paper, emb)
    assert res_single["success"] is False
    assert "At least 2 different" in res_single["error"]

    two_papers = [
        _make_claim("CLM-001", "a.pdf", 1, "Claim 1"),
        _make_claim("CLM-002", "b.pdf", 1, "Claim 2"),
    ]
    res_bad_thresh = find_similar_cross_paper_claims(two_papers, emb, similarity_threshold=1.5)
    assert res_bad_thresh["success"] is False

    res_mismatch = find_similar_cross_paper_claims(two_papers, emb[:1])
    assert res_mismatch["success"] is False
    assert "Mismatch" in res_mismatch["error"]

    with pytest.raises(ValueError):
        compute_similarity_matrix(np.array([1.0, 2.0]))


def test_real_all_minilm_embeddings_and_cross_paper_retrieval():
    """Integration test using the real all-MiniLM-L6-v2 SentenceTransformer model."""
    claims = [
        _make_claim(
            "CLM-001",
            "paper_a.pdf",
            2,
            "Random Forest achieves 95% accuracy on UCI tabular datasets.",
            dataset="UCI",
            metric="Accuracy",
        ),
        _make_claim(
            "CLM-002",
            "paper_a.pdf",
            3,
            "Random Forest outperforms Support Vector Machines on UCI classification tasks.",
            dataset="UCI",
            metric="Accuracy",
        ),
        _make_claim(
            "CLM-003",
            "paper_b.pdf",
            4,
            "Support Vector Machines outperform Random Forest on small UCI datasets.",
            dataset="UCI",
            metric="Accuracy",
        ),
        _make_claim(
            "CLM-004",
            "paper_b.pdf",
            7,
            "3D brain MRI segmentation requires high GPU memory bandwidth.",
            dataset="BraTS MRI",
            metric="Dice Score",
        ),
    ]

    emb_res = generate_claim_embeddings(claims)
    assert emb_res["success"] is True, f"Embedding failed: {emb_res['error']}"
    embeddings = emb_res["embeddings"]
    assert embeddings.shape == (4, 384)

    # Verify L2 normalization
    norms = np.linalg.norm(embeddings, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-4)

    search_res = find_similar_cross_paper_claims(
        claims=claims,
        embeddings=embeddings,
        similarity_threshold=0.55,
        top_k=2,
    )
    assert search_res["success"] is True
    assert len(search_res["pairs"]) >= 1

    top_pair = search_res["pairs"][0]
    assert top_pair["claim_a"]["paper_name"] != top_pair["claim_b"]["paper_name"]
    pair_ids = {top_pair["claim_a"]["claim_id"], top_pair["claim_b"]["claim_id"]}
    # Top match must involve CLM-003 from paper_b and either CLM-001 or CLM-002 from paper_a, NOT CLM-004 (MRI)
    assert "CLM-003" in pair_ids
    assert "CLM-004" not in pair_ids


def test_app_contradiction_page_retrieves_cross_paper_pairs():
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path, default_timeout=30)
    at.run()

    at.session_state["extracted_claims"] = [
        _make_claim("CLM-001", "paper_a.pdf", 2, "Random Forest achieves 95% accuracy on UCI datasets."),
        _make_claim("CLM-002", "paper_b.pdf", 4, "SVM outperforms Random Forest on small UCI datasets."),
    ]
    at.sidebar.radio(key="nav_section").set_value("Contradiction Analysis").run()

    retrieve_btn = [b for b in at.button if b.label == "Find Similar Cross-Paper Claims"][0]
    retrieve_btn.click().run()

    assert not at.exception
    assert len(at.session_state["candidate_pairs"]) == 1
    pair = at.session_state["candidate_pairs"][0]
    assert pair["claim_a"]["paper_name"] != pair["claim_b"]["paper_name"]
    assert pair["similarity_score"] >= 0.55
