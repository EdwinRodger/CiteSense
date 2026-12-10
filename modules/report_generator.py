"""
modules/report_generator.py — Generate downloadable PDF comparison reports.

Uses ReportLab Platypus (`SimpleDocTemplate`, `Paragraph`, `Table`) to produce
a clean, evidence-traceable PDF report covering uploaded papers, extracted
claims, classified relationships (SUPPORT, CONTRADICTION, POTENTIAL_CONFLICT,
NEUTRAL), explanations, experimental-condition comparisons, source paper names,
original page numbers, and an overall research summary.
"""

from datetime import datetime, timezone
import io
from pathlib import Path
from typing import Dict, List, Optional, Union
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import config
from modules.claim_extractor import get_groq_client


PROJECT_TITLE = (
    "AI-Powered Research Paper Analysis and Contradiction Detection "
    "Using RAG and NLP (CiteSense)"
)


_UNICODE_REPLACEMENTS = {
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2212": "-",
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2026": "...",
    "\u2265": ">=",
    "\u2264": "<=",
    "\u2260": "!=",
    "\u00d7": "x",
    "\u00a0": " ",
    "\u03b1": "alpha",
    "\u03b2": "beta",
    "\u03b3": "gamma",
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
}


def _safe_text(value: object, default: str = "Not specified") -> str:
    """Normalize unsupported Unicode glyphs and escape XML characters for ReportLab."""
    if value is None:
        raw = default
    else:
        raw = str(value).strip() or default

    for src, target in _UNICODE_REPLACEMENTS.items():
        raw = raw.replace(src, target)

    # ReportLab built-in Type1 fonts use WinAnsi/Latin-1 encoding
    raw = raw.encode("latin-1", errors="replace").decode("latin-1")
    return escape(raw).replace("\n", "<br/>")


def build_default_summary(
    papers: List[Dict],
    claims: List[Dict],
    comparisons: List[Dict],
) -> str:
    """Build a deterministic, factual summary of the analysis results."""
    c_sup = sum(1 for c in comparisons if c.get("classification") == "SUPPORT")
    c_con = sum(1 for c in comparisons if c.get("classification") == "CONTRADICTION")
    c_pot = sum(1 for c in comparisons if c.get("classification") == "POTENTIAL_CONFLICT")
    c_neu = sum(1 for c in comparisons if c.get("classification") == "NEUTRAL")

    paper_names = ", ".join(p.get("filename", "Unknown") for p in papers) or "None"
    return (
        f"This analysis examined {len(papers)} research paper(s) ({paper_names}) "
        f"and extracted {len(claims)} structured claim(s) with preserved PDF page numbers. "
        f"Cross-paper semantic retrieval and comparison evaluated {len(comparisons)} "
        f"claim pair(s), identifying {c_con} direct contradiction(s), "
        f"{c_pot} potential conflict(s) (where experimental conditions or datasets differ), "
        f"{c_sup} supporting relationship(s), and {c_neu} neutral relationship(s)."
    )


def generate_ai_research_summary(
    papers: List[Dict],
    claims: List[Dict],
    comparisons: List[Dict],
    model: Optional[str] = None,
) -> Dict:
    """
    Optionally synthesize a concise overall research summary via Groq API.

    Falls back cleanly to `build_default_summary` on any error or missing key.
    """
    fallback = build_default_summary(papers, claims, comparisons)
    if not comparisons:
        return {"success": True, "summary": fallback, "used_ai": False, "error": None}

    try:
        client = get_groq_client()
    except ValueError as exc:
        return {"success": False, "summary": fallback, "used_ai": False, "error": str(exc)}

    active_model = model or config.GROQ_MODEL
    highlights = []
    for comp in comparisons[:12]:
        highlights.append(
            f"- [{comp['classification']}] {comp['paper_a']} (p.{comp['page_a']}) vs "
            f"{comp['paper_b']} (p.{comp['page_b']}): {comp['explanation']}"
        )

    prompt = (
        f"Papers analyzed: {', '.join(p['filename'] for p in papers)}\n"
        f"Total claims: {len(claims)} | Total comparisons: {len(comparisons)}\n\n"
        "Key comparison findings:\n"
        + "\n".join(highlights)
        + "\n\nWrite a concise 4-5 sentence academic summary highlighting main agreements, "
        "contradictions or potential conflicts, and how experimental conditions explain differences. "
        "Do not invent any findings not listed above."
    )

    try:
        completion = client.chat.completions.create(
            model=active_model,
            messages=[
                {
                    "role": "system",
                    "content": "You write clear, objective academic literature comparison summaries.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=config.GROQ_TEMPERATURE,
            max_tokens=512,
        )
        text = (completion.choices[0].message.content or "").strip()
        if not text:
            return {"success": False, "summary": fallback, "used_ai": False, "error": "Empty summary response."}
        return {"success": True, "summary": text, "used_ai": True, "error": None}
    except Exception as exc:
        return {"success": False, "summary": fallback, "used_ai": False, "error": str(exc)}


def _build_styles():
    """Create clean ReportLab paragraph styles for the report."""
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=base["Title"],
            fontSize=16,
            leading=20,
            textColor=colors.HexColor("#1B365D"),
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "SectionHeading",
            parent=base["Heading2"],
            fontSize=12.5,
            leading=16,
            textColor=colors.HexColor("#1B365D"),
            spaceBefore=12,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "ReportBody",
            parent=base["Normal"],
            fontSize=9.5,
            leading=13,
        ),
        "small": ParagraphStyle(
            "ReportSmall",
            parent=base["Normal"],
            fontSize=8.5,
            leading=11.5,
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            parent=base["Normal"],
            fontSize=8.5,
            leading=11,
            textColor=colors.white,
        ),
    }


def _styled_table(data: List[List], col_widths: List[float], header_bg=colors.HexColor("#1B365D")) -> Table:
    """Create a neatly formatted ReportLab Table with repeating headers."""
    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), header_bg),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#888888")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def _append_relationship_section(
    story: List,
    styles: Dict,
    title: str,
    accent_color,
    items: List[Dict],
) -> None:
    """Append one relationship category section (Contradiction, Support, etc.) to the PDF."""
    story.append(Paragraph(f"<font color='{accent_color}'><b>{_safe_text(title)} ({len(items)})</b></font>", styles["h2"]))

    if not items:
        story.append(Paragraph("None detected in the analyzed cross-paper claim pairs.", styles["body"]))
        story.append(Spacer(1, 6))
        return

    for comp in items:
        claim_a = comp.get("claim_a", {})
        claim_b = comp.get("claim_b", {})
        header_line = (
            f"<b>{_safe_text(comp.get('comparison_id', 'CMP'))}</b> "
            f"({_safe_text(comp.get('pair_id', ''))}) | "
            f"Classification: <b>{_safe_text(comp.get('classification', ''))}</b> | "
            f"Similarity: {float(comp.get('similarity_score', 0.0)):.4f} | "
            f"Confidence Indicator: {float(comp.get('confidence_score', 0.5)):.2f}"
        )

        rows = [
            [
                Paragraph("<b>Item</b>", styles["table_header"]),
                Paragraph("<b>Source &amp; Traceable Details</b>", styles["table_header"]),
            ],
            [
                Paragraph("<b>Comparison</b>", styles["small"]),
                Paragraph(header_line, styles["small"]),
            ],
            [
                Paragraph(
                    f"<b>Claim A</b><br/>{_safe_text(comp.get('paper_a'))}<br/>"
                    f"Page {_safe_text(comp.get('page_a'))}",
                    styles["small"],
                ),
                Paragraph(
                    f"{_safe_text(claim_a.get('claim_text'))}<br/>"
                    f"<i>Dataset:</i> {_safe_text(claim_a.get('dataset'))} | "
                    f"<i>Metric:</i> {_safe_text(claim_a.get('evaluation_metric'))}<br/>"
                    f"<i>Evidence quote:</i> {_safe_text(claim_a.get('evidence_quote', ''))}",
                    styles["small"],
                ),
            ],
            [
                Paragraph(
                    f"<b>Claim B</b><br/>{_safe_text(comp.get('paper_b'))}<br/>"
                    f"Page {_safe_text(comp.get('page_b'))}",
                    styles["small"],
                ),
                Paragraph(
                    f"{_safe_text(claim_b.get('claim_text'))}<br/>"
                    f"<i>Dataset:</i> {_safe_text(claim_b.get('dataset'))} | "
                    f"<i>Metric:</i> {_safe_text(claim_b.get('evaluation_metric'))}<br/>"
                    f"<i>Evidence quote:</i> {_safe_text(claim_b.get('evidence_quote', ''))}",
                    styles["small"],
                ),
            ],
            [
                Paragraph("<b>Explanation</b>", styles["small"]),
                Paragraph(_safe_text(comp.get("explanation")), styles["small"]),
            ],
            [
                Paragraph("<b>Experimental Conditions</b>", styles["small"]),
                Paragraph(
                    _safe_text(comp.get("relevant_experimental_conditions")),
                    styles["small"],
                ),
            ],
        ]

        story.append(
            _styled_table(
                rows,
                col_widths=[1.85 * inch, 5.35 * inch],
                header_bg=colors.HexColor(accent_color),
            )
        )
        story.append(Spacer(1, 8))


def generate_comparison_report_pdf(
    papers: List[Dict],
    claims: List[Dict],
    comparisons: List[Dict],
    overall_summary: Optional[str] = None,
    output_path: Optional[Union[str, Path]] = None,
    analysis_date: Optional[str] = None,
) -> Dict:
    """
    Generate a complete, evidence-traceable PDF comparison report with ReportLab.

    Returns:
        {
            "success": bool,
            "pdf_bytes": bytes,
            "filename": str,
            "output_path": Optional[str],
            "error": Optional[str],
        }
    """
    if not papers and not claims and not comparisons:
        return {
            "success": False,
            "pdf_bytes": b"",
            "filename": "",
            "output_path": None,
            "error": "No uploaded papers, claims, or comparisons available to include in the report.",
        }

    resolved_date = analysis_date or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    summary_text = (overall_summary or "").strip() or build_default_summary(
        papers, claims, comparisons
    )
    styles = _build_styles()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=40,
        bottomMargin=40,
        title=PROJECT_TITLE,
    )

    story: List = []

    # 1. Project Title & 2. Analysis Date
    story.append(Paragraph(_safe_text(PROJECT_TITLE), styles["title"]))
    story.append(
        Paragraph(
            f"<b>Analysis Date:</b> {_safe_text(resolved_date)}",
            styles["body"],
        )
    )
    story.append(Spacer(1, 10))

    # 13. Overall Research Summary + Quantitative Overview
    story.append(Paragraph("1. Overall Research Summary", styles["h2"]))
    story.append(Paragraph(_safe_text(summary_text), styles["body"]))
    story.append(Spacer(1, 6))

    c_con = [c for c in comparisons if c.get("classification") == "CONTRADICTION"]
    c_pot = [c for c in comparisons if c.get("classification") == "POTENTIAL_CONFLICT"]
    c_sup = [c for c in comparisons if c.get("classification") == "SUPPORT"]
    c_neu = [c for c in comparisons if c.get("classification") == "NEUTRAL"]

    metrics_rows = [
        [
            Paragraph("<b>Uploaded Papers</b>", styles["table_header"]),
            Paragraph("<b>Extracted Claims</b>", styles["table_header"]),
            Paragraph("<b>Comparisons</b>", styles["table_header"]),
            Paragraph("<b>Contradictions</b>", styles["table_header"]),
            Paragraph("<b>Potential Conflicts</b>", styles["table_header"]),
            Paragraph("<b>Supporting</b>", styles["table_header"]),
            Paragraph("<b>Neutral</b>", styles["table_header"]),
        ],
        [
            Paragraph(str(len(papers)), styles["small"]),
            Paragraph(str(len(claims)), styles["small"]),
            Paragraph(str(len(comparisons)), styles["small"]),
            Paragraph(str(len(c_con)), styles["small"]),
            Paragraph(str(len(c_pot)), styles["small"]),
            Paragraph(str(len(c_sup)), styles["small"]),
            Paragraph(str(len(c_neu)), styles["small"]),
        ],
    ]
    story.append(
        _styled_table(
            metrics_rows,
            col_widths=[1.0 * inch, 1.0 * inch, 1.0 * inch, 1.05 * inch, 1.15 * inch, 1.0 * inch, 1.0 * inch],
        )
    )
    story.append(Spacer(1, 10))

    # 3. Uploaded Research Papers
    story.append(Paragraph(f"2. Uploaded Research Papers ({len(papers)})", styles["h2"]))
    if papers:
        paper_rows = [
            [
                Paragraph("<b>#</b>", styles["table_header"]),
                Paragraph("<b>Paper Filename</b>", styles["table_header"]),
                Paragraph("<b>Total Pages</b>", styles["table_header"]),
                Paragraph("<b>Extraction Status</b>", styles["table_header"]),
            ]
        ]
        for idx, paper in enumerate(papers, start=1):
            paper_rows.append(
                [
                    Paragraph(str(idx), styles["small"]),
                    Paragraph(_safe_text(paper.get("filename")), styles["small"]),
                    Paragraph(str(paper.get("total_pages", "N/A")), styles["small"]),
                    Paragraph(_safe_text(paper.get("status", "Uploaded")), styles["small"]),
                ]
            )
        story.append(
            _styled_table(
                paper_rows,
                col_widths=[0.4 * inch, 3.6 * inch, 1.0 * inch, 2.2 * inch],
            )
        )
    else:
        story.append(Paragraph("No uploaded paper records attached.", styles["body"]))
    story.append(Spacer(1, 10))

    # 5-12. Relationship Sections (with Explanations, Experimental Conditions, Papers & Page Numbers)
    _append_relationship_section(
        story, styles, "3. Contradictory Relationships", "#B3261E", c_con
    )
    _append_relationship_section(
        story, styles, "4. Potential Conflicts", "#C76D00", c_pot
    )
    _append_relationship_section(
        story, styles, "5. Supporting Relationships", "#1B7A3E", c_sup
    )
    _append_relationship_section(
        story, styles, "6. Neutral Relationships", "#5F6368", c_neu
    )

    # 4. Extracted Claims (with Source Paper & Original Page Numbers)
    story.append(Paragraph(f"7. Extracted Claims ({len(claims)})", styles["h2"]))
    if claims:
        claim_rows = [
            [
                Paragraph("<b>ID</b>", styles["table_header"]),
                Paragraph("<b>Paper &amp; Page</b>", styles["table_header"]),
                Paragraph("<b>Category</b>", styles["table_header"]),
                Paragraph("<b>Claim &amp; Conditions</b>", styles["table_header"]),
            ]
        ]
        for clm in claims:
            claim_details = (
                f"{_safe_text(clm.get('claim_text'))}<br/>"
                f"<i>Dataset:</i> {_safe_text(clm.get('dataset'))} | "
                f"<i>Metric:</i> {_safe_text(clm.get('evaluation_metric'))} | "
                f"<i>Conditions:</i> {_safe_text(clm.get('experimental_conditions'))}"
            )
            claim_rows.append(
                [
                    Paragraph(_safe_text(clm.get("claim_id")), styles["small"]),
                    Paragraph(
                        f"{_safe_text(clm.get('paper_name'))}<br/>"
                        f"<b>Page {_safe_text(clm.get('page_number'))}</b>",
                        styles["small"],
                    ),
                    Paragraph(_safe_text(clm.get("claim_category")), styles["small"]),
                    Paragraph(claim_details, styles["small"]),
                ]
            )
        story.append(
            _styled_table(
                claim_rows,
                col_widths=[0.75 * inch, 1.85 * inch, 1.15 * inch, 3.45 * inch],
            )
        )
    else:
        story.append(Paragraph("No extracted claims available.", styles["body"]))

    try:
        doc.build(story)
        pdf_bytes = buffer.getvalue()
    except Exception as exc:
        return {
            "success": False,
            "pdf_bytes": b"",
            "filename": "",
            "output_path": None,
            "error": f"Failed to build PDF report: {exc}",
        }
    finally:
        buffer.close()

    filename = f"CiteSense_Comparison_Report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"
    saved_to: Optional[str] = None
    if output_path is not None:
        target_path = Path(output_path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(pdf_bytes)
        saved_to = str(target_path)

    return {
        "success": True,
        "pdf_bytes": pdf_bytes,
        "filename": filename,
        "output_path": saved_to,
        "error": None,
    }
