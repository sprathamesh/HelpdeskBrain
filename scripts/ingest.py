"""Ingest a folder of PDF and Markdown files into PostgreSQL + pgvector.

Usage (from repo root with .venv activated):
    python scripts/ingest.py --folder path/to/docs --department IT
"""

import argparse
import hashlib
import sys
from pathlib import Path

from sqlalchemy import select

# Allow importing backend/app when running from repo root
BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.database.session import SessionLocal
from app.ingestion.chunkers.recursive import chunk_sections
from app.ingestion.cleaners.text import clean_pages
from app.ingestion.parsers.markdown import extract_markdown_sections
from app.ingestion.parsers.pdf import extract_pdf_pages
from app.models.schema import (
    Chunk,
    Department,
    Document,
    DocumentPermission,
    DocumentVersion,
)
from app.retrieval.embeddings import embed_documents

SUPPORTED_EXTENSIONS = {".pdf", ".md"}


def _file_checksum(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def _parse_and_chunk(path: Path):
    ext = path.suffix.lower()
    if ext == ".pdf":
        pages = extract_pdf_pages(path)
        cleaned = clean_pages(pages)
        sections = [(page_num, None, text) for page_num, text in cleaned]
        return chunk_sections(sections), "pdf"
    if ext == ".md":
        sections = extract_markdown_sections(path)
        return chunk_sections(sections), "md"
    raise ValueError(f"Unsupported file type: {ext}")


def ingest_folder(folder: Path, department_name: str, category: str = "general") -> None:
    if not folder.exists() or not folder.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")

    files = sorted(
        p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )
    if not files:
        print(f"No supported files (.pdf, .md) found in {folder}")
        return

    with SessionLocal() as db:
        dept = db.scalar(select(Department).where(Department.name == department_name))
        if dept is None:
            raise ValueError(
                f"Department '{department_name}' not found. Run backend/app/database/seed.py first."
            )

        for file_path in files:
            checksum = _file_checksum(file_path)
            existing = db.scalar(
                select(DocumentVersion).where(
                    DocumentVersion.checksum == checksum,
                    DocumentVersion.is_active.is_(True),
                )
            )
            if existing is not None:
                print(f"[SKIP] {file_path.name} (unchanged checksum)")
                continue

            chunks, file_type = _parse_and_chunk(file_path)
            if not chunks:
                print(f"[SKIP] {file_path.name} (no chunks produced)")
                continue

            vectors = embed_documents([c.content for c in chunks])

            # Save document, permission, version, and all chunks in ONE transaction
            doc = Document(
                filename=file_path.name,
                file_type=file_type,
                storage_path=str(file_path.resolve()),
                category=category,
                status="indexed",
            )
            db.add(doc)
            db.flush()

            db.add(
                DocumentPermission(
                    document_id=doc.id,
                    department_id=dept.id,
                    access_level="read",
                )
            )

            version = DocumentVersion(
                document_id=doc.id,
                version_number=1,
                checksum=checksum,
                is_active=True,
            )
            db.add(version)
            db.flush()

            for chunk, vector in zip(chunks, vectors, strict=True):
                db.add(
                    Chunk(
                        version_id=version.id,
                        chunk_index=chunk.chunk_index,
                        page_number=chunk.page_number,
                        section=chunk.section,
                        content=chunk.content,
                        content_hash=chunk.content_hash,
                        embedding=vector,
                        embedding_model=settings.EMBEDDING_MODEL,
                    )
                )

            db.commit()
            print(f"[INDEXED] {file_path.name} -> {len(chunks)} chunks")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest PDF/MD files into HelpdeskBrain.")
    parser.add_argument("--folder", required=True, type=Path, help="Folder containing docs")
    parser.add_argument("--department", required=True, type=str, help="Department name (e.g. IT)")
    parser.add_argument("--category", default="general", type=str, help="Document category")
    args = parser.parse_args()
    ingest_folder(args.folder, args.department, args.category)


if __name__ == "__main__":
    main()
