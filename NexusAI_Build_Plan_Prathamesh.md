# HelpdeskBrain -- your build plan

**Start:** Wednesday 23 December 2026
**Target:** a working, measured, demoable system by the end of week 10 (2 March 2027)

You are using a coding agent to write code. That is fine, and it is how the job is done now. The plan below is built around one rule: **the agent writes, you understand.** If you can't explain a file, it doesn't count.

---

## The learning contract

Four rules. Break them and you'll have a repo you can't defend in an interview.

1. **One module at a time.** Never let the agent write more than one file or one function group in a sitting. Big prompts produce code you'll never read.
2. **Read it before you run it.** For every file: what goes in, what comes out, what it talks to.
3. **Keep a `LEARNING.md` in the repo.** Three lines per file: what it does, why it exists, what breaks if you delete it. This becomes your interview revision sheet.
4. **The explain-back test.** Before moving to the next module, explain the last one to me in your own words, out loud or by voice note. If you can't, we rewrite it smaller.

The coding agent is your hands. I'm your reviewer and your examiner. That split is the whole plan.

---

## Phase 0 -- today, about two hours

Goal: prove the machine works before writing anything real.

1. Install Docker Desktop, Python 3.11+, VS Code, Git, Ollama.
2. `ollama pull qwen2.5:3b` (about 2GB). Test it: `ollama run qwen2.5:3b "say hi"`.
3. Create the repo, `git init`, first commit with just a README.
4. Run Postgres with pgvector: `docker run -d --name helpdesk-pg -e POSTGRES_PASSWORD=dev -p 5432:5432 pgvector/pgvector:pg16`.
5. Connect to it and run `CREATE EXTENSION vector;`. If that works, your foundation is real.

**You can explain:** what Docker is doing here, why Postgres and not SQLite, and what the `vector` extension adds.

**Send me:** your RAM, OS, and the output of `ollama run qwen2.5:3b "say hi"`. If the model takes more than ten seconds for that, we switch to a smaller model or a free API before you build anything on top of it.

---

## Week 1 (23-29 Dec) -- the skeleton and the first PDF

**Goal:** an endpoint that takes a PDF and returns its text, page by page.

- `docker-compose.yml` with Postgres + pgvector
- `backend/app/main.py` -- FastAPI app, one health route
- `backend/app/ingestion/parsers/pdf.py` -- PyMuPDF, returns `[(page_number, text), ...]`
- `POST /api/v1/documents/extract` -- upload a PDF, get the pages back as JSON

**Understand:** why PyMuPDF over pdfplumber, what a page object is, why you keep page numbers at all (citations later).

**Quiz you'll get from me:** why page numbers matter for RAG; what happens when a PDF is a scan with no text layer.

**Demo:** curl the endpoint with a real PDF, see page text come back.

---

## Week 2 (30 Dec - 5 Jan) -- cleaning, chunking, embeddings, pgvector

**Goal:** a question returns the five most relevant chunks.

- `ingestion/cleaners/text.py` -- strip headers, footers, page numbers, repeated boilerplate
- `ingestion/chunkers/recursive.py` -- ~500 tokens, ~75 overlap, keep page + section metadata
- `retrieval/embeddings.py` -- sentence-transformers, `BAAI/bge-small-en-v1.5`
- `retrieval/vector_search.py` -- pgvector cosine search
- `scripts/ingest.py` -- ingest a folder end to end

**Understand:** what an embedding is, why chunk size is a trade-off, why overlap exists, what the `<=>` operator does in pgvector.

**Quiz:** why do headers and footers wreck retrieval; what changes if you halve the chunk size; why cosine and not Euclidean.

**Demo:** type a question in the terminal, get five chunks with their source pages.

---

## Week 3 (6-12 Jan) -- the answer, with citations, and the refusal

**Goal:** an answer that cites the page it came from, and says "I don't have that" when it can't.

- `generation/llm.py` -- Ollama client
- `generation/prompts.py` -- the grounding prompt
- `generation/context_builder.py` -- assemble chunks with source labels
- `generation/citations.py` -- parse and verify cited sources
- `POST /api/v1/chat/query` -- the whole path in one endpoint

**Understand:** the grounding instruction, why citations are verified in code and not trusted from the model, how abstention is decided.

**Quiz:** what makes a citation "correct"; how you decide to abstain; what happens if the model cites a page that wasn't in the context.

**Demo:** three questions -- one answerable, one needing two documents, one unanswerable. The third must refuse.

---

## Week 4 (13-19 Jan) -- hybrid retrieval and reranking, measured

**Goal:** four configurations compared on the same questions, with numbers.

- `retrieval/keyword_search.py` -- Postgres `ts_rank_cd` (say it correctly: this is lexical search, not BM25)
- `retrieval/hybrid_search.py` + `fusion.py` -- reciprocal rank fusion
- `retrieval/reranker.py` -- BGE cross-encoder on the top 30
- `evaluation/benchmarks.py` -- run all four configs

**Understand:** what RRF actually does, why a cross-encoder beats a bi-encoder, where latency goes.

**Quiz:** explain RRF in one sentence; why rerank 30 and not 300; which config won and why you think so.

**Demo:** a table: vector-only vs keyword vs hybrid vs hybrid+rerank, with Recall@5 and MRR.

---

## Week 5 (20-26 Jan) -- the flagship: discovery, sync, versioning

**Goal:** drop a PDF in a folder and watch it become searchable. Edit it and watch version 2 replace version 1.

- `ingestion/sync/watcher.py` -- Watchdog observer
- `ingestion/sync/scanner.py` -- APScheduler safety net
- `ingestion/sync/change_detect.py` -- checksum + source id
- `ingestion/sync/versioning.py` -- new version, archive old, keep history
- `ingestion/sync/incremental.py` -- reuse embeddings for unchanged chunks
- tables: `source_connections`, `sync_items`, `document_versions`
- `POST /api/v1/sources/connect`, `/sync`, `/status`

**Understand:** why checksum and not filename, why the old version stays, how the hash lookup saves embedding calls, what breaks when the embedding model changes.

**Quiz:** walk me through a file change end to end; how many embeddings does a 3-chunk change cost; what happens on delete.

**Demo:** the ninety-second sequence -- drop, index, ask, edit, re-index, ask again.

---

## Week 6 (27 Jan - 2 Feb) -- evaluation you can defend

**Goal:** 60-80 labelled questions, a results file, a failure log.

- `evaluation/datasets/questions.jsonl` -- question, expected answer, expected document, page
- `evaluation/metrics.py` -- Recall@K, MRR, NDCG, faithfulness, citation accuracy, abstention accuracy
- `evaluation/reports/` -- generated results
- `docs/failure_log.md` -- twenty failures and the reason for each

**Understand:** what each metric measures and what it can't; how an LLM judge is used and where it lies.

**Quiz:** why Recall@K and faithfulness measure different things; how you'd spot a regression after a change.

**Demo:** `python -m evaluation.benchmarks` prints a results table you can paste into the README.

---

## Week 7 (3-9 Feb) -- a screen you can show

**Goal:** five pages, not fifteen.

- Login, Chat, Documents, Sync status, Evaluation
- React + Vite + Tailwind, or Streamlit if React is slowing you down
- Citation click opens the source page with the passage highlighted

**Understand:** how the frontend talks to the API, what state lives where.

**Demo:** the whole system used by someone who isn't you.

---

## Week 8 (10-16 Feb) -- auth and permissions

**Goal:** a user cannot retrieve a document they aren't allowed to see.

- JWT auth, hashed passwords
- `document_permissions` enforced **inside the retrieval query**, not after it
- tests: cross-department access, cross-user access, prompt injection inside a document

**Understand:** why filtering after retrieval is a data leak, how RLS works as a second layer.

**Quiz:** how would you prove no unauthorised chunk ever reaches the prompt.

---

## Week 9 (17-23 Feb) -- ship it

**Goal:** `docker compose up` runs everything.

- Dockerfile for the backend, Compose for backend + frontend + Postgres
- Pytest suite: ingestion, chunking, retrieval, citations, permissions
- `docs/architecture.md`, `docs/api.md`, `docs/evaluation.md`
- `README.md` with the numbers table at the top

---

## Week 10 (24 Feb - 2 Mar) -- the interview package

- Five-minute demo video, recorded once, no editing
- README final pass: problem, architecture, numbers, failure log, what you'd do next
- Resume bullets: only features that exist and that you can explain
- Run the ten drills in Section 20 of the blueprint until you can do them cold

---

## How to work with the coding agent

Good prompt:

> "In `backend/app/ingestion/chunkers/recursive.py`, write a function `chunk_pages(pages, size=500, overlap=75)` that takes the list of (page_number, text) and returns a list of dicts with text, page_number, chunk_index. Preserve page numbers. No other files."

Bad prompt:

> "Build the ingestion pipeline."

Then: read the file line by line, ask me about anything unclear, and only then run it. If the agent produces something you can't follow, say "rewrite this in the simplest possible way and explain each line in comments" -- then delete the comments once you understand them.

---

## How to work with me

- **Stuck on an error:** send the error text and the file. I'll debug with you, not for you.
- **"Why is this here?"** -- ask me anything, any time. That's the point of the plan.
- **End of each week:** send me the demo and I'll quiz you before you move on.
- **If a week slips:** tell me. We'll cut scope, not standards.

---

## What we cut from v1, on purpose

RBAC with tenants, row-level security, Google Drive and GitHub sync, incident intelligence, OpenTelemetry and Prometheus, model management UI, GraphRAG.

All of it is in the blueprint and all of it is v2. If you finish v1 early, the next thing you add is Google Drive sync, because it extends the flagship feature and demos beautifully.
