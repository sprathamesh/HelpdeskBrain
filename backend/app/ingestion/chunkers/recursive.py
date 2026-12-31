import hashlib
import re
from dataclasses import dataclass

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    content: str
    page_number: int | None
    section: str | None
    content_hash: str


def _estimate_tokens(text: str) -> int:
    """Fast approximate token count (~1.3 tokens per word) used when no tokenizer is passed."""
    return len(text.split())


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def _split_long_paragraph(paragraph: str, max_tokens: int) -> list[str]:
    """Split a paragraph that exceeds max_tokens along sentence boundaries."""
    if _estimate_tokens(paragraph) <= max_tokens:
        return [paragraph]

    sentences = _SENTENCE_SPLIT_RE.split(paragraph)
    pieces: list[str] = []
    current: list[str] = []
    current_tokens = 0

    for sent in sentences:
        sent_tokens = _estimate_tokens(sent)
        if sent_tokens > max_tokens:
            if current:
                pieces.append(" ".join(current).strip())
                current = []
                current_tokens = 0
            words = sent.split()
            for start in range(0, len(words), max_tokens):
                pieces.append(" ".join(words[start : start + max_tokens]))
            continue
        if current and current_tokens + sent_tokens > max_tokens:
            pieces.append(" ".join(current).strip())
            current = [sent]
            current_tokens = sent_tokens
        else:
            current.append(sent)
            current_tokens += sent_tokens

    if current:
        pieces.append(" ".join(current).strip())

    return pieces


def chunk_sections(
    sections: list[tuple[int | None, str | None, str]],
    chunk_size: int = 400,
    overlap: int = 60,
) -> list[TextChunk]:
    """Split (page_number, section, text) entries into overlapping chunks.

    Rules:
    - Splits by section -> paragraph -> sentence.
    - Overlap NEVER crosses a section boundary.
    - Each chunk preserves its page_number, section heading, and SHA-256 content_hash.
    """
    chunks: list[TextChunk] = []
    chunk_index = 0

    for page_num, section, text in sections:
        cleaned = text.strip()
        if not cleaned:
            continue

        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", cleaned) if p.strip()]
        units: list[str] = []
        unit_limit = max(1, chunk_size - overlap)
        for p in paragraphs:
            units.extend(_split_long_paragraph(p, unit_limit))

        current_words: list[str] = []
        for unit in units:
            unit_words = unit.split()
            if current_words and len(current_words) + len(unit_words) > chunk_size:
                content = " ".join(current_words).strip()
                chunks.append(
                    TextChunk(
                        chunk_index=chunk_index,
                        content=content,
                        page_number=page_num,
                        section=section,
                        content_hash=_hash_text(content),
                    )
                )
                chunk_index += 1
                # Keep overlap strictly within this section
                current_words = current_words[-overlap:] if overlap > 0 else []

            current_words.extend(unit_words)

        if current_words:
            content = " ".join(current_words).strip()
            chunks.append(
                TextChunk(
                    chunk_index=chunk_index,
                    content=content,
                    page_number=page_num,
                    section=section,
                    content_hash=_hash_text(content),
                )
            )
            chunk_index += 1

    return chunks
