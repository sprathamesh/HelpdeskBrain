from pathlib import Path

import pymupdf


class PDFParseError(ValueError):
    """Raised when a PDF cannot be parsed into usable text."""


def extract_pdf_pages(file_path: str | Path) -> list[tuple[int, str]]:
    """Extract text from a PDF one page at a time.

    Returns a list of (page_number, text) tuples with 1-based page numbers.
    Raises PDFParseError for missing, non-PDF, corrupt, encrypted, or no-text PDFs.
    """
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise PDFParseError(f"File not found: {path}")

    with path.open("rb") as f:
        header = f.read(5)
    if path.suffix.lower() != ".pdf" or header != b"%PDF-":
        raise PDFParseError(f"File is not a valid PDF: {path.name}")

    try:
        doc = pymupdf.open(path)
    except Exception as exc:
        raise PDFParseError(f"Corrupt or unreadable PDF: {exc}") from exc

    try:
        if doc.is_encrypted:
            raise PDFParseError("PDF is encrypted and cannot be extracted without a password.")

        if len(doc) == 0:
            raise PDFParseError("PDF contains no pages.")

        pages: list[tuple[int, str]] = []
        has_text = False

        for index in range(len(doc)):
            page = doc.load_page(index)
            text = page.get_text("text").strip()
            if text:
                has_text = True
            pages.append((index + 1, text))

        if not has_text:
            raise PDFParseError(
                "PDF contains no extractable text (it may be scanned images; OCR is not supported in v1)."
            )

        return pages
    finally:
        doc.close()
