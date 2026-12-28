# HelpdeskBrain — Q&A & Concept Log

> Automatically updated whenever the user asks a conceptual, architectural, or command-explanation question.  
> Use this as an interview revision sheet alongside `LEARNING.md`.

---

## Phase 0 — Setup (Docker, PostgreSQL, pgvector)

### Q1: What did each Docker command we ran do?
- **`docker run -d --name helpdesk-pg -e POSTGRES_USER=helpdesk -e POSTGRES_PASSWORD=dev -e POSTGRES_DB=helpdeskbrain -v helpdesk_pgdata:/var/lib/postgresql/data -p 5432:5432 pgvector/pgvector:pg16`**
  - `-d`: Run in background (detached).
  - `--name helpdesk-pg`: Friendly container name.
  - `-e ...`: Sets initial Postgres user, password, and database.
  - `-v helpdesk_pgdata:/var/lib/postgresql/data`: Mounts a named volume so data survives container restarts/deletes.
  - `-p 5432:5432`: Maps laptop port `5432` to container port `5432`.
  - `pgvector/pgvector:pg16`: Image with PostgreSQL 16 + `pgvector` pre-installed.
- **`docker exec -it helpdesk-pg psql -U helpdesk -d helpdeskbrain -c "CREATE EXTENSION IF NOT EXISTS vector;"`**
  - Runs SQL inside the running container to enable the `pgvector` extension.
- **`docker restart helpdesk-pg`**
  - Restarts the container to verify persistence.
- **`docker exec -it helpdesk-pg psql -U helpdesk -d helpdeskbrain -c "\dx"`**
  - Lists installed extensions (`vector 1.0.0`) to confirm the extension persisted across restart.

### Q2: Why do we use Docker, PostgreSQL, and pgvector?
- **Docker:** Reproducible, isolated local setup without polluting Windows with manual DB installs. Later `docker compose up` starts Postgres, backend, and frontend together.
- **PostgreSQL (instead of SQLite):** Supports concurrent writes safely (API + background sync), transactions, JSONB metadata, foreign keys, full-text search, and Row-Level Security (RLS).
- **pgvector (instead of a separate vector DB):** Vectors live next to `document_permissions` so permission filters run **inside the same SQL query** as similarity search — unauthorized chunks never leave the DB. Simpler architecture, free, and local-first.
- **One-sentence interview answer:** *"We use Docker for a reproducible local setup, Postgres so relational data, permissions, and full-text search live in one transactional database, and pgvector so we can run permission-filtered vector search in the same SQL query without managing a separate vector DB."*

---

## Phase 1 — Skeleton & PDF Extraction

### Q3: What are Docker volumes and what are they used for?
- **Problem:** Containers are ephemeral (temporary). When you delete or recreate a container, any files created inside it are wiped.
- **What a volume is:** A persistent storage folder managed by Docker on your host machine that gets mounted into a path inside the container (e.g., `helpdesk_pgdata:/var/lib/postgresql/data`).
- **Why we use it:** So our PostgreSQL tables, users, document chunks, and `vector` embeddings survive container restarts, upgrades, and `docker compose down` / `up`.
- **Note:** `docker compose down` keeps volumes; only `docker compose down -v` deletes them.
