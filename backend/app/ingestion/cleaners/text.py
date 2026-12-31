import re
from collections import Counter

_BARE_PAGE_NUM_RE = re.compile(r"^\s*(?:page\s*)?\d+\s*(?:of\s*\d+)?\s*$", re.IGNORECASE)
_MULTI_BLANK_RE = re.compile(r"\n{3,}")


def clean_pages(pages: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Clean extracted (page_number, text) pairs.

    Removes:
    - Bare page numbers (e.g. '12', 'Page 3 of 10')
    - Short boilerplate lines repeated on >= 50% of pages (when >= 3 pages exist)

    Preserves error codes, commands, headings, and normal paragraph structure.
    """
    if not pages:
        return []

    line_page_counts: Counter[str] = Counter()
    for _, text in pages:
        unique_lines = {line.strip() for line in text.splitlines() if line.strip()}
        for line in unique_lines:
            line_page_counts[line] += 1

    min_repeat = max(3, int(len(pages) * 0.5)) if len(pages) >= 3 else len(pages) + 1

    cleaned: list[tuple[int, str]] = []
    for page_num, text in pages:
        kept_lines: list[str] = []
        for raw_line in text.splitlines():
            stripped = raw_line.strip()
            if not stripped:
                kept_lines.append("")
                continue
            if _BARE_PAGE_NUM_RE.match(stripped):
                continue
            # Only strip repeated lines if they look like headers/footers (short, non-heading)
            if (
                not stripped.startswith("#")
                and len(stripped) <= 100
                and line_page_counts[stripped] >= min_repeat
            ):
                continue
            kept_lines.append(raw_line.rstrip())

        normalized = "\n".join(kept_lines).strip()
        normalized = _MULTI_BLANK_RE.sub("\n\n", normalized)
        cleaned.append((page_num, normalized))

    return cleaned
