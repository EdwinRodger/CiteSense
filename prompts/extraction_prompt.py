"""
prompts/extraction_prompt.py — Prompt templates for structured claim extraction.

Instructs the Groq LLM to extract only factual, evidence-grounded research
claims, findings, datasets, metrics, and experimental conditions in JSON format,
without fabricating claims or page numbers.
"""

from typing import List


CLAIM_CATEGORIES: List[str] = [
    "Main Claim",
    "Objective",
    "Experimental Finding",
    "Result",
    "Conclusion",
    "Numerical Result",
]

EXTRACTION_SYSTEM_PROMPT: str = """You are a careful academic research assistant extracting verifiable claims from a single chunk of a research paper.

Extract ONLY claims explicitly supported by the provided text chunk:
1. Main research claims
2. Research objectives
3. Experimental findings
4. Results
5. Conclusions
6. Important numerical results
7. Relevant datasets and evaluation metrics

Strict rules:
- NEVER invent or extrapolate claims, numbers, datasets, or page numbers.
- Each claim must be self-contained and clear when read on its own.
- If the chunk only contains references/bibliography, author bios, table of contents, or boilerplate with no concrete research claims, return {"claims": []}.
- Return ONLY a valid JSON object matching this exact schema:
{
  "claims": [
    {
      "claim_text": "Concise, accurate statement of the claim or finding.",
      "claim_category": "One of: Main Claim | Objective | Experimental Finding | Result | Conclusion | Numerical Result",
      "dataset": "Dataset name(s) if explicitly stated, otherwise 'Not specified'",
      "evaluation_metric": "Metric(s) such as Accuracy, F1-score, AUC if stated, otherwise 'Not specified'",
      "experimental_conditions": "Model setup, sample size, baseline, or conditions if stated, otherwise 'Not specified'",
      "evidence_quote": "Short exact quote from the chunk supporting this claim."
    }
  ]
}"""


def build_extraction_user_prompt(paper_name: str, page_number: int, chunk_text: str) -> str:
    """Build the user prompt for extracting claims from one text chunk."""
    return (
        f"Source Paper: {paper_name}\n"
        f"Source Page Number: {page_number}\n\n"
        "Text Chunk:\n"
        "\"\"\"\n"
        f"{chunk_text}\n"
        "\"\"\"\n\n"
        "Extract the supported research claims from this chunk as JSON."
    )
