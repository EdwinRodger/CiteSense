"""
modules/embedding_generator.py — Local text embeddings using Sentence Transformers.

Uses the pretrained `all-MiniLM-L6-v2` model to encode extracted research claims
into normalized NumPy vectors for simple, fast cosine similarity search.
"""

from typing import Any, Dict, List, Optional

import numpy as np

import config


_MODEL_CACHE: Dict[str, Any] = {}


def load_embedding_model(model_name: Optional[str] = None) -> Any:
    """Load and cache the SentenceTransformer embedding model."""
    target_model = (model_name or config.EMBEDDING_MODEL).strip()
    if target_model not in _MODEL_CACHE:
        from sentence_transformers import SentenceTransformer

        _MODEL_CACHE[target_model] = SentenceTransformer(target_model)
    return _MODEL_CACHE[target_model]


def build_claim_embedding_text(claim: Dict) -> str:
    """
    Build a concise text representation of a claim for semantic embedding.

    Includes dataset and evaluation metric when available so claims studying
    the same datasets or metrics cluster more accurately.
    """
    claim_text = str(claim.get("claim_text", "")).strip()
    if not claim_text:
        return ""

    extras: List[str] = []
    dataset = str(claim.get("dataset", "")).strip()
    metric = str(claim.get("evaluation_metric", "")).strip()

    if dataset and dataset.lower() != "not specified":
        extras.append(f"Dataset: {dataset}")
    if metric and metric.lower() != "not specified":
        extras.append(f"Metric: {metric}")

    if extras:
        return f"{claim_text} ({'; '.join(extras)})"
    return claim_text


def generate_claim_embeddings(
    claims: List[Dict],
    model: Optional[Any] = None,
    model_name: Optional[str] = None,
) -> Dict:
    """
    Generate L2-normalized NumPy embeddings for a list of extracted claims.

    Returns:
        {
            "success": bool,
            "embeddings": np.ndarray of shape (N, D),
            "texts": List[str],
            "model_name": str,
            "error": Optional[str],
        }
    """
    resolved_model_name = (model_name or config.EMBEDDING_MODEL).strip()

    if not claims:
        return {
            "success": False,
            "embeddings": np.empty((0, 0), dtype=np.float32),
            "texts": [],
            "model_name": resolved_model_name,
            "error": "No extracted claims available to embed.",
        }

    texts = [build_claim_embedding_text(claim) for claim in claims]
    if any(not text for text in texts):
        return {
            "success": False,
            "embeddings": np.empty((0, 0), dtype=np.float32),
            "texts": texts,
            "model_name": resolved_model_name,
            "error": "One or more claims have empty claim_text and cannot be embedded.",
        }

    try:
        active_model = model if model is not None else load_embedding_model(resolved_model_name)
        raw_embeddings = active_model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        embeddings = np.asarray(raw_embeddings, dtype=np.float32)

        if embeddings.ndim != 2 or embeddings.shape[0] != len(claims):
            return {
                "success": False,
                "embeddings": np.empty((0, 0), dtype=np.float32),
                "texts": texts,
                "model_name": resolved_model_name,
                "error": f"Unexpected embedding shape {embeddings.shape} for {len(claims)} claim(s).",
            }

        return {
            "success": True,
            "embeddings": embeddings,
            "texts": texts,
            "model_name": resolved_model_name,
            "error": None,
        }
    except Exception as exc:
        return {
            "success": False,
            "embeddings": np.empty((0, 0), dtype=np.float32),
            "texts": texts,
            "model_name": resolved_model_name,
            "error": f"Failed to generate embeddings: {exc}",
        }
