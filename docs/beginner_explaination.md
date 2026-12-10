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
