import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.schema import Chunk, Document, DocumentPermission, DocumentVersion


@dataclass(frozen=True)
class SearchResult:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    filename: str
    page_number: int | None
    section: str | None
    content: str
    score: float  # Cosine similarity (1 - cosine_distance)


def vector_search(
    db: Session,
    query_embedding: list[float],
    department_id: uuid.UUID,
    top_k: int = 5,
) -> list[SearchResult]:
    """Exact pgvector cosine search (<=>), scoped by permission and active version.

    Over-fetches chunks, then keeps only the best chunk per document so the
    result list holds top_k DISTINCT documents, not top_k chunks of one file.
    """
    distance = Chunk.embedding.cosine_distance(query_embedding).label("distance")
    candidate_k = top_k * 8

    stmt = (
        select(
            Chunk.id,
            Document.id.label("document_id"),
            Document.filename,
            Chunk.page_number,
            Chunk.section,
            Chunk.content,
            distance,
        )
        .join(DocumentVersion, Chunk.version_id == DocumentVersion.id)
        .join(Document, DocumentVersion.document_id == Document.id)
        .join(DocumentPermission, DocumentPermission.document_id == Document.id)
        .where(
            DocumentVersion.is_active.is_(True),
            DocumentPermission.department_id == department_id,
        )
        .order_by(distance.asc())
        .limit(candidate_k)
    )

    rows = db.execute(stmt).all()

    results: list[SearchResult] = []
    seen: set[uuid.UUID] = set()
    for row in rows:
        if row.document_id in seen:
            continue
        seen.add(row.document_id)
        results.append(
            SearchResult(
                chunk_id=row.id,
                document_id=row.document_id,
                filename=row.filename,
                page_number=row.page_number,
                section=row.section,
                content=row.content,
                score=round(1.0 - float(row.distance), 4),
            )
        )
        if len(results) == top_k:
            break

    return results
