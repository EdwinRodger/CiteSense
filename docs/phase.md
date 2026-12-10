# CiteSense — Phased Development Plan

**Project Title:** AI-Powered Research Paper Analysis and Contradiction Detection Using Retrieval-Augmented Generation (RAG) and NLP  
**Source Specification:** [master.md](./master.md)  
**Branching Workflow:** All phases are developed, tested, and committed feature-by-feature on `dev`, and merged into `master` only after user review and approval. Each phase awaits user testing and confirmation before proceeding to the next.

---

## Phase 1: Project Setup
- **Goal:** Establish the project skeleton, Python virtual environment (`venv`), configuration, and environment security.
- **Deliverables:**
  - Folder structure: `modules/`, `prompts/`, `data/uploads/`, `data/database/`, `tests/`
  - `requirements.txt`
  - `.gitignore` (excluding `.env`, `venv/`, `__pycache__/`, uploaded PDFs, local DB files)
  - `.env.example` (template for `GROQ_API_KEY` and `GROQ_MODEL`)
  - `config.py` (centralized settings: paths, Groq config, chunk size/overlap, embedding model, similarity threshold)
- **Verification:** Create `python -m venv venv`, install dependencies, validate `config.py` loading and package imports.

## Phase 2: Streamlit Interface (Shell & Upload UI)
- **Goal:** Build the clean, beginner-friendly Streamlit web UI shell and multi-PDF upload workflow.
- **Deliverables:**
  - `app.py` with navigation across the 6 sections:
    1. Home / Dashboard
    2. Upload Research Papers
    3. Extracted Claims
    4. Contradiction Analysis
    5. Supporting Findings
    6. Research Comparison Report
  - Multi-PDF upload (2–5 files), file type validation, duplicate prevention, file removal, and upload status display.
- **Verification:** Launch Streamlit and verify navigation, upload validation, duplicate checks, and file removal in Chrome.

## Phase 3: PDF Processing & Text Chunking
- **Goal:** Extract text reliably from uploaded PDFs while strictly preserving 1-indexed source page numbers and handling invalid/scanned files.
- **Deliverables:**
  - `modules/pdf_processor.py` (PyMuPDF extraction page-by-page, 1-indexed page numbers, detection of empty/scanned/password-protected/corrupted PDFs)
  - `modules/text_chunker.py` (simple fixed-size/paragraph chunking with small overlap and preserved paper/page metadata)
  - `tests/test_pdf_processor.py`
- **Verification:** Run unit tests covering normal multi-page PDFs, page number accuracy, empty pages, scanned PDFs, and corrupted/invalid inputs.

## Phase 4: Research Claim Extraction
- **Goal:** Extract structured research claims, findings, metrics, datasets, and experimental conditions using the Groq API.
- **Deliverables:**
  - `prompts/extraction_prompt.py`
  - `modules/claim_extractor.py` (Groq SDK integration, structured JSON parsing & schema validation, error/rate-limit handling, strict retention of chunk source page metadata)
  - `tests/test_claim_extraction.py`
- **Verification:** Run unit tests (including JSON validation, error handling, and real Groq API extraction test when `.env` key is configured).

## Phase 5: Embeddings & Semantic Retrieval
- **Goal:** Implement the simple RAG retrieval pipeline locally using Sentence Transformers, NumPy, and scikit-learn.
- **Deliverables:**
  - `modules/embedding_generator.py` (`all-MiniLM-L6-v2` embeddings stored in NumPy arrays)
  - `modules/similarity_search.py` (`cosine_similarity` ranking, configurable similarity threshold, strict exclusion of same-paper claim pairs)
  - `tests/test_similarity_search.py`
- **Verification:** Run unit tests verifying embedding shapes, cosine similarity accuracy, threshold filtering, and cross-paper-only retrieval.

## Phase 6: Contradiction & Support Detection
- **Goal:** Compare semantically retrieved cross-paper claims via Groq and classify relationships with evidence-grounded explanations.
- **Deliverables:**
  - `prompts/comparison_prompt.py`
  - `modules/contradiction_detector.py` classifying into `SUPPORT`, `CONTRADICTION`, `NEUTRAL`, and `POTENTIAL_CONFLICT`, accounting for differing datasets, sample sizes, metrics, and experimental conditions, while preserving source paper names and page numbers.
  - Unit/integration tests for all 4 classification types.
- **Verification:** Verify classification outputs, condition awareness (e.g., different datasets not misclassified as direct contradiction), and source traceability.

## Phase 7: Comparison Dashboard & Persistence
- **Goal:** Connect the full backend pipeline to the Streamlit dashboard and optionally persist analyses in SQLite.
- **Deliverables:**
  - `modules/database.py` (lightweight SQLite persistence via `sqlite3`)
  - Complete interactive Streamlit pages in `app.py`: summary metrics, color-coded visual badges (Red: Contradiction, Green: Support, Orange: Potential Conflict, Grey: Neutral), side-by-side comparisons, relationship & paper filters, expandable explanations, and original source text inspection.
- **Verification:** End-to-end UI testing in Chrome across all 6 navigation sections.

## Phase 8: PDF Comparison Report Generation
- **Goal:** Generate a downloadable, evidence-traceable PDF report summarizing the analysis.
- **Deliverables:**
  - `modules/report_generator.py` using ReportLab (project title, date, uploaded papers, extracted claims, all relationship categories, explanations, experimental conditions, source papers, page numbers, overall summary)
  - Download button wired in the Research Comparison Report section of `app.py`.
- **Verification:** Generate a PDF report, verify file creation and text/metadata integrity, and test download in Chrome.

## Phase 9: End-to-End Testing, Evaluation & Improvements
- **Goal:** Validate the complete workflow, polish UX/error handling, and measure contradiction detection metrics on a manually verified mini-dataset.
- **Deliverables:**
  - Small manually verified evaluation dataset (supporting, contradictory, neutral, and experimental-condition-difference pairs)
  - Evaluation script/results reporting Precision, Recall, and F1-score
  - Bug fixes, UI polish, and verified source/page traceability across the full app.
- **Verification:** Run the full test suite and evaluation script; inspect live app flow in Chrome.

## Phase 10: Documentation & Viva Preparation
- **Goal:** Finalize project documentation and study/viva materials for easy demonstration and explanation.
- **Deliverables:**
  - `README.md` (setup, installation, usage, architecture, RAG workflow, evaluation results, limitations, future enhancements)
  - Viva preparation guide (key concepts, design choices, likely viva questions and answers).
- **Verification:** Final review of documentation, clean repository state, and ready-to-demo checklist.
