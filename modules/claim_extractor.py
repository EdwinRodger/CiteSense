"""
modules/claim_extractor.py — Extract structured research claims using Groq API.

Sends extracted text chunks to Groq with JSON mode enabled, validates the
returned JSON schema strictly, handles API errors and rate limits gracefully,
and preserves each chunk's original paper name and 1-indexed page number.
"""

import json
import time
from typing import Callable, Dict, List, Optional, Tuple

import groq
from groq import Groq

import config
from prompts.extraction_prompt import (
    CLAIM_CATEGORIES,
    EXTRACTION_SYSTEM_PROMPT,
    build_extraction_user_prompt,
)


MIN_CHUNK_CHARS_FOR_EXTRACTION = 60


def get_groq_client(api_key: Optional[str] = None) -> Groq:
    """Create a configured Groq client or raise ValueError if key is missing."""
    key = (api_key if api_key is not None else config.GROQ_API_KEY).strip()
    if not key or key == "your_groq_api_key_here":
        raise ValueError(
            "Groq API key is missing or not configured. "
            "Please set GROQ_API_KEY in your `.env` file."
        )
    return Groq(api_key=key)


def build_completion_kwargs(model: str) -> Dict:
    """Return model-safe completion kwargs (token limits and low reasoning effort)."""
    lower = model.lower()
    kwargs: Dict = {
        "temperature": config.GROQ_TEMPERATURE,
        "max_tokens": 900 if "qwen" in lower else config.GROQ_MAX_TOKENS,
        "response_format": {"type": "json_object"},
    }
    if "gpt-oss" in lower:
        kwargs["reasoning_effort"] = "low"
    return kwargs


def is_skippable_chunk(text: str) -> bool:
    """Return True if a chunk is too short to contain meaningful research claims."""
    return len(text.strip()) < MIN_CHUNK_CHARS_FOR_EXTRACTION


def _strip_markdown_fences(raw_text: str) -> str:
    """Remove accidental markdown code fences around JSON responses if present."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def _normalize_category(category: object) -> str:
    """Normalize a category string to one of the allowed CLAIM_CATEGORIES."""
    if not isinstance(category, str) or not category.strip():
        return "Experimental Finding"
    lowered = category.strip().lower()
    for allowed in CLAIM_CATEGORIES:
        if allowed.lower() == lowered:
            return allowed
    return "Experimental Finding"


def _clean_optional_field(value: object, default: str = "Not specified") -> str:
    """Return a clean non-empty string or fallback default."""
    if isinstance(value, str) and value.strip():
        return value.strip()
    return default


def parse_and_validate_claims_json(
    raw_response: str,
    paper_name: str,
    page_number: int,
    source_text: str,
) -> Tuple[List[Dict], Optional[str]]:
    """
    Parse and validate Groq's JSON response into structured claim records.

    Source metadata (`paper_name`, `page_number`, `source_text`) always comes
    from the original PDF chunk rather than the LLM response.
    """
    if not raw_response or not raw_response.strip():
        return [], "Groq returned an empty response."

    cleaned_json = _strip_markdown_fences(raw_response)

    try:
        parsed = json.loads(cleaned_json)
    except json.JSONDecodeError as exc:
        return [], f"Invalid JSON returned by Groq: {exc}"

    if not isinstance(parsed, dict):
        return [], "Invalid JSON structure: expected a JSON object at top level."

    raw_claims = parsed.get("claims")
    if raw_claims is None:
        return [], "Invalid JSON structure: missing 'claims' key."
    if not isinstance(raw_claims, list):
        return [], "Invalid JSON structure: 'claims' must be a list."

    validated_claims: List[Dict] = []
    for item in raw_claims:
        if not isinstance(item, dict):
            continue

        claim_text = item.get("claim_text")
        if not isinstance(claim_text, str) or not claim_text.strip():
            continue

        evidence_quote = _clean_optional_field(
            item.get("evidence_quote"),
            default=source_text[:220].strip(),
        )

        validated_claims.append(
            {
                "claim_id": "",  # Assigned sequentially after deduplication
                "paper_name": paper_name,
                "page_number": int(page_number),
                "claim_text": claim_text.strip(),
                "claim_category": _normalize_category(item.get("claim_category")),
                "dataset": _clean_optional_field(item.get("dataset")),
                "evaluation_metric": _clean_optional_field(item.get("evaluation_metric")),
                "experimental_conditions": _clean_optional_field(
                    item.get("experimental_conditions")
                ),
                "evidence_quote": evidence_quote,
                "source_text": source_text,
            }
        )

    return validated_claims, None


def extract_claims_from_chunk(
    chunk: Dict,
    client: Optional[Groq] = None,
    model: Optional[str] = None,
    max_retries: int = 2,
    retry_delay_seconds: float = 1.5,
) -> Dict:
    """
    Extract and validate claims from a single text chunk via Groq API.

    Returns:
        {
            "success": bool,
            "claims": List[Dict],
            "error": Optional[str],
            "rate_limited": bool,
            "auth_error": bool,
        }
    """
    paper_name = chunk["paper_name"]
    page_number = int(chunk["page_number"])
    chunk_text = chunk.get("text", "")

    if is_skippable_chunk(chunk_text):
        return {
            "success": True,
            "claims": [],
            "error": None,
            "rate_limited": False,
            "auth_error": False,
        }

    try:
        active_client = client or get_groq_client()
    except ValueError as exc:
        return {
            "success": False,
            "claims": [],
            "error": str(exc),
            "rate_limited": False,
            "auth_error": True,
        }

    active_model = model or config.GROQ_MODEL
    user_prompt = build_extraction_user_prompt(paper_name, page_number, chunk_text)

    last_error: Optional[str] = None
    for attempt in range(max_retries + 1):
        try:
            completion = active_client.chat.completions.create(
                model=active_model,
                messages=[
                    {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                **build_completion_kwargs(active_model),
            )

            raw_content = completion.choices[0].message.content or ""
            claims, parse_error = parse_and_validate_claims_json(
                raw_response=raw_content,
                paper_name=paper_name,
                page_number=page_number,
                source_text=chunk_text,
            )

            if parse_error:
                return {
                    "success": False,
                    "claims": [],
                    "error": f"{paper_name} (page {page_number}): {parse_error}",
                    "rate_limited": False,
                    "auth_error": False,
                }

            return {
                "success": True,
                "claims": claims,
                "error": None,
                "rate_limited": False,
                "auth_error": False,
            }

        except groq.AuthenticationError:
            return {
                "success": False,
                "claims": [],
                "error": (
                    "Groq API authentication failed. Please check that GROQ_API_KEY "
                    "in `.env` is valid."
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
                f"Groq API rate limit reached while processing {paper_name} "
                f"(page {page_number}): {exc}{tip}"
            )
            if not is_daily_limit and attempt < max_retries:
                time.sleep(retry_delay_seconds * (attempt + 1))
                continue
            return {
                "success": False,
                "claims": [],
                "error": last_error,
                "rate_limited": True,
                "auth_error": False,
            }
        except groq.NotFoundError:
            return {
                "success": False,
                "claims": [],
                "error": (
                    f"Groq model '{active_model}' is unavailable or deprecated. "
                    "Please update GROQ_MODEL in your `.env` file to a supported model "
                    "(e.g. `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, or `qwen/qwen3.8-27b`)."
                ),
                "rate_limited": False,
                "auth_error": True,
            }
        except groq.BadRequestError as exc:
            last_error = (
                f"Groq request validation error on {paper_name} (page {page_number}): {exc}"
            )
            if "json_validate_failed" in str(exc) and attempt < max_retries:
                continue
            return {
                "success": False,
                "claims": [],
                "error": last_error,
                "rate_limited": False,
                "auth_error": False,
            }
        except (groq.APIConnectionError, groq.APIStatusError) as exc:
            return {
                "success": False,
                "claims": [],
                "error": f"Groq API error on {paper_name} (page {page_number}): {exc}",
                "rate_limited": False,
                "auth_error": False,
            }
        except Exception as exc:
            return {
                "success": False,
                "claims": [],
                "error": f"Unexpected claim extraction error on {paper_name}: {exc}",
                "rate_limited": False,
                "auth_error": False,
            }

    return {
        "success": False,
        "claims": [],
        "error": last_error or "Claim extraction failed.",
        "rate_limited": False,
        "auth_error": False,
    }


def _select_chunks_for_extraction(
    chunks: List[Dict],
    max_chunks_per_paper: Optional[int],
) -> List[Dict]:
    """Optionally cap the number of chunks processed per paper."""
    if max_chunks_per_paper is None or max_chunks_per_paper <= 0:
        return list(chunks)

    per_paper_counts: Dict[str, int] = {}
    selected: List[Dict] = []
    for chunk in chunks:
        name = chunk["paper_name"]
        count = per_paper_counts.get(name, 0)
        if count < max_chunks_per_paper:
            selected.append(chunk)
            per_paper_counts[name] = count + 1
    return selected


def extract_claims_from_chunks(
    chunks: List[Dict],
    client: Optional[Groq] = None,
    model: Optional[str] = None,
    max_chunks_per_paper: Optional[int] = None,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    detailed_progress_callback: Optional[
        Callable[[int, int, str, int, int], None]
    ] = None,
) -> Dict:
    """
    Extract claims across a list of text chunks, assigning sequential Claim IDs.

    Deduplicates identical claim text within the same paper and page, and halts
    early if an authentication error or persistent rate limit occurs so partial
    progress and clear feedback are preserved.
    """
    if not chunks:
        return {
            "success": False,
            "claims": [],
            "processed_chunks": 0,
            "total_chunks": 0,
            "errors": ["No text chunks available for claim extraction."],
            "warnings": [],
        }

    try:
        active_client = client or get_groq_client()
    except ValueError as exc:
        return {
            "success": False,
            "claims": [],
            "processed_chunks": 0,
            "total_chunks": len(chunks),
            "errors": [str(exc)],
            "warnings": [],
        }

    selected_chunks = _select_chunks_for_extraction(chunks, max_chunks_per_paper)
    total = len(selected_chunks)

    # Precompute total selected chunks per paper for accurate per-paper progress
    per_paper_totals: Dict[str, int] = {}
    for ch in selected_chunks:
        name = ch["paper_name"]
        per_paper_totals[name] = per_paper_totals.get(name, 0) + 1
    per_paper_seen: Dict[str, int] = {}

    all_claims: List[Dict] = []
    seen_keys = set()
    errors: List[str] = []
    warnings: List[str] = []
    processed = 0

    if max_chunks_per_paper and len(selected_chunks) < len(chunks):
        warnings.append(
            f"Analyzed {len(selected_chunks)} of {len(chunks)} total chunks "
            f"(capped at {max_chunks_per_paper} chunk(s) per paper)."
        )

    for idx, chunk in enumerate(selected_chunks, start=1):
        paper_name = chunk["paper_name"]
        per_paper_seen[paper_name] = per_paper_seen.get(paper_name, 0) + 1
        paper_idx = per_paper_seen[paper_name]
        paper_total = per_paper_totals[paper_name]

        if progress_callback:
            progress_callback(idx, total, paper_name)
        if detailed_progress_callback:
            detailed_progress_callback(idx, total, paper_name, paper_idx, paper_total)

        res = extract_claims_from_chunk(
            chunk=chunk,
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

        for claim in res["claims"]:
            dedup_key = (
                claim["paper_name"],
                claim["page_number"],
                claim["claim_text"].lower(),
            )
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)
            claim["claim_id"] = f"CLM-{len(all_claims) + 1:03d}"
            all_claims.append(claim)

    return {
        "success": len(all_claims) > 0 or not errors,
        "claims": all_claims,
        "processed_chunks": processed,
        "total_chunks": total,
        "errors": errors,
        "warnings": warnings,
    }
