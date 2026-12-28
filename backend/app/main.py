import psycopg
from fastapi import FastAPI, HTTPException

from app.api.v1.documents import router as documents_router
from app.core.config import settings

app = FastAPI(title="HelpdeskBrain API", version="0.1.0")
app.include_router(documents_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    """Verify the API is running and can reach PostgreSQL."""
    try:
        with psycopg.connect(settings.DATABASE_URL, connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                cur.fetchone()
    except psycopg.Error as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Database unreachable: {exc}",
        ) from exc

    return {"status": "ok", "database": "connected"}
