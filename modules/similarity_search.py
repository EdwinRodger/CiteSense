"""
modules/similarity_search.py — Simple cosine-similarity retrieval across papers.

Uses NumPy arrays and scikit-learn's `cosine_similarity` to retrieve the top-k
semantically related claims from DIFFERENT research papers above a configurable
similarity threshold.
"""

from typing import Dict, List, Optional, Set, Tuple

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

import config


def compute_similarity_matrix(embeddings: np.ndarray) -> np.ndarray:
    """
    Compute the pairwise cosine similarity matrix for a 2D embedding array.

    Raises ValueError if embeddings are empty or not 2-dimensional.
    """
    if embeddings is None or embeddings.size == 0:
        raise ValueError("Embeddings array is empty.")
    if embeddings.ndim != 2:
        raise ValueError(f"Expected 2D embeddings array, got shape {embeddings.shape}.")

    return cosine_similarity(embeddings)


def find_similar_cross_paper_claims(
    claims: List[Dict],
    embeddings: np.ndarray,
    similarity_threshold: Optional[float] = None,
    top_k: Optional[int] = None,
    exclude_categories: Optional[List[str]] = None,
) -> Dict:
    """
    Retrieve top-k semantically similar claim pairs from DIFFERENT papers.

    Rules enforced:
    1. Same-paper claim pairs are strictly excluded.
    2. Only pairs with cosine similarity >= `similarity_threshold` are kept.
    3. Undirected pairs (A, B) and (B, A) are deduplicated so each pair is
       compared only once.
    4. Claims belonging to `exclude_categories` (e.g. ['Objective']) are skipped.

    Returns:
        {
            "success": bool,
            "pairs": List[Dict],
            "total_claims": int,
            "threshold": float,
            "top_k": int,
            "warnings": List[str],
            "error": Optional[str],
        }
    """
    threshold = (
        config.SIMILARITY_THRESHOLD
        if similarity_threshold is None
        else float(similarity_threshold)
    )
    k = config.TOP_K_SIMILAR_CLAIMS if top_k is None else int(top_k)
    excluded = {cat.strip().lower() for cat in (exclude_categories or []) if cat}

    if not 0.0 <= threshold <= 1.0:
        return {
            "success": False,
            "pairs": [],
            "total_claims": len(claims),
            "threshold": threshold,
            "top_k": k,
            "warnings": [],
            "error": "similarity_threshold must be between 0.0 and 1.0.",
        }

    if k <= 0:
        return {
            "success": False,
            "pairs": [],
            "total_claims": len(claims),
            "threshold": threshold,
            "top_k": k,
            "warnings": [],
            "error": "top_k must be greater than 0.",
        }

    if not claims:
        return {
            "success": False,
            "pairs": [],
            "total_claims": 0,
            "threshold": threshold,
            "top_k": k,
            "warnings": [],
            "error": "No claims provided for similarity search.",
        }

    distinct_papers = {c.get("paper_name", "") for c in claims if c.get("paper_name")}
    if len(distinct_papers) < 2:
        return {
            "success": False,
            "pairs": [],
            "total_claims": len(claims),
            "threshold": threshold,
            "top_k": k,
            "warnings": [],
            "error": "At least 2 different research papers are required for cross-paper comparison.",
        }

    try:
        sim_matrix = compute_similarity_matrix(embeddings)
    except Exception as exc:
        return {
            "success": False,
            "pairs": [],
            "total_claims": len(claims),
            "threshold": threshold,
            "top_k": k,
            "warnings": [],
            "error": f"Similarity calculation failed: {exc}",
        }

    if sim_matrix.shape[0] != len(claims):
        return {
            "success": False,
            "pairs": [],
            "total_claims": len(claims),
            "threshold": threshold,
            "top_k": k,
            "warnings": [],
            "error": (
                f"Mismatch between claims count ({len(claims)}) and "
                f"embeddings count ({sim_matrix.shape[0]})."
            ),
        }

    seen_pairs: Set[Tuple[int, int]] = set()
    candidate_pairs: List[Dict] = []

    for i, claim_i in enumerate(claims):
        if claim_i.get("claim_category", "").strip().lower() in excluded:
            continue
        paper_i = claim_i["paper_name"]
        scored_matches: List[Tuple[int, float]] = []

        for j, claim_j in enumerate(claims):
            if i == j:
                continue
            if claim_j.get("claim_category", "").strip().lower() in excluded:
                continue
            # Strictly exclude claims from the same paper
            if claim_j["paper_name"] == paper_i:
                continue

            score = float(sim_matrix[i, j])
            if score >= threshold:
                scored_matches.append((j, score))

        # Keep top-k highest scoring matches for claim i
        scored_matches.sort(key=lambda item: item[1], reverse=True)
        for j, score in scored_matches[:k]:
            pair_key = (min(i, j), max(i, j))
            if pair_key in seen_pairs:
                continue
            seen_pairs.add(pair_key)

            idx_a, idx_b = pair_key
            candidate_pairs.append(
                {
                    "pair_id": "",
                    "claim_a": claims[idx_a],
                    "claim_b": claims[idx_b],
                    "similarity_score": round(score, 4),
                }
            )

    # Sort strongest matches first and assign sequential PAIR-001 IDs
    candidate_pairs.sort(key=lambda p: p["similarity_score"], reverse=True)
    for idx, pair in enumerate(candidate_pairs, start=1):
        pair["pair_id"] = f"PAIR-{idx:03d}"

    warnings: List[str] = []
    if not candidate_pairs:
        warnings.append(
            f"No cross-paper claim pairs met the similarity threshold of {threshold:.2f}. "
            "Try lowering the similarity threshold to find broader matches."
        )

    return {
        "success": True,
        "pairs": candidate_pairs,
        "total_claims": len(claims),
        "threshold": threshold,
        "top_k": k,
        "warnings": warnings,
        "error": None,
    }
