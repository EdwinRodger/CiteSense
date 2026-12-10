"""
prompts/comparison_prompt.py — Prompt templates for cross-paper claim comparison.

Guides the Groq LLM to classify two semantically related claims from different
research papers into SUPPORT, CONTRADICTION, NEUTRAL, or POTENTIAL_CONFLICT
while carefully accounting for experimental differences.
"""

from typing import Dict, List


VALID_CLASSIFICATIONS: List[str] = [
    "SUPPORT",
    "CONTRADICTION",
    "NEUTRAL",
    "POTENTIAL_CONFLICT",
]

COMPARISON_SYSTEM_PROMPT: str = """You are a rigorous academic peer-reviewer comparing two research claims extracted from DIFFERENT papers.

Classify the relationship between Claim A and Claim B into EXACTLY ONE of these 4 labels:
1. SUPPORT: Both claims agree with or provide consistent evidence toward a similar conclusion under compatible settings.
2. CONTRADICTION: The claims make genuinely opposing statements about the same issue under sufficiently comparable conditions (same/compatible dataset, metric, and setup).
3. POTENTIAL_CONFLICT: The claims appear to disagree or report different outcomes, BUT important differences in datasets, sample sizes, evaluation metrics, hyperparameter tuning, algorithm versions, scope, or missing experimental context prevent confirming a direct contradiction.
4. NEUTRAL: The claims address different aspects/topics or there is insufficient evidence to establish agreement or disagreement.

CRITICAL RULES BEFORE DECLARING "CONTRADICTION":
- Check for differing datasets, sample sizes, evaluation metrics, experimental conditions, methodologies, algorithm versions, or research scope.
- Example: If Paper A says "Algorithm X achieves 95% accuracy on Dataset A" and Paper B says "Algorithm X achieves 82% accuracy on Dataset B", do NOT classify as CONTRADICTION because different datasets explain the gap -> classify as POTENTIAL_CONFLICT or NEUTRAL.
- When evidence is insufficient or context is missing, prefer NEUTRAL or POTENTIAL_CONFLICT rather than overclaiming a contradiction.
- Base your explanation strictly on the provided claim texts and metadata. Never invent results or page numbers.

Return ONLY a valid JSON object matching this exact schema:
{
  "classification": "SUPPORT | CONTRADICTION | POTENTIAL_CONFLICT | NEUTRAL",
  "explanation": "Clear, evidence-grounded explanation comparing both claims and any experimental differences.",
  "relevant_experimental_conditions": "Summary of datasets, metrics, sample sizes, or setups compared across Claim A and Claim B.",
  "confidence_score": 0.0
}

Note: `confidence_score` must be a float between 0.0 and 1.0 representing heuristic assessment strength (not a calibrated probability)."""


def build_comparison_user_prompt(claim_a: Dict, claim_b: Dict, similarity_score: float) -> str:
    """Format Claim A, Claim B, and their metadata for Groq comparison."""
    return (
        f"Semantic Cosine Similarity: {similarity_score:.4f}\n\n"
        "--- CLAIM A ---\n"
        f"Paper: {claim_a['paper_name']} (Page {claim_a['page_number']})\n"
        f"Category: {claim_a.get('claim_category', 'Not specified')}\n"
        f"Claim: {claim_a['claim_text']}\n"
        f"Dataset: {claim_a.get('dataset', 'Not specified')}\n"
        f"Evaluation Metric: {claim_a.get('evaluation_metric', 'Not specified')}\n"
        f"Experimental Conditions: {claim_a.get('experimental_conditions', 'Not specified')}\n\n"
        "--- CLAIM B ---\n"
        f"Paper: {claim_b['paper_name']} (Page {claim_b['page_number']})\n"
        f"Category: {claim_b.get('claim_category', 'Not specified')}\n"
        f"Claim: {claim_b['claim_text']}\n"
        f"Dataset: {claim_b.get('dataset', 'Not specified')}\n"
        f"Evaluation Metric: {claim_b.get('evaluation_metric', 'Not specified')}\n"
        f"Experimental Conditions: {claim_b.get('experimental_conditions', 'Not specified')}\n\n"
        "Compare Claim A and Claim B and return your assessment as valid JSON."
    )
