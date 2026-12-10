# PROJECT: AI-POWERED RESEARCH PAPER CONTRADICTION DETECTION USING RAG AND NLP

Act as a senior Python developer, AI/ML engineer, software architect and technical mentor.

I want you to develop a complete, functional college minor project titled:

**"AI-Powered Research Paper Analysis and Contradiction Detection Using Retrieval-Augmented Generation (RAG) and NLP."**

The application should help researchers identify agreements and disagreements between multiple research papers.

IMPORTANT: This is a college-level minor project. The codebase, RAG implementation, architecture and overall working must remain simple, understandable, maintainable and easy to explain during a college demonstration and viva.

DO NOT overengineer the application.

---

# 1. PROJECT OVERVIEW

Different research papers sometimes reach conflicting conclusions about the same research topic.

For example:

Paper A:
"Algorithm X performs better than Algorithm Y."

Paper B:
"Algorithm Y performs better than Algorithm X."

The application should analyze uploaded research papers, extract important claims and findings, compare them, and identify whether they support, contradict or are neutral toward each other.

The application should display:

- Extracted claims.
- Supporting statements.
- Potentially contradictory statements.
- Source research paper.
- Original page number.
- Explanation of the disagreement.
- Comparison report.

The system should help researchers understand disagreements in existing literature rather than simply answering questions about uploaded documents.

# 2. DEVELOPMENT PHILOSOPHY: SIMPLICITY AND EXPLAINABILITY

This requirement is extremely important.

The project will be developed and demonstrated by college students. Therefore, prioritize simplicity, clarity and ease of understanding over advanced technical complexity.

## A. Keep the RAG architecture simple

Implement a basic RAG pipeline:

1. Upload research papers.
2. Extract text from PDFs.
3. Divide text into manageable chunks.
4. Generate embeddings using a pretrained embedding model.
5. Calculate semantic similarity between claims or chunks.
6. Retrieve the most relevant claims.
7. Send the retrieved evidence to Groq API.
8. Generate a comparison and relationship classification.
9. Display the results with source references.

Do not implement advanced RAG architectures.

Avoid:

- Agentic RAG.
- Graph RAG.
- Multi-agent systems.
- Complex reranking pipelines.
- Multi-query retrieval.
- Complicated orchestration frameworks.
- Unnecessary microservices.

## B. Keep the code beginner-friendly

- Use straightforward Python.
- Use simple functions with clear responsibilities.
- Keep modules logically organized.
- Use meaningful variable and function names.
- Add comments to explain important operations.
- Avoid unnecessary abstractions and complicated design patterns.
- Avoid excessive dependencies.
- Prefer simple Python implementations over complicated frameworks.

## C. Explain every major component

For each module, explain:

- What it does.
- Why it is needed.
- How it works.
- What input it receives.
- What output it produces.
- How it connects to other modules.

## D. Prioritize functionality

The application must actually work.

Do not use fake AI responses, hardcoded demonstration results or placeholder functions.

Use real API calls and actual semantic similarity calculations.

## E. Viva preparation

At the end of every development phase, provide:

- A beginner-friendly explanation.
- Important concepts used.
- Why the technology was selected.
- Likely viva questions and answers.

The students must be able to understand and explain the entire application.

# 3. TECHNOLOGY STACK

Use the following simplified technology stack.

### Programming language

Python 3.11 or a compatible stable version.

### Frontend

Streamlit.

Use Streamlit for:

- PDF uploads.
- Dashboard.
- Claim comparison.
- Analysis results.
- Report downloads.

### PDF processing

PyMuPDF.

Use it to:

- Read PDF documents.
- Extract text page by page.
- Preserve page numbers.
- Handle extraction errors.
- Detect pages with no extractable text.

### AI and LLM

Groq API.

Use the official Groq Python SDK.

Use Groq for:

- Research claim extraction.
- Finding and conclusion extraction.
- Claim comparison.
- Contradiction explanations.
- Research summaries.
- Structured JSON responses.

Do not train your own LLM.

Keep the Groq model name configurable. Check the currently supported models and API documentation before implementation.

Official documentation:
[https://console.groq.com/docs/quickstart](https://console.groq.com/docs/quickstart)

### Embeddings

Sentence Transformers.

Use the pretrained model:

all-MiniLM-L6-v2

Use it to generate text embeddings locally.

Do not train your own embedding model.

### Similarity calculation and retrieval

NumPy and scikit-learn.

Use:

- NumPy for storing and handling embeddings.
- scikit-learn's cosine_similarity for semantic similarity.
- Simple Python lists or NumPy arrays for storing embeddings and metadata.
- Top-k similarity ranking for retrieving relevant claims.

IMPORTANT:
Do not use FAISS, ChromaDB or other dedicated vector databases in the initial implementation.

The project only needs a small-scale retrieval system for approximately 2–5 uploaded research papers.

Implement simple, understandable vector retrieval using cosine similarity.

### Contradiction detection

Use Groq API for comparing retrieved claims and explaining their relationship.

Optionally use a pretrained Natural Language Inference (NLI) model if necessary.

Start with the simplest reliable approach. Do not introduce an additional NLI model unless it provides a clear improvement.

### Database

Use SQLite with Python's built-in sqlite3 module only if persistent storage is required.

Avoid complicated database frameworks.

### PDF report generation

Use ReportLab to generate downloadable comparison reports.

### Environment and API security

Use:

- python-dotenv.
- .env file for API keys.
- .env.example.
- .gitignore.

Never hardcode or expose API keys.

# 4. CORE FEATURES

## A. Multiple PDF Upload

Allow users to upload 2–5 research papers.

Requirements:

- Accept PDF files.
- Display uploaded filenames.
- Allow users to remove uploaded files.
- Validate file types.
- Prevent duplicate uploads.
- Display upload status.
- Handle invalid or corrupted PDFs.

## B. PDF Text Extraction

Use PyMuPDF to extract text from each PDF.

Requirements:

- Extract text page by page.
- Preserve the original filename.
- Preserve the original page number.
- Store extracted text and metadata together.
- Handle empty pages.
- Handle extraction failures.
- Identify scanned PDFs with no extractable text.

Do not invent page numbers.

Use the original PDF page index converted to human-readable page numbering, starting at page 1.

If a scanned PDF requires OCR, display a meaningful message explaining that OCR is not supported in the initial version.

## C. Text Chunking

Divide extracted text into manageable chunks.

Requirements:

- Use simple fixed-size chunking or paragraph-based chunking.
- Keep a small overlap between chunks if necessary.
- Preserve paper name and page number.
- Avoid unnecessarily complicated chunking algorithms.

Every chunk must retain its source metadata.

## D. Research Claim Extraction

Use Groq API to extract:

1. Main research claims.
2. Research objectives.
3. Experimental findings.
4. Results.
5. Conclusions.
6. Important numerical results.
7. Relevant datasets and evaluation metrics.

Ask Groq to return structured JSON.

Each extracted claim should contain:

- Claim ID.
- Paper name.
- Page number.
- Claim text.
- Claim category.
- Dataset, if mentioned.
- Evaluation metric, if mentioned.
- Experimental conditions, if mentioned.

Only extract claims supported by the original text.

Never fabricate claims, results or page numbers.

Validate the returned JSON before using it.

If a claim is extracted from a chunk, retain that chunk's source page metadata.

## E. RAG IMPLEMENTATION

Implement a genuine but simple Retrieval-Augmented Generation pipeline.

Workflow:

1. Extract PDF text.
2. Split text into chunks.
3. Generate embeddings using Sentence Transformers.
4. Store embeddings in NumPy arrays.
5. Calculate cosine similarity using scikit-learn.
6. Retrieve the top relevant claims from different papers.
7. Send retrieved claims and their source information to Groq.
8. Generate an evidence-grounded comparison.

Important requirements:

- Do not compare unrelated claims.
- Exclude claims from the same paper when performing cross-paper comparisons.
- Use similarity thresholds that can be configured.
- Keep the retrieval code simple and understandable.
- Do not add FAISS or another vector database.
- Do not simply send all uploaded PDF text to Groq and call it RAG.

## F. Contradiction and Support Detection

This is the most important feature of the application.

Compare semantically related claims from different research papers.

Classify the relationship into:

### 1. SUPPORT

Both claims agree with or provide consistent evidence for a similar conclusion.

### 2. CONTRADICTION

The claims make opposing statements about the same issue under sufficiently comparable conditions.

### 3. NEUTRAL

The claims are unrelated or there is insufficient evidence to establish agreement or disagreement.

### 4. POTENTIAL_CONFLICT

The claims appear to disagree, but important experimental differences or missing context prevent confirmation of a genuine contradiction.

Consider the following before declaring a contradiction:

- Different datasets.
- Different sample sizes.
- Different evaluation metrics.
- Different experimental conditions.
- Different research environments.
- Different methodologies.
- Different versions of algorithms.
- Differences in the scope of the research.

For example:

Paper A: Algorithm X achieves 95% accuracy on Dataset A.

Paper B: Algorithm X achieves 82% accuracy on Dataset B.

Do not automatically classify this as a contradiction.

Different datasets may explain the different results.

The system must distinguish between a genuine opposing conclusion and different experimental outcomes.

For each comparison, return:

- Claim A.
- Claim B.
- Paper A name.
- Paper B name.
- Page number A.
- Page number B.
- Relationship classification.
- Explanation.
- Relevant experimental conditions.
- Confidence score.

The AI must explain its classification using the provided evidence.

Do not treat an LLM confidence score as a calibrated probability.

When evidence is insufficient, prefer NEUTRAL or POTENTIAL_CONFLICT rather than making unsupported conclusions.

## G. Comparison Dashboard

Create a clean and professional Streamlit dashboard.

Display:

- Total uploaded papers.
- Total extracted claims.
- Total claim comparisons.
- Number of supporting relationships.
- Number of contradictions.
- Number of potential conflicts.
- Number of neutral relationships.

Show claim comparisons side by side.

Use visual indicators:

- Red: Contradiction.
- Green: Support.
- Grey: Neutral.
- Orange: Potential conflict.

Allow users to:

- Filter by relationship type.
- Filter by research paper.
- View individual claims.
- Expand explanations.
- See original source references.

## H. Source Traceability

This feature is essential.

For every extracted claim and comparison:

- Display the source paper name.
- Display the original page number.
- Display the extracted supporting text.
- Preserve the relationship between the claim and its original PDF.

Never generate a page number using the LLM.

Page numbers must come from the original PDF extraction metadata.

If possible, allow the user to inspect the original extracted text associated with a claim.

## I. Comparison Report

Use ReportLab to generate a downloadable PDF report.

Include:

1. Project title.
2. Analysis date.
3. Uploaded research papers.
4. Extracted claims.
5. Supporting relationships.
6. Contradictory relationships.
7. Potential conflicts.
8. Neutral relationships.
9. Explanations.
10. Experimental-condition comparisons.
11. Source paper names.
12. Original page numbers.
13. Overall research summary.

Ensure that the report contains traceable evidence.

# 5. USER INTERFACE DESIGN

Use Streamlit.

Create the following sections:

1. Home / Dashboard.
2. Upload Research Papers.
3. Extracted Claims.
4. Contradiction Analysis.
5. Supporting Findings.
6. Research Comparison Report.

Design requirements:

- Clean and professional interface.
- Simple navigation.
- Easy-to-understand labels.
- Clear comparison tables.
- Progress indicators during processing.
- Loading messages during API calls.
- Error messages when something fails.
- Download buttons for reports.

Avoid unnecessary animations and complex UI components.

# 6. PROJECT FOLDER STRUCTURE

Use a modular but simple folder structure.

research-contradiction-detector/
│
├── app.py
├── config.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── modules/
│   ├── pdf_processor.py
│   ├── text_chunker.py
│   ├── claim_extractor.py
│   ├── embedding_generator.py
│   ├── similarity_search.py
│   ├── contradiction_detector.py
│   ├── report_generator.py
│   └── database.py
│
├── prompts/
│   ├── extraction_prompt.py
│   └── comparison_prompt.py
│
├── data/
│   ├── uploads/
│   └── database/
│
└── tests/
├── test_pdf_processor.py
├── test_claim_extraction.py
└── test_similarity_search.py

You may make minor improvements if they simplify the implementation.

Do not create unnecessary folders or modules.

# 7. API SECURITY

- Store the Groq API key in .env.
- Use python-dotenv.
- Never hardcode API keys.
- Never expose API keys in the frontend.
- Include .env in .gitignore.
- Provide a .env.example file.
- Handle missing API keys.
- Handle API errors and rate limits.
- Make the Groq model configurable.

# 8. ERROR HANDLING

Handle the following situations:

- Invalid PDFs.
- Password-protected PDFs.
- Empty pages.
- Scanned PDFs.
- Missing API keys.
- Groq API failures.
- API rate limits.
- Invalid JSON responses.
- Embedding generation failures.
- Missing or insufficient text.
- Duplicate documents.
- Large PDFs.
- Similarity search failures.

Display understandable error messages instead of crashing.

# 9. TESTING AND EVALUATION

Create basic test cases.

Test:

- PDF extraction.
- Page number preservation.
- Claim extraction.
- Embedding generation.
- Similarity calculation.
- Retrieval of relevant claims.
- Support classification.
- Contradiction classification.
- Neutral classification.
- Report generation.

Create a small manually verified evaluation dataset containing examples of:

- Supporting claims.
- Contradictory claims.
- Neutral claims.
- Different numerical results caused by different experimental conditions.

Evaluate contradiction detection using:

- Precision.
- Recall.
- F1-score.

Explain how the evaluation was performed.

Do not claim perfect accuracy.

# 10. DEVELOPMENT PROCESS: BUILD STEP BY STEP

IMPORTANT:

Do not generate the entire application in one response.

Build the application incrementally.

Follow this order:

### Phase 1: Project setup

- Create folder structure.
- Create requirements.txt.
- Create config.py.
- Create .env.example.
- Explain installation.

### Phase 2: Streamlit interface

- Create the basic application.
- Add navigation.
- Implement PDF upload.
- Display uploaded documents.

### Phase 3: PDF processing

- Implement PyMuPDF extraction.
- Preserve page numbers.
- Test extraction.

### Phase 4: Claim extraction

- Integrate Groq API.
- Create extraction prompts.
- Extract claims using structured JSON.
- Validate the output.

### Phase 5: Embeddings and retrieval

- Integrate Sentence Transformers.
- Generate embeddings.
- Implement cosine similarity with NumPy and scikit-learn.
- Retrieve similar claims from different papers.

### Phase 6: Contradiction detection

- Integrate Groq comparison logic.
- Implement SUPPORT, CONTRADICTION, NEUTRAL and POTENTIAL_CONFLICT.
- Preserve source references.
- Test comparisons.

### Phase 7: Dashboard

- Display extracted claims.
- Display comparison results.
- Add filters and explanations.

### Phase 8: PDF report

- Integrate ReportLab.
- Generate downloadable reports.

### Phase 9: Testing and improvements

- Test the entire workflow.
- Fix errors.
- Improve the UI.
- Verify page numbers and source traceability.

### Phase 10: Documentation and viva

- Write README.md.
- Explain architecture.
- Explain the RAG workflow.
- Prepare project documentation.
- Prepare likely viva questions and answers.

# 11. RULES FOR GENERATING CODE

For every development phase:

1. Explain what you are implementing.
2. Provide complete working code.
3. Specify the exact filename.
4. Explain where to save the file.
5. Explain required dependencies.
6. Provide installation commands.
7. Provide commands to run the application.
8. Explain how to test the implementation.
9. Explain common errors and their solutions.
10. Provide a beginner-friendly explanation of the code.

If a file needs modification, provide the complete updated file rather than isolated snippets whenever practical.

Do not omit important code.

Do not use placeholder functions.

Do not use fake API responses.

Do not claim that a feature is implemented unless it actually works.

Use current, supported versions of libraries and APIs.

If a Groq model becomes unavailable, explain how to configure another supported model.

Do not proceed to the next phase until I have tested the current phase and confirmed that it works.

# 12. FINAL DELIVERABLES

The completed project should include:

- Complete Python source code.
- requirements.txt.
- .env.example.
- .gitignore.
- README.md.
- Working Streamlit application.
- PDF extraction functionality.
- Groq API integration.
- Claim extraction.
- Embedding generation.
- Semantic retrieval.
- Contradiction and support detection.
- Source paper and page references.
- Comparison dashboard.
- Downloadable PDF report.
- Basic evaluation results.
- Testing instructions.
- System architecture explanation.
- Project workflow explanation.
- Limitations and future enhancements.
- Viva preparation questions and answers.

# 13. FINAL INSTRUCTIONS

Remember that this is a college minor project, not an enterprise-level production application.

The implementation must be:

- Simple.
- Functional.
- Modular.
- Beginner-friendly.
- Easy to install.
- Easy to demonstrate.
- Easy to explain during viva.

Do not introduce technologies just to make the project look more advanced.

Prefer the simplest approach that achieves the required functionality.

The priority is to create a reliable application that identifies potentially conflicting research findings and provides traceable evidence from the original papers.

**Start with Phase 1 only. Explain the setup, generate the required files and wait for me to test it before proceeding to Phase 2.**
