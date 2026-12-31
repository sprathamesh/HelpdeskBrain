import re
from pathlib import Path

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


class MarkdownParseError(ValueError):
    """Raised when a Markdown file cannot be read or contains no text."""


def extract_markdown_sections(file_path: str | Path) -> list[tuple[None, str, str]]:
    """Parse a Markdown file into (None, section_heading, text) tuples.

    Markdown has no page numbers, so page_number is None and citations use the heading.
    """
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise MarkdownParseError(f"File not found: {path}")

    raw = path.read_text(encoding="utf-8", errors="replace").strip()
    if not raw:
        raise MarkdownParseError(f"Markdown file is empty: {path.name}")

    sections: list[tuple[None, str, str]] = []
    current_heading = path.stem
    current_lines: list[str] = []

    for line in raw.splitlines():
        match = _HEADING_RE.match(line)
        if match:
            body = "\n".join(current_lines).strip()
            if body:
                sections.append((None, current_heading, body))
            current_heading = match.group(2).strip()
            current_lines = []
        else:
            current_lines.append(line)

    body = "\n".join(current_lines).strip()
    if body:
        sections.append((None, current_heading, body))

    if not sections:
        raise MarkdownParseError(f"Markdown file contains no body text: {path.name}")

    return sections
