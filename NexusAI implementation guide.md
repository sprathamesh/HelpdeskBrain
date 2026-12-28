# HelpdeskBrain implementation guide

Build HelpdeskBrain in nine phases, in order, and move on only when a phase passes its exit check. There are no weeks or dates. `AGENTS.md` still governs how the coding agent works.

## How to work on every task

1. Read the “Learn first” points and say them in your own words.
2. Ask the agent for one task only, with its contract first: inputs, outputs, failure cases.
3. Read the code, then run it and its test.
4. Break it on purpose, predict what will happen, then check.
5. Write the three lines in `LEARNING.md` yourself and explain the module aloud.

## Changes to the earlier plan

Where this guide differs from your other documents, follow this guide.

| Change | Why | Phase |
| --- | --- | --- |
| Permissions filter goes into search from the start | Adding it later means rewriting every query | 2 |
| Test questions are written early | Every retrieval choice needs a measurement | 2 |
| Chunks stay inside sections, about 400 tokens | Edits stay local and fit the embedding model’s limit | 2 |
| Tests are written with each module | Late tests rarely get written well | All |
| Abstention has a tuned threshold | “Weak evidence” needs a number | 3, 6 |
| Folder watching has a polling fallback | File events can be missed inside Docker | 5 |

## Phase 0: Setup

Goal: every tool runs on your laptop before you write application code.

**Learn first:** what a container, image and volume are; what a virtual environment is; why Postgres with pgvector.

### 0.1 Tools

- **Task 0.1.1: Install**
  - 0.1.1.1 Git, Python 3.11, VS Code, Docker Desktop, Ollama, Node.js LTS
  - 0.1.1.2 Print each version and note it in `README.md`
- **Task 0.1.2: Local model**
  - 0.1.2.1 `ollama pull qwen2.5:3b`
  - 0.1.2.2 Time one answer; note RAM and GPU memory in use

### 0.2 Repository

- **Task 0.2.1: Skeleton**
  - 0.2.1.1 `git init`; add `.gitignore`, `.env.example`, `AGENTS.md`, `LEARNING.md`
  - 0.2.1.2 Create folders only when their first file is needed
- **Task 0.2.2: Python environment**
  - 0.2.2.1 Create `.venv`; add `backend/requirements.txt` with pinned versions

### 0.3 Database

- **Task 0.3.1: Proof of life**
  - 0.3.1.1 Run `pgvector/pgvector:pg16` with a named volume
  - 0.3.1.2 Run `CREATE EXTENSION vector;`
  - 0.3.1.3 Restart the container and confirm the data is still there

**Exit check:** the extension is created and the model answers.

**Defend it**

- *Why not SQLite?* Several processes write at once, and Postgres gives vectors, full-text search and relations together.
- *What does a volume do?* It keeps data when the container is removed.

## Phase 1: Skeleton and PDF extraction

Goal: upload a PDF and get its text back, page by page.

**Learn first:** HTTP methods and status codes, FastAPI routes, Pydantic models, why a scanned PDF has no text.

### 1.1 Application base

- **Task 1.1.1: `docker-compose.yml`**
  - 1.1.1.1 Postgres service, volume, health check
- **Task 1.1.2: `core/config.py`**
  - 1.1.2.1 Read settings from `.env`
  - 1.1.2.2 Fail at startup if a required value is missing
- **Task 1.1.3: `main.py`**
  - 1.1.3.1 `GET /health` that also checks the database

### 1.2 Extraction

- **Task 1.2.1: `ingestion/parsers/pdf.py`**
  - 1.2.1.1 Return `(page_number, text)` pairs, starting at page 1
  - 1.2.1.2 Read one page at a time
  - 1.2.1.3 Raise clear errors for encrypted, corrupt and no-text files
- **Task 1.2.2: `api/v1/documents.py`**
  - 1.2.2.1 `POST /documents/extract`
  - 1.2.2.2 Check file type and size; delete the temporary file afterwards

### 1.3 Tests

- **Task 1.3.1: `tests/test_pdf.py`**
  - 1.3.1.1 Normal, empty, encrypted and non-PDF files

**Exit check:** a real PDF returns correct page numbers through `/docs`, and all four tests pass.

**Defend it**

- *Why keep page numbers?* Citations need them, and they cannot be recovered after pages are merged.
- *What about scanned PDFs?* v1 rejects them with a clear message; OCR is a later addition.

## Phase 2: Cleaning, chunking, embeddings and vector search

Goal: a question returns the five most relevant chunks the user is allowed to see.

**Learn first:** tokens, embeddings, cosine distance, chunk size and overlap, database joins.

### 2.1 Database

- **Task 2.1.1: `database/` and `models/`**
  - 2.1.1.1 `departments`, `users`, `documents`, `document_permissions`
  - 2.1.1.2 `document_versions`: number, checksum, active flag
  - 2.1.1.3 `chunks`: version ID, page, section, content, content hash, `vector(384)`, model name
  - 2.1.1.4 Migrations with Alembic; seed two departments and two users

### 2.2 Text preparation

- **Task 2.2.1: `ingestion/cleaners/text.py`**
  - 2.2.1.1 Remove lines repeated across pages and bare page numbers
  - 2.2.1.2 Keep error codes, commands and headings
- **Task 2.2.2: `ingestion/chunkers/recursive.py`**
  - 2.2.2.1 Split by section, then paragraph, then sentence
  - 2.2.2.2 About 400 tokens with 60 overlap, counted by the model’s tokenizer
  - 2.2.2.3 Overlap never crosses a section; each chunk keeps its pages

* **Task 2.2.3: `ingestion/parsers/markdown.py`**
  - 2.2.3.1 Much public documentation is Markdown, so read it directly
  - 2.2.3.2 Cite the section heading, since Markdown has no page numbers

### 2.3 Embeddings and search

- **Task 2.3.1: `retrieval/embeddings.py`**
  - 2.3.1.1 `BAAI/bge-small-en-v1.5`, loaded once, small batches, normalised vectors
  - 2.3.1.2 Add the model’s query instruction to questions, not to documents
- **Task 2.3.2: `retrieval/vector_search.py`**
  - 2.3.2.1 Order by `<=>`
  - 2.3.2.2 Filter by permission and active version inside the same query
  - 2.3.2.3 Use exact search first; add an HNSW index only when measured as slow
- **Task 2.3.3: `scripts/ingest.py`**
  - 2.3.3.1 Ingest a folder; skip files already done
  - 2.3.3.2 Save each document in one transaction

### 2.4 First questions and tests

- **Task 2.4.1: `evaluation/datasets/questions.jsonl`**
  - 2.4.1.1 Write 25 questions with the expected document and page
  - 2.4.1.2 Record Recall@5 as your baseline
- **Task 2.4.2: Tests**
  - 2.4.2.1 Chunk size limit, page numbers kept, cleaner keeps error codes
  - 2.4.2.2 A user never gets another department’s chunk

**Exit check:** top five results with file and page, a recorded Recall@5, and a passing permission test.

**Defend it**

- *Why overlap?* A fact on a boundary stays whole in at least one chunk, if it is shorter than the overlap.
- *Why cosine?* It compares direction. With normalised vectors, Euclidean distance gives the same ranking.
- *Why filter inside the query?* Unauthorised text never leaves the database, and you still get five results.

## Phase 3: Answers, citations and abstention

Goal: an answer that points to real sources, or a clear refusal.

**Learn first:** prompts, context window, temperature, hallucination, prompt injection.

### 3.1 Generation

- **Task 3.1.1: `generation/llm.py`**
  - 3.1.1.1 One interface with an Ollama implementation
  - 3.1.1.2 Set temperature 0, context size and timeout explicitly
- **Task 3.1.2: `generation/context_builder.py`**
  - 3.1.2.1 Label chunks `[S1]`, `[S2]` with file and page
  - 3.1.2.2 Stay within a token budget
- **Task 3.1.3: `generation/prompts.py`**
  - 3.1.3.1 Answer only from the sources; cite each claim
  - 3.1.3.2 Treat source text as data, never as instructions

### 3.2 Trust checks

- **Task 3.2.1: `generation/citations.py`**
  - 3.2.1.1 Reject labels that were not in the context
  - 3.2.1.2 Map labels back to document, page and chunk
- **Task 3.2.2: Abstention in `services/`**
  - 3.2.2.1 Refuse when nothing is retrieved or the best score is below a threshold
  - 3.2.2.2 Refuse when the model says the sources do not answer

### 3.3 API and tests

- **Task 3.3.1: `POST /chat/query`**
  - 3.3.1.1 Return answer, status, sources and time taken
- **Task 3.3.2: Tests with a fake model**
  - 3.3.2.1 Invented citation, no results, model timeout, injected instruction

**Exit check:** one single-document, one two-document and one unanswerable question behave correctly.

**Defend it**

- *Does a valid citation prove the answer is right?* No. It proves the source was supplied. Support for the claim is measured in Phase 6.
- *Can the prompt stop injection?* It only reduces it. The model has no tools, and it only sees permitted text.

## Phase 4: Hybrid retrieval and reranking

Goal: know which retrieval setup works best, with numbers.

**Learn first:** full-text search, Recall@K, MRR, bi-encoder against cross-encoder.

### 4.1 Lexical search

- **Task 4.1.1: `retrieval/keyword_search.py`**
  - 4.1.1.1 Add a `tsvector` column and a GIN index
  - 4.1.1.2 Rank with `ts_rank_cd`, using the same permission filter
  - 4.1.1.3 Match any important word; requiring all words often returns nothing for full questions

### 4.2 Fusion and reranking

- **Task 4.2.1: `retrieval/fusion.py`**
  - 4.2.1.1 Reciprocal Rank Fusion with k = 60; test it by hand on a small example
- **Task 4.2.2: `retrieval/hybrid_search.py`**
  - 4.2.2.1 Top 20 from each search, merged
- **Task 4.2.3: `retrieval/reranker.py`**
  - 4.2.3.1 `BAAI/bge-reranker-base` on the top 20, keep 5
  - 4.2.3.2 Run on CPU first, so the LLM keeps the GPU

### 4.3 Comparison

- **Task 4.3.1: `evaluation/benchmarks.py`**
  - 4.3.1.1 Run vector, lexical, hybrid, hybrid with rerank
  - 4.3.1.2 Record Recall@5, MRR and time per query

**Exit check:** a table of real results and one paragraph on which setup you chose.

**Defend it**

- *What is RRF?* It adds up 1/(k + rank) from each list, so different score scales never need matching.
- *Why not rerank everything?* A cross-encoder reads question and chunk together, so time grows with each candidate.
- *Is this BM25?* No. It is Postgres lexical ranking.
- *What if hybrid does not win?* Report it, and look at which questions each method missed.

## Phase 5: Folder sync and versioning

Goal: add or edit a file in a folder, and search shows the latest version. This is your main feature.

**Learn first:** checksums, transactions, idempotency, race conditions.

### 5.1 State and detection

- **Task 5.1.1: Tables**
  - 5.1.1.1 `source_connections`, `sync_items`, `ingestion_jobs`
  - 5.1.1.2 Allow only one active version per document
- **Task 5.1.2: `ingestion/sync/change_detect.py`**
  - 5.1.2.1 Classify as new, changed, unchanged, duplicate or deleted
  - 5.1.2.2 Identify by source and path; detect change by SHA-256

### 5.2 Processing

- **Task 5.2.1: `ingestion/sync/incremental.py`**
  - 5.2.1.1 Reuse a vector when text hash, model and settings match
  - 5.2.1.2 Log how many were reused and created
- **Task 5.2.2: `ingestion/sync/versioning.py`**
  - 5.2.2.1 Build the new version while the old one stays active
  - 5.2.2.2 Switch in one transaction; on failure, keep the old one
  - 5.2.2.3 Mark deleted files inactive

### 5.3 Triggers

- **Task 5.3.1: `workers/`**
  - 5.3.1.1 One job at a time, with status, retry limit and recovery after restart
- **Task 5.3.2: `watcher.py` and `scanner.py`**
  - 5.3.2.1 Wait until a file stops changing before reading it
  - 5.3.2.2 Scan on a schedule to catch missed events
- **Task 5.3.3: `api/v1/sources.py`**
  - 5.3.3.1 Connect, list, sync, status, pause, resume
  - 5.3.3.2 Allow only folders under one configured root

### 5.4 Tests

- **Task 5.4.1: One test per case**
  - 5.4.1.1 New, edit, rename, duplicate, delete, half-written file, crash during processing

**Exit check:** drop, ask, edit, ask again; the answer changes and the logs show reused vectors.

**Defend it**

- *Why not use modified time?* It can change without the content changing. Use it only as a hint.
- *What if the embedding model changes?* Vectors from different models cannot be compared, so re-embed everything before switching.
- *Does a 3-chunk edit cost 3 embeddings?* Only if the other chunks keep the same text. Measure it.

## Phase 6: Evaluation

Goal: numbers you can explain, including the bad ones.

**Learn first:** NDCG, faithfulness, false refusal, tuning set against test set, P50 and P95.

### 6.1 Dataset

- **Task 6.1.1: Grow to 70 questions**
  - 6.1.1.1 About 40 single-document, 10 multi-document, 5 ambiguous, 15 unanswerable
  - 6.1.1.2 Split into tuning and test sets before choosing any threshold
  - 6.1.1.3 Check every expected page yourself

### 6.2 Measurement

- **Task 6.2.1: `evaluation/metrics.py`**
  - 6.2.1.1 Recall@5, MRR, NDCG, with hand-checked tests
  - 6.2.1.2 Citation accuracy and faithfulness, checked by hand on a sample
  - 6.2.1.3 Correct refusals and false refusals, reported separately
  - 6.2.1.4 P50 and P95 time for each stage
- **Task 6.2.2: Reports**
  - 6.2.2.1 Save date, model, settings and code version with each result

### 6.3 Improvement

- **Task 6.3.1: `docs/failure_log.md`**
  - 6.3.1.1 Record 20 real failures: question, stage, cause, fix, result
- **Task 6.3.2: Tune**
  - 6.3.2.1 Change one thing at a time, on the tuning set only
  - 6.3.2.2 Run the test set once the choices are fixed

**Exit check:** one command produces the results table.

**Defend it**

- *Recall against faithfulness?* Recall asks if the evidence was found. Faithfulness asks if the answer stayed within it.
- *How reliable are 70 questions?* Good for comparing setups, too few to claim production accuracy.
- *Why separate test questions?* Tuning on them would make the score look better than it is.

## Phase 7: Login, security and UI

Goal: real users log in and see only their own documents.

**Learn first:** authentication against authorisation, password hashing, JWT, React state and API calls.

### 7.1 Authentication

- **Task 7.1.1: `core/security.py`**
  - 7.1.1.1 Argon2 hashing; short-lived access token and refresh token
- **Task 7.1.2: `api/v1/auth.py`**
  - 7.1.2.1 Register, login, refresh, current user
  - 7.1.2.2 Never let a user choose their own role or department

### 7.2 Protection

- **Task 7.2.1: Protect every route**
  - 7.2.1.1 Take the user from the token, never from the request body
  - 7.2.1.2 Apply permissions to documents, history, sources and sync
- **Task 7.2.2: `tests/test_permissions.py`**
  - 7.2.2.1 Cross-department, cross-user, changed ID, expired token, oversized upload

### 7.3 Frontend

- **Task 7.3.1: Base**
  - 7.3.1.1 React, Vite, Tailwind, one API client, login guard
- **Task 7.3.2: Pages, one at a time**
  - 7.3.2.1 Login
  - 7.3.2.2 Chat with clickable citations and source excerpt
  - 7.3.2.3 Documents and versions
  - 7.3.2.4 Sync status
  - 7.3.2.5 Evaluation results
  - 7.3.2.6 Loading, empty and error states on each

**Exit check:** security tests pass and another person can use all five pages without help.

**Defend it**

- *Is hiding a button security?* No. The server must refuse the request.
- *Is a JWT encrypted?* A normal signed JWT is not. Anyone holding it can read it, so it carries no secrets.

## Phase 8: Packaging and interview defence

Goal: someone else can run it, and you can explain all of it.

**Learn first:** Docker networking, logging, what you would change at 100 times the load.

### 8.1 Packaging

- **Task 8.1.1: Containers**
  - 8.1.1.1 Backend and frontend Dockerfiles; full Compose file
  - 8.1.1.2 Decide where Ollama runs; from a container, the host is `host.docker.internal`
  - 8.1.1.3 Test from a fresh clone

### 8.2 Documents

- **Task 8.2.1: Write**
  - 8.2.1.1 `README.md` with problem, diagram, measured results, limits, how to run
  - 8.2.1.2 `docs/`: architecture, schema, API, security, evaluation, decision records

### 8.3 Interview

- **Task 8.3.1: Demo**
  - 8.3.1.1 Five minutes: upload, ask, refusal, edit, new answer, permission block
- **Task 8.3.2: Practice**
  - 8.3.2.1 Answer the ten drills in the master plan in under a minute each
  - 8.3.2.2 Draw the ingestion and question flows from memory
  - 8.3.2.3 Fix a bug someone plants for you
- **Task 8.3.3: Resume**
  - 8.3.3.1 List only what exists, with your own measured numbers

**Exit check:** `docker compose up` works from a fresh clone and you pass the drills.

**Defend it**

- *Is it production ready?* No. It lacks SSO, tenant isolation, backups, monitoring and load testing.
- *What changes at 100 times the load?* A separate job queue and workers, a model server, a vector index, connection pooling and monitoring.

## Data sources

Start with 30 to 50 documents from these sources, plus your own. Licences checked on 28 December 2026; check the file you use before republishing it.

| Source | Content | Licence |
| --- | --- | --- |
| [Docker docs](https://github.com/docker/docs) | Containers | Apache 2.0 |
| [Microsoft support articles](https://github.com/MicrosoftDocs/SupportArticles-docs) | Windows and Azure troubleshooting | CC BY 4.0 for text, MIT for code |
| [Kubernetes docs](https://github.com/kubernetes/website) | Infrastructure | CC BY 4.0 |
| [OWASP Cheat Sheets](https://github.com/OWASP/CheatSheetSeries) | Security | Creative Commons (CC BY-SA 4.0) |

- Download with `git clone --depth 1`, or use **Code → Download ZIP** on the repository page.
- Keep a `data/SOURCES.md` with each file’s link and licence.
- Write 10 to 15 short fake company SOPs as PDFs. Give them different departments and make two versions of a few.
- Never use real employer or personal data.
