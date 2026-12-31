# HelpdeskBrain - Phase 1 notes

**Goal of this phase:** a PDF goes in, its text comes out page by page, and every page knows its number.

That sounds small. It isn't. Everything later depends on this: citations need page numbers, chunking needs sections, retrieval needs text that isn't full of repeated headers. Get this wrong and you rebuild everything in Phase 3.

---

## Part 1 - The four ideas you must have before the code makes sense

### 1. HTTP in one minute

When your React app later asks the backend something, it sends a **request** with a **method** and gets a **response** with a **status code**.

- `GET` - "give me this". Used for `/health`.
- `POST` - "here is data, do something with it". Used for `/documents/extract`, because you are sending a file.

Status codes you use in this phase, and why each one exists:

| Code | Meaning | Where you use it |
|---|---|---|
| 200 | OK | normal answer |
| 400 | You sent something wrong | file is empty, not a .pdf |
| 413 | Too large | file over 20 MB |
| 422 | I understood you, but the content is unusable | encrypted PDF, scanned PDF |
| 503 | I'm up but a dependency is down | database unreachable in `/health` |

The difference between 400 and 422 is the one interviewers probe. 400 is "your request is malformed". 422 is "your request was fine, the thing inside it cannot be processed". A corrupt PDF is 422, not 400.

**Real life:** 400 is the courier refusing a parcel because the address is unreadable. 422 is the parcel arriving fine but the box inside is broken.

### 2. FastAPI routes

A route is a function attached to a URL and a method. FastAPI reads your function signature and does the boring work: parsing the upload, validating types, converting your return value to JSON.

```python
@router.post("/extract", response_model=ExtractPDFResponse)
async def extract_document(file: UploadFile = File(...)) -> ExtractPDFResponse:
```

`response_model` is a promise: "whatever I return will match this shape, and FastAPI should filter it to exactly these fields." It protects you from accidentally leaking internal fields to the client.

### 3. Pydantic models

```python
class ExtractedPage(BaseModel):
    page_number: int
    text: str
```

A Pydantic model is a typed box. You declare what must be inside; Pydantic refuses to build one that doesn't match. In this project every API response is a model, so the frontend always knows the shape.

**Real life:** a customs declaration form. Fields are defined, wrong types get rejected at the border instead of causing chaos inside the country.

### 4. Why a scanned PDF has no text

A PDF is a container. Inside it are either:

- **text objects** - actual characters with positions, which PyMuPDF can read, or
- **images** - a photo or a scan of a page. To a PDF reader that is just a picture of words.

A scanned document has no text layer, so `page.get_text()` returns an empty string. You cannot fix this with better code; you need **OCR** (Optical Character Recognition), which is a separate engine that looks at the image and guesses the letters. v1 refuses these files with a clear message. That's a deliberate product decision, not a bug.

**Real life:** a Word document is a list of letters. A photocopy of a Word document is a photo of letters. You can read both; a program can only read the first.

---

## Part 2 - File by file

### `docker-compose.yml`

**What it does:** describes the services the project needs, so one command starts them all.

**What's inside and why:**
- `image: pgvector/pgvector:pg16` - Postgres 16 with the vector extension already compiled in. You never build it yourself.
- `container_name: helpdesk-pg` - a fixed name, so `docker exec` and logs don't need a random container id.
- `restart: unless-stopped` - comes back after a reboot, but stays down if you stopped it on purpose.
- `volumes: helpdesk_pgdata:/var/lib/postgresql/data` - the named volume. **This is the line that makes your data survive.** Delete the container, the data is still there.
- `healthcheck` - `pg_isready` every 5s. Later, the backend can wait for the database to be healthy instead of crashing on startup.

**Interview question:** *Why a named volume and not a bind mount?* Docker manages it, it works the same on Windows, Mac and Linux, and it doesn't depend on a host folder's permissions. A bind mount is for when you need to see or edit the files from outside.

### `backend/app/core/config.py`

**What it does:** loads settings from `.env` once, at import time, into a single `settings` object.

```python
ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"
```

`parents[0]` is `core`, `[1]` is `app`, `[2]` is `backend`, `[3]` is the repo root. So the `.env` is found no matter which folder you run from. That's the fix for "works when I run it from backend/ but not from the root".

```python
DATABASE_URL: str          # no default = required
OLLAMA_BASE_URL: str = "http://localhost:11434"
```

A field with no default is **required**. If `.env` is missing it, the app refuses to start - at startup, not three requests later. That is the "fail fast" rule.

**Interview question:** *Why not just `os.getenv` everywhere?* Because then a missing value explodes deep inside a request, at 3am, in production. Here it explodes immediately, with the name of the missing key.

**Interview question:** *What's the downside of a settings singleton?* It's fixed at import. You can't change a value at runtime, and tests have to override it before import or monkeypatch it.

### `backend/app/ingestion/parsers/pdf.py`

This is the heart of Phase 1. Read it twice.

**What goes in:** a file path.
**What comes out:** `[(1, "page one text"), (2, "page two text")]`.
**What can go wrong:** missing file, not a PDF, corrupt, encrypted, no text.

The order of the checks is deliberate, and cheap checks come first:

1. **Does the file exist?** - a `stat` call, microseconds.
2. **Do the first five bytes say `%PDF-`?** - every real PDF starts with this. Reading 5 bytes is free; trusting the `.pdf` extension is not. Anyone can rename `virus.exe` to `x.pdf`.
3. **Can PyMuPDF open it?** - if not, it's corrupt.
4. **Is it encrypted?** - `doc.is_encrypted`. PyMuPDF can open the file but the text is scrambled without the password.
5. **Are there pages at all?**
6. **Does any page have text?** - if every page returns an empty string, it's a scan.

```python
for index in range(len(doc)):
    page = doc.load_page(index)
    text = page.get_text("text").strip()
```

One page at a time, not the whole document at once. On a 500-page manual, loading every page into memory at once is how you hit your 16 GB ceiling.

```python
pages.append((index + 1, text))
```

`index` is 0-based because Python is. Humans say "page 3" meaning the third page, not the fourth. So you store `index + 1`. **This is the single most important line in the file.** Get it wrong and every citation in your project points one page off, and nobody notices until an interviewer opens page 12 and finds nothing.

```python
finally:
    doc.close()
```

`finally` runs even if an exception is thrown above it. Without it, the file handle leaks and Windows will refuse to delete the file later - "the file is in use by another process".

**Interview question:** *Why keep page numbers at all?* Because once you merge pages into one text blob for chunking, the boundaries are gone and cannot be recovered. Citations are the product here; page numbers are their address.

**Interview question:** *What does `strip()` do that matters?* PDFs are full of whitespace-only pages and trailing spaces. Without stripping, a blank page looks like it has text and your "is this scanned?" check fails.

### `backend/app/api/v1/documents.py`

**What it does:** the HTTP endpoint. Validates, saves the upload to a temp file, calls the parser, returns JSON, deletes the temp file.

Order of operations, and why:

1. **Extension check first** - reject obviously wrong uploads before reading 20 MB into memory.
2. **Read the bytes** - `await file.read()`. Note: this loads the whole file into RAM. Fine at 20 MB, wrong at 2 GB. At scale you would stream to disk in chunks.
3. **Empty check** - an empty upload is a client bug, say so.
4. **Size check** - 413, and it happens *after* reading, so the memory is already spent. A stricter version checks `file.size` before reading.
5. **Temp file** - PyMuPDF needs a real path, not bytes. `NamedTemporaryFile(delete=False)` gives you one you can reopen. `delete=False` because on Windows an open handle cannot be reopened by another function.
6. **`finally: temp_path.unlink(missing_ok=True)`** - the file is deleted on success and on failure. `missing_ok=True` means no crash if it's already gone.
7. **`except PDFParseError -> 422`** - your parser raises a typed error; the API translates it into an HTTP code. The parser knows nothing about HTTP, and that separation is the point.

**Interview question:** *Why does the parser raise its own error instead of an HTTPException?* So it can be reused by the ingestion script in Phase 2, which has no HTTP at all. Layers talk in their own language; only the API layer speaks HTTP.

**The one thing to fix before load:** `extract_document` is `async def`, but `extract_pdf_pages` is blocking CPU work. While it parses a big PDF, the whole event loop is frozen and every other request waits. The fix is one line:

```python
from starlette.concurrency import run_in_threadpool
pages = await run_in_threadpool(extract_pdf_pages, temp_path)
```

Say this in an interview and you sound like someone who has run something in production.

### `backend/app/main.py`

**What it does:** creates the app, mounts the router, and provides `/health`.

```python
app.include_router(documents_router)
```

The router already carries its own prefix `/api/v1/documents`, so routes stay grouped by version. When you break the API later, you add `/api/v2` and old clients keep working.

```python
with psycopg.connect(settings.DATABASE_URL, connect_timeout=3) as conn:
    cur.execute("SELECT 1;")
```

`/health` does not just say "I'm alive". It proves the database answers. A health check that doesn't touch its dependencies is a lie that pages you at 3am.

`connect_timeout=3` - without it, a dead database makes the health check hang for a minute, and your load balancer thinks the API is slow instead of broken.

**Interview question:** *Why is `/health` important if you're not deploying yet?* Because in Phase 8 `docker compose up` needs to know when the backend is actually ready, and the frontend will call it on load.

### `backend/tests/test_pdf.py`

Four tests, and the choice of four is the lesson:

1. **Normal PDF** - the happy path, proves extraction and 1-based numbering.
2. **Blank PDF** - a page with nothing on it. Proves the scanned/no-text error fires.
3. **Encrypted PDF** - proves you detect encryption instead of returning garbage.
4. **Non-PDF file** - proves the magic-byte check works, not just the extension.

The PDFs are **generated inside the test** with PyMuPDF, into `tmp_path`. So no binary files in the repo, no fixtures to maintain, and the test runs anywhere.

```python
with pytest.raises(PDFParseError, match="no extractable text"):
```

`match=` checks the message too. Without it, a test passes if *any* error is raised, including the wrong one - and then it hides real bugs.

**Interview question:** *What's missing from these tests?* The API layer. Nothing tests `/documents/extract` itself: no test for a 400 on a `.txt` upload, none for 413, none for the temp file being cleaned up. That's the next test to write, with FastAPI's `TestClient`.

### `backend/pytest.ini`

```ini
[pytest]
pythonpath = .
testpaths = tests
```

`pythonpath = .` puts `backend/` on the import path, so `from app.ingestion...` works. `testpaths = tests` means plain `pytest` finds them without arguments. Run pytest from `backend/`.

---

## Part 3 - The whole flow, once

```
POST /api/v1/documents/extract  (a .pdf)
        |
        v
documents.py      extension? empty? too big?
        |
        v
temp file on disk
        |
        v
pdf.py            exists? %PDF-? opens? encrypted? pages? any text?
        |
        v
[(1, "..."), (2, "...")]
        |
        v
Pydantic -> JSON  {filename, page_count, pages:[{page_number, text}]}
        |
        v
temp file deleted
```

If you can draw that from memory, Phase 1 is understood.

---

## Part 4 - The ten questions you will be asked

1. **Why page numbers?** Citations need an address, and merging pages destroys it.
2. **What happens with a scanned PDF?** No text layer, so extraction returns empty; v1 rejects it with a clear 422. OCR is a separate engine, added later.
3. **Why check the file header instead of the extension?** The extension is a name anyone can change; `%PDF-` is what the file actually is.
4. **Why 422 and not 400 for a broken PDF?** The request was well-formed; the content could not be processed.
5. **Why a temp file instead of parsing bytes in memory?** PyMuPDF wants a path, and a path keeps peak memory lower on large files.
6. **Why `finally` around the delete?** So a failed parse doesn't leave files piling up on disk.
7. **What's the performance problem in the endpoint?** Blocking CPU work inside `async def` freezes the event loop; move it to a threadpool.
8. **Why does the parser not know about HTTP?** So the Phase 2 ingestion script can reuse it unchanged.
9. **What breaks if you drop `index + 1`?** Every citation is one page early, silently.
10. **How would you handle a 2 GB PDF?** Stream the upload to disk in chunks, parse page by page, cap page count, and move the job to a worker with a job id instead of holding the request open.

---

## Part 5 - The exit check, out loud

Before you move to Phase 2, say these three sentences without looking:

1. "A PDF upload comes in, I check the header, I open it page by page, I return a list of page numbers and text, and I delete the temp file whether it worked or not."
2. "A scanned PDF has no text layer, so it's refused with a 422 instead of returning empty pages."
3. "The parser knows nothing about HTTP, which is why the ingestion script can use it later."

If any sentence comes out vague, reread that file before you start Phase 2. Phase 2 assumes all of this is solid.
