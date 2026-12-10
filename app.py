"""
app.py — Main Streamlit application for CiteSense.

Phase 2 & 3 implement the 6-section navigation shell, multi-PDF upload with
validation/deduplication, and PyMuPDF page-by-page text extraction + chunking
with strict 1-indexed page number preservation.
"""

import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import streamlit as st

import config
from modules.pdf_processor import extract_text_from_pdf
from modules.text_chunker import chunk_extracted_pages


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
# Session State Helpers
# ---------------------------------------------------------------------------
def sync_extracted_data() -> None:
    """Rebuild flat page and chunk lists from the active uploaded papers."""
    all_pages: List[Dict] = []
    for paper in st.session_state.uploaded_papers:
        all_pages.extend(paper.get("pages", []))

    st.session_state.extracted_pages = all_pages
    st.session_state.text_chunks = chunk_extracted_pages(all_pages)


def init_session_state() -> None:
    """Initialize required Streamlit session state keys safely."""
    config.ensure_directories()

    if "uploaded_papers" not in st.session_state:
        st.session_state.uploaded_papers = []
    if "uploader_key" not in st.session_state:
        st.session_state.uploader_key = 0
    if "upload_feedback" not in st.session_state:
        st.session_state.upload_feedback = []
    if "extracted_pages" not in st.session_state:
        st.session_state.extracted_pages = []
    if "text_chunks" not in st.session_state:
        st.session_state.text_chunks = []
    if "extracted_claims" not in st.session_state:
        st.session_state.extracted_claims = []
    if "comparisons" not in st.session_state:
        st.session_state.comparisons = []


# ---------------------------------------------------------------------------
# Page Renderers
# ---------------------------------------------------------------------------
def render_sidebar() -> str:
    """Render the sidebar navigation and project status summary."""
    with st.sidebar:
        st.title("CiteSense")
        st.caption("Research Paper Contradiction Detector (RAG + NLP)")
        st.divider()

        selected_page = st.radio(
            "Navigation",
            options=NAV_SECTIONS,
            key="nav_section",
        )

        st.divider()
        paper_count = len(st.session_state.uploaded_papers)
        st.metric("Uploaded Papers", f"{paper_count} / {config.MAX_PAPERS}")
        st.caption(
            f"Extracted pages: {len(st.session_state.extracted_pages)} | "
            f"Chunks: {len(st.session_state.text_chunks)}"
        )

        if config.is_groq_configured():
            st.success(f"Groq API configured (`{config.GROQ_MODEL}`)")
        else:
            st.warning("Groq API key not set in `.env` yet.")

    return selected_page


def render_home_page() -> None:
    """Render Section 1: Home / Dashboard."""
    st.header("Home / Dashboard")
    st.write(
        "CiteSense helps researchers compare **2–5 research papers**, extract key "
        "claims with exact page numbers, and detect supporting or contradictory "
        "findings using Retrieval-Augmented Generation (RAG)."
    )

    papers = st.session_state.uploaded_papers
    pages = st.session_state.extracted_pages
    chunks = st.session_state.text_chunks
    claims = st.session_state.extracted_claims
    comparisons = st.session_state.comparisons

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Uploaded Papers", len(papers))
    col2.metric("Extracted Pages / Chunks", f"{len(pages)} / {len(chunks)}")
    col3.metric("Extracted Claims", len(claims))
    col4.metric(
        "Contradictions Found",
        sum(1 for c in comparisons if c.get("classification") == "CONTRADICTION"),
    )

    st.divider()
    st.subheader("Workflow Progress")

    if len(papers) < config.MIN_PAPERS:
        st.info(
            f"Step 1: Go to **Upload Research Papers** and upload at least "
            f"{config.MIN_PAPERS} PDF papers (up to {config.MAX_PAPERS}) to get started."
        )
    else:
        st.success(
            f"{len(papers)} research papers uploaded ({len(pages)} pages extracted into "
            f"{len(chunks)} text chunks). Claim extraction via Groq will be connected in Phase 4."
        )

    with st.expander("System Configuration Overview", expanded=False):
        st.write(f"- **Paper Limit:** {config.MIN_PAPERS} to {config.MAX_PAPERS} PDFs")
        st.write(f"- **Max File Size:** {config.MAX_FILE_SIZE_MB} MB per PDF")
        st.write(f"- **Chunk Size / Overlap:** {config.CHUNK_SIZE} / {config.CHUNK_OVERLAP} chars")
        st.write(f"- **Embedding Model:** `{config.EMBEDDING_MODEL}`")
        st.write(f"- **Similarity Threshold:** `{config.SIMILARITY_THRESHOLD}`")
        st.write(f"- **Groq Model:** `{config.GROQ_MODEL}`")


def render_upload_page() -> None:
    """Render Section 2: Upload Research Papers."""
    st.header("Upload Research Papers")
    st.write(
        f"Upload **{config.MIN_PAPERS} to {config.MAX_PAPERS} research papers** in PDF format "
        f"(maximum {config.MAX_FILE_SIZE_MB} MB per file). Text is extracted page by page using "
        "PyMuPDF while preserving exact source page numbers."
    )

    # Display feedback from the previous upload/removal action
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
                # Remove unusable/scanned/locked file so it doesn't clutter uploads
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
            sync_extracted_data()
            st.session_state.upload_feedback = feedback
            # Reset widget key so processed files aren't re-processed on subsequent reruns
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
            f"{len(st.session_state.text_chunks)} chunks). Ready for claim extraction."
        )

    for idx, paper in enumerate(papers):
        col_name, col_size, col_status, col_action = st.columns([4, 1.5, 2.5, 1.2])
        col_name.write(f"**{idx + 1}. {paper['filename']}**")
        col_size.write(format_file_size(paper["size_bytes"]))
        col_status.write(f"Status: `{paper['status']}`")

        if col_action.button("Remove", key=f"remove_paper_{idx}_{paper['file_hash'][:8]}"):
            removed = st.session_state.uploaded_papers.pop(idx)
            remove_saved_pdf(removed)
            sync_extracted_data()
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
        sync_extracted_data()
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
        initial_sidebar_state="expanded",
    )

    init_session_state()
    selected_page = render_sidebar()

    if selected_page == "Home / Dashboard":
        render_home_page()
    elif selected_page == "Upload Research Papers":
        render_upload_page()
    elif selected_page == "Extracted Claims":
        render_placeholder_section(
            "Extracted Claims",
            "View research claims, experimental findings, datasets, metrics, and source page numbers extracted from your uploaded PDFs.",
            "This section will become active once Groq claim extraction (Phase 4) is implemented.",
        )
    elif selected_page == "Contradiction Analysis":
        render_placeholder_section(
            "Contradiction Analysis",
            "Compare semantically related claims across different papers to inspect contradictions, potential conflicts, and explanations.",
            "This section will become active once embeddings/retrieval (Phase 5) and contradiction detection (Phase 6) are implemented.",
        )
    elif selected_page == "Supporting Findings":
        render_placeholder_section(
            "Supporting Findings",
            "Browse claims where multiple papers agree and reinforce consistent conclusions, complete with source page traceability.",
            "This section will become active once contradiction and support detection (Phase 6) and the dashboard (Phase 7) are implemented.",
        )
    elif selected_page == "Research Comparison Report":
        render_placeholder_section(
            "Research Comparison Report",
            "Generate and download a structured PDF report summarizing uploaded papers, claims, comparisons, and traceable evidence.",
            "This section will become active once ReportLab PDF report generation (Phase 8) is implemented.",
        )


if __name__ == "__main__":
    main()
