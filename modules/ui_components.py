"""
modules/ui_components.py — Reusable styled UI components for CiteSense.

All dynamic text rendered inside custom HTML blocks is escaped with html.escape()
to prevent layout breakage or HTML injection from PDF content.
"""

from html import escape
from typing import Dict

import streamlit as st


def render_navbar_brand() -> None:
    """Render the compact CiteSense logo + name for the top navigation bar."""
    st.markdown(
        """
        <div class="cs-nav-brand">
            <svg width="28" height="28" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect width="36" height="36" rx="10" fill="#4F46E5"/>
                <path d="M11 10.5C11 9.67 11.67 9 12.5 9H20L25 14V25.5C25 26.33 24.33 27 23.5 27H12.5C11.67 27 11 26.33 11 25.5V10.5Z" stroke="white" stroke-width="1.8" stroke-linejoin="round"/>
                <path d="M20 9V14H25" stroke="white" stroke-width="1.8" stroke-linejoin="round"/>
                <path d="M14.5 18.5H21.5M14.5 22H19" stroke="#C7D2FE" stroke-width="1.8" stroke-linecap="round"/>
            </svg>
            <span class="cs-nav-brand-name">CiteSense</span>
            <span class="cs-nav-brand-tag">RAG</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    """Render a subtle webpage-style footer at the bottom of the page."""
    st.markdown(
        """
        <div class="cs-footer">
            <span><strong>CiteSense</strong> · Evidence-Traceable Research Contradiction Detector</span>
            <span>PyMuPDF · Sentence Transformers · Groq LLM · ReportLab</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_brand_header() -> None:
    """Render the CiteSense sidebar brand card with a crisp inline SVG mark."""
    st.markdown(
        """
        <div class="cs-brand-card">
            <div class="cs-brand-row">
                <svg width="34" height="34" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <rect width="36" height="36" rx="10" fill="#4F46E5"/>
                    <path d="M11 10.5C11 9.67 11.67 9 12.5 9H20L25 14V25.5C25 26.33 24.33 27 23.5 27H12.5C11.67 27 11 26.33 11 25.5V10.5Z" stroke="white" stroke-width="1.8" stroke-linejoin="round"/>
                    <path d="M20 9V14H25" stroke="white" stroke-width="1.8" stroke-linejoin="round"/>
                    <path d="M14.5 18.5H21.5M14.5 22H19" stroke="#C7D2FE" stroke-width="1.8" stroke-linecap="round"/>
                </svg>
                <div>
                    <div class="cs-brand-title">CiteSense</div>
                    <div class="cs-brand-sub">RAG Contradiction Engine</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_status(
    paper_count: int,
    max_papers: int,
    pages_count: int,
    chunks_count: int,
    claims_count: int,
    comparisons_count: int,
    last_saved_at: str | None,
) -> None:
    """Render a compact workspace telemetry card in the sidebar."""
    pct = min(100, int((paper_count / max(1, max_papers)) * 100))
    saved_html = (
        f'<div style="font-size:0.71rem;color:var(--cs-text-light);margin-top:0.5rem;">'
        f'Saved: <span class="cs-mono">{escape(str(last_saved_at))}</span></div>'
        if last_saved_at
        else ""
    )
    st.markdown(
        f"""
        <div class="cs-sidebar-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <span style="font-size:0.76rem;font-weight:600;color:var(--cs-text-muted);">PAPER CAPACITY</span>
                <span class="cs-mono" style="font-size:0.8rem;font-weight:700;color:var(--cs-text);">{paper_count} / {max_papers}</span>
            </div>
            <div class="cs-progress-track">
                <div class="cs-progress-fill" style="width:{pct}%;"></div>
            </div>
            <div class="cs-stat-grid">
                <div class="cs-stat-pill"><span>Pages</span><strong>{pages_count}</strong></div>
                <div class="cs-stat-pill"><span>Chunks</span><strong>{chunks_count}</strong></div>
                <div class="cs-stat-pill"><span>Claims</span><strong>{claims_count}</strong></div>
                <div class="cs-stat-pill"><span>Pairs</span><strong>{comparisons_count}</strong></div>
            </div>
            {saved_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_groq_status_pill(configured: bool, model_name: str) -> None:
    """Render a compact status indicator for Groq API configuration."""
    if configured:
        st.markdown(
            f'<div class="cs-status-pill cs-status-ok">'
            f'<span class="cs-dot cs-dot-ok"></span>'
            f'Groq Ready · <span class="cs-mono">{escape(model_name)}</span></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="cs-status-pill cs-status-warn">'
            '<span class="cs-dot cs-dot-warn"></span>'
            'Groq API key missing in .env</div>',
            unsafe_allow_html=True,
        )


def render_page_subtitle(text: str) -> None:
    """Render a clean muted subtitle directly beneath st.header."""
    st.markdown(f'<p class="cs-page-subtitle">{escape(text)}</p>', unsafe_allow_html=True)


def render_workflow_stepper(
    papers_count: int,
    min_papers: int,
    claims_count: int,
    comparisons_count: int,
) -> None:
    """Render the 4-stage horizontal RAG pipeline progress stepper."""
    s1_done = papers_count >= min_papers
    s2_done = claims_count > 0
    s3_done = comparisons_count > 0

    steps = [
        ("01", "Upload PDFs", f"{papers_count} paper(s) loaded", s1_done, not s1_done),
        ("02", "Extract Claims", f"{claims_count} claim(s) parsed", s2_done, s1_done and not s2_done),
        ("03", "Detect Conflicts", f"{comparisons_count} pair(s) classified", s3_done, s2_done and not s3_done),
        ("04", "Export Report", "Evidence-linked PDF", s3_done, False),
    ]

    cards_html = []
    for num, title, sub, done, active in steps:
        cls = "cs-step cs-step-done" if done else ("cs-step cs-step-active" if active else "cs-step")
        status_tag = "DONE" if done else ("ACTIVE" if active else "PENDING")
        cards_html.append(
            f'<div class="{cls}">'
            f'<div class="cs-step-num">STEP {num} · {status_tag}</div>'
            f'<div class="cs-step-title">{escape(title)}</div>'
            f'<div class="cs-step-sub">{escape(sub)}</div>'
            f'</div>'
        )

    st.markdown(f'<div class="cs-stepper">{"".join(cards_html)}</div>', unsafe_allow_html=True)


def render_breakdown_bar(c_sup: int, c_con: int, c_pot: int, c_neu: int) -> None:
    """Render a proportional stacked distribution bar for classification results."""
    total = c_sup + c_con + c_pot + c_neu
    if total == 0:
        return

    segments = [
        ("Support", c_sup, "#10B981"),
        ("Contradiction", c_con, "#EF4444"),
        ("Potential Conflict", c_pot, "#F59E0B"),
        ("Neutral", c_neu, "#94A3B8"),
    ]

    bar_parts = []
    legend_parts = []
    for label, count, color in segments:
        if count > 0:
            pct = (count / total) * 100
            bar_parts.append(f'<div style="width:{pct:.2f}%;background:{color};" title="{label}: {count}"></div>')
        legend_parts.append(
            f'<span style="display:inline-flex;align-items:center;gap:0.35rem;font-size:0.78rem;color:var(--cs-text-muted);margin-right:1rem;">'
            f'<span style="width:9px;height:9px;border-radius:3px;background:{color};display:inline-block;"></span>'
            f'{label}: <strong style="color:var(--cs-text);">{count}</strong></span>'
        )

    st.markdown(
        f"""
        <div class="cs-breakdown-card">
            <div style="font-size:0.78rem;font-weight:600;color:var(--cs-text-muted);text-transform:uppercase;letter-spacing:0.04em;">
                Classification Distribution ({total} total comparisons)
            </div>
            <div class="cs-breakdown-bar">{"".join(bar_parts)}</div>
            <div style="margin-top:0.35rem;">{"".join(legend_parts)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_comparison_card_styled(comp: Dict, expand_details: bool = False) -> None:
    """Render a color-coded side-by-side comparison card with source traceability."""
    label = comp["classification"]
    badge_cls = f"cs-badge-{label}" if label in {"CONTRADICTION", "SUPPORT", "POTENTIAL_CONFLICT", "NEUTRAL"} else "cs-badge-NEUTRAL"

    claim_a = comp["claim_a"]
    claim_b = comp["claim_b"]

    with st.container(border=True):
        st.markdown(
            f"""
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;margin-bottom:0.75rem;">
                <div>
                    <span class="cs-mono" style="font-weight:700;font-size:0.92rem;color:var(--cs-text);">{escape(str(comp['comparison_id']))}</span>
                    <span class="cs-mono" style="font-size:0.8rem;color:var(--cs-text-muted);margin-left:0.35rem;">({escape(str(comp['pair_id']))})</span>
                    <span class="cs-badge cs-badge-info" style="margin-left:0.5rem;">Sim {comp['similarity_score']:.4f}</span>
                </div>
                <span class="cs-badge {badge_cls}">{escape(label)}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2 = st.columns(2)
        with c1:
            st.markdown(
                f"""
                <div class="cs-claim-panel">
                    <div class="cs-claim-panel-header">
                        <span class="cs-paper-title">{escape(str(comp['paper_a']))}</span>
                        <span class="cs-page-pill">Page {escape(str(comp['page_a']))} · {escape(str(comp['claim_a_id']))}</span>
                    </div>
                    <div class="cs-claim-body">{escape(str(claim_a['claim_text']))}</div>
                    <div>
                        <span class="cs-chip">Dataset: {escape(str(claim_a.get('dataset', 'Not specified')))}</span>
                        <span class="cs-chip">Metric: {escape(str(claim_a.get('evaluation_metric', 'Not specified')))}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with c2:
            st.markdown(
                f"""
                <div class="cs-claim-panel">
                    <div class="cs-claim-panel-header">
                        <span class="cs-paper-title">{escape(str(comp['paper_b']))}</span>
                        <span class="cs-page-pill">Page {escape(str(comp['page_b']))} · {escape(str(comp['claim_b_id']))}</span>
                    </div>
                    <div class="cs-claim-body">{escape(str(claim_b['claim_text']))}</div>
                    <div>
                        <span class="cs-chip">Dataset: {escape(str(claim_b.get('dataset', 'Not specified')))}</span>
                        <span class="cs-chip">Metric: {escape(str(claim_b.get('evaluation_metric', 'Not specified')))}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with st.expander("Explanation & Original Source Evidence", expanded=expand_details):
            st.markdown(f"**Explanation:** {comp['explanation']}")
            st.markdown(
                f"**Experimental Conditions Compared:** {comp['relevant_experimental_conditions']}"
            )
            st.caption(
                f"**Model Confidence Indicator:** {comp['confidence_score']:.2f} "
                "(heuristic score, not a calibrated probability)"
            )
            st.divider()
            src_a, src_b = st.columns(2)
            with src_a:
                st.markdown(f"**Source A — {comp['paper_a']} (Page {comp['page_a']})**")
                st.text(claim_a.get("source_text", claim_a["claim_text"]))
            with src_b:
                st.markdown(f"**Source B — {comp['paper_b']} (Page {comp['page_b']})**")
                st.text(claim_b.get("source_text", claim_b["claim_text"]))


def render_claim_card_styled(claim: Dict) -> None:
    """Render an extracted claim card with category pill and metadata chips."""
    with st.container(border=True):
        st.markdown(
            f"""
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;margin-bottom:0.5rem;">
                <div>
                    <span class="cs-mono" style="font-weight:700;font-size:0.9rem;color:var(--cs-text);">{escape(str(claim['claim_id']))}</span>
                    <span class="cs-badge cs-badge-info" style="margin-left:0.45rem;">{escape(str(claim['claim_category']))}</span>
                </div>
                <span class="cs-page-pill">{escape(str(claim['paper_name']))} · Page {escape(str(claim['page_number']))}</span>
            </div>
            <div class="cs-claim-body">{escape(str(claim['claim_text']))}</div>
            <div style="margin-bottom:0.4rem;">
                <span class="cs-chip">Dataset: {escape(str(claim['dataset']))}</span>
                <span class="cs-chip">Metric: {escape(str(claim['evaluation_metric']))}</span>
                <span class="cs-chip">Conditions: {escape(str(claim['experimental_conditions']))}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.expander("View Original Source Evidence"):
            st.markdown(f"**Evidence Quote:** {claim['evidence_quote']}")
            st.text(claim["source_text"])
