# HelpdeskBrain — Coding Agent Rules (`AGENTS.md`)

> **Core Mandate:** *The agent writes, you understand.*  
> If the developer cannot explain a file—its inputs, outputs, dependencies, and failure modes—the task is **not complete**.

This file governs how any AI coding agent (VS Code, Cursor, Antigravity, etc.) must operate inside the **HelpdeskBrain** repository. Read and obey every rule below on every single sub-task.

---

## 1. Environment & Hardware Guardrails

The target development machine is:
- **CPU:** AMD Ryzen 5 8645HS w/ Radeon 760M Graphics
- **RAM:** 16.0 GB (15.2 GB usable)
- **GPU:** NVIDIA GeForce RTX 2050 (**4 GB VRAM**)
- **Storage:** ~324 GB free

**Mandatory engineering constraints:**
1. **Respect the 4 GB VRAM ceiling.** Do not load multiple heavy models into GPU memory simultaneously. Default embeddings (`BAAI/bge-small-en-v1.5`, 384-dim) and reranking to predictable, bounded batch sizes.
2. **Keep LLM inference swappable.** All local LLM calls (e.g., Ollama `qwen2.5:3b`) must sit behind `backend/app/generation/llm.py` so providers can be swapped cleanly.
3. **Protect system RAM during ingestion.** Stream PDF extraction page by page, chunk in bounded batches, and design ingestion/sync jobs to be resumable.
4. **Honest terminology.** PostgreSQL full-text search (`ts_rank_cd`) is **lexical search**, not BM25. Never label it BM25 in code comments, API responses, or docs.

---

## 2. Reconciled Repository Folder Structure

Never invent new top-level directories or scatter files outside this layout. This structure reconciles `HelpdeskBrain_Enterprise_IT_Intelligence_Copilot_v2.md` with the v1 spine (`ingestion/sync/`, `LEARNING.md`, `AGENTS.md`, `docs/adr/`, `docs/failure_log.md`).

```text
helpdesk-brain/
├── AGENTS.md                        # This file — rules for coding agents
├── LEARNING.md                      # Living interview revision sheet (3 lines/file)
├── README.md                        # Project overview + real measured benchmark table
├── docker-compose.yml               # Local stack (Postgres+pgvector, backend, frontend)
├── .env.example                     # Required environment variables (never commit .env)
├── .gitignore
│
├── frontend/                        # React + Vite + Tailwind CSS (5 core v1 views)
│   ├── src/
│   │   ├── components/              # Reusable UI (citation highlight, upload modal, badges)
│   │   ├── pages/                   # Login, Chat, Documents, SyncStatus, Evaluation
│   │   ├── layouts/                 # App shell, sidebar, auth wrapper
│   │   ├── services/                # Typed API client matching FastAPI Pydantic schemas
│   │   ├── hooks/                   # Custom React hooks
│   │   └── context/                 # Auth & minimal app state
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint, health route, router mounts
│   │   ├── api/v1/                  # REST route handlers (auth, documents, chat, sources, eval)
│   │   ├── core/                    # Config, env loading, security/JWT/Argon2, logging
│   │   ├── database/                # SQLAlchemy engine, session, pgvector setup, migrations
│   │   ├── models/                  # ORM models (documents, chunks, versions, sync, users)
│   │   ├── schemas/                 # Pydantic request/response contracts
│   │   ├── services/                # Business logic orchestration
│   │   ├── middleware/              # Error handling, request timing, rate limits
│   │   ├── workers/                 # Background ingestion/sync runner
│   │   ├── ingestion/
│   │   │   ├── parsers/             # pdf.py (PyMuPDF), docx, txt/md parsers
│   │   │   ├── cleaners/            # text.py (strip headers, footers, page boilerplate)
│   │   │   ├── chunkers/            # recursive.py (~500 tokens, ~75 overlap, metadata)
│   │   │   ├── metadata/            # Document/page/section metadata builders
│   │   │   └── sync/                # Flagship v1: watcher.py, scanner.py, change_detect.py,
│   │   │                            #              versioning.py, incremental.py
│   │   ├── retrieval/
│   │   │   ├── embeddings.py        # BAAI/bge-small-en-v1.5 (384-dim) wrapper
│   │   │   ├── vector_search.py     # pgvector cosine (<=>) search + ACL predicate
│   │   │   ├── keyword_search.py    # Postgres ts_rank_cd lexical search + ACL predicate
│   │   │   ├── fusion.py            # Reciprocal Rank Fusion (RRF)
│   │   │   ├── hybrid_search.py     # Vector + lexical + RRF pipeline
│   │   │   └── reranker.py          # BGE cross-encoder on top candidates
│   │   ├── generation/
│   │   │   ├── llm.py               # Ollama client (swappable provider interface)
│   │   │   ├── prompts.py           # Grounded system prompts & refusal instructions
│   │   │   ├── context_builder.py   # Assemble chunks with source/page labels
│   │   │   └── citations.py         # Code-level parsing & verification of cited sources
│   │   └── evaluation/
│   │       ├── datasets.py          # Loader for questions.jsonl
│   │       ├── metrics.py           # Recall@K, MRR, NDCG, faithfulness, citation, abstention
│   │       └── benchmarks.py        # 4-config comparison runner
│   ├── tests/                       # Pytest: ingestion, chunking, retrieval, citations, ACL
│   ├── requirements.txt
│   └── Dockerfile
│
├── evaluation/
│   ├── datasets/                    # questions.jsonl (60–80 labelled Q&A for v1)
│   ├── results/                     # Raw JSON/CSV benchmark outputs
│   └── reports/                     # Generated Markdown evaluation summaries
│
├── docs/
│   ├── architecture.md              # System, ingestion, query, and sync diagrams
│   ├── database-schema.md           # ERD, DDL, indexes, versioning model
│   ├── api.md                       # OpenAPI summary and example payloads
│   ├── security.md                  # Threat model, retrieval-time ACL, prompt injection
│   ├── evaluation.md                # Evaluation methodology and benchmark tables
│   ├── failure_log.md               # Categorized failure analysis (20+ entries)
│   └── adr/                         # Lightweight Architecture Decision Records
│
└── scripts/
    └── ingest.py                    # End-to-end CLI ingestion script for local folders
```

**Note on v1 vs. v2:** Do not create folders or stub code for Google Drive/GitHub sync, multi-tenant RLS, incident intelligence, OpenTelemetry/Prometheus, or GraphRAG until the v1 spine exit gates are passed.

---

## 3. Mandatory Execution Protocol (Every Sub-Task)

For **every single sub-task** assigned to you, follow these 6 steps in exact order:

### Step 1 — Scope Lock
- Modify or create **only** the single file or single function group requested.
- **Never** rewrite unrelated files, silently install unapproved libraries, or introduce v2 features early.
- If a requested change requires touching another file, **stop and ask** first.

### Step 2 — Pre-Code Contract (Before Writing Code)
State briefly in plain English:
- **File path:** Exact path in the folder structure above.
- **Inputs:** Types, shapes, and assumptions.
- **Outputs:** Return type, schema, or side effects.
- **Dependencies:** Which modules, DB tables, or env vars it touches.
- **Edge cases:** At least 2 concrete failure modes to handle.

### Step 3 — Clean, Minimal Implementation
- Write the simplest, most readable code that satisfies the contract.
- Use explicit type hints and Pydantic models for API/data boundaries.
- Enforce document permissions **inside** retrieval queries—never filter unauthorized chunks after retrieval.
- Never trust LLM-generated citations without code-level verification against retrieved chunk IDs/pages.

### Step 4 — Post-Task Walkthrough (Mandatory After Writing Code)
Explain the completed code in plain English:
1. **What goes in and what comes out** (trace one real example).
2. **Why this approach** (key design choice or trade-off vs. an alternative).
3. **What breaks on bad input** (empty PDF, missing env var, DB timeout, etc.).

### Step 5 — Interview Q&A Block (Mandatory After Every Sub-Task)
Provide **3 to 5 targeted interview questions with crisp, defensible answers** tied directly to the code you just wrote:
- At least one **design trade-off** question (*"Why X instead of Y?"*).
- At least one **failure / debugging** question (*"What breaks if...?"*).
- At least one **scaling / production** question (*"How would this change at 100x load?"*).

### Step 6 — `LEARNING.md` Entry & Explain-Back Gate
1. Output a **ready-to-paste 3-line entry** for `LEARNING.md`:
   ```markdown
   ### `path/to/file.py`
   - **What it does:** ...
   - **Why it exists:** ...
   - **What breaks if deleted:** ...
   ```
2. **Stop immediately** and end with one short prompt asking the developer to explain the module back in their own words before moving to the next sub-task.

---

## 4. Red Lines (Never Do These)

- Never generate placeholder or fabricated benchmark numbers in docs or README.
- Never swallow exceptions silently (`except Exception: pass`). Log or raise explicitly.
- Never commit secrets, API keys, `.env` files, or large binary model weights.
- Never proceed to the next sub-task without developer approval.

---

## 5. Automatic Q&A Logging

- Whenever the developer asks a conceptual, architectural, or command-explanation question, automatically append a concise, interview-ready Q&A entry to `Initial_Docs/HelpdeskBrain_QA_Log.md` **without asking for permission first**.
- Group entries by Phase (e.g., Phase 0 — Setup, Phase 1 — Skeleton & PDF Extraction, etc.).
- Keep each entry short, accurate, and easy to revise before an interview.