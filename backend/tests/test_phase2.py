from pathlib import Path

from app.ingestion.chunkers.recursive import chunk_sections
from app.ingestion.cleaners.text import clean_pages
from app.ingestion.parsers.markdown import extract_markdown_sections


def test_cleaner_removes_headers_and_page_numbers_keeps_error_codes() -> None:
    pages = [
        (1, "ACME IT Manual\nERR_CONNECTION_TIMED_OUT\nRun: ipconfig /flushdns\n1"),
        (2, "ACME IT Manual\nVPN setup instructions.\n2"),
        (3, "ACME IT Manual\nFirewall rules.\nPage 3 of 4"),
        (4, "ACME IT Manual\nDNS troubleshooting.\n4"),
    ]
    cleaned = clean_pages(pages)

    assert len(cleaned) == 4
    page1 = cleaned[0][1]
    assert "ACME IT Manual" not in page1
    assert "ERR_CONNECTION_TIMED_OUT" in page1
    assert "ipconfig /flushdns" in page1
    assert not page1.endswith("\n1")
    assert "Page 3 of 4" not in cleaned[2][1]


def test_chunker_respects_size_limit_and_keeps_pages() -> None:
    text = " ".join(f"word{i}" for i in range(120))
    chunks = chunk_sections([(3, "Networking", text)], chunk_size=50, overlap=10)

    assert len(chunks) >= 3
    for chunk in chunks:
        assert len(chunk.content.split()) <= 50
        assert chunk.page_number == 3
        assert chunk.section == "Networking"
        assert len(chunk.content_hash) == 64


def test_chunker_overlap_never_crosses_section() -> None:
    sections = [
        (1, "Section A", "alpha " * 30),
        (2, "Section B", "beta " * 30),
    ]
    chunks = chunk_sections(sections, chunk_size=25, overlap=5)

    sec_a_chunks = [c for c in chunks if c.section == "Section A"]
    sec_b_chunks = [c for c in chunks if c.section == "Section B"]
    assert sec_a_chunks and sec_b_chunks
    assert all("alpha" not in c.content for c in sec_b_chunks)


def test_markdown_parser_keeps_section_headings(tmp_path: Path) -> None:
    md_path = tmp_path / "vpn_guide.md"
    md_path.write_text(
        "# VPN Setup\nInstall the client.\n\n## Error 809\nCheck UDP port 500.\n",
        encoding="utf-8",
    )

    sections = extract_markdown_sections(md_path)

    assert len(sections) == 2
    assert sections[0] == (None, "VPN Setup", "Install the client.")
    assert sections[1] == (None, "Error 809", "Check UDP port 500.")
