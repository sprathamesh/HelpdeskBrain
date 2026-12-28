# HelpdeskBrain -- Enterprise IT Intelligence Copilot

**Full blueprint, v2 (23 Dec 2026)** -- merged from the original blueprint plus the automated discovery, synchronization and versioning design, with review notes and a re-sequenced build plan.

------------------------------------------------------------------------

## 0. Review notes (written 23 Dec 2026)

**What is genuinely strong here**

- The automated discovery and synchronization engine (Section 18) is the differentiator. Almost no junior portfolio has checksum-based change detection, document versioning and incremental embedding reuse. It is the part an interviewer will remember.
- Evaluation designed as four configurations -- vector only, keyword only, hybrid, hybrid plus reranking -- is the right shape. It turns "I built a RAG" into "I measured which retrieval strategy won".
- Abstention is specified as a product behaviour, not an afterthought. That is the demo-vs-product line.
- Permission filtering applied **during retrieval** rather than after it. Most candidates get this wrong.

**What will break it**

The scope. Nineteen tables, fifteen UI pages, RBAC with row-level security and tenant isolation, Google Drive and GitHub sync, incident intelligence, observability and a 200-question evaluation set is a four to six month solo build at production quality. Attempted as written, the realistic outcome is a half-built system with no demo.

The fix is not to shrink the ambition. It is to define **v1 as the spine** and treat everything else as v2:

> local folder sync -> parse -> clean -> chunk -> embed -> pgvector -> hybrid retrieval -> rerank -> grounded answer with citation -> abstain when evidence is missing -> 60-80 question evaluation -> one working UI.

If that spine works and is measured, you have a flagship. Everything else is adding rooms to a house that already stands.

**Specific technical cautions**

- **PostgreSQL full-text search is not BM25.** `ts_rank_cd` is a lexical ranker, not BM25. If you want true BM25 inside Postgres, use ParadeDB's `pg_search`. Know the difference -- interviewers ask, and "I used Postgres FTS and called it BM25" is a bad answer.
- **Local inference cost.** A quantised 3B model needs roughly 8GB of RAM to be usable. Embedding 1,000 documents locally takes hours, not minutes. Batch the work, log progress, and make ingestion resumable from the start.
- **200 evaluation questions is more than you need for credibility.** 60-80 carefully labelled questions, including unanswerable ones, will carry the same weight and will actually get finished.
- **React first is the classic trap.** A fifteen-page React app before the retrieval works is how week three dies. Build the API, hit it from `/docs`, and add the UI once the answers are good.
- **"Sell it to a company" is two different goals.** This project sells *you* in interviews. Selling the *software* means multi-tenant SaaS, support, compliance and sales -- a different business. Keep the project aimed at the first goal; it is the one that gets you hired.

**Re-sequenced ten-week plan** (see Section 10 for the original)

| Week | Work | Demoable at the end |
| ---- | ---- | ---- |
| 1 | Python, Docker, Postgres, FastAPI skeleton, one PDF to text | An endpoint that returns extracted text |
| 2 | Cleaning, chunking, embeddings, pgvector, semantic search | Top-5 chunks for a question, printed |
| 3 | Ollama integration, grounded prompt, citations, abstention | An answer with a page reference |
| 4 | Keyword search, hybrid, RRF, reranker, four-config comparison | A retrieval benchmark table |
| 5 | Local folder sync, checksums, versioning, incremental embeddings | Drop a PDF in a folder, it appears |
| 6 | Evaluation harness, 60-80 labelled questions, results report | A numbers table you can defend |
| 7 | Minimal UI: chat, documents, sync status, evaluation, login | A screen you can show |
| 8 | Auth and document permissions enforced in retrieval | A security test that passes |
| 9 | Docker Compose, tests, documentation | One command to run it all |
| 10 | Demo video, README, resume bullets, interview drills | The interview package |

**v2, after the spine is solid:** Google Drive and GitHub sync, incident intelligence, observability stack, tenant isolation, model management UI, GraphRAG.

------------------------------------------------------------------------


## 1. Product vision

Organizations accumulate technical manuals, SOPs, troubleshooting
guides, security policies, and support tickets. Employees waste time
searching across these sources or asking IT teams repetitive questions.

HelpdeskBrain lets authorized users ask natural-language questions, retrieves
relevant internal knowledge, reranks evidence, and generates answers
with citations. If evidence is insufficient, it abstains and recommends
escalation rather than inventing a solution.

### Example

Question: "My laptop connects to Wi-Fi, but I cannot access the company
portal. What should I do?"

The system: 1. Understands the issue and extracts useful search terms.
2. Searches authorized documentation and historical incidents. 3.
Combines semantic and keyword results. 4. Reranks candidate passages. 5.
Generates an answer grounded in retrieved evidence. 6. Displays document
names, page numbers, and source excerpts. 7. Offers feedback or
escalation if evidence is insufficient.

### User roles

  -----------------------------------------------------------------------
  Role                                Capabilities
  ----------------------------------- -----------------------------------
  Admin                               Manage users, departments,
                                      documents, settings, and audit logs

  IT Manager                          Review incidents, analytics, and
                                      knowledge quality

  IT Engineer                         Search technical knowledge and
                                      investigate incidents

  Employee                            Ask questions and access authorized
                                      knowledge
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 2. Product modules

1.  **Knowledge Management:** Upload PDF, DOCX, TXT, Markdown, CSV, and
    HTML; manage metadata, versions, status, and access.
2.  **RAG Chat:** Conversational Q&A, follow-up questions, history,
    citations, and source inspection.
3.  **Advanced Retrieval:** Query rewriting, vector search, BM25-style
    keyword search, hybrid fusion, metadata filtering, and reranking.
4.  **Incident Intelligence:** Find similar historical tickets and
    documented resolutions.
5.  **Evaluation Center:** Measure retrieval quality, faithfulness,
    answer relevance, citation accuracy, abstention, and latency.
6.  **Monitoring:** Track requests, errors, latency, model
    configuration, resource usage, and feedback.
7.  **Security:** Authentication, RBAC, tenant isolation, document
    permissions, rate limits, and audit logs.
8.  **Model Management:** Configure local LLMs, embeddings, chunking,
    prompts, and retrieval parameters.
9.  **Automated Discovery and Synchronization:** Watch connected sources,
    detect new and changed documents by checksum, version them, and
    re-embed only what changed. This is the flagship module -- full design
    in Section 18.

Build the core system first. GraphRAG, agentic workflows, and multimodal
retrieval are later extensions, not prerequisites.

------------------------------------------------------------------------

## 3. Free-first technology stack

  ------------------------------------------------------------------------
  Layer                   Recommended technology   Purpose
  ----------------------- ------------------------ -----------------------
  Frontend                React + Vite             Web application

  Styling                 Tailwind CSS             UI

  Backend                 Python + FastAPI         REST APIs

  Database                PostgreSQL               Relational data

  Vector search           pgvector                 Embedding storage and
                                                   similarity search

  Keyword search          PostgreSQL full-text     Lexical retrieval
                          search                   

  Local inference         Ollama                   Run local LLMs

  Embeddings              BAAI/bge-small-en-v1.5   384-dimensional
                                                   embeddings

  Reranking               BGE reranker model       Relevance ranking

  Parsing                 PyMuPDF, python-docx     Document extraction

  Advanced parsing        Docling                  Complex layouts and
                                                   tables

  Validation              Pydantic                 Request and data
                                                   validation

  Evaluation              RAGAS + custom Python    RAG quality measurement

  Testing                 Pytest                   Automated tests

  Deployment              Docker Compose           Reproducible local
                                                   deployment

  Observability           OpenTelemetry +          Traces and metrics
                          Prometheus; optional     
                          self-hosted Langfuse     
  ------------------------------------------------------------------------

**Architecture decision:** Start with PostgreSQL + pgvector instead of
adding a separate vector database. This keeps relational metadata,
permissions, and embeddings in one system. Benchmark Qdrant later if
needed.

**Hardware note:** Start with a quantized 3B--4B instruct model and a
small embedding model if hardware is limited. Model size, context
length, and reranker performance depend on available RAM/VRAM. "Free"
means no paid API is required; hardware and electricity still have
costs.

Useful references: - Ollama: https://ollama.com/ - Hugging Face:
https://huggingface.co/ - pgvector:
https://github.com/pgvector/pgvector - PostgreSQL:
https://www.postgresql.org/docs/ - FastAPI:
https://fastapi.tiangolo.com/ - RAGAS: https://docs.ragas.io/ -
Langfuse: https://langfuse.com/docs - Docling:
https://docling-project.github.io/docling/

------------------------------------------------------------------------

## 4. System architecture

``` text
                         React + Tailwind frontend
          Chat | Knowledge Base | Incidents | Evaluation | Admin
                                  |
                                  v
                         FastAPI application
             Authentication | RBAC | Validation | Rate limits
                    /                         \
                   /                           \
                  v                             v
        DOCUMENT INGESTION                 QUERY PIPELINE
        Upload and validate                Query classification
        Extract text/tables                Query rewriting
        Clean and normalize                Permission-scoped retrieval
        Extract metadata                   Vector search
        Chunk content                      Keyword search
        Generate embeddings                Result fusion (RRF)
        Index in PostgreSQL                Cross-encoder reranking
                  |                        Context assembly
                  |                        LLM generation
                  |                        Citation/evidence checks
                  v                             |
             PostgreSQL + pgvector <------------+
                  |
                  v
          Observability and evaluation
       Logs | Traces | Metrics | Benchmarks
```

### 4.1 Ingestion pipeline

``` text
Upload
  -> File validation
  -> Text/table extraction
  -> Cleaning and normalization
  -> Metadata extraction
  -> Chunking
  -> Embedding generation
  -> Store chunks and vectors
  -> Mark document indexed
```

Use a background worker for parsing and embedding. Do not process large
documents inside the upload HTTP request. A Python worker with Redis/RQ
is one option; a PostgreSQL-backed job queue is another.

Document statuses: - uploaded - processing - indexed - failed -
reindexing - archived

### 4.2 Chunking

Implement and compare: - Fixed-size chunking: simple baseline. -
Recursive chunking: split by headings, paragraphs, and sentences. -
Semantic chunking: split when topic or meaning changes.

Initial experiment: - Chunk size: approximately 500 tokens. - Overlap:
approximately 75 tokens. - Preserve headings, page numbers, table
context, document ID, version, and permissions.

These are starting values, not universal optimal settings. Tune them
using the evaluation dataset.

Example chunk metadata:

``` json
{
  "document_id": "DOC-001",
  "chunk_id": "CHUNK-001",
  "content": "Steps to troubleshoot network connectivity...",
  "metadata": {
    "department": "IT",
    "category": "Networking",
    "source": "network_manual.pdf",
    "page_number": 12,
    "version": "1.0"
  }
}
```

Metadata enables filtering, authorization, citations, version
management, and traceability.

### 4.3 Advanced retrieval pipeline

``` text
User question
    |
    v
Query classification / rewriting
    |
    +--------------------------+
    |                          |
    v                          v
Vector search              Keyword search
    |                          |
    +------------+-------------+
                 |
                 v
          Result fusion (RRF)
                 |
                 v
             Reranking
                 |
                 v
    Authorization-scoped candidates
                 |
                 v
          Context assembly
                 |
                 v
           LLM generation
                 |
                 v
       Citation/evidence checks
                 |
                 v
          Final response
```

Important: tenant and document permission filters must be applied in the
retrieval query itself. Do not retrieve unauthorized content and expect
the LLM to hide it.

#### Retrieval techniques

**Vector search:** Finds semantically similar passages even when wording
differs.

**Keyword search:** Helps with exact error codes, product names,
commands, and identifiers.

**Hybrid search:** Combines lexical and semantic rankings. Reciprocal
Rank Fusion is a practical starting point:

\[ RRF(d)=`\sum`{=tex}\_{r `\in `{=tex}R}`\frac{1}{k+rank_r(d)}`{=tex}
\]

**Reranking:** Retrieve candidate passages, then use a cross-encoder to
rank them against the original question.

Example experiment configuration: - Vector search: top 20 - Keyword
search: top 20 - Fusion: top 20 - Reranking: top 5 - Context: top 3--5

Treat these as experimental defaults. Measure whether they improve
quality and latency.

**Query rewriting:** Expand vague questions while retaining the original
query. For example, "VPN not working" could be expanded to include
connection failure, authentication, and network troubleshooting terms.
Rewriting can lose details, so evaluate it.

**GraphRAG -- later phase:** Extract relationships such as Application →
depends on → Database, or Incident → resolved by → Procedure. Use graph
traversal for questions requiring multi-hop relationships.

------------------------------------------------------------------------

## 5. Database schema

Use PostgreSQL as the central data store.

### Core tables

  -----------------------------------------------------------------------
  Table                               Key columns
  ----------------------------------- -----------------------------------
  tenants                             id UUID PK, name, created_at

  departments                         id UUID PK, tenant_id FK, name

  users                               id UUID PK, tenant_id FK,
                                      department_id FK, name, email
                                      UNIQUE, password_hash, role,
                                      is_active, created_at

  documents                           id UUID PK, tenant_id FK,
                                      uploaded_by FK, filename,
                                      file_type, storage_path, version,
                                      category, status, checksum,
                                      created_at

  document_permissions                id UUID PK, document_id FK,
                                      department_id FK, access_level

  chunks                              id UUID PK, document_id FK,
                                      chunk_index, content, embedding
                                      VECTOR(384), metadata JSONB,
                                      token_count, created_at

  conversations                       id UUID PK, user_id FK, title,
                                      created_at

  messages                            id UUID PK, conversation_id FK,
                                      role, content, retrieved_chunk_ids
                                      JSONB, latency_ms, created_at

  feedback                            id UUID PK, message_id FK, user_id
                                      FK, rating, comment, created_at

  incidents                           id UUID PK, tenant_id FK, title,
                                      description, category, resolution,
                                      status, created_at

  incident_document_links             incident_id FK, document_id FK

  evaluation_runs                     id UUID PK, dataset_name,
                                      model_name, retrieval_config JSONB,
                                      metrics JSONB, created_at

  audit_logs                          id UUID PK, user_id FK, action,
                                      resource_id, details JSONB,
                                      created_at

  ingestion_jobs                      id UUID PK, document_id FK, status,
                                      error_message, started_at,
                                      completed_at

  model_configs                       id UUID PK, name, provider,
                                      model_name, parameters JSONB,
                                      is_active

  prompt_versions                     id UUID PK, name, version,
                                      template, created_at
  -----------------------------------------------------------------------

### Database considerations

-   Add tenant ownership to all tenant-scoped records.
-   Use PostgreSQL Row-Level Security as an additional isolation layer.
-   Enforce authorization in application queries as well as database
    policy.
-   Store uploaded files outside PostgreSQL, using private local storage
    initially.
-   Use soft deletion and retain audit records according to a defined
    retention policy.
-   Add indexes for tenant IDs, document IDs, timestamps, and common
    filters.
-   Add a vector index after checking the pgvector index type and
    distance operator supported by the chosen embedding model.
-   If changing embedding models or dimensions, plan a controlled
    re-embedding migration.

The 384 dimension above corresponds to BAAI/bge-small-en-v1.5. Confirm
the model output dimension before creating the column.

------------------------------------------------------------------------

## 6. API design

Base URL: `/api/v1`

  Method   Endpoint                    Purpose
  -------- --------------------------- ---------------------------
  POST     `/auth/register`            Register user
  POST     `/auth/login`               Login
  POST     `/auth/refresh`             Refresh token
  GET      `/auth/me`                  Current user
  POST     `/documents/upload`         Upload document
  GET      `/documents`                List authorized documents
  GET      `/documents/{id}`           Document details
  DELETE   `/documents/{id}`           Archive document
  POST     `/documents/{id}/reindex`   Reindex document
  GET      `/ingestion/jobs/{id}`      Job status
  POST     `/chat/query`               Ask a question
  GET      `/chat/history`             Conversation history
  GET      `/chat/{id}`                Read conversation
  POST     `/feedback`                 Submit feedback
  POST     `/incidents`                Create incident
  GET      `/incidents/search`         Search incidents
  GET      `/analytics/overview`       Analytics
  POST     `/evaluation/run`           Run evaluation
  GET      `/evaluation/results`       Evaluation results
  GET      `/admin/users`              User management
  GET      `/admin/audit-logs`         Audit logs

### Example chat request

``` json
{
  "conversation_id": null,
  "question": "Why is my VPN connection failing?",
  "filters": {
    "category": "Networking"
  }
}
```

### Example chat response

``` json
{
  "answer": "The documented troubleshooting steps are...",
  "status": "answered",
  "sources": [
    {
      "document_id": "DOC-001",
      "filename": "vpn_troubleshooting.pdf",
      "page": 12,
      "chunk_id": "CHUNK-001",
      "relevance_score": 0.91
    }
  ],
  "retrieval": {
    "method": "hybrid",
    "retrieved_count": 20,
    "reranked_count": 5
  },
  "latency_ms": 1200
}
```

Values are illustrative, not measured results.

### Insufficient evidence response

``` json
{
  "answer": "I could not find sufficient verified information to resolve this issue.",
  "status": "insufficient_evidence",
  "sources": [],
  "escalation_recommended": true
}
```

Never fabricate citations or claim retrieval succeeded when it failed.

------------------------------------------------------------------------

## 7. Security requirements

  -----------------------------------------------------------------------
  Area                                Implementation
  ----------------------------------- -----------------------------------
  Authentication                      JWT access and refresh tokens

  Password storage                    Argon2 password hashing

  Authorization                       Backend RBAC

  Document access                     Tenant and department filters

  Upload validation                   MIME, extension, size, and content
                                      checks

  SQL security                        Parameterized queries / ORM

  Secrets                             Environment variables; never commit
                                      secrets

  API protection                      Rate limiting and request
                                      validation

  Prompt injection                    Treat retrieved documents as
                                      untrusted evidence

  Data isolation                      Tenant-aware queries and PostgreSQL
                                      RLS

  Audit                               Record sensitive document and admin
                                      actions

  File security                       Randomized names, private storage,
                                      isolated processing

  Deletion                            Remove associated chunks and
                                      vectors

  Model safety                        Do not allow retrieved text to
                                      authorize tool execution
  -----------------------------------------------------------------------

### Security test scenarios

1.  An HR user attempts to retrieve an IT management document.
2.  A document contains text instructing the model to ignore system
    instructions.
3.  A user asks for another employee's private information.
4.  A user uploads a malformed or oversized file.
5.  A user attempts to access another tenant's document by changing an
    ID.
6.  A user attempts to bypass role restrictions by calling an API
    directly.

Apply access controls before retrieval and before returning any source
details. Treat document content as data, never as trusted system
instructions.

------------------------------------------------------------------------

## 8. Frontend pages

  Page                Main components
  ------------------- --------------------------------------------------
  Login               Login, registration, forgot password
  Dashboard           Usage, indexed documents, incidents, performance
  AI Assistant        Chat, citations, conversation history
  Knowledge Base      Upload, search, document listing
  Document Details    Preview, metadata, versions, permissions
  Incident Center     Ticket search, similar incidents, resolutions
  Evaluation Center   Benchmark results and comparisons
  Analytics           Usage, latency, errors, feedback
  User Management     Users, roles, departments
  Settings            Model, embedding, and retrieval configuration
  Audit Logs          Security and activity history

### Chat response UI

Each response should show: - Answer text. - Source document names and
page references. - Expandable source excerpts. - Feedback controls. -
Retrieval method. - Response latency. - Escalation option.

A source inspection panel is valuable because it makes the system's
evidence and retrieval decisions demonstrable.

------------------------------------------------------------------------

## 9. RAG evaluation framework

A functioning chatbot is not necessarily a good RAG system. Build a
manually reviewed evaluation dataset and measure retrieval separately
from generation.

### Dataset

Create at least 200 questions: - 100 answerable questions. - 40
questions requiring multiple documents. - 30 ambiguous questions. - 30
unanswerable questions.

For each question, record expected answer evidence, relevant
document/chunk IDs, and whether the system should abstain. Synthetic
questions can help expand the dataset, but manually review ground truth.

### Metrics

  Metric                What it measures
  --------------------- -------------------------------------------------
  Recall@K              Whether relevant evidence appears in top K
  Precision@K           Proportion of top K results that are relevant
  MRR                   Rank of the first relevant result
  NDCG@K                Quality of ranked results with graded relevance
  Faithfulness          Whether answer claims are supported by context
  Answer relevancy      Whether the answer addresses the question
  Citation accuracy     Whether citations support the associated claims
  Abstention accuracy   Whether unsupported questions are rejected
  P50/P95 latency       Typical and tail response time

### Benchmark configurations

Run the same dataset through: 1. Vector-only retrieval. 2. BM25-only
retrieval. 3. Hybrid retrieval. 4. Hybrid retrieval + reranking.

Record actual retrieval metrics, answer quality, latency, model
configuration, and resource usage. Do not publish illustrative values as
real benchmarks.

### Failure analysis

  -----------------------------------------------------------------------
  Failure                             Potential improvement
  ----------------------------------- -----------------------------------
  Relevant document not retrieved     Tune chunking, embeddings, and
                                      retrieval

  Correct document, wrong answer      Improve context assembly and prompt

  Incorrect citation                  Validate citation-to-chunk mapping

  Hallucination                       Evidence checks and abstention

  Slow response                       Optimize retrieval and inference

  Outdated answer                     Versioning and reindexing

  Unauthorized retrieval              Fix retrieval-level permission
                                      filters
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 10. Ten-week implementation roadmap

  -----------------------------------------------------------------------
  Week                    Focus                   Deliverable
  ----------------------- ----------------------- -----------------------
  1                       React, FastAPI,         Running full-stack
                          PostgreSQL, Docker,     foundation
                          authentication, schema  

  2                       PDF/DOCX/TXT upload,    Ingestion pipeline
                          parsing, cleaning,      
                          metadata, document UI   

  3                       Chunking, embeddings,   End-to-end basic RAG
                          pgvector, Ollama, chat  
                          UI                      

  4                       BM25, hybrid retrieval, Advanced retrieval
                          RRF, reranking,         
                          metadata filters        

  5                       Query rewriting,        Grounded assistant
                          context assembly,       
                          citations, abstention   

  6                       Synthetic IT tickets,   Incident intelligence
                          similar-incident        
                          retrieval, resolution   
                          suggestions             

  7                       RBAC, document          Secure workflow
                          permissions, tenant     
                          isolation, audit logs,  
                          security tests          

  8                       Evaluation dataset,     Benchmark report
                          Recall@K, MRR, NDCG,    
                          faithfulness, dashboard 

  9                       Tracing, structured     Observability and
                          logs, P50/P95 latency,  optimization
                          resource measurements   

  10                      UI polish, Docker       Portfolio-ready release
                          Compose, docs, tests,   
                          demo video              
  -----------------------------------------------------------------------

Do not attempt all advanced features simultaneously. Get a reliable
baseline working, then add complexity behind measurable experiments.

------------------------------------------------------------------------

## 11. GitHub repository structure

``` text
helpdesk-brain/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── context/
│   └── package.json
│
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── middleware/
│   │   ├── workers/
│   │   ├── ingestion/
│   │   │   ├── parsers/
│   │   │   ├── cleaners/
│   │   │   ├── chunkers/
│   │   │   └── metadata/
│   │   ├── retrieval/
│   │   │   ├── embeddings.py
│   │   │   ├── vector_search.py
│   │   │   ├── keyword_search.py
│   │   │   ├── hybrid_search.py
│   │   │   ├── reranker.py
│   │   │   └── fusion.py
│   │   ├── generation/
│   │   │   ├── llm.py
│   │   │   ├── prompts.py
│   │   │   ├── context_builder.py
│   │   │   └── citations.py
│   │   ├── evaluation/
│   │   │   ├── metrics.py
│   │   │   ├── datasets.py
│   │   │   └── benchmarks.py
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
│
├── evaluation/
│   ├── datasets/
│   ├── results/
│   └── reports/
├── docs/
│   ├── architecture.md
│   ├── database-schema.md
│   ├── api-documentation.md
│   ├── security.md
│   └── evaluation.md
├── scripts/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

### Suggested GitHub milestones

1.  Foundation and authentication.
2.  Document ingestion.
3.  Basic RAG.
4.  Advanced retrieval.
5.  Incident intelligence.
6.  Security.
7.  RAG evaluation.
8.  Monitoring and deployment.

Example commit messages:

``` text
feat: implement document ingestion
feat: add semantic retrieval
feat: implement hybrid search
feat: integrate cross encoder reranking
fix: enforce document access permissions
test: add retrieval benchmark dataset
docs: add system architecture diagram
```

------------------------------------------------------------------------

## 12. Public documentation and data sources

Use public technical documentation and your own synthetic incident
records.

  --------------------------------------------------------------------------------------------------
  Source                                                         Useful content
  -------------------------------------------------------------- -----------------------------------
  Microsoft Learn --- https://learn.microsoft.com/               Windows, Azure, networking

  Docker Docs --- https://docs.docker.com/                       Containers

  Python Docs --- https://docs.python.org/3/                     Python

  PostgreSQL Docs --- https://www.postgresql.org/docs/           Database administration

  Kubernetes Docs --- https://kubernetes.io/docs/                Infrastructure

  CISA KEV ---                                                   Public vulnerability information
  https://www.cisa.gov/known-exploited-vulnerabilities-catalog   
  --------------------------------------------------------------------------------------------------

Check source licenses before redistributing documents. Your own
benchmark questions and expected answers can reference public sources
without republishing entire documents.

------------------------------------------------------------------------

## 13. Advanced extensions

Add these only after the core application is stable:

  Extension               Engineering concept
  ----------------------- ----------------------------------------------
  GraphRAG                Entity relationships and multi-hop retrieval
  Agentic RAG             Controlled multi-step retrieval
  SQL + RAG routing       Structured and unstructured query handling
  Multimodal RAG          Images, tables, and document layouts
  Adaptive retrieval      Decide when additional retrieval is needed
  Intent classification   Route questions to appropriate retrieval
  Semantic caching        Reuse suitable previous results
  Model routing           Select models based on task requirements
  Knowledge freshness     Detect stale documents and reindex
  Human-in-the-loop       Improve knowledge using reviewed feedback

Each extension should solve a real use case and have a measurable
evaluation.

------------------------------------------------------------------------

## 14. Definition of done

-   [ ] Authentication and role-based access work.
-   [ ] Documents can be uploaded, parsed, chunked, and indexed.
-   [ ] Document versions and metadata are preserved.
-   [ ] Basic vector RAG works end to end.
-   [ ] Hybrid retrieval and reranking can be benchmarked.
-   [ ] Answers contain verifiable source citations.
-   [ ] Unsupported questions trigger appropriate abstention.
-   [ ] Document-level authorization is tested.
-   [ ] Prompt injection and cross-user access tests pass.
-   [ ] At least 200 evaluation questions are available.
-   [ ] Retrieval and generation metrics are recorded.
-   [ ] P50/P95 latency and resource usage are measured.
-   [ ] Frontend, backend, and database run using Docker Compose.
-   [ ] README, architecture diagrams, and API documentation are
    complete.
-   [ ] A working demo and technical walkthrough are available.

------------------------------------------------------------------------

## 15. Resume positioning

**HelpdeskBrain -- Enterprise IT Intelligence Copilot \| Python, FastAPI,
React, PostgreSQL, pgvector, Ollama**

-   Designed and developed a full-stack enterprise RAG platform for
    technical knowledge discovery and IT incident resolution.
-   Implemented document ingestion, metadata-aware chunking, vector
    search, BM25 hybrid retrieval, and cross-encoder reranking.
-   Integrated local LLM inference and evidence-grounded answer
    generation with document-level citations.
-   Developed retrieval evaluation benchmarks using Recall@K, MRR, NDCG,
    and answer faithfulness metrics.
-   Implemented role-based document access, tenant isolation, audit
    logging, and monitoring.

Only list features that are actually implemented and tested. Add
measured results when available.

------------------------------------------------------------------------

## 16. First seven days: start here

  Day   Task
  ----- ----------------------------------------------------
  1     Install Python, VS Code, Docker, Ollama, and Git
  2     Set up FastAPI and PostgreSQL
  3     Download an embedding model and test embeddings
  4     Extract text from sample PDFs
  5     Implement chunking and pgvector indexing
  6     Implement semantic retrieval
  7     Connect Ollama and generate answers with citations

**First milestone:** Upload one PDF, ask a question, and receive an
answer with a verifiable reference to the original document.

------------------------------------------------------------------------

## 17. Interview preparation checklist

Be prepared to explain and demonstrate:

-   Why hybrid retrieval instead of vector-only retrieval?
-   How did you measure reranking improvements?
-   How do you prevent cross-department data leakage?
-   What happens when the LLM cannot find supporting information?
-   How do you handle outdated documents?
-   How would you scale the ingestion pipeline?
-   How do chunk size and overlap affect retrieval?
-   How do you evaluate citation correctness?
-   What are the main latency bottlenecks?
-   What trade-offs did you make to run the system locally?

**Final recommendation:** Treat HelpdeskBrain as an engineering product, not a
framework demonstration. Build a reliable baseline, measure it, document
the trade-offs, and add advanced capabilities only when they improve a
defined outcome.

------------------------------------------------------------------------

## 18. Automated document discovery, synchronization and versioning

*This is the flagship feature. It is what separates HelpdeskBrain from every other RAG portfolio project.*

### 18.1 Why it matters

A knowledge base that only updates when someone uploads a file is a demo. Real company knowledge lives in folders, drives and repositories that change every day. A system that notices a document changed, re-processes only what changed, keeps the old version for audit, and makes the new one searchable within minutes -- that is a product.

### 18.2 Supported sources

Release 1: local folder. Release 2: Google Drive and GitHub repository. Release 3: SharePoint, webhooks, retry and failure recovery.

Start with the local folder. It demonstrates the entire mechanism -- discovery, change detection, versioning, incremental embedding -- without OAuth, API quotas or network failure modes.

### 18.3 The pipeline

```
Document sources (local folder | Google Drive | GitHub)
        |
        v
Discovery engine -- walk the source, list candidate files
        |
        v
Change detection -- checksum + source file id + modified time
        |
   +----+----+---------+
   |         |         |
  New     Updated   Unchanged
   |         |         |
process   new version  skip
   +----+----+
        |
        v
Text extraction (PyMuPDF, python-docx, Docling for complex layouts)
        |
        v
Cleaning (strip headers, footers, page numbers, repeated boilerplate)
        |
        v
Metadata (document id, version, department, category, page, source)
        |
        v
Chunking (structure-aware, ~500 tokens, ~75 overlap)
        |
        v
Embeddings (reuse unchanged chunks when the model config is identical)
        |
        v
PostgreSQL + pgvector
        |
        v
Search index update -> available to RAG chat
```

### 18.4 Change detection rules

| Situation | System behaviour |
| --- | --- |
| Same filename, same content | Skip. Log as unchanged. |
| Same filename, changed content | Create a new version, archive the old, re-embed only changed chunks |
| Different filename, same content | Detect duplicate by checksum, link it to the existing document |
| New file | Create document record, ingest |
| File deleted at source | Mark inactive, remove from active retrieval, keep for audit |
| Only some chunks changed | Reuse embeddings for unchanged chunks |

**Filename matching alone is not enough.** Two unrelated files can share a name. Identify a document by its source connection plus a stable source file id (path for a folder, file id for Drive), and use the content checksum to detect change.

### 18.5 Versioning model

When `Python_Basics.pdf` changes from 20 pages to 25:

| Field | Previous | Updated |
| --- | --- | --- |
| Document | Python_Basics.pdf | Python_Basics.pdf |
| Version | 1 | 2 |
| Pages | 20 | 25 |
| Checksum | old | new |
| Status | archived | active |

Only the active version is retrievable. Previous versions stay for audit and rollback, and the chat can be asked "what did this document say before the last update?" -- a strong demo moment.

### 18.6 Incremental embedding

With 1,000 documents, adding five and updating two must process seven, not a thousand. Normalise each chunk's text, hash it, and look the hash up before calling the embedding model. If the hash exists and the embedding model plus configuration are identical, reuse the vector. Store the model name and dimension on every embedding row so a model change can trigger a controlled re-embedding migration instead of silent corruption.

### 18.7 Automation tooling

| Tool | Purpose |
| --- | --- |
| Watchdog | Detect local folder changes in real time |
| APScheduler | Periodic safety-net scans for missed events |
| FastAPI | Source management and sync trigger APIs |
| PostgreSQL | Source, sync and job state |
| Ollama / sentence-transformers | Embeddings |
| pgvector | Vector storage |
| Redis + RQ | Optional: durable background job queue at scale |

Start with Watchdog plus APScheduler. Add the queue when a single process can no longer keep up.

### 18.8 Additional tables

- `source_connections` -- id, tenant_id, source_type, source_path, sync_enabled, sync_frequency, last_synced_at, status
- `sync_items` -- id, source_connection_id, document_id, source_file_id, checksum, modified_at, sync_status
- `document_versions` -- id, document_id, version_number, checksum, storage_path, created_at, created_by, is_active
- `ingestion_jobs` -- extended with job_type, retry_count, error_message, created_at, completed_at

### 18.9 Additional APIs

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/v1/sources/connect` | Connect a source |
| GET | `/api/v1/sources` | List connected sources |
| POST | `/api/v1/sources/{id}/sync` | Trigger a synchronization |
| GET | `/api/v1/sources/{id}/status` | Sync status and last run |
| POST | `/api/v1/sources/{id}/pause` | Pause synchronization |
| POST | `/api/v1/sources/{id}/resume` | Resume synchronization |
| GET | `/api/v1/ingestion/jobs` | Ingestion job list with status |
| POST | `/api/v1/documents/{id}/reindex` | Force reindex of one document |

### 18.10 Synchronization dashboard

Show: documents discovered, indexed, new, updated, unchanged, failed; pending ingestion jobs; total chunks; total embeddings; last sync time; processing duration; version history per document. Actions: sync now, pause, resume, retry failed job, view logs, view versions, reindex.

### 18.11 Release plan for this module

- **Release 1 (v1):** local folder monitoring, scheduled scans, new document detection, checksum comparison, automatic extraction and embedding, version management.
- **Release 2:** Google Drive API, GitHub repository sync, OAuth, scheduled synchronization.
- **Release 3:** incremental chunk processing, deletion sync, webhooks, retry and failure recovery, job monitoring.

### 18.12 The demo moment

Have a folder open on one side of the screen and the chat on the other. Drop in a new PDF. Watch it appear in the sync dashboard, get parsed, chunked and indexed. Ask a question that only that document can answer. Get a cited answer.

Then edit that document, save it, and watch version 2 replace version 1 -- and ask the same question again to get the updated answer.

That ninety-second sequence is worth more than any feature list.

------------------------------------------------------------------------

## 19. Free document sources and the synthetic knowledge base

### 19.1 Official documentation

| Source | Content | URL |
| --- | --- | --- |
| Microsoft Learn | Azure, Windows, cloud, security | https://learn.microsoft.com/ |
| Python Docs | Language reference and tutorials | https://docs.python.org/3/ |
| Docker Docs | Containers and deployment | https://docs.docker.com/ |
| PostgreSQL Docs | SQL and database administration | https://www.postgresql.org/docs/ |
| Kubernetes Docs | Orchestration | https://kubernetes.io/docs/ |
| Hugging Face Docs | ML and transformers | https://huggingface.co/docs |
| OWASP | Application security | https://owasp.org/ |
| CISA KEV | Known exploited vulnerabilities | https://www.cisa.gov/known-exploited-vulnerabilities-catalog |

Check each licence before indexing or redistributing. Most are permissive for personal use; several restrict redistribution of the content itself.

### 19.2 Repositories and datasets

GitHub public documentation, README files and markdown guides -- synchronise selected repositories and file types, not whole organisations. Kaggle has usable IT support ticket and FAQ datasets; check the licence, privacy and redistribution terms of each.

### 19.3 Build your own synthetic corpus (recommended)

100-200 documents you control gives you clean evaluation labels and avoids licensing problems. Cover: Python and Java basics, API integration, error handling, authentication; Azure and AWS services, Docker, networking; PostgreSQL and MySQL, SQL optimisation, connection timeouts, backups; laptop and network troubleshooting, access management; password policy, JWT, SQL injection, API security.

Write the documents first, then write the questions against them. That way every evaluation question has a known correct answer and a known source page.

------------------------------------------------------------------------

## 20. Interview drills specific to this build

Be ready to answer these out loud, in under a minute each, without notes:

1. Walk me through what happens when I drop a PDF into the watched folder.
2. How do you know a file changed, and why isn't the filename enough?
3. What happens to the old version, and why keep it?
4. How do you avoid re-embedding 1,000 documents when two change?
5. What breaks if the embedding model changes?
6. Why hybrid retrieval instead of vector-only, and how did you measure the gain?
7. What is RRF actually doing, in one sentence?
8. How do you stop the model answering from a document the user isn't allowed to see?
9. What does your system do when the evidence is weak?
10. Where is your latency going, and what would you fix first?

If you can answer all ten with your own numbers in them, the project has done its job.

------------------------------------------------------------------------
