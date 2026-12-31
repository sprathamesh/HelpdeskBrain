<div align="center">

# 🧠 HelpdeskBrain

**Enterprise IT Intelligence Copilot — Local-First RAG with Grounded Citations, Hybrid Retrieval & Automated Doc Sync**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-336791?logo=postgresql&logoColor=white)](https://github.com/pgvector/pgvector)
[![Ollama](https://img.shields.io/badge/Ollama-Local%20LLM-000000?logo=ollama&logoColor=white)](https://ollama.com/)
[![React](https://img.shields.io/badge/React-Vite%20%2B%20Tailwind-61DAFB?logo=react&logoColor=black)](https://react.dev/)

*Ask technical questions across internal IT docs, get cited answers with exact page references — or an honest refusal when evidence is missing.*

</div>

---

## Why HelpdeskBrain?

Most RAG demos stop at *upload a PDF → chat*. **HelpdeskBrain** is built like a real engineering product:

- **Automated Discovery, Sync & Versioning** — Watch a local folder, detect new/changed files by **content checksum** (not just filename), keep full version history, and re-embed only what changed.
- **Measured Hybrid Retrieval** — Benchmarks four retrieval strategies side-by-side: `vector-only` vs `keyword-only (FTS)` vs `hybrid (RRF)` vs `hybrid + cross-encoder reranking`.
- **Grounded Answers & Honest Abstention** — Every claim is mapped to a verified `[S1]` source citation with document name and page number. Weak evidence triggers abstention + escalation instead of hallucinations.
- **Retrieval-Time Permissions** — Access filters run *inside* the SQL/vector query so unauthorized chunks never leave PostgreSQL or reach the LLM prompt.
- **100% Free & Local-First** — Runs locally with Ollama, `BAAI/bge-small-en-v1.5`, and PostgreSQL + `pgvector`. No paid APIs required.

---

## Architecture

```mermaid
flowchart LR
    U[User / React UI] --> API[FastAPI API]
    API --> Q[Query Pipeline]
    F[Watched Folder] --> S[Sync & Checksum Engine]
    S --> I[Ingestion: Parse → Clean → Chunk → Embed]
    I --> DB[(PostgreSQL + pgvector)]
    Q --> DB
    Q --> R[Hybrid Search + RRF + Reranker]
    R --> LLM[Ollama Local LLM]
    LLM --> C[Citation Verify & Abstention]
    C --> U
```

---

## Core Tech Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Backend** | Python, FastAPI, Pydantic | REST API, validation, orchestration |
| **Database** | PostgreSQL 16 + `pgvector` | Relational data, permissions, vector similarity & FTS |
| **Local LLM** | Ollama (`qwen2.5:3b`) | Grounded answer generation |
| **Embeddings** | `BAAI/bge-small-en-v1.5` (384-d) | Dense semantic vectors |
| **Reranking** | BGE Cross-Encoder | Precision reranking of top candidates |
| **Parsing** | PyMuPDF (`fitz`), `python-docx` | Page-aware document extraction |
| **Sync Engine** | Watchdog + APScheduler | Real-time folder watching + polling fallback |
| **Frontend** | React + Vite + Tailwind CSS | Chat, citations, documents, sync & evaluation UI |
| **Testing & Eval** | Pytest, custom harness, RAGAS | Retrieval & generation quality benchmarks |
| **Deployment** | Docker Compose | Reproducible local stack |

---

## Build Roadmap (v1 Spine)

| Phase | Milestone | Exit Check |
| :---: | :--- | :--- |
| **0** | Local setup (Git, Python, Docker, `pgvector`, Ollama) | `vector` extension active & local LLM responds |
| **1** | FastAPI skeleton + page-aware PDF extraction | `/documents/extract` returns clean page JSON + tests pass |
| **2** | Cleaning, section-aware chunking, embeddings, vector search | Top-5 permission-filtered chunks + baseline Recall@5 |
| **3** | Ollama generation, citation verification, abstention | Single-doc, multi-doc & unanswerable queries pass |
| **4** | Hybrid retrieval (RRF) + cross-encoder reranking | 4-config benchmark table with real numbers |
| **5** | Automated folder sync, checksums, versioning, incremental embed | Drop/edit PDF → auto-indexed as v1 → v2 |
| **6** | 60–80 question evaluation harness & failure log | Reproducible metrics report |
| **7** | Minimal UI (Login, Chat, Docs, Sync, Eval) & Auth/RBAC security | Cross-dept & prompt-injection tests pass |
| **8** | Packaging, Docker Compose & documentation | One command runs the full stack |

> **v2 (after v1 is solid):** Google Drive & GitHub sync, incident intelligence, observability stack, tenant isolation, GraphRAG.

---

## Project Setup Status

| Tool | Status |
| :--- | :--- |
| **Git** | `2.52.0.windows.1` |
| **Python** | `3.14.3` |
| **Node.js** | `v26.15.1` |
| **Docker** | Ready (`pgvector/pgvector:pg16` running, `vector 1.0.0` persisted) |
| **Ollama** | Installed (`qwen2.5:3b`) |

---

## Baseline Retrieval Benchmark (Phase 2 — Measured)

Evaluated on **40 real technical documents (1,732 chunks)** indexed in PostgreSQL + `pgvector` with `BAAI/bge-small-en-v1.5` (384-d) and retrieval-time department ACL filtering, across **25 realistic end-user helpdesk questions** (`evaluation/datasets/questions.jsonl`):

| Configuration | Hits | Recall | MRR |
| :--- | :---: | :---: | :---: |
| **Vector top-5 (served results)** | **23 / 25** | **0.9200 (92.0%)** | **0.7967** |
| **Vector top-50 (candidate pool)** | **25 / 25** | **1.0000 (100.0%)** | **0.8067** |

The expected document is always inside the top-50 pool, so Phase 4 measures how much a cross-encoder recovers when it cuts 50 candidates down to 5.

---

## Quick Start (Phase 0)

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Start PostgreSQL + pgvector
docker run -d --name helpdesk-pg `
  -e POSTGRES_USER=helpdesk `
  -e POSTGRES_PASSWORD=dev `
  -e POSTGRES_DB=helpdeskbrain `
  -v helpdesk_pgdata:/var/lib/postgresql/data `
  -p 5432:5432 `
  pgvector/pgvector:pg16

# 3. Enable pgvector extension
docker exec -it helpdesk-pg psql -U helpdesk -d helpdeskbrain -c "CREATE EXTENSION IF NOT EXISTS vector;"

# 4. Pull & test local LLM
ollama pull qwen2.5:3b
ollama run qwen2.5:3b "say hi"
```

---

## Planning & Reference Docs

All blueprint and learning files live in [`Initial_Docs/`](Initial_Docs/):

- `HelpdeskBrain_Enterprise_IT_Intelligence_Copilot_v2.md` — Full architecture blueprint
- `HelpdeskBrain_implementation_guide.md` — Phase-by-phase build guide & exit checks
- `HelpdeskBrain_Build_Plan_Prathamesh.md` — 10-week schedule & learning contract
- `HelpdeskBrain_agent_rules.md` — Collaboration rules
- `HelpdeskBrain_learning_log.md` — 3-line-per-file interview revision template

---

<div align="center">

Built by **Prathamesh** · *Local-first, measured, and interview-defensible.*

</div>
