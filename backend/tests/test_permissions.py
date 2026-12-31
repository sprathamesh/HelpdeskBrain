"""Integration tests verifying retrieval-time department ACL and active-version filtering.

Requires the local PostgreSQL + pgvector container to be running.
"""

import uuid

import pytest
from sqlalchemy import text

from app.database.session import Base, SessionLocal, engine
from app.models.schema import (
    Chunk,
    Department,
    Document,
    DocumentPermission,
    DocumentVersion,
)
from app.retrieval.vector_search import vector_search


def _unit_vector(dim_index: int = 0) -> list[float]:
    vec = [0.0] * 384
    vec[dim_index] = 1.0
    return vec


@pytest.fixture()
def db_session():
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def test_cross_department_user_gets_zero_results(db_session) -> None:
    suffix = uuid.uuid4().hex[:8]
    it_dept = Department(name=f"IT-{suffix}")
    hr_dept = Department(name=f"HR-{suffix}")
    db_session.add_all([it_dept, hr_dept])
    db_session.flush()

    doc = Document(
        filename=f"it_secret_{suffix}.pdf",
        file_type="pdf",
        storage_path=f"/tmp/it_secret_{suffix}.pdf",
        category="security",
        status="indexed",
    )
    db_session.add(doc)
    db_session.flush()

    # Only IT can read this document
    db_session.add(
        DocumentPermission(
            document_id=doc.id,
            department_id=it_dept.id,
            access_level="read",
        )
    )

    version = DocumentVersion(
        document_id=doc.id,
        version_number=1,
        checksum=f"chk-{suffix}",
        is_active=True,
    )
    db_session.add(version)
    db_session.flush()

    chunk = Chunk(
        version_id=version.id,
        chunk_index=0,
        page_number=1,
        section="Secrets",
        content="Admin VPN recovery procedure.",
        content_hash=f"hash-{suffix}",
        embedding=_unit_vector(0),
        embedding_model="test-model",
    )
    db_session.add(chunk)
    db_session.flush()

    # Query from HR -> MUST return zero results
    hr_results = vector_search(
        db=db_session,
        query_embedding=_unit_vector(0),
        department_id=hr_dept.id,
        top_k=5,
    )
    assert hr_results == []

    # Query from IT -> MUST return the chunk
    it_results = vector_search(
        db=db_session,
        query_embedding=_unit_vector(0),
        department_id=it_dept.id,
        top_k=5,
    )
    assert len(it_results) == 1
    assert it_results[0].chunk_id == chunk.id
    assert it_results[0].content == "Admin VPN recovery procedure."

    # Mark version inactive -> even IT MUST get zero results
    version.is_active = False
    db_session.flush()

    inactive_results = vector_search(
        db=db_session,
        query_embedding=_unit_vector(0),
        department_id=it_dept.id,
        top_k=5,
    )
    assert inactive_results == []
