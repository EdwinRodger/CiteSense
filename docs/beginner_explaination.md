# CiteSense — Beginner Explanation & Viva Guide

This document is updated incrementally after each phase. It explains every module and file in plain language, why each technology was chosen, how components connect, and common viva questions with clear answers.

---

## Phase 1: Project Setup

### Overview
Phase 1 builds the **foundation and configuration layer** of CiteSense before writing any UI or AI logic. It sets up an isolated Python 3.15 environment, separates folders by responsibility, protects secret API keys, and centralizes adjustable settings in one place.

### Files & What Each One Does

1. **`requirements.txt`**
   - **What it does:** Lists all external Python libraries the project needs (`streamlit`, `pymupdf`, `groq`, `sentence-transformers`, `numpy`, `scikit-learn`, `reportlab`, `python-dotenv`, `pytest`).
   - **Why it is needed:** Anyone setting up the project can install the exact required stack with one command (`pip install -r requirements.txt`).
   - **Input / Output:** Input to `pip`; output is installed packages inside `venv/`.

2. **`.env.example` (and local `.env`)**
   - **What it does:** Defines environment variables such as `GROQ_API_KEY`, `GROQ_MODEL`, `EMBEDDING_MODEL`, and `SIMILARITY_THRESHOLD`.
   - **Why it is needed:** Keeps private API keys out of Python code. `.env.example` acts as a safe template committed to Git, while `.env` holds your real key locally and is ignored by Git.
   - **How it connects:** Read by `config.py` at startup using `python-dotenv`.

3. **`.gitignore`**
   - **What it does:** Tells Git which files and folders should *not* be tracked (`venv/`, `.env`, `__pycache__/`, `.pytest_cache/`, uploaded PDFs, local SQLite databases).
   - **Why it is needed:** Prevents leaking secret keys (`.env`) and avoids bloating the repository with large virtual environment or temporary files.

4. **`config.py`**
   - **What it does:** Loads `.env` and exposes clean Python constants and helper functions used across the entire project:
     - Folder paths: `BASE_DIR`, `DATA_DIR`, `UPLOAD_DIR`, `DATABASE_DIR`, `DATABASE_PATH`
     - `ensure_directories()`: Creates `data/uploads/` and `data/database/` if missing.
     - Groq settings: `GROQ_API_KEY`, `GROQ_MODEL` (default `llama-3.3-70b-versatile`), `GROQ_TEMPERATURE` (`0.1`), `GROQ_MAX_TOKENS` (`2048`).
     - Upload & chunking settings: `MIN_PAPERS` (`2`), `MAX_PAPERS` (`5`), `MAX_FILE_SIZE_MB` (`25`), `CHUNK_SIZE` (`1500`), `CHUNK_OVERLAP` (`200`).
     - Retrieval settings: `EMBEDDING_MODEL` (`all-MiniLM-L6-v2`), `SIMILARITY_THRESHOLD` (`0.55`), `TOP_K_SIMILAR_CLAIMS` (`3`).
     - `is_groq_configured()`: Checks whether a real (non-placeholder) Groq API key is present.
   - **Why it is needed:** Avoids scattering magic numbers or API settings across multiple files.
   - **How it connects:** Imported by `app.py` and every module inside `modules/`.

5. **Folder Skeleton (`modules/`, `prompts/`, `data/`, `tests/`)**
   - `modules/`: Will contain core logic (PDF extraction, chunking, claim extraction, embeddings, similarity search, contradiction detection, SQLite storage, PDF report generation).
   - `prompts/`: Will store LLM prompt templates separately from Python logic so prompts are easy to read and tune.
   - `data/uploads/` & `data/database/`: Store uploaded research PDFs and optional SQLite storage locally.
   - `tests/`: Automated `pytest` verification scripts (`test_phase1_setup.py` verifies all libraries import and `config.py` defaults work).

---

### Important Concepts & Why Technologies Were Selected

- **Virtual Environment (`python -m venv venv`)**: Creates an isolated Python installation inside the project folder so installed library versions do not conflict with other projects on your computer.
- **Environment Variables (`python-dotenv`)**: Industry-standard way to separate configuration/secrets (`.env`) from source code.
- **Modular Architecture**: Splitting UI (`app.py`), config (`config.py`), prompts (`prompts/`), core logic (`modules/`), and tests (`tests/`) makes the project easy to debug and explain.

---

### Likely Viva Questions & Answers (Phase 1)

1. **Q: Why did you use a virtual environment (`venv`) instead of installing packages globally?**  
   **A:** A virtual environment isolates project dependencies and package versions so the app behaves identically across machines and doesn't break other Python projects.

2. **Q: How do you keep your Groq API key secure?**  
   **A:** The key is stored in a local `.env` file loaded via `python-dotenv` inside `config.py`. `.env` is listed in `.gitignore` so it is never committed to Git, while `.env.example` shows teammates which variables are required without revealing secrets.

3. **Q: Why is `GROQ_TEMPERATURE` set low (`0.1`) in `config.py`?**  
   **A:** Lower temperature makes LLM outputs more deterministic and consistent, which is important when extracting structured JSON claims and factual comparisons rather than creative writing.

4. **Q: Why did you choose PyMuPDF, Sentence Transformers (`all-MiniLM-L6-v2`), NumPy/scikit-learn, and Groq instead of a complex framework or vector database?**  
   **A:** For 2–5 research papers, local `all-MiniLM-L6-v2` embeddings with NumPy and `cosine_similarity` are fast, transparent, free of external database setup, and easy to understand and explain in a viva. Groq provides fast inference for structured claim extraction and reasoning without needing to train or host an LLM ourselves.

5. **Q: What happens if a library warns about `DeprecationWarning` on Python 3.15 (like PyMuPDF's `typing.ByteString`)?**  
   **A:** A `DeprecationWarning` means the library works today on Python 3.15, while Python is giving advance notice that an internal type alias will be removed in Python 3.17. All tests still pass cleanly.


---

## Phase 2: Streamlit Interface (Shell & Multi-PDF Upload)

### Overview
Phase 2 creates the user-facing web interface in `app.py` using **Streamlit**. It provides a clean 6-section sidebar navigation layout and a robust multi-PDF upload manager for 2–5 research papers, validating file types, detecting duplicates, and managing uploaded files safely on disk and in `st.session_state`.

### Files & What Each One Does

1. **`app.py`**
   - **What it does:** Serves as the main Streamlit entry point and renders the 6 application views:
     1. `Home / Dashboard` — Overview metrics (`Uploaded Papers`, `Extracted Claims`, `Claim Comparisons`, `Contradictions Found`), workflow status, and system configuration summary.
     2. `Upload Research Papers` — Multi-PDF uploader (`st.file_uploader`), validation feedback, list of uploaded papers with file size and status, individual **Remove** buttons, and **Clear All Uploaded Papers**.
     3. `Extracted Claims`, `Contradiction Analysis`, `Supporting Findings`, `Research Comparison Report` — Clean placeholder sections ready to connect to backend modules in Phases 3–8.
   - **Key Helper Functions:**
     - `compute_file_hash(file_bytes)`: Calculates a SHA-256 fingerprint of a file's bytes so identical PDFs are caught even if renamed.
     - `sanitize_filename(filename)`: Strips directory paths (`../`) using `pathlib.Path.name` to prevent unsafe file writes.
     - `validate_pdf_upload(...)`: Enforces the 2–5 paper maximum (`config.MAX_PAPERS`), `.pdf` extension, non-empty content, max size (`config.MAX_FILE_SIZE_MB`), `%PDF-` magic header bytes, and duplicate filename/hash checks.
     - `save_uploaded_pdf(...)` & `remove_saved_pdf(...)`: Saves valid PDFs to `data/uploads/` and cleans them up when removed.
     - `init_session_state()`: Initializes `uploaded_papers`, `uploader_key`, `upload_feedback`, `extracted_claims`, and `comparisons` so data persists across Streamlit reruns.
   - **Why it is needed:** Streamlit reruns the Python script top-to-bottom on every user interaction, so `st.session_state` and explicit validation helpers keep state predictable and prevent duplicate or broken uploads.
   - **How it connects:** Reads configuration limits and Groq status from `config.py` (`MIN_PAPERS`, `MAX_PAPERS`, `MAX_FILE_SIZE_MB`, `UPLOAD_DIR`, `is_groq_configured()`).

2. **`tests/test_app_phase2.py`**
   - **What it does:** Automated tests covering both pure validation functions (`validate_pdf_upload`, `save_uploaded_pdf`, `remove_saved_pdf`) and headless Streamlit UI navigation/upload behavior using `streamlit.testing.v1.AppTest`.

---

### Important Concepts & Design Choices

- **Streamlit Execution Model (`st.session_state` + `st.rerun()`)**: Every button click or upload reruns `app.py`. Storing the paper list in `st.session_state.uploaded_papers` preserves uploads across page switches, and incrementing `uploader_key` resets `st.file_uploader` cleanly after uploads, removals, or clearing all papers so previously selected files are not re-ingested on rerun.
- **Magic Bytes Check (`%PDF-`)**: Checking only `.pdf` in the filename can be fooled by renaming a `.txt` file to `notes.pdf`. Inspecting the first 1024 bytes for `%PDF-` catches fake or header-corrupted files before PDF parsing.
- **Content Hashing (SHA-256)**: Prevents the user from accidentally uploading the exact same paper twice under two different filenames (e.g., `paper.pdf` and `paper_copy.pdf`).

---

### Likely Viva Questions & Answers (Phase 2)

1. **Q: Why did you choose Streamlit for the frontend instead of React or Flask?**  
   **A:** Streamlit lets us build a clean, interactive Python data/AI dashboard rapidly without maintaining separate JavaScript, HTML/CSS, and REST API codebases—keeping the college project simple and focused on RAG and NLP.

2. **Q: How do you prevent duplicate PDFs even if a user renames the file?**  
   **A:** Besides comparing filenames case-insensitively, `compute_file_hash()` computes a SHA-256 hash of the raw PDF bytes and rejects any upload whose hash already exists in `uploaded_papers`.

3. **Q: Why check for `%PDF-` in the file bytes when `st.file_uploader` already has `type=["pdf"]`?**  
   **A:** Browser file-extension filters only inspect the filename extension. Checking the `%PDF-` header verifies the file actually starts with a valid PDF signature before saving it.

4. **Q: Why do you increment `uploader_key` when adding, removing, or clearing papers?**  
   **A:** In Streamlit, `st.file_uploader` retains its selected files across reruns under the same widget key. Changing the key cleanly clears the widget after processing so removed or cleared files do not get re-uploaded automatically on the next rerun.

5. **Q: How did you test the Streamlit UI automatically?**  
   **A:** Using Streamlit's built-in `streamlit.testing.v1.AppTest` in `pytest` to verify all 6 navigation sections and upload/remove/clear flows headlessly, followed by live verification in Chrome.


---

## Phase 3: PDF Processing & Text Chunking

### Overview
Phase 3 implements the document ingestion pipeline: reading uploaded PDFs page by page with **PyMuPDF**, strictly preserving original **1-indexed page numbers**, gracefully rejecting scanned/password-protected/corrupted PDFs, and splitting extracted text into overlapping chunks with source metadata intact.

### Files & What Each One Does

1. **`modules/pdf_processor.py`**
   - **What it does:** Extracts text page by page from PDFs using `import pymupdf`.
   - **Key Functions:**
     - `clean_page_text(raw_text)`: Trims trailing spaces and collapses excessive blank lines while keeping paragraphs readable.
     - `extract_text_from_pdf(file_path, paper_name=None)`:
       - Opens the PDF safely and handles `FileNotFoundError`, `pymupdf.EmptyFileError`, `pymupdf.FileDataError`, and `RuntimeError`.
       - Checks `doc.needs_pass` (and tries empty user password `doc.authenticate("")`) so password-protected PDFs show a friendly error instead of crashing.
       - Warns when a large PDF (> 100 pages) is uploaded.
       - Loops over every page (`page_number = page_index + 1`), keeping human-readable 1-based page numbers directly from PDF page indices.
       - Tracks empty/image-only pages (`empty_pages`) and skips them from text extraction while emitting a clear warning.
       - Detects fully scanned PDFs (`is_scanned=True` when 0 pages have extractable text) and explains that OCR is not supported in the initial version.
     - `extract_multiple_pdfs(paper_records)`: Helper to run extraction across multiple uploaded paper records and aggregate pages, warnings, and errors.
   - **Why it is needed:** Downstream RAG and contradiction detection must never guess or invent page numbers—every piece of text must trace back to an exact paper name and page number.
   - **Input / Output:** Input is a PDF file path; output is a structured dictionary containing `pages` (`paper_name`, `page_number`, `text`, `char_count`), `empty_pages`, `warnings`, `is_scanned`, and `error`.

2. **`modules/text_chunker.py`**
   - **What it does:** Splits long page texts into manageable overlapping chunks (`config.CHUNK_SIZE = 1500`, `config.CHUNK_OVERLAP = 200`).
   - **Key Functions:**
     - `split_text_into_chunks(text, chunk_size, chunk_overlap)`: Uses a simple sliding character window that breaks on whitespace/newlines near the chunk boundary whenever possible so words aren't cut in half.
     - `chunk_extracted_pages(pages, chunk_size, chunk_overlap)`: Converts page dicts into chunk dicts (`chunk_id`, `paper_name`, `page_number`, `chunk_index`, `text`, `char_count`), preserving source metadata on every chunk.
   - **Why it is needed:** LLMs and embedding models work best on focused, medium-sized chunks rather than entire multi-page documents dumped at once. Overlap prevents important sentences from being cut off at chunk boundaries.

3. **`app.py` (Phase 3 Integration)**
   - Automatically extracts text via `extract_text_from_pdf` right when PDFs are uploaded, rejects scanned/password-protected/corrupted PDFs with clear error messages, syncs `extracted_pages` and `text_chunks` via `sync_extracted_data()` whenever papers are added/removed/cleared, and provides an **"Inspect Extracted Pages & Text Chunks"** expander with a paper filter.

4. **`tests/test_pdf_processor.py`**
   - Verifies multi-page extraction and 1-indexed page numbers, skipping empty pages, scanned PDF detection, AES-256 password-protected PDF rejection, corrupted/empty/missing file handling, batch extraction, chunk overlap, and metadata preservation.

---

### Important Concepts & Why Technologies Were Selected

- **PyMuPDF (`import pymupdf`)**: Chosen over heavier OCR/PDF suites because it is fast, lightweight, accurate on academic PDFs, and gives direct page-by-page text access and encryption checks (`doc.needs_pass`).
- **1-Indexed Source Traceability**: By recording `page_number = page_index + 1` during extraction and copying `paper_name` + `page_number` onto every chunk, later LLM prompts never have to guess page numbers.
- **Overlapping Fixed-Size Chunking**: Simple, deterministic, and easy to explain—each chunk stays within `CHUNK_SIZE` characters while `CHUNK_OVERLAP` preserves context across boundaries.

---

### Likely Viva Questions & Answers (Phase 3)

1. **Q: How do you ensure page numbers are always accurate and never hallucinated by the AI?**  
   **A:** Page numbers are recorded deterministically from PyMuPDF's PDF page index (`page_index + 1`) during extraction and attached as metadata to every page and text chunk. The LLM is never asked to guess page numbers.

2. **Q: What happens if a user uploads a scanned PDF (only images, no selectable text)?**  
   **A:** PyMuPDF returns empty text on every page. `extract_text_from_pdf()` detects `len(extracted_pages) == 0`, sets `is_scanned = True`, and shows a clear message stating that OCR is not supported in the initial version.

3. **Q: Why do you use overlap between text chunks (`CHUNK_OVERLAP = 200`)?**  
   **A:** If a research claim or numerical result sits right at the end of one chunk, splitting without overlap could cut off its condition or metric. A 200-character overlap preserves boundary context.

4. **Q: Why do you split text *within* each page rather than merging all pages together before chunking?**  
   **A:** Chunking per page guarantees every chunk belongs to one exact `page_number`, keeping source citations unambiguous.


---

## Phase 4: Research Claim Extraction (Groq API)

### Overview
Phase 4 integrates the **Groq API** (`groq` Python SDK) to extract structured research claims, objectives, experimental findings, numerical results, datasets, evaluation metrics, and experimental conditions from the text chunks created in Phase 3. Every extracted claim strictly inherits its `paper_name`, `page_number`, and `source_text` directly from the PDF chunk metadata.

### Files & What Each One Does

1. **`prompts/extraction_prompt.py`**
   - **What it does:** Defines `CLAIM_CATEGORIES`, `EXTRACTION_SYSTEM_PROMPT`, and `build_extraction_user_prompt(paper_name, page_number, chunk_text)`.
   - **Why it is needed:** Separating prompts from Python execution logic makes prompts easy to inspect, explain, and refine without touching API error-handling code.
   - **Key Rules in Prompt:** Instructs Groq to return ONLY valid JSON (`{"claims": [...]}`), extract only facts explicitly present in the chunk, and return an empty list for boilerplate or bibliography chunks.

2. **`modules/claim_extractor.py`**
   - **What it does:** Sends chunks to Groq with `response_format={"type": "json_object"}`, validates the returned JSON, handles errors/rate limits, and builds clean claim records.
   - **Key Functions:**
     - `get_groq_client()`: Validates that `GROQ_API_KEY` is configured and initializes `Groq`.
     - `parse_and_validate_claims_json(...)`: Parses JSON safely (even stripping accidental markdown code fences), checks types/keys, normalizes `claim_category`, fills `"Not specified"` for missing optional fields, and attaches deterministic Python metadata (`paper_name`, `page_number`, `source_text`).
     - `extract_claims_from_chunk(...)`: Calls `client.chat.completions.create(...)` with retry/backoff for `groq.RateLimitError`, plus clear error messages for `AuthenticationError`, `NotFoundError` (unavailable/deprecated models), `APIConnectionError`, and invalid JSON.
     - `extract_claims_from_chunks(...)`: Iterates across chunks with an optional per-paper chunk cap and progress callback, deduplicates identical claims on the same paper/page, and assigns sequential IDs (`CLM-001`, `CLM-002`, ...).

3. **`config.py` & `.env.example` (Model Availability Update)**
   - Updated the default `GROQ_MODEL` to `openai/gpt-oss-120b` and added `SUPPORTED_GROQ_MODELS` (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`) after live API testing showed `llama-3.3-70b-versatile` returned `404 model_not_found`.

4. **`app.py` (Phase 4 Integration)**
   - Added a **Groq Model** selector in the sidebar (auto-falling back safely to `openai/gpt-oss-120b` if `.env` references an unavailable model).
   - Built the **Extracted Claims** page (`render_claims_page()`) with chunk-scope selection, live progress bar, Paper & Category filters, and expandable **"View Original Source Evidence"** panels showing the exact quote and raw chunk text.

5. **`tests/test_claim_extraction.py`**
   - Covers missing API keys, JSON schema validation & normalization, malformed JSON handling, rate-limit/auth/404 error handling, deduplication, live Groq API extraction, and Streamlit `AppTest` UI rendering.

---

### Important Concepts & Why Technologies Were Selected

- **Groq JSON Object Mode (`response_format={"type": "json_object"}`)**: Ensures Groq returns syntactically valid JSON across supported models, which our Python validator then checks field-by-field before accepting.
- **Zero Page-Number Hallucination**: The LLM is never trusted to generate page numbers; `page_number` is copied directly from each input chunk's PyMuPDF metadata.
- **Configurable Model Selection**: Defining `GROQ_MODEL` in `.env` / `config.py` and the sidebar lets us switch immediately whenever Groq updates or deprecates models.

---

### Likely Viva Questions & Answers (Phase 4)

1. **Q: Why use `response_format={"type": "json_object"}` and also validate the JSON in Python?**  
   **A:** JSON mode guarantees valid JSON syntax, while Python validation (`parse_and_validate_claims_json`) verifies required fields (`claims`, `claim_text`), normalizes categories, and prevents crashes if the model omits an optional field.

2. **Q: How do you prevent the LLM from hallucinating page numbers or source citations?**  
   **A:** We pass each single-page chunk along with its PyMuPDF `page_number` and `paper_name`, and attach `paper_name`, `page_number`, and `source_text` deterministically in Python after parsing the LLM response.

3. **Q: What happens if a Groq model becomes unavailable or you hit a rate limit?**  
   **A:** `NotFoundError` displays a clear message guiding the user to update `GROQ_MODEL` (or select another active model in the sidebar), and `RateLimitError` retries briefly with backoff before stopping cleanly while keeping any claims extracted so far.

4. **Q: Why do you cap or allow choosing how many chunks per paper to analyze?**  
   **A:** Full research papers can have 50–100+ chunks. Letting users pick a smaller cap (e.g., 5 or 15 chunks) makes demos fast and avoids hitting free-tier token-per-minute limits, while `"All chunks"` remains available for complete analysis.


---

## Phase 5: Embeddings & Semantic Retrieval (RAG Retrieval Layer)

### Overview
Phase 5 builds the local semantic retrieval layer of our RAG pipeline. Instead of sending every possible claim pair from 2–5 papers to the LLM (which is slow, expensive, and compares unrelated topics), we convert extracted claims into dense numeric vectors using **Sentence Transformers (`all-MiniLM-L6-v2`)**, store them in **NumPy** arrays, compute **cosine similarity** with **scikit-learn**, and retrieve only the most semantically related cross-paper claim pairs above a configurable threshold.

Also included before Phase 5: improved the Phase 4 extraction progress bar (`detailed_progress_callback`) to display per-paper chunk progress alongside the overall progress (`Analyzing '<paper>': chunk X/Y (overall A/B)...`), and made the sidebar `Claims` count refresh immediately after extraction.

### Files & What Each One Does

1. **`modules/embedding_generator.py`**
   - **What it does:** Loads and caches the pretrained `all-MiniLM-L6-v2` model locally and converts extracted claims into 384-dimensional L2-normalized NumPy vectors.
   - **Key Functions:**
     - `load_embedding_model()`: Caches the `SentenceTransformer` instance in `_MODEL_CACHE` so the model is only loaded once per session.
     - `build_claim_embedding_text(claim)`: Combines `claim_text` with `dataset` and `evaluation_metric` (when specified) so claims studying the same datasets/metrics align more strongly.
     - `generate_claim_embeddings(claims)`: Validates non-empty claims, encodes texts via `model.encode(..., normalize_embeddings=True, convert_to_numpy=True)`, and returns a float32 NumPy matrix of shape `(N, 384)` with clear error handling.

2. **`modules/similarity_search.py`**
   - **What it does:** Finds semantically related claim pairs across *different* research papers.
   - **Key Functions:**
     - `compute_similarity_matrix(embeddings)`: Validates a 2D NumPy array and computes pairwise scores via `sklearn.metrics.pairwise.cosine_similarity`.
     - `find_similar_cross_paper_claims(claims, embeddings, similarity_threshold, top_k)`:
       - Strictly skips pairs where `claim_a["paper_name"] == claim_b["paper_name"]` (same-paper claims are never paired).
       - Keeps only pairs with `cosine_similarity >= similarity_threshold` (default `0.55`).
       - Keeps up to `top_k` best matches per claim (default `3`), deduplicates symmetric pairs `(A, B)` and `(B, A)`, sorts strongest matches first, and assigns `PAIR-001`, `PAIR-002`, ... IDs.

3. **`app.py` (Phase 5 Integration)**
   - Added `render_contradiction_page()` under **Contradiction Analysis** with a live **Cosine Similarity Threshold** slider, **Top-K per Claim** input, **Find Similar Cross-Paper Claims** button, and side-by-side preview cards for retrieved candidate pairs (`PAIR-001`, similarity score, paper names, and page numbers).

4. **`tests/test_similarity_search.py`**
   - Tests embedding text construction, empty/invalid input error handling, strict same-paper exclusion, threshold & top-k filtering, symmetric pair deduplication, real `all-MiniLM-L6-v2` `(4, 384)` normalized embeddings, and Streamlit `AppTest` UI retrieval.

---

### Important Concepts & Why Technologies Were Selected

- **Sentence Embeddings (`all-MiniLM-L6-v2`)**: Maps sentences with similar meaning (e.g., *"Random Forest beats SVM"* and *"SVM outperforms Random Forest"*) close together in 384-dimensional vector space even when exact wording differs.
- **Cosine Similarity (`sklearn.metrics.pairwise.cosine_similarity`)**: Measures the angle between two embedding vectors (`-1` to `1`, typically `0` to `1` for sentence embeddings). A higher score means the two claims talk about the same topic/entities.
- **Why NumPy + scikit-learn instead of FAISS/ChromaDB?**: For 2–5 research papers (~20–200 claims), an in-memory NumPy array + `cosine_similarity` computes in milliseconds, requires zero database server setup, and is transparent to inspect and explain in a viva.
- **Why Exclude Same-Paper Claims?**: Comparing two claims from the same paper does not detect cross-paper disagreements and wastes LLM calls.

---

### Likely Viva Questions & Answers (Phase 5)

1. **Q: Why use embeddings and cosine similarity before calling the Groq LLM?**  
   **A:** Comparing every claim against every other claim from other papers grows quadratically ($O(n^2)$) and compares unrelated sentences (like GPU memory vs accuracy). Embeddings + cosine similarity filter down to only topically related pairs before calling Groq.

2. **Q: Why does a high cosine similarity score NOT mean two claims agree?**  
   **A:** Cosine similarity measures *topical relatedness*, not logical agreement. *"Algorithm X beats Y on UCI"* and *"Algorithm Y beats X on UCI"* have very high cosine similarity because they share the same entities and topic—which is why we retrieve them and let the Phase 6 LLM classify `SUPPORT` vs `CONTRADICTION`.

3. **Q: What does `normalize_embeddings=True` do?**  
   **A:** It scales every embedding vector to unit L2 length (`||v|| = 1.0`), making cosine similarity mathematically cleaner and equivalent to a dot product.

4. **Q: Why did you avoid FAISS or ChromaDB?**  
   **A:** For 2–5 papers, NumPy + `cosine_similarity` handles retrieval in milliseconds with minimal dependencies and straightforward, viva-friendly code.


---

## Phase 6: Contradiction & Support Detection

### Overview
Phase 6 completes the reasoning stage of the RAG pipeline. Given the semantically related cross-paper claim pairs retrieved in Phase 5, **Groq** evaluates each pair's claims alongside their datasets, evaluation metrics, and experimental conditions, classifying the relationship into `SUPPORT`, `CONTRADICTION`, `POTENTIAL_CONFLICT`, or `NEUTRAL` while preserving exact paper names and page numbers.

### Files & What Each One Does

1. **`prompts/comparison_prompt.py`**
   - **What it does:** Defines `VALID_CLASSIFICATIONS`, `COMPARISON_SYSTEM_PROMPT`, and `build_comparison_user_prompt(claim_a, claim_b, similarity_score)`.
   - **Why it is needed:** Instructs the LLM to distinguish between a *genuine* contradiction (opposing conclusions under comparable conditions) and a `POTENTIAL_CONFLICT` or `NEUTRAL` outcome caused by different datasets, sample sizes, evaluation metrics, or hyperparameter tuning.

2. **`modules/contradiction_detector.py`**
   - **What it does:** Sends retrieved cross-paper pairs to Groq in JSON mode, validates the comparison output, handles errors/rate limits, and preserves source traceability.
   - **Key Functions:**
     - `parse_and_validate_comparison_json(raw_response, pair)`: Parses JSON safely, normalizes `classification` to one of the 4 valid labels (defaulting unknown labels to `NEUTRAL`), clamps `confidence_score` to `[0.0, 1.0]`, and attaches `paper_a`, `paper_b`, `page_a`, `page_b`, `claim_a`, and `claim_b` directly from the input pair (never generated by the LLM).
     - `compare_claim_pair(pair, ...)`: Enforces the same-paper guard (`paper_a != paper_b`), calls Groq with retries on `RateLimitError`, and handles `AuthenticationError`, `NotFoundError`, and connection errors cleanly.
     - `detect_contradictions(candidate_pairs, ..., max_pairs, progress_callback)`: Compares pairs sequentially with progress updates, assigns `CMP-001`, `CMP-002`, ... IDs, and keeps partial results if interrupted.

3. **`app.py` (Phase 6 Integration)**
   - Updated **Contradiction Analysis** (`render_contradiction_page()`) into a clear two-step workflow:
     - **Step 1:** Retrieve semantically similar cross-paper pairs (`Find Similar Cross-Paper Claims`).
     - **Step 2:** Classify pairs via Groq (`Analyze Pairs with Groq`) with a pair-cap selector and live progress bar.
   - Displays summary metrics (`Contradictions`, `Potential Conflicts`, `Supporting`, `Neutral`) and color-coded `st.badge` cards (`red`, `green`, `orange`, `grey`) with side-by-side claims, page numbers, explanation, experimental conditions compared, and a reminder that `confidence_score` is a heuristic indicator, not a calibrated probability.

4. **`tests/test_contradiction_detector.py`**
   - Tests JSON validation/normalization, confidence clamping, same-paper rejection, rate-limit handling, batch comparison, live 4-class Groq classification (verifying different datasets are NOT blindly marked `CONTRADICTION`), and Streamlit `AppTest` integration.

---

### Important Concepts & Why Design Choices Were Made

- **4-Class Taxonomy (`SUPPORT`, `CONTRADICTION`, `POTENTIAL_CONFLICT`, `NEUTRAL`)**: Binary Agree/Disagree classifiers falsely flag legitimate differences across benchmarks (e.g., 95% on Dataset A vs 82% on Dataset B) as contradictions. Adding `POTENTIAL_CONFLICT` captures apparent disagreements where experimental setups differ.
- **Heuristic Confidence Score**: LLMs do not output mathematically calibrated probabilities; showing `Model Confidence Indicator (heuristic score, not a calibrated probability)` keeps interpretation honest for users and viva examiners.
- **Strict Source Traceability**: Paper names and page numbers are never generated or rewritten by the comparison prompt—they are passed through unchanged from PyMuPDF's original extraction metadata.

---

### Likely Viva Questions & Answers (Phase 6)

1. **Q: How does your system avoid false contradictions when two papers report different numbers?**  
   **A:** Both claims' `dataset`, `evaluation_metric`, and `experimental_conditions` are passed into the comparison prompt, which explicitly checks for differing datasets, tuning, sample sizes, or metrics before allowing `CONTRADICTION`, preferring `POTENTIAL_CONFLICT` or `NEUTRAL` when setups differ.

2. **Q: What is the difference between `CONTRADICTION` and `POTENTIAL_CONFLICT`?**  
   **A:** `CONTRADICTION` means opposing findings under compatible conditions (same dataset/metric/setup), whereas `POTENTIAL_CONFLICT` means the findings appear opposed but differing conditions or missing context prevent confirming a direct contradiction.

3. **Q: Should the LLM's `confidence_score` be treated as a true statistical probability?**  
   **A:** No. It is a heuristic self-assessment indicator from the LLM, not a calibrated probability, and is labeled accordingly in the UI.


---

## Phase 7: Comparison Dashboard & Persistence

### Overview
Phase 7 ties the entire pipeline into a cohesive, interactive Streamlit dashboard and adds lightweight local persistence using Python's built-in **`sqlite3`** module so uploaded papers, extracted claims, and comparison results survive browser refreshes.

### Files & What Each One Does

1. **`modules/database.py`**
   - **What it does:** Manages local SQLite storage in `data/database/citesense.db` using standard `sqlite3` (no ORMs or external database servers).
   - **Key Functions:**
     - `init_database()`: Creates `papers`, `claims`, `comparisons`, and `app_meta` tables if they do not exist.
     - `save_analysis_session(papers, claims, comparisons)`: Atomically saves the current session snapshot in one SQLite transaction and records the UTC save timestamp (`saved_at`).
     - `load_analysis_session()`: Restores saved papers, claims, and comparisons on app startup.
     - `clear_analysis_session()`: Clears database records cleanly when the user removes or resets uploaded papers.

2. **`app.py` (Phase 7 Integration)**
   - **Session Persistence:** Automatically restores the latest SQLite snapshot on fresh startup (`init_session_state()`) and saves updates whenever papers, claims, or comparisons change (`persist_current_session()`).
   - **Home / Dashboard (`render_home_page()`):** Displays all 7 key metrics (`Uploaded Papers`, `Extracted Claims`, `Claim Comparisons`, `Supporting (Green)`, `Contradictions (Red)`, `Potential Conflicts (Orange)`, `Neutral (Grey)`), workflow progress, highlighted `CONTRADICTION` / `POTENTIAL_CONFLICT` cards, and a **Reset Saved Session** action.
   - **Reusable Comparison Card (`render_comparison_card()`):** Shows color-coded `st.badge` indicators (`red`, `green`, `orange`, `grey`), side-by-side Claim A & Claim B with paper names, original page numbers, dataset/metric captions, and an expandable **"Explanation & Original Source Evidence"** drawer displaying both papers' raw extracted text.
   - **Contradiction Analysis (`render_contradiction_page()`):** Added **Filter by Relationship Type** and **Filter by Research Paper** controls.
   - **Supporting Findings (`render_supporting_findings_page()`):** Dedicated page filtering `SUPPORT` comparisons with a paper filter and full source traceability.

3. **`tests/conftest.py` & `tests/test_database_and_dashboard.py`**
   - `conftest.py` isolates `config.DATABASE_PATH` to a temporary directory during `pytest` runs so tests never overwrite real user sessions.
   - `test_database_and_dashboard.py` tests SQLite save/load/clear roundtrips, Dashboard metrics, Relationship/Paper filters, Supporting Findings, and automatic SQLite restore via `AppTest`.

---

### Important Concepts & Why Design Choices Were Selected

- **Built-in `sqlite3` vs External DB**: Python ships with `sqlite3` out of the box—requiring zero extra servers, credentials, or ORM complexity—making persistence easy to demonstrate and explain.
- **Session Snapshot Model**: Replacing the active session tables atomically inside a `with conn:` transaction prevents partial writes or mismatched papers/claims after edits or removals.
- **Source Inspection Drawer**: Allowing users to expand original extracted text alongside every comparison directly satisfies source traceability requirements without cluttering the side-by-side layout.

---

### Likely Viva Questions & Answers (Phase 7)

1. **Q: Why did you use SQLite with `sqlite3` instead of PostgreSQL, MongoDB, or SQLAlchemy?**  
   **A:** A college minor project analyzing 2–5 PDFs does not need a separate database server or heavy ORM. SQLite is serverless, built into Python, stores everything in one portable `.db` file, and uses clean, readable SQL queries.

2. **Q: How does the app preserve user results if the browser tab is refreshed?**  
   **A:** Every time papers are uploaded, claims are extracted, or comparisons are classified, `persist_current_session()` writes a snapshot to `citesense.db`. On a fresh browser load, `init_session_state()` calls `load_analysis_session()` to restore the session automatically.

3. **Q: How do you prevent automated tests from corrupting the user's real SQLite database?**  
   **A:** An `autouse` fixture in `tests/conftest.py` redirects `config.DATABASE_PATH` to pytest's temporary folder (`tmp_path`) for every test run.


---

## Phase 8: PDF Comparison Report Generation (ReportLab)

### Overview
Phase 8 adds downloadable, evidence-traceable PDF comparison reports using **ReportLab**. Researchers can optionally generate an AI-synthesized overall summary via Groq (with a deterministic fallback), review or edit the summary, build the formatted PDF in memory, and download it directly from the Streamlit interface.

### Files & What Each One Does

1. **`modules/report_generator.py`**
   - **What it does:** Builds multi-page structured PDF reports using ReportLab Platypus (`SimpleDocTemplate`, `Paragraph`, `Table`, `TableStyle`).
   - **Key Functions:**
     - `_safe_text(value)`: Uses `xml.sax.saxutils.escape` on all dynamic strings before passing them to ReportLab `Paragraph` objects so mathematical symbols (`<`, `>`, `&`) in scientific claims never break XML parsing.
     - `build_default_summary(papers, claims, comparisons)`: Generates an instant, factual summary count without needing an API call.
     - `generate_ai_research_summary(papers, claims, comparisons)`: Optionally asks Groq to synthesize a concise 4–5 sentence academic overview based strictly on the comparison findings, falling back cleanly to `build_default_summary` on errors.
     - `generate_comparison_report_pdf(...)`: Renders all 13 required sections (Project title, Analysis date, Overall research summary + metrics table, Uploaded research papers, Contradictory relationships, Potential conflicts, Supporting relationships, Neutral relationships, Explanations, Experimental-condition comparisons, Source paper names, Original page numbers, and Extracted claims) into PDF bytes (`io.BytesIO`) and optionally writes to disk.

2. **`app.py` (Phase 8 Integration)**
   - Built `render_report_page()` for **Research Comparison Report**:
     - Shows included paper, claim, and comparison counts.
     - Provides **Generate AI Summary (via Groq)** plus an editable **Overall Research Summary** text area.
     - Provides **Generate PDF Comparison Report** and **Download PDF Report** (`st.download_button`) buttons.
     - Clears stale generated PDFs automatically whenever uploaded papers, extracted claims, or comparisons change.

3. **`tests/test_report_generator.py`**
   - Tests empty-input rejection, ReportLab XML escaping (`< 500ms`, `>`, `&`), PyMuPDF verification that generated PDFs contain all relationship sections, source papers, and exact page numbers, and Streamlit `AppTest` PDF export flow.

---

### Important Concepts & Why Design Choices Were Selected

- **ReportLab Platypus (`SimpleDocTemplate` + `Table` + `Paragraph`)**: Handles automatic text wrapping inside table cells and repeating header rows (`repeatRows=1`) across multi-page reports, which low-level canvas drawing (`canvas.drawString`) does not handle automatically.
- **XML Entity Escaping (`xml.sax.saxutils.escape`)**: Because ReportLab `Paragraph` parses inline markup tags like `<b>` and `<br/>`, unescaped `<` or `&` characters in academic text (e.g., `n < 500` or `A & B`) would otherwise raise parser errors.
- **In-Memory `BytesIO` Generation**: Generating the PDF into `io.BytesIO` feeds `st.download_button` directly without leaving temporary report files cluttered on disk.

---

### Likely Viva Questions & Answers (Phase 8)

1. **Q: Why did you choose ReportLab Platypus (`SimpleDocTemplate`) instead of drawing manually with `reportlab.pdfgen.canvas`?**  
   **A:** Platypus manages page breaks, multi-line paragraph wrapping inside tables, and repeating table headers automatically—critical when claim texts and explanations have variable lengths.

2. **Q: What special problem can happen when putting research text into ReportLab `Paragraph` elements, and how did you prevent it?**  
   **A:** Research papers frequently include `<`, `>`, and `&` symbols (such as `< 500 samples` or `p < 0.05`). ReportLab interprets `<...>` as XML tags, so we sanitize every dynamic field using `xml.sax.saxutils.escape()`.

3. **Q: How does the PDF report preserve source traceability?**  
   **A:** Every comparison table and extracted claim row explicitly prints the original PDF filename, 1-indexed `Page N`, experimental conditions, and verbatim evidence quote directly from our validated metadata.


---

## Phase 9: End-to-End Testing, Evaluation & Improvements

### Overview
Phase 9 stress-tested CiteSense across combinations of the 5 real machine-learning research papers in `data/pdfs/`, measured contradiction detection quantitatively on a 12-pair manually verified evaluation dataset using Precision, Recall, and F1-score, and resolved real-world edge cases discovered during testing.

### Real-World Improvements Made
1. **Model-Safe Completion Parameters (`build_completion_kwargs` in `modules/claim_extractor.py`, shared with `modules/contradiction_detector.py`):**
   - Testing dense academic PDFs revealed that `gpt-oss` reasoning models could hit `max completion tokens reached` (`json_validate_failed`) when reasoning tokens consumed the budget, while `qwen/qwen3.8-27b` enforces a `1,000` output-tokens-per-minute cap.
   - Added a shared helper `build_completion_kwargs(model)` that sets `reasoning_effort="low"` on `gpt-oss` models with `max_tokens=2048`, and caps `max_tokens=900` for `qwen` models—eliminating truncation/validation errors and reducing daily token consumption.
2. **Fast-Fail TPD Rate Limit & JSON Retry Handling:**
   - Added automatic retry on transient `BadRequestError` (`json_validate_failed`).
   - Added detection for daily token-per-day (`TPD`) limits so the app fails fast with a helpful tip to switch models in the sidebar instead of wasting time on short sleep retries.
   - Updated default model in `config.py` / `.env.example` to `openai/gpt-oss-20b` for fast, quota-friendly execution.
3. **Skip `Objective` Claims During Cross-Paper Retrieval (`modules/similarity_search.py` & `app.py`):**
   - Real-paper testing showed introductory `"We compare algorithms X, Y, Z"` (`Objective`) claims matched against empirical findings, inflating `NEUTRAL` pairs.
   - Added `exclude_categories` to `find_similar_cross_paper_claims()` and a UI checkbox (**"Focus on findings, results & conclusions (skip 'Objective' claims)"**, checked by default).

### Evaluation Dataset & Quantitative Results
- **Dataset (`tests/evaluation_dataset.json`):** 12 manually verified cross-paper claim pairs balanced equally across all 4 classes (`3` `SUPPORT`, `3` `CONTRADICTION`, `3` `POTENTIAL_CONFLICT` with differing datasets/tuning/metrics, and `3` `NEUTRAL`).
- **Evaluation Script (`tests/evaluate_contradiction_detection.py`):** Uses `sklearn.metrics.precision_recall_fscore_support` and `classification_report` against `openai/gpt-oss-20b`.
- **Observed Results (12/12 evaluated, 91.67% accuracy):**
  - **Macro Precision:** `0.9375` | **Macro Recall:** `0.9167` | **Macro F1-score:** `0.9143`
  - `SUPPORT` (3 pairs): Precision `1.00`, Recall `1.00`, F1 `1.00`
  - `CONTRADICTION` (3 pairs): Precision `1.00`, Recall `1.00`, F1 `1.00`
  - `POTENTIAL_CONFLICT` (3 pairs): Precision `1.00`, Recall `0.67`, F1 `0.80` (one clean-vs-noisy dataset pair `EVAL-07` was conservatively predicted as `NEUTRAL` rather than overclaiming contradiction)
  - `NEUTRAL` (3 pairs): Precision `0.75`, Recall `1.00`, F1 `0.86`

---

### Likely Viva Questions & Answers (Phase 9)

1. **Q: How did you evaluate your contradiction detection pipeline quantitatively?**  
   **A:** We built a 12-pair manually verified dataset (`evaluation_dataset.json`) covering `SUPPORT`, `CONTRADICTION`, `POTENTIAL_CONFLICT` (differing experimental conditions), and `NEUTRAL` pairs, ran the real Groq classifier on all 12 pairs, and computed Precision, Recall, and F1-score using `scikit-learn`.

2. **Q: Why is macro F1 (`0.9143`) more informative than plain accuracy alone?**  
   **A:** Macro F1 averages the F1-score across all 4 classes equally, ensuring strong performance on `NEUTRAL` or `SUPPORT` cannot hide mistakes on harder classes like `CONTRADICTION` or `POTENTIAL_CONFLICT`.

3. **Q: What real-world bug did testing on actual research PDFs uncover?**  
   **A:** Dense academic pages caused reasoning models to consume output tokens before completing JSON (`json_validate_failed`), and `Objective` claims matched empirical findings as noisy `NEUTRAL` pairs. Setting `reasoning_effort="low"` and adding the `Objective`-claim filter resolved both.


---

## Phase 10: Complete System Architecture & Final Viva Master Guide

### End-to-End Module Connection Map
1. **`config.py` + `.env`**: Supplies paths, chunking parameters, embedding model (`all-MiniLM-L6-v2`), similarity threshold (`0.55`), and Groq credentials/models to every module.
2. **`app.py` (Upload)** → calls `modules/pdf_processor.py` (`extract_text_from_pdf`) → returns 1-indexed page records → calls `modules/text_chunker.py` (`chunk_extracted_pages`) → stores chunks with `paper_name` and `page_number`.
3. **`app.py` (Extracted Claims)** → calls `modules/claim_extractor.py` + `prompts/extraction_prompt.py` → sends chunks to Groq JSON mode → validates JSON & attaches deterministic source metadata (`claim_id`, `paper_name`, `page_number`, `source_text`).
4. **`app.py` (Contradiction Analysis - Step 1)** → calls `modules/embedding_generator.py` (`all-MiniLM-L6-v2` → `(N, 384)` NumPy array) → calls `modules/similarity_search.py` (`cosine_similarity`, excludes same-paper pairs and optional `Objective` claims, deduplicates pairs).
5. **`app.py` (Contradiction Analysis - Step 2)** → calls `modules/contradiction_detector.py` + `prompts/comparison_prompt.py` → classifies each pair into `SUPPORT`, `CONTRADICTION`, `POTENTIAL_CONFLICT`, or `NEUTRAL` with explanations and experimental-condition checks.
6. **`modules/database.py`**: Persists active papers, claims, and comparisons in `data/database/citesense.db` (`sqlite3`) across browser reloads.
7. **`modules/report_generator.py`**: Builds a formatted, XML-escaped, Unicode-normalized ReportLab PDF report downloadable from the **Research Comparison Report** page.

### Top Viva Summary Questions (Full Project)

1. **Q: Walk me through your entire RAG pipeline in 30 seconds.**  
   **A:** We extract 1-indexed page text from 2–5 PDFs using PyMuPDF, split pages into overlapping chunks, extract structured JSON claims with Groq, embed those claims locally using `all-MiniLM-L6-v2` into NumPy arrays, retrieve top-k semantically similar claims from *different* papers using `cosine_similarity`, and pass those retrieved evidence pairs + experimental conditions to Groq to classify `SUPPORT`, `CONTRADICTION`, `POTENTIAL_CONFLICT`, or `NEUTRAL` with traceable page numbers and an exportable ReportLab PDF report.

2. **Q: Why is this genuine RAG and not just "pasting PDFs into ChatGPT/Groq"?**  
   **A:** Instead of dumping raw PDF text into one giant prompt, we index extracted claims as vector embeddings, compute mathematical cosine similarity (`sklearn`) to retrieve only relevant cross-paper evidence above a threshold, and ground the LLM comparison strictly on retrieved claim pairs and their source metadata.

3. **Q: What are the main limitations of CiteSense and how would you extend it?**  
   **A:** Currently OCR is not supported for scanned PDFs, tables/charts aren't parsed as structured objects, and large batch runs are bounded by free-tier LLM token quotas. Future upgrades include OCR integration, table-aware parsing, and a local NLI pre-filter.
