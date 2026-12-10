# CiteSense — AI-Powered Research Paper Analysis and Contradiction Detection

**College Minor Project:** *AI-Powered Research Paper Analysis and Contradiction Detection Using Retrieval-Augmented Generation (RAG) and NLP*

CiteSense helps researchers and students analyze **2–5 uploaded research paper PDFs**, extract structured claims and empirical findings with exact original page numbers, retrieve semantically related cross-paper claims, classify agreements or disagreements (`SUPPORT`, `CONTRADICTION`, `POTENTIAL_CONFLICT`, `NEUTRAL`), and export an evidence-traceable PDF comparison report.

---

## Key Features

- **Multi-PDF Upload & Validation (2–5 Papers):** Accepts `.pdf` documents up to 25 MB, verifies PDF headers (`%PDF-`), prevents duplicate filenames or identical file contents (SHA-256), and allows individual removal or clearing all papers.
- **Page-Preserving PDF Extraction (PyMuPDF):** Extracts text page by page with 1-indexed page numbers (`page_index + 1`), warns on empty/image-only pages, rejects password-protected or corrupted PDFs cleanly, and detects scanned PDFs (informing the user that OCR is not supported in the initial version).
- **Overlapping Text Chunking:** Splits long pages into manageable character chunks (`1500` chars with `200`-char overlap) while preserving the exact `paper_name` and `page_number` on every chunk.
- **Structured Claim Extraction (Groq API):** Extracts main claims, objectives, experimental findings, numerical results, datasets, evaluation metrics, experimental conditions, and verbatim evidence quotes using Groq JSON mode with schema validation.
- **Simple, Transparent RAG Retrieval:** Generates local 384-dimensional embeddings via Sentence Transformers (`all-MiniLM-L6-v2`), stores them in NumPy arrays, computes pairwise cosine similarity with `scikit-learn`, strictly excludes same-paper pairs, and filters by configurable similarity thresholds.
- **4-Class Contradiction & Support Detection:** Classifies cross-paper pairs into:
  - `CONTRADICTION` (Red): Opposing claims under comparable conditions.
  - `POTENTIAL_CONFLICT` (Orange): Apparent disagreement where differing datasets, metrics, sample sizes, or hyperparameter tuning prevent confirming a direct contradiction.
  - `SUPPORT` (Green): Consistent or reinforcing evidence.
  - `NEUTRAL` (Grey): Different topics or insufficient overlapping evidence.
- **Interactive Dashboard & SQLite Persistence:** Displays 7 summary metrics, relationship/paper filters, expandable explanations, raw extracted source text inspection, and automatic session persistence via Python's built-in `sqlite3`.
- **Downloadable PDF Comparison Report (ReportLab):** Exports a structured multi-page PDF containing project title, date, uploaded papers, overall summary (optional Groq synthesis + editable text), all 4 relationship categories, experimental-condition comparisons, extracted claims, and original page references.

---

## System Architecture & RAG Pipeline

```text
[2–5 Research PDFs]
        │
        ▼  (modules/pdf_processor.py — PyMuPDF)
[1-Indexed Page Text + Metadata]
        │
        ▼  (modules/text_chunker.py)
[Overlapping Chunks with paper_name & page_number]
        │
        ▼  (modules/claim_extractor.py + prompts/extraction_prompt.py — Groq JSON Mode)
[Validated Structured Claims + Evidence Quotes]
        │
        ▼  (modules/embedding_generator.py — all-MiniLM-L6-v2)
[384-D Normalized NumPy Embeddings]
        │
        ▼  (modules/similarity_search.py — scikit-learn cosine_similarity)
[Top-K Cross-Paper Candidate Pairs (>= threshold, same-paper excluded)]
        │
        ▼  (modules/contradiction_detector.py + prompts/comparison_prompt.py — Groq)
[Classified Comparisons: SUPPORT / CONTRADICTION / POTENTIAL_CONFLICT / NEUTRAL]
        │
        ├──▶ Streamlit Dashboard & Supporting Findings (app.py + modules/database.py)
        └──▶ Downloadable PDF Comparison Report (modules/report_generator.py — ReportLab)
```

---

## Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Language** | Python 3.11+ (verified on 3.15.2) | Core application |
| **Frontend UI** | Streamlit | Multi-page dashboard, uploads, filters, downloads |
| **PDF Parsing** | PyMuPDF (`pymupdf`) | Fast page-by-page extraction & encryption checks |
| **LLM Inference** | Groq Python SDK (`groq`) | Structured claim extraction & comparison reasoning |
| **Embeddings** | Sentence Transformers (`all-MiniLM-L6-v2`) | Local semantic vector generation |
| **Vector Retrieval** | NumPy + scikit-learn (`cosine_similarity`) | Lightweight in-memory cross-paper retrieval |
| **Persistence** | SQLite (`sqlite3`) | Local session storage without external DB servers |
| **PDF Export** | ReportLab (`SimpleDocTemplate`, `Table`) | Downloadable comparison reports |
| **Configuration** | `python-dotenv` | Environment variable & API key security |

---

## Folder Structure

```text
CiteSense/
├── app.py                              # Streamlit web application (6 navigation sections)
├── config.py                           # Centralized settings loaded from .env
├── requirements.txt                    # Python dependencies
├── .env.example                        # Environment variable template
├── .gitignore                          # Excludes venv/, .env, PDFs, local DBs
├── README.md                           # Project documentation
├── docs/
│   ├── master.md                       # Original project specification
│   ├── phase.md                        # 10-phase incremental plan
│   └── beginner_explaination.md        # Beginner guide & viva Q&A for every phase
├── modules/
│   ├── pdf_processor.py                # PyMuPDF page extraction & edge-case checks
│   ├── text_chunker.py                 # Overlapping chunking with metadata retention
│   ├── claim_extractor.py              # Groq JSON claim extraction & validation
│   ├── embedding_generator.py          # Local all-MiniLM-L6-v2 embeddings
│   ├── similarity_search.py            # Cross-paper cosine similarity retrieval
│   ├── contradiction_detector.py       # 4-class Groq comparison & source traceability
│   ├── database.py                     # SQLite session save/load/clear
│   └── report_generator.py             # ReportLab PDF report generation
├── prompts/
│   ├── extraction_prompt.py            # Prompt template for structured claim extraction
│   └── comparison_prompt.py            # Prompt template for 4-class claim comparison
├── data/
│   ├── uploads/                        # Uploaded PDFs at runtime (ignored by git)
│   └── database/                       # Local SQLite database (ignored by git)
└── tests/
    ├── conftest.py                     # Test DB isolation fixture
    ├── evaluation_dataset.json         # 12-pair manually verified evaluation dataset
    ├── evaluate_contradiction_detection.py  # Precision, Recall, F1 evaluation script
    ├── test_phase1_setup.py
    ├── test_app_phase2.py
    ├── test_pdf_processor.py
    ├── test_claim_extraction.py
    ├── test_similarity_search.py
    ├── test_contradiction_detector.py
    ├── test_database_and_dashboard.py
    ├── test_report_generator.py
    └── test_evaluation_metrics.py
```

---

## Installation & Running Locally

### 1. Create and Activate Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and add your Groq API key from [Groq Console](https://console.groq.com/keys):
```powershell
Copy-Item .env.example .env
```
Example `.env`:
```env
GROQ_API_KEY=gsk_your_actual_key_here
GROQ_MODEL=openai/gpt-oss-20b
EMBEDDING_MODEL=all-MiniLM-L6-v2
SIMILARITY_THRESHOLD=0.55
```
*(Note: If a Groq model is deprecated or hits daily token limits, update `GROQ_MODEL` in `.env` or switch between supported models directly in the Streamlit sidebar.)*

### 4. Run the Application
```powershell
streamlit run app.py
```

---

## Testing & Evaluation

### Run Automated Tests
```powershell
.\venv\Scripts\pytest -v
```
The test suite (`52` tests) covers PDF extraction, page number preservation, scanned/encrypted/corrupted PDF handling, chunking, JSON validation, embeddings, same-paper exclusion, 4-class contradiction detection, SQLite roundtrips, Streamlit `AppTest` flows, and ReportLab PDF export.

### Quantitative Contradiction Evaluation
We evaluated the 4-class contradiction detector on a 12-pair manually verified dataset ([tests/evaluation_dataset.json](tests/evaluation_dataset.json) — 3 pairs each for `SUPPORT`, `CONTRADICTION`, `POTENTIAL_CONFLICT`, and `NEUTRAL`) using `openai/gpt-oss-20b`:
```powershell
.\venv\Scripts\python -m tests.evaluate_contradiction_detection
```
**Observed Results (12/12 evaluated):**
- **Accuracy:** `0.9167` (`11 / 12`)
- **Macro Precision:** `0.9375` | **Macro Recall:** `0.9167` | **Macro F1-score:** `0.9143`
- Per-class F1-scores: `SUPPORT` `1.0000`, `CONTRADICTION` `1.0000`, `NEUTRAL` `0.8571`, `POTENTIAL_CONFLICT` `0.8000` (one differing-dataset pair was conservatively classified as `NEUTRAL` rather than overclaiming contradiction).

---

## Troubleshooting

| Issue | Cause & Fix |
| :--- | :--- |
| **`GROQ_API_KEY` missing / authentication error** | Ensure `.env` exists in the project root with a valid `GROQ_API_KEY` and restart Streamlit. |
| **Model `404 model_not_found`** | The configured Groq model was deprecated/unavailable; choose `openai/gpt-oss-20b`, `openai/gpt-oss-120b`, or `qwen/qwen3.8-27b` in `.env` or the sidebar. |
| **Groq `429` Rate Limit (TPD/TPM)** | Free-tier daily/minute token quotas reached; select another model in the sidebar or analyze fewer chunks per paper (`First 5 chunks`). |
| **Scanned PDF rejected** | PyMuPDF extracts embedded text only; OCR for image-only scanned PDFs is not supported in this version. |
| **Zero cross-paper pairs retrieved** | Lower the **Cosine Similarity Threshold** slider in **Contradiction Analysis** (e.g., from `0.55` to `0.45`) or uncheck the `Objective` filter if papers are very short. |

---

## Limitations & Future Enhancements

### Current Limitations
- **No OCR Support:** Image-only/scanned PDFs without embedded text cannot be analyzed.
- **Plain Text Extraction Only:** Complex multi-column tables, mathematical equations, and figures/plots are not parsed separately.
- **API Rate Limits:** Large papers analyzed in full depend on external Groq API token quotas.
- **Heuristic Confidence:** Model confidence scores are qualitative LLM indicators, not statistically calibrated probabilities.

### Future Enhancements
- Add optional OCR (Tesseract / PaddleOCR) fallback for scanned PDFs.
- Extract structured tables and figure captions explicitly.
- Add hybrid NLI (Natural Language Inference) pre-scoring before LLM explanation generation.
- Support citation graph linking and batch export across larger literature collections.
