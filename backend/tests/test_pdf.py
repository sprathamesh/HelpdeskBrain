from pathlib import Path

import pymupdf
import pytest

from app.ingestion.parsers.pdf import PDFParseError, extract_pdf_pages


def test_normal_pdf_extracts_pages(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    doc = pymupdf.open()
    page1 = doc.new_page()
    page1.insert_text((72, 72), "Page one content")
    page2 = doc.new_page()
    page2.insert_text((72, 72), "Page two content")
    doc.save(pdf_path)
    doc.close()

    pages = extract_pdf_pages(pdf_path)

    assert len(pages) == 2
    assert pages[0][0] == 1
    assert "Page one content" in pages[0][1]
    assert pages[1][0] == 2
    assert "Page two content" in pages[1][1]


def test_empty_no_text_pdf_raises(tmp_path: Path) -> None:
    pdf_path = tmp_path / "blank.pdf"
    doc = pymupdf.open()
    doc.new_page()
    doc.save(pdf_path)
    doc.close()

    with pytest.raises(PDFParseError, match="no extractable text"):
        extract_pdf_pages(pdf_path)


def test_encrypted_pdf_raises(tmp_path: Path) -> None:
    pdf_path = tmp_path / "encrypted.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Secret content")
    doc.save(
        pdf_path,
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner123",
        user_pw="user123",
    )
    doc.close()

    with pytest.raises(PDFParseError, match="encrypted"):
        extract_pdf_pages(pdf_path)


def test_non_pdf_file_raises(tmp_path: Path) -> None:
    fake_path = tmp_path / "notes.txt"
    fake_path.write_text("just plain text", encoding="utf-8")

    with pytest.raises(PDFParseError, match="not a valid PDF"):
        extract_pdf_pages(fake_path)
