"""
app.py — Main Streamlit application for CiteSense.

Phases 2–7 implement the 6-section navigation shell, multi-PDF upload with
validation/deduplication, PyMuPDF page-by-page extraction + chunking, Groq
claim extraction, local SentenceTransformer retrieval, 4-class contradiction
detection, interactive comparison dashboard with filters & source inspection,
and lightweight SQLite persistence.
"""

import hashlib
from html import escape
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import streamlit as st

import config
from modules.claim_extractor import extract_claims_from_chunks
from modules.contradiction_detector import detect_contradictions
from modules.database import (
    clear_analysis_session,
    load_analysis_session,
    save_analysis_session,
)
from modules.embedding_generator import generate_claim_embeddings
from modules.pdf_processor import extract_text_from_pdf
from modules.report_generator import (
    build_default_summary,
    generate_ai_research_summary,
    generate_comparison_report_pdf,
)
from modules.similarity_search import find_similar_cross_paper_claims
from modules.text_chunker import chunk_extracted_pages
from modules.ui_components import (
    render_breakdown_bar,
    render_claim_card_styled,
    render_comparison_card_styled,
    render_footer,
    render_groq_status_pill,
    render_navbar_brand,
    render_page_subtitle,
    render_sidebar_status,
    render_workflow_stepper,
)
from modules.ui_styles import inject_custom_css
from prompts.comparison_prompt import VALID_CLASSIFICATIONS
from prompts.extraction_prompt import CLAIM_CATEGORIES


# ---------------------------------------------------------------------------
# Navigation Sections (aligned with docs/master.md Section 5)
# ---------------------------------------------------------------------------
NAV_SECTIONS: List[str] = [
    "Home / Dashboard",
    "Upload Research Papers",
    "Extracted Claims",
    "Contradiction Analysis",
    "Supporting Findings",
    "Research Comparison Report",
]

NAV_SHORT_LABELS: Dict[str, str] = {
    "Home / Dashboard": "Dashboard",
    "Upload Research Papers": "Upload",
    "Extracted Claims": "Claims",
    "Contradiction Analysis": "Analysis",
    "Supporting Findings": "Supporting",
    "Research Comparison Report": "Report",
}

CLASSIFICATION_COLORS: Dict[str, str] = {
    "CONTRADICTION": "red",
    "SUPPORT": "green",
    "POTENTIAL_CONFLICT": "orange",
    "NEUTRAL": "grey",
}


# ---------------------------------------------------------------------------
# Pure Helper Functions for Upload Validation & Storage
# ---------------------------------------------------------------------------
def compute_file_hash(file_bytes: bytes) -> str:
    """Return the SHA-256 hex digest of an uploaded file's bytes."""
    return hashlib.sha256(file_bytes).hexdigest()


def sanitize_filename(filename: str) -> str:
    """Return a safe basename without directory traversal components."""
    return Path(filename).name.strip()


def validate_pdf_upload(
    filename: str,
    file_bytes: bytes,
    existing_papers: List[Dict],
    max_papers: int = config.MAX_PAPERS,
    max_file_size_mb: int = config.MAX_FILE_SIZE_MB,
) -> Tuple[bool, str]:
    """
    Validate a single uploaded PDF before accepting it.

    Checks:
    1. Maximum paper count limit.
    2. `.pdf` file extension.
    3. Non-empty content and maximum file size.
    4. PDF magic bytes (`%PDF-`) to catch renamed or corrupted non-PDF files.
    5. Duplicate filename or duplicate file content (SHA-256 hash).

    Returns:
        (is_valid, message)
    """
    clean_name = sanitize_filename(filename)

    if len(existing_papers) >= max_papers:
        return (
            False,
            f"Maximum limit of {max_papers} papers reached. Remove a paper before uploading '{clean_name}'.",
        )

    if not clean_name.lower().endswith(".pdf"):
        return False, f"'{clean_name}' is not a PDF file. Please upload `.pdf` files only."

    if not file_bytes:
        return False, f"'{clean_name}' is empty (0 bytes) and cannot be processed."

    max_bytes = max_file_size_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        size_mb = len(file_bytes) / (1024 * 1024)
        return (
            False,
            f"'{clean_name}' is {size_mb:.1f} MB, exceeding the {max_file_size_mb} MB limit.",
        )

    # Valid PDFs start with the %PDF- signature near the start of the file
    if b"%PDF-" not in file_bytes[:1024]:
        return (
            False,
            f"'{clean_name}' does not appear to be a valid PDF document (missing PDF header).",
        )

    existing_names = {paper["filename"].lower() for paper in existing_papers}
    if clean_name.lower() in existing_names:
        return False, f"Duplicate filename: '{clean_name}' is already uploaded."

    file_hash = compute_file_hash(file_bytes)
    existing_hashes = {paper["file_hash"] for paper in existing_papers}
    if file_hash in existing_hashes:
        return (
            False,
            f"Duplicate content: '{clean_name}' matches an already uploaded paper.",
        )

    return True, f"Uploaded '{clean_name}' successfully."


def save_uploaded_pdf(
    filename: str,
    file_bytes: bytes,
    upload_dir: Optional[Path] = None,
) -> Path:
    """Save validated PDF bytes to the local uploads directory and return the path."""
    target_dir = upload_dir or config.UPLOAD_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / sanitize_filename(filename)
    target_path.write_bytes(file_bytes)
    return target_path


def remove_saved_pdf(paper: Dict) -> None:
    """Delete an uploaded paper's local file if it exists on disk."""
    file_path = Path(paper.get("path", ""))
    if file_path.exists() and file_path.is_file():
        file_path.unlink()


def format_file_size(num_bytes: int) -> str:
    """Format byte size as a human-readable KB or MB string."""
    if num_bytes < 1024 * 1024:
        return f"{max(1, num_bytes // 1024)} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


# ---------------------------------------------------------------------------
# Session State & Persistence Helpers
# ---------------------------------------------------------------------------
def persist_current_session() -> None:
    """Save current papers, claims, and comparisons to local SQLite."""
    papers = st.session_state.uploaded_papers
    claims = st.session_state.extracted_claims
    comparisons = st.session_state.comparisons

    if not papers and not claims and not comparisons:
        clear_analysis_session()
        st.session_state.last_saved_at = None
        return

    saved_at = save_analysis_session(papers, claims, comparisons)
    st.session_state.last_saved_at = saved_at


def sync_extracted_data(persist: bool = True) -> None:
    """Rebuild flat page/chunk lists and clear stale claims when papers change."""
    all_pages: List[Dict] = []
    for paper in st.session_state.uploaded_papers:
        all_pages.extend(paper.get("pages", []))

    st.session_state.extracted_pages = all_pages
    st.session_state.text_chunks = chunk_extracted_pages(all_pages)
    st.session_state.extracted_claims = []
    st.session_state.candidate_pairs = []
    st.session_state.comparisons = []
    st.session_state.generated_report_pdf = None
    st.session_state.report_summary_text = ""

    if persist:
        persist_current_session()


def init_session_state() -> None:
    """Initialize required Streamlit session state keys and restore SQLite snapshot."""
    config.ensure_directories()

    if "db_initialized" not in st.session_state:
        saved = load_analysis_session()
        st.session_state.uploaded_papers = saved["papers"]
        st.session_state.extracted_claims = saved["claims"]
        st.session_state.comparisons = saved["comparisons"]
        st.session_state.last_saved_at = saved["saved_at"]

        all_pages: List[Dict] = []
        for paper in st.session_state.uploaded_papers:
            all_pages.extend(paper.get("pages", []))
        st.session_state.extracted_pages = all_pages
        st.session_state.text_chunks = chunk_extracted_pages(all_pages)
        st.session_state.db_initialized = True

    if "nav_section" not in st.session_state or st.session_state.nav_section not in NAV_SECTIONS:
        st.session_state.nav_section = NAV_SECTIONS[0]
    if "uploader_key" not in st.session_state:
        st.session_state.uploader_key = 0
    if "upload_feedback" not in st.session_state:
        st.session_state.upload_feedback = []
    if "claim_feedback" not in st.session_state:
        st.session_state.claim_feedback = []
    if "candidate_pairs" not in st.session_state:
        st.session_state.candidate_pairs = []
    if "comparison_feedback" not in st.session_state:
        st.session_state.comparison_feedback = []
    if "generated_report_pdf" not in st.session_state:
        st.session_state.generated_report_pdf = None
    if "report_summary_text" not in st.session_state:
        st.session_state.report_summary_text = ""
    if "last_saved_at" not in st.session_state:
        st.session_state.last_saved_at = None
    if "selected_groq_model" not in st.session_state:
        st.session_state.selected_groq_model = (
            config.GROQ_MODEL
            if config.GROQ_MODEL in config.SUPPORTED_GROQ_MODELS
            else config.DEFAULT_GROQ_MODEL
        )


# ---------------------------------------------------------------------------
# Reusable UI Components
# ---------------------------------------------------------------------------
def render_comparison_card(comp: Dict, expand_details: bool = False) -> None:
    """Render a color-coded side-by-side comparison card with source traceability."""
    render_comparison_card_styled(comp, expand_details=expand_details)


# ---------------------------------------------------------------------------
# Page Renderers
# ---------------------------------------------------------------------------
def render_top_navbar() -> str:
    """Render the webpage-style top navigation bar, status, and model settings popover."""
    current_page = st.session_state.nav_section
    paper_count = len(st.session_state.uploaded_papers)

    with st.container(key="top_navbar_shell"):
        cols = st.columns([1.8, 1.0, 0.9, 0.85, 0.9, 1.0, 0.85, 1.45])

        with cols[0]:
            render_navbar_brand()

        for idx, section in enumerate(NAV_SECTIONS):
            is_active = current_page == section
            label = NAV_SHORT_LABELS.get(section, section)
            if cols[idx + 1].button(
                label,
                key=f"top_nav_{idx}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if not is_active:
                    st.session_state.nav_section = section
                    st.rerun()

        with cols[7]:
            with st.popover(
                f"⚙ {paper_count}/{config.MAX_PAPERS} Papers",
                use_container_width=True,
            ):
                render_sidebar_status(
                    paper_count=paper_count,
                    max_papers=config.MAX_PAPERS,
                    pages_count=len(st.session_state.extracted_pages),
                    chunks_count=len(st.session_state.text_chunks),
                    claims_count=len(st.session_state.extracted_claims),
                    comparisons_count=len(st.session_state.comparisons),
                    last_saved_at=st.session_state.last_saved_at,
                )

                model_options = list(config.SUPPORTED_GROQ_MODELS)
                if config.GROQ_MODEL not in model_options:
                    st.caption(
                        f"Note: `.env` `GROQ_MODEL` (`{config.GROQ_MODEL}`) is not in the active "
                        f"preset list; defaulted to `{config.DEFAULT_GROQ_MODEL}`."
                    )

                st.selectbox(
                    "Groq Model",
                    options=model_options,
                    key="selected_groq_model",
                    help="Choose an active Groq model for claim extraction and comparison.",
                )

                render_groq_status_pill(
                    configured=config.is_groq_configured(),
                    model_name=st.session_state.selected_groq_model,
                )

    return st.session_state.nav_section


def render_home_page() -> None:
    """Render Section 1: Home / Dashboard."""
    st.header("Home / Dashboard")
    st.markdown(
        """
        <div class="cs-hero-banner">
            <div class="cs-hero-kicker">Evidence-Traceable Literature Analysis</div>
            <p class="cs-hero-desc">
                Compare <strong>2–5 research papers</strong>, extract structured claims with exact page numbers,
                and detect supporting or contradictory findings using local embeddings + Groq LLM reasoning.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    papers = st.session_state.uploaded_papers
    pages = st.session_state.extracted_pages
    chunks = st.session_state.text_chunks
    claims = st.session_state.extracted_claims
    comparisons = st.session_state.comparisons

    c_sup = sum(1 for c in comparisons if c.get("classification") == "SUPPORT")
    c_con = sum(1 for c in comparisons if c.get("classification") == "CONTRADICTION")
    c_pot = sum(1 for c in comparisons if c.get("classification") == "POTENTIAL_CONFLICT")
    c_neu = sum(1 for c in comparisons if c.get("classification") == "NEUTRAL")

    render_workflow_stepper(
        papers_count=len(papers),
        min_papers=config.MIN_PAPERS,
        claims_count=len(claims),
        comparisons_count=len(comparisons),
    )

    row1_1, row1_2, row1_3, row1_4 = st.columns(4)
    row1_1.metric("Uploaded Papers", len(papers))
    row1_2.metric("Extracted Claims", len(claims))
    row1_3.metric("Claim Comparisons", len(comparisons))
    row1_4.metric("Extracted Pages / Chunks", f"{len(pages)} / {len(chunks)}")

    row2_1, row2_2, row2_3, row2_4 = st.columns(4)
    row2_1.metric("Supporting (Green)", c_sup)
    row2_2.metric("Contradictions (Red)", c_con)
    row2_3.metric("Potential Conflicts (Orange)", c_pot)
    row2_4.metric("Neutral (Grey)", c_neu)

    if comparisons:
        render_breakdown_bar(c_sup, c_con, c_pot, c_neu)

    st.subheader("Next Recommended Action")

    if len(papers) < config.MIN_PAPERS:
        st.info(
            f"Step 1: Go to **Upload Research Papers** and upload at least "
            f"{config.MIN_PAPERS} PDF papers (up to {config.MAX_PAPERS}) to get started."
        )
    elif not claims:
        st.info(
            f"Step 2: {len(papers)} research papers are extracted ({len(chunks)} chunks). "
            "Go to **Extracted Claims** to extract structured claims via Groq."
        )
    elif not comparisons:
        st.info(
            f"Step 3: {len(claims)} claims extracted across {len(papers)} papers. "
            "Go to **Contradiction Analysis** to retrieve similar cross-paper pairs and classify relationships."
        )
    else:
        st.success(
            f"Analysis complete: {len(comparisons)} cross-paper claim comparison(s) classified "
            f"({c_con} contradiction(s), {c_pot} potential conflict(s), {c_sup} supporting, {c_neu} neutral)."
        )

        flagged = [
            c
            for c in comparisons
            if c.get("classification") in {"CONTRADICTION", "POTENTIAL_CONFLICT"}
        ]
        if flagged:
            st.subheader(f"Highlighted Disagreements & Potential Conflicts ({len(flagged)})")
            for comp in flagged[:5]:
                render_comparison_card(comp, expand_details=False)

    with st.expander("System Configuration & Persistence", expanded=False):
        st.write(f"- **Paper Limit:** {config.MIN_PAPERS} to {config.MAX_PAPERS} PDFs")
        st.write(f"- **Max File Size:** {config.MAX_FILE_SIZE_MB} MB per PDF")
        st.write(f"- **Chunk Size / Overlap:** {config.CHUNK_SIZE} / {config.CHUNK_OVERLAP} chars")
        st.write(f"- **Embedding Model:** `{config.EMBEDDING_MODEL}`")
        st.write(f"- **Similarity Threshold:** `{config.SIMILARITY_THRESHOLD}`")
        st.write(f"- **Active Groq Model:** `{st.session_state.selected_groq_model}`")
        st.write(f"- **SQLite Database:** `{config.DATABASE_PATH}`")
        if st.session_state.last_saved_at:
            st.write(f"- **Last Saved Snapshot:** `{st.session_state.last_saved_at}`")
            if st.button("Reset Saved Session", key="dashboard_reset_db_btn"):
                for paper in st.session_state.uploaded_papers:
                    remove_saved_pdf(paper)
                st.session_state.uploaded_papers = []
                sync_extracted_data(persist=True)
                st.rerun()


def render_upload_page() -> None:
    """Render Section 2: Upload Research Papers."""
    st.header("Upload Research Papers")
    render_page_subtitle(
        f"Upload {config.MIN_PAPERS} to {config.MAX_PAPERS} PDF research papers "
        f"(max {config.MAX_FILE_SIZE_MB} MB each). Text is extracted page by page via PyMuPDF "
        "while preserving exact source page numbers."
    )

    for level, msg in st.session_state.upload_feedback:
        if level == "success":
            st.success(msg)
        elif level == "warning":
            st.warning(msg)
        else:
            st.error(msg)
    st.session_state.upload_feedback = []

    uploaded_files = st.file_uploader(
        "Select PDF research papers",
        type=["pdf"],
        accept_multiple_files=True,
        max_upload_size=config.MAX_FILE_SIZE_MB,
        key=f"pdf_uploader_{st.session_state.uploader_key}",
        help=f"Upload between {config.MIN_PAPERS} and {config.MAX_PAPERS} PDF files.",
    )

    if uploaded_files:
        feedback: List[Tuple[str, str]] = []
        added_any = False

        for uploaded_file in uploaded_files:
            file_bytes = uploaded_file.getvalue()
            is_valid, message = validate_pdf_upload(
                filename=uploaded_file.name,
                file_bytes=file_bytes,
                existing_papers=st.session_state.uploaded_papers,
            )

            if not is_valid:
                level = "warning" if "Duplicate" in message or "Maximum limit" in message else "error"
                feedback.append((level, message))
                continue

            clean_name = sanitize_filename(uploaded_file.name)
            saved_path = save_uploaded_pdf(clean_name, file_bytes)

            with st.spinner(f"Extracting text from '{clean_name}'..."):
                extraction = extract_text_from_pdf(saved_path, paper_name=clean_name)

            if not extraction["success"]:
                remove_saved_pdf({"path": str(saved_path)})
                feedback.append(("error", extraction["error"] or f"Failed to process '{clean_name}'."))
                continue

            extracted_count = len(extraction["pages"])
            total_pages = extraction["total_pages"]
            st.session_state.uploaded_papers.append(
                {
                    "filename": clean_name,
                    "size_bytes": len(file_bytes),
                    "file_hash": compute_file_hash(file_bytes),
                    "path": str(saved_path),
                    "total_pages": total_pages,
                    "pages": extraction["pages"],
                    "warnings": extraction["warnings"],
                    "status": f"Extracted {extracted_count}/{total_pages} page(s)",
                }
            )
            feedback.append(
                (
                    "success",
                    f"Uploaded and extracted '{clean_name}' ({extracted_count}/{total_pages} page(s)).",
                )
            )
            for warn in extraction["warnings"]:
                feedback.append(("warning", warn))
            added_any = True

        if added_any:
            sync_extracted_data(persist=True)
            st.session_state.upload_feedback = feedback
            st.session_state.uploader_key += 1
            st.rerun()
        else:
            for level, msg in feedback:
                if level == "warning":
                    st.warning(msg)
                else:
                    st.error(msg)

    st.divider()
    papers = st.session_state.uploaded_papers
    st.subheader(f"Uploaded Documents ({len(papers)} / {config.MAX_PAPERS})")

    if not papers:
        st.info("No papers uploaded yet. Use the file uploader above to add 2–5 PDF files.")
        return

    if len(papers) < config.MIN_PAPERS:
        st.warning(
            f"Currently {len(papers)} paper uploaded. Upload at least "
            f"{config.MIN_PAPERS - len(papers)} more paper(s) for cross-paper comparison."
        )
    else:
        st.success(
            f"{len(papers)} papers uploaded ({len(st.session_state.extracted_pages)} pages, "
            f"{len(st.session_state.text_chunks)} chunks). Go to **Extracted Claims** to analyze."
        )

    for idx, paper in enumerate(papers):
        with st.container(border=True):
            col_info, col_action = st.columns([5.5, 1.1])
            with col_info:
                st.markdown(
                    f"""
                    <div class="cs-paper-row">
                        <div>
                            <div class="cs-paper-name">{idx + 1}. {escape(str(paper['filename']))}</div>
                            <div class="cs-paper-meta">
                                <span class="cs-chip">{escape(format_file_size(paper['size_bytes']))}</span>
                                <span class="cs-badge cs-badge-SUPPORT">{escape(str(paper['status']))}</span>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with col_action:
                st.write("")
                if st.button("Remove", key=f"remove_paper_{idx}_{paper['file_hash'][:8]}"):
                    removed = st.session_state.uploaded_papers.pop(idx)
                    remove_saved_pdf(removed)
                    sync_extracted_data(persist=True)
                    st.session_state.uploader_key += 1
                    st.session_state.upload_feedback = [
                        ("warning", f"Removed '{removed['filename']}'.")
                    ]
                    st.rerun()

    st.write("")
    if st.button("Clear All Uploaded Papers", type="secondary"):
        for paper in st.session_state.uploaded_papers:
            remove_saved_pdf(paper)
        st.session_state.uploaded_papers = []
        sync_extracted_data(persist=True)
        st.session_state.uploader_key += 1
        st.session_state.upload_feedback = [("warning", "Cleared all uploaded papers.")]
        st.rerun()

    if st.session_state.text_chunks:
        st.divider()
        with st.expander("Inspect Extracted Pages & Text Chunks", expanded=False):
            paper_names = [p["filename"] for p in papers]
            selected_paper = st.selectbox(
                "Filter preview by paper",
                options=["All Papers"] + paper_names,
                key="chunk_preview_paper_filter",
            )
            chunks_to_show = [
                c
                for c in st.session_state.text_chunks
                if selected_paper == "All Papers" or c["paper_name"] == selected_paper
            ]
            st.caption(f"Showing {min(len(chunks_to_show), 10)} of {len(chunks_to_show)} chunk(s).")
            for chunk in chunks_to_show[:10]:
                st.markdown(
                    f"**{chunk['paper_name']}** — Page **{chunk['page_number']}** "
                    f"(Chunk {chunk['chunk_index']}, {chunk['char_count']} chars)"
                )
                st.text(chunk["text"][:400] + ("..." if len(chunk["text"]) > 400 else ""))


def render_claims_page() -> None:
    """Render Section 3: Extracted Claims using Groq API."""
    st.header("Extracted Claims")
    render_page_subtitle(
        "Extract structured research claims, objectives, experimental findings, datasets, "
        "metrics, and conditions via Groq. Every claim preserves its exact paper name and page number."
    )

    papers = st.session_state.uploaded_papers
    chunks = st.session_state.text_chunks

    if not papers or not chunks:
        st.info("No extracted paper text available yet. Upload PDFs in **Upload Research Papers** first.")
        return

    if not config.is_groq_configured():
        st.error(
            "Groq API key is missing. Add `GROQ_API_KEY` to your `.env` file and restart the app."
        )
        return

    for level, msg in st.session_state.claim_feedback:
        if level == "success":
            st.success(msg)
        elif level == "warning":
            st.warning(msg)
        else:
            st.error(msg)
    st.session_state.claim_feedback = []

    with st.container(border=True):
        col_scope, col_btn = st.columns([2.2, 1])
        chunk_limit_choice = col_scope.selectbox(
            "Chunks per paper to analyze",
            options=["First 5 chunks (quick test)", "First 15 chunks", "All chunks"],
            index=1,
            key="claim_chunk_scope",
            help="Use a smaller cap for fast demos or 'All chunks' for full paper coverage.",
        )
        cap_map = {
            "First 5 chunks (quick test)": 5,
            "First 15 chunks": 15,
            "All chunks": None,
        }
        max_chunks_per_paper = cap_map[chunk_limit_choice]

        col_btn.write("")
        col_btn.write("")
        run_clicked = col_btn.button(
            "Extract Research Claims",
            type="primary",
            key="extract_claims_btn",
            use_container_width=True,
        )

    if run_clicked:
        progress_bar = st.progress(0, text="Starting Groq claim extraction...")

        def on_progress(
            current: int,
            total: int,
            paper_name: str,
            paper_current: int,
            paper_total: int,
        ) -> None:
            ratio = min(1.0, current / max(1, total))
            progress_bar.progress(
                ratio,
                text=(
                    f"Analyzing '{paper_name}': chunk {paper_current}/{paper_total} "
                    f"(overall {current}/{total})..."
                ),
            )

        with st.spinner("Extracting research claims via Groq..."):
            result = extract_claims_from_chunks(
                chunks=chunks,
                model=st.session_state.selected_groq_model,
                max_chunks_per_paper=max_chunks_per_paper,
                detailed_progress_callback=on_progress,
            )

        progress_bar.empty()
        st.session_state.extracted_claims = result["claims"]
        st.session_state.candidate_pairs = []
        st.session_state.comparisons = []
        st.session_state.generated_report_pdf = None
        st.session_state.report_summary_text = ""
        persist_current_session()

        feedback: List[Tuple[str, str]] = []
        for warn in result["warnings"]:
            feedback.append(("warning", warn))
        for err in result["errors"]:
            feedback.append(("error", err))

        if result["claims"]:
            feedback.append(
                (
                    "success",
                    f"Extracted {len(result['claims'])} claim(s) across "
                    f"{result['processed_chunks']} chunk(s).",
                )
            )
        elif not result["errors"]:
            feedback.append(("warning", "No research claims were found in the analyzed chunks."))

        st.session_state.claim_feedback = feedback
        st.rerun()

    claims = st.session_state.extracted_claims
    if not claims:
        st.info("Click **Extract Research Claims** above to analyze your uploaded papers.")
        return

    st.divider()
    st.subheader(f"Extracted Claims ({len(claims)})")

    paper_options = ["All Papers"] + sorted({c["paper_name"] for c in claims})
    category_options = ["All Categories"] + CLAIM_CATEGORIES

    f_col1, f_col2 = st.columns(2)
    selected_paper = f_col1.selectbox("Filter by Paper", options=paper_options, key="claims_paper_filter")
    selected_category = f_col2.selectbox(
        "Filter by Category",
        options=category_options,
        key="claims_category_filter",
    )

    filtered_claims = [
        c
        for c in claims
        if (selected_paper == "All Papers" or c["paper_name"] == selected_paper)
        and (selected_category == "All Categories" or c["claim_category"] == selected_category)
    ]

    st.caption(f"Showing {len(filtered_claims)} of {len(claims)} extracted claim(s).")

    for claim in filtered_claims:
        render_claim_card_styled(claim)


def render_contradiction_page() -> None:
    """Render Section 4: Semantic Retrieval & Contradiction Analysis (Phases 5–7)."""
    st.header("Contradiction Analysis")
    render_page_subtitle(
        "Step 1 retrieves semantically related cross-paper claim pairs locally using "
        "Sentence Transformers (all-MiniLM-L6-v2) and cosine similarity. Step 2 classifies "
        "each pair into SUPPORT, CONTRADICTION, POTENTIAL_CONFLICT, or NEUTRAL via Groq."
    )

    claims = st.session_state.extracted_claims
    if not claims:
        st.info("No extracted claims yet. Upload PDFs and run **Extracted Claims** first.")
        return

    distinct_papers = {c["paper_name"] for c in claims}
    if len(distinct_papers) < 2:
        st.warning(
            "Claims from at least **2 different papers** are needed for cross-paper comparison. "
            "Upload and extract claims from another paper first."
        )
        return

    for level, msg in st.session_state.comparison_feedback:
        if level == "success":
            st.success(msg)
        elif level == "warning":
            st.warning(msg)
        else:
            st.error(msg)
    st.session_state.comparison_feedback = []

    with st.container(border=True):
        st.subheader("Step 1: Retrieve Semantically Similar Cross-Paper Claims")
        col_thresh, col_topk, col_btn = st.columns([2, 1, 1.5])
        threshold = col_thresh.slider(
            "Cosine Similarity Threshold",
            min_value=0.30,
            max_value=0.90,
            value=float(config.SIMILARITY_THRESHOLD),
            step=0.05,
            key="similarity_threshold_slider",
        )
        top_k = col_topk.number_input(
            "Top-K per Claim",
            min_value=1,
            max_value=10,
            value=int(config.TOP_K_SIMILAR_CLAIMS),
            step=1,
            key="similarity_top_k_input",
        )
        skip_objectives = st.checkbox(
            "Focus on findings, results & conclusions (skip 'Objective' claims)",
            value=True,
            key="skip_objective_claims_chk",
            help="Skips purely introductory goal statements ('We study X...') so retrieval focuses on empirical findings and conclusions.",
        )
        col_btn.write("")
        col_btn.write("")
        if col_btn.button(
            "Find Similar Cross-Paper Claims",
            type="primary",
            key="run_retrieval_btn",
            use_container_width=True,
        ):
            with st.spinner("Generating embeddings and computing cosine similarity..."):
                emb_res = generate_claim_embeddings(claims)
                if not emb_res["success"]:
                    st.error(emb_res["error"])
                else:
                    search_res = find_similar_cross_paper_claims(
                        claims=claims,
                        embeddings=emb_res["embeddings"],
                        similarity_threshold=threshold,
                        top_k=int(top_k),
                        exclude_categories=["Objective"] if skip_objectives else None,
                    )
                    if not search_res["success"]:
                        st.error(search_res["error"])
                    else:
                        st.session_state.candidate_pairs = search_res["pairs"]
                        st.session_state.comparisons = []
                        persist_current_session()
                        feedback: List[Tuple[str, str]] = [
                            ("warning", w) for w in search_res["warnings"]
                        ]
                        if search_res["pairs"]:
                            feedback.append(
                                (
                                    "success",
                                    f"Retrieved {len(search_res['pairs'])} cross-paper claim pair(s) "
                                    f"(threshold >= {threshold:.2f}).",
                                )
                            )
                        st.session_state.comparison_feedback = feedback
                        st.rerun()

    pairs = st.session_state.candidate_pairs
    if pairs:
        with st.container(border=True):
            st.subheader(f"Step 2: Detect Contradictions & Support ({len(pairs)} pair(s) ready)")

            if not config.is_groq_configured():
                st.error("Groq API key is missing. Add `GROQ_API_KEY` to `.env` to run comparisons.")
            else:
                p_col1, p_col2 = st.columns([2, 1.2])
                pair_cap_choice = p_col1.selectbox(
                    "Pairs to classify with Groq",
                    options=["Top 10 pairs", "Top 20 pairs", "All pairs"],
                    index=0,
                    key="comparison_pair_scope",
                )
                pair_cap_map = {"Top 10 pairs": 10, "Top 20 pairs": 20, "All pairs": None}
                max_pairs = pair_cap_map[pair_cap_choice]

                p_col2.write("")
                p_col2.write("")
                if p_col2.button(
                    "Analyze Pairs with Groq",
                    type="primary",
                    key="run_comparison_btn",
                    use_container_width=True,
                ):
                    progress_bar = st.progress(0, text="Starting Groq claim comparison...")

                    def on_compare_progress(current: int, total: int, pair_label: str) -> None:
                        ratio = min(1.0, current / max(1, total))
                        progress_bar.progress(
                            ratio,
                            text=f"Comparing {pair_label} ({current}/{total}) via Groq...",
                        )

                    with st.spinner("Comparing cross-paper claims via Groq..."):
                        comp_res = detect_contradictions(
                            candidate_pairs=pairs,
                            model=st.session_state.selected_groq_model,
                            max_pairs=max_pairs,
                            progress_callback=on_compare_progress,
                        )

                    progress_bar.empty()
                    st.session_state.comparisons = comp_res["comparisons"]
                    st.session_state.generated_report_pdf = None
                    st.session_state.report_summary_text = ""
                    persist_current_session()
                    feedback = [("warning", w) for w in comp_res["warnings"]]
                    for err in comp_res["errors"]:
                        feedback.append(("error", err))
                    if comp_res["comparisons"]:
                        feedback.append(
                            (
                                "success",
                                f"Classified {len(comp_res['comparisons'])} cross-paper comparison(s).",
                            )
                        )
                    st.session_state.comparison_feedback = feedback
                    st.rerun()

    comparisons = st.session_state.comparisons
    if comparisons:
        st.divider()
        st.subheader(f"Comparison Results ({len(comparisons)})")

        c_contra = sum(1 for c in comparisons if c["classification"] == "CONTRADICTION")
        c_pot = sum(1 for c in comparisons if c["classification"] == "POTENTIAL_CONFLICT")
        c_sup = sum(1 for c in comparisons if c["classification"] == "SUPPORT")
        c_neu = sum(1 for c in comparisons if c["classification"] == "NEUTRAL")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Contradictions", c_contra)
        m2.metric("Potential Conflicts", c_pot)
        m3.metric("Supporting", c_sup)
        m4.metric("Neutral", c_neu)

        render_breakdown_bar(c_sup, c_contra, c_pot, c_neu)

        comp_papers = sorted(
            {c["paper_a"] for c in comparisons} | {c["paper_b"] for c in comparisons}
        )
        f_col1, f_col2 = st.columns(2)
        selected_rel = f_col1.selectbox(
            "Filter by Relationship Type",
            options=["All Relationships"] + VALID_CLASSIFICATIONS,
            key="comparison_rel_filter",
        )
        selected_paper = f_col2.selectbox(
            "Filter by Research Paper",
            options=["All Papers"] + comp_papers,
            key="comparison_paper_filter",
        )

        filtered_comparisons = [
            c
            for c in comparisons
            if (selected_rel == "All Relationships" or c["classification"] == selected_rel)
            and (
                selected_paper == "All Papers"
                or c["paper_a"] == selected_paper
                or c["paper_b"] == selected_paper
            )
        ]

        st.caption(
            f"Showing {len(filtered_comparisons)} of {len(comparisons)} comparison(s)."
        )

        if not filtered_comparisons:
            st.info("No comparisons match the selected filters.")
        else:
            for comp in filtered_comparisons:
                render_comparison_card(comp, expand_details=True)

    elif pairs:
        st.divider()
        st.subheader(f"Retrieved Candidate Pairs Preview ({len(pairs)})")
        for pair in pairs:
            ca = pair["claim_a"]
            cb = pair["claim_b"]
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.6rem;">
                        <span class="cs-mono" style="font-weight:700;font-size:0.9rem;color:var(--cs-text);">{escape(str(pair['pair_id']))}</span>
                        <span class="cs-badge cs-badge-info">Cosine Similarity: {pair['similarity_score']:.4f}</span>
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
                                <span class="cs-paper-title">{escape(str(ca['paper_name']))}</span>
                                <span class="cs-page-pill">Page {escape(str(ca['page_number']))} · {escape(str(ca['claim_id']))}</span>
                            </div>
                            <div class="cs-claim-body">{escape(str(ca['claim_text']))}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with c2:
                    st.markdown(
                        f"""
                        <div class="cs-claim-panel">
                            <div class="cs-claim-panel-header">
                                <span class="cs-paper-title">{escape(str(cb['paper_name']))}</span>
                                <span class="cs-page-pill">Page {escape(str(cb['page_number']))} · {escape(str(cb['claim_id']))}</span>
                            </div>
                            <div class="cs-claim-body">{escape(str(cb['claim_text']))}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )


def render_supporting_findings_page() -> None:
    """Render Section 5: Supporting Findings across research papers."""
    st.header("Supporting Findings")
    render_page_subtitle(
        "Review cross-paper claims classified as SUPPORT, where multiple papers provide "
        "consistent or reinforcing evidence with exact page references."
    )

    comparisons = st.session_state.comparisons
    if not comparisons:
        st.info(
            "No comparisons available yet. Run **Contradiction Analysis** first to classify "
            "cross-paper claim pairs."
        )
        return

    supporting = [c for c in comparisons if c.get("classification") == "SUPPORT"]
    if not supporting:
        st.warning("No `SUPPORT` relationships were found in the current comparison results.")
        return

    sup_papers = sorted(
        {c["paper_a"] for c in supporting} | {c["paper_b"] for c in supporting}
    )
    sf_col1, sf_col2 = st.columns([2, 1])
    selected_paper = sf_col1.selectbox(
        "Filter Supporting Findings by Paper",
        options=["All Papers"] + sup_papers,
        key="supporting_paper_filter",
    )

    filtered = [
        c
        for c in supporting
        if selected_paper == "All Papers"
        or c["paper_a"] == selected_paper
        or c["paper_b"] == selected_paper
    ]

    sf_col2.metric("Supporting Relationships Found", len(filtered))
    st.divider()

    for comp in filtered:
        render_comparison_card(comp, expand_details=True)


def render_report_page() -> None:
    """Render Section 6: Research Comparison Report (ReportLab PDF export)."""
    st.header("Research Comparison Report")
    render_page_subtitle(
        "Generate a downloadable, evidence-traceable PDF report containing uploaded papers, "
        "extracted claims, all classified relationships, explanations, experimental conditions, "
        "original page numbers, and an overall research summary."
    )

    papers = st.session_state.uploaded_papers
    claims = st.session_state.extracted_claims
    comparisons = st.session_state.comparisons

    if not papers and not claims and not comparisons:
        st.info(
            "No analysis data available yet. Upload PDFs and run claim extraction and "
            "contradiction analysis first."
        )
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Papers Included", len(papers))
    c2.metric("Claims Included", len(claims))
    c3.metric("Comparisons Included", len(comparisons))

    if not comparisons:
        st.warning(
            "Comparisons have not been run yet. You can still export papers and claims, "
            "or run **Contradiction Analysis** first for a complete comparison report."
        )

    with st.container(border=True):
        st.subheader("Overall Research Summary")

        if not st.session_state.report_summary_text.strip():
            st.session_state.report_summary_text = build_default_summary(
                papers, claims, comparisons
            )

        if comparisons and config.is_groq_configured():
            if st.button("Generate AI Summary (via Groq)", key="generate_ai_summary_btn"):
                with st.spinner("Generating overall research summary via Groq..."):
                    ai_res = generate_ai_research_summary(
                        papers=papers,
                        claims=claims,
                        comparisons=comparisons,
                        model=st.session_state.selected_groq_model,
                    )
                st.session_state.report_summary_text = ai_res["summary"]
                if ai_res["used_ai"]:
                    st.success("Generated AI research summary.")
                elif ai_res["error"]:
                    st.warning(f"Used deterministic summary fallback ({ai_res['error']}).")

        summary_input = st.text_area(
            "Summary text included in the PDF report (editable)",
            key="report_summary_text",
            height=130,
        )

    with st.container(border=True):
        st.subheader("Export PDF Report")
        btn_col1, btn_col2 = st.columns([1, 1])
        if btn_col1.button(
            "Generate PDF Comparison Report",
            type="primary",
            key="build_pdf_report_btn",
            use_container_width=True,
        ):
            with st.spinner("Building PDF comparison report with ReportLab..."):
                report_res = generate_comparison_report_pdf(
                    papers=papers,
                    claims=claims,
                    comparisons=comparisons,
                    overall_summary=summary_input,
                )

            if not report_res["success"]:
                st.error(report_res["error"])
            else:
                st.session_state.generated_report_pdf = {
                    "bytes": report_res["pdf_bytes"],
                    "filename": report_res["filename"],
                }
                st.success(
                    f"PDF report generated ({len(report_res['pdf_bytes']) // 1024} KB). "
                    "Click Download PDF Report to save."
                )

        ready_pdf = st.session_state.generated_report_pdf
        if ready_pdf:
            btn_col2.download_button(
                label="Download PDF Report",
                data=ready_pdf["bytes"],
                file_name=ready_pdf["filename"],
                mime="application/pdf",
                type="primary",
                key="download_pdf_report_btn",
                use_container_width=True,
            )


def render_placeholder_section(title: str, description: str, phase_hint: str) -> None:
    """Render clean placeholder views for sections populated in later phases."""
    st.header(title)
    st.write(description)
    st.info(phase_hint)


# ---------------------------------------------------------------------------
# Main App Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    """Configure and render the CiteSense Streamlit application."""
    st.set_page_config(
        page_title="CiteSense — Research Contradiction Detector",
        page_icon="📄",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    inject_custom_css()
    init_session_state()
    selected_page = render_top_navbar()

    if selected_page == "Home / Dashboard":
        render_home_page()
    elif selected_page == "Upload Research Papers":
        render_upload_page()
    elif selected_page == "Extracted Claims":
        render_claims_page()
    elif selected_page == "Contradiction Analysis":
        render_contradiction_page()
    elif selected_page == "Supporting Findings":
        render_supporting_findings_page()
    elif selected_page == "Research Comparison Report":
        render_report_page()

    render_footer()


if __name__ == "__main__":
    main()
