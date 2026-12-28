import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.core.config import settings
from app.ingestion.parsers.pdf import PDFParseError, extract_pdf_pages

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


class ExtractedPage(BaseModel):
    page_number: int
    text: str


class ExtractPDFResponse(BaseModel):
    filename: str
    page_count: int
    pages: list[ExtractedPage]


@router.post("/extract", response_model=ExtractPDFResponse)
async def extract_document(file: UploadFile = File(...)) -> ExtractPDFResponse:
    """Validate an uploaded PDF, extract its text page by page, and remove the temp file."""
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are supported.")

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    content = await file.read()

    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(content)
            temp_path = Path(tmp.name)

        pages = extract_pdf_pages(temp_path)
    except PDFParseError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink(missing_ok=True)

    return ExtractPDFResponse(
        filename=filename,
        page_count=len(pages),
        pages=[ExtractedPage(page_number=num, text=text) for num, text in pages],
    )
