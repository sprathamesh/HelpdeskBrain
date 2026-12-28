# HelpdeskBrain — `LEARNING.md` (Interview Revision Sheet)

> **Rule:** Three lines per file. Written **after** you understand the code—not before.  
> Review this file before any mock interview or architecture walkthrough.

---

## Quick Template

Copy and fill this block after every completed sub-task:

```markdown
### `path/to/file.ext`
- **What it does:** One sentence describing inputs, behavior, and outputs.
- **Why it exists:** What architectural or product problem it solves.
- **What breaks if deleted:** Exact downstream failure or missing capability.
```

---

## Stage 1 — Foundation & v1 Spine

### Infrastructure & Entrypoint

<!-- Add entries for: docker-compose.yml, backend/app/main.py, backend/app/core/config.py -->

### Ingestion (Extraction, Cleaning, Chunking)

<!-- Add entries for: parsers/pdf.py, cleaners/text.py, chunkers/recursive.py, scripts/ingest.py -->

### Embeddings & Vector Baseline

<!-- Add entries for: retrieval/embeddings.py, retrieval/vector_search.py -->

### Grounded Generation, Citations & Abstention

<!-- Add entries for: generation/llm.py, generation/prompts.py, generation/context_builder.py, generation/citations.py -->

---

## Stage 2 — Retrieval Quality & Flagship Sync

### Hybrid Retrieval & Reranking

<!-- Add entries for: retrieval/keyword_search.py, retrieval/fusion.py, retrieval/hybrid_search.py, retrieval/reranker.py -->

### Automated Discovery, Versioning & Incremental Embeddings

<!-- Add entries for: sync/watcher.py, sync/scanner.py, sync/change_detect.py, sync/versioning.py, sync/incremental.py -->

---

## Stage 3 — Evaluation, Security & UI

### Evaluation Harness

<!-- Add entries for: evaluation/datasets.py, evaluation/metrics.py, evaluation/benchmarks.py -->

### Auth & Retrieval-Time Permissions

<!-- Add entries for: core/security.py, api/v1/auth.py, tests/test_permissions.py -->

### React + Vite + Tailwind Frontend

<!-- Add entries for: services/api.ts, pages/Login.tsx, pages/Chat.tsx, pages/Documents.tsx, pages/SyncStatus.tsx, pages/Evaluation.tsx -->

---

## My Explain-Back Notes (Optional Scratchpad)

Use this space for tricky concepts you want to drill in under 60 seconds (e.g., RRF formula, cosine vs. Euclidean distance, checksum versioning, why Postgres FTS ≠ BM25, why post-retrieval ACL leaks data).