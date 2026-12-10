"""
modules/contradiction_detector.py — Cross-paper claim comparison using Groq API.

Compares retrieved pairs of semantically similar claims from different papers,
classifies their relationship (SUPPORT, CONTRADICTION, POTENTIAL_CONFLICT, or
NEUTRAL), accounts for differing experimental conditions, and strictly preserves
original paper names, page numbers, and source text.
"""

import json
import time
from typing import Callable, Dict, List, Optional, Tuple

import groq
from groq import Groq

import config
from modules.claim_extractor import (
    _strip_markdown_fences,
    build_completion_kwargs,
    get_groq_client,
)
from prompts.comparison_prompt import (
    COMPARISON_SYSTEM_PROMPT,
    VALID_CLASSIFICATIONS,
    build_comparison_user_prompt,
)


def _normalize_classification(value: object) -> str:
    """Normalize classification string to one of the 4 allowed labels."""
    if not isinstance(value, str):
        return "NEUTRAL"
    cleaned = value.strip().upper().replace(" ", "_")
    if cleaned in VALID_CLASSIFICATIONS:
        return cleaned
    return "NEUTRAL"


def _normalize_confidence(value: object) -> float:
    """Clamp confidence score safely to [0.0, 1.0], defaulting to 0.5."""
    try:
        score = float(value)
    except (TypeError, ValueError):
        return 0.5
    return round(max(0.0, min(1.0, score)), 2)


def parse_and_validate_comparison_json(
    raw_response: str,
    pair: Dict,
) -> Tuple[Optional[Dict], Optional[str]]:
    """
    Parse and validate Groq's comparison JSON response for one candidate pair.

    All source traceability fields (`paper_a`, `paper_b`, `page_a`, `page_b`,
    `claim_a`, `claim_b`) are taken directly from `pair` rather than the LLM.
    """
    if not raw_response or not raw_response.strip():
        return None, "Groq returned an empty comparison response."

    cleaned_json = _strip_markdown_fences(raw_response)

    try:
        parsed = json.loads(cleaned_json)
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON returned by Groq during comparison: {exc}"

    if not isinstance(parsed, dict):
        return None, "Invalid JSON structure: expected a JSON object."

    explanation = parsed.get("explanation")
    if not isinstance(explanation, str) or not explanation.strip():
        return None, "Invalid comparison JSON: missing non-empty 'explanation'."

    conditions = parsed.get("relevant_experimental_conditions")
    if not isinstance(conditions, str) or not conditions.strip():
        conditions = "Not specified"

    claim_a = pair["claim_a"]
    claim_b = pair["claim_b"]

    comparison_record = {
        "comparison_id": "",
        "pair_id": pair.get("pair_id", ""),
        "claim_a": claim_a,
        "claim_b": claim_b,
        "claim_a_id": claim_a.get("claim_id", ""),
        "claim_b_id": claim_b.get("claim_id", ""),
        "paper_a": claim_a["paper_name"],
        "paper_b": claim_b["paper_name"],
        "page_a": int(claim_a["page_number"]),
        "page_b": int(claim_b["page_number"]),
        "similarity_score": float(pair.get("similarity_score", 0.0)),
        "classification": _normalize_classification(parsed.get("classification")),
        "explanation": explanation.strip(),
        "relevant_experimental_conditions": conditions.strip(),
        "confidence_score": _normalize_confidence(parsed.get("confidence_score")),
    }

    return comparison_record, None


def compare_claim_pair(
    pair: Dict,
    client: Optional[Groq] = None,
    model: Optional[str] = None,
    max_retries: int = 2,
    retry_delay_seconds: float = 1.5,
) -> Dict:
    """
    Compare a single retrieved cross-paper claim pair using Groq API.

    Returns:
        {
            "success": bool,
            "comparison": Optional[Dict],
            "error": Optional[str],
            "rate_limited": bool,
            "auth_error": bool,
        }
    """
    claim_a = pair.get("claim_a", {})
    claim_b = pair.get("claim_b", {})

    if not claim_a or not claim_b:
        return {
            "success": False,
            "comparison": None,
            "error": "Candidate pair is missing claim_a or claim_b.",
            "rate_limited": False,
            "auth_error": False,
        }

    if claim_a.get("paper_name") == claim_b.get("paper_name"):
        return {
            "success": False,
            "comparison": None,
            "error": (
                f"Cannot compare claims from the same paper "
                f"('{claim_a.get('paper_name')}')."
            ),
            "rate_limited": False,
            "auth_error": False,
        }

    try:
        active_client = client or get_groq_client()
    except ValueError as exc:
        return {
            "success": False,
            "comparison": None,
            "error": str(exc),
            "rate_limited": False,
            "auth_error": True,
        }

    active_model = model or config.GROQ_MODEL
    similarity_score = float(pair.get("similarity_score", 0.0))
    user_prompt = build_comparison_user_prompt(claim_a, claim_b, similarity_score)

    last_error: Optional[str] = None
    for attempt in range(max_retries + 1):
        try:
            completion = active_client.chat.completions.create(
                model=active_model,
                messages=[
                    {"role": "system", "content": COMPARISON_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                **build_completion_kwargs(active_model),
            )

            raw_content = completion.choices[0].message.content or ""
            record, parse_error = parse_and_validate_comparison_json(raw_content, pair)

            if parse_error:
                return {
                    "success": False,
                    "comparison": None,
                    "error": f"{pair.get('pair_id', 'Pair')}: {parse_error}",
                    "rate_limited": False,
                    "auth_error": False,
                }

            return {
                "success": True,
                "comparison": record,
                "error": None,
                "rate_limited": False,
                "auth_error": False,
            }

        except groq.AuthenticationError:
            return {
                "success": False,
                "comparison": None,
                "error": (
                    "Groq API authentication failed. Please verify GROQ_API_KEY "
                    "in `.env`."
                ),
                "rate_limited": False,
                "auth_error": True,
            }
        except groq.NotFoundError:
            return {
                "success": False,
                "comparison": None,
                "error": (
                    f"Groq model '{active_model}' is unavailable or deprecated. "
                    "Update GROQ_MODEL in `.env` or pick another model in the sidebar."
                ),
                "rate_limited": False,
                "auth_error": True,
            }
        except groq.RateLimitError as exc:
            err_text = str(exc)
            is_daily_limit = "tokens per day" in err_text.lower() or "tpd" in err_text.lower()
            tip = (
                " Tip: Switch to another Groq model in the sidebar (e.g. `openai/gpt-oss-20b`)."
                if is_daily_limit
                else ""
            )
            last_error = (
                f"Groq API rate limit reached while comparing "
                f"{pair.get('pair_id', 'pair')}: {exc}{tip}"
            )
            if not is_daily_limit and attempt < max_retries:
                time.sleep(retry_delay_seconds * (attempt + 1))
                continue
            return {
                "success": False,
                "comparison": None,
                "error": last_error,
                "rate_limited": True,
                "auth_error": False,
            }
        except groq.BadRequestError as exc:
            last_error = (
                f"Groq request validation error comparing {pair.get('pair_id', 'pair')}: {exc}"
            )
            if "json_validate_failed" in str(exc) and attempt < max_retries:
                continue
            return {
                "success": False,
                "comparison": None,
                "error": last_error,
                "rate_limited": False,
                "auth_error": False,
            }
        except (groq.APIConnectionError, groq.APIStatusError) as exc:
            return {
                "success": False,
                "comparison": None,
                "error": f"Groq API error comparing {pair.get('pair_id', 'pair')}: {exc}",
                "rate_limited": False,
                "auth_error": False,
            }
        except Exception as exc:
            return {
                "success": False,
                "comparison": None,
                "error": f"Unexpected comparison error: {exc}",
                "rate_limited": False,
                "auth_error": False,
            }

    return {
        "success": False,
        "comparison": None,
        "error": last_error or "Claim comparison failed.",
        "rate_limited": False,
        "auth_error": False,
    }


def detect_contradictions(
    candidate_pairs: List[Dict],
    client: Optional[Groq] = None,
    model: Optional[str] = None,
    max_pairs: Optional[int] = None,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
) -> Dict:
    """
    Compare a list of retrieved cross-paper claim pairs and assign CMP-001 IDs.

    Preserves partial results and stops gracefully on authentication or
    persistent rate-limit errors.
    """
    if not candidate_pairs:
        return {
            "success": False,
            "comparisons": [],
            "processed_pairs": 0,
            "total_pairs": 0,
            "errors": ["No cross-paper candidate pairs available to compare."],
            "warnings": [],
        }

    try:
        active_client = client or get_groq_client()
    except ValueError as exc:
        return {
            "success": False,
            "comparisons": [],
            "processed_pairs": 0,
            "total_pairs": len(candidate_pairs),
            "errors": [str(exc)],
            "warnings": [],
        }

    selected_pairs = (
        list(candidate_pairs[:max_pairs])
        if max_pairs is not None and max_pairs > 0
        else list(candidate_pairs)
    )
    total = len(selected_pairs)

    warnings: List[str] = []
    if max_pairs and len(selected_pairs) < len(candidate_pairs):
        warnings.append(
            f"Analyzed top {len(selected_pairs)} of {len(candidate_pairs)} "
            "retrieved candidate pair(s)."
        )

    comparisons: List[Dict] = []
    errors: List[str] = []
    processed = 0

    for idx, pair in enumerate(selected_pairs, start=1):
        pair_label = pair.get("pair_id") or f"Pair {idx}"
        if progress_callback:
            progress_callback(idx, total, pair_label)

        res = compare_claim_pair(
            pair=pair,
            client=active_client,
            model=model,
        )
        processed += 1

        if not res["success"]:
            if res["error"]:
                errors.append(res["error"])
            if res["auth_error"] or res["rate_limited"]:
                break
            continue

        record = res["comparison"]
        if record:
            record["comparison_id"] = f"CMP-{len(comparisons) + 1:03d}"
            comparisons.append(record)

    return {
        "success": len(comparisons) > 0 or not errors,
        "comparisons": comparisons,
        "processed_pairs": processed,
        "total_pairs": total,
        "errors": errors,
        "warnings": warnings,
    }
