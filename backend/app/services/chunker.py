"""Token-aware chunking. Chunks never cross a page boundary, so each chunk has exactly one page."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Iterable, Protocol

from app.services.pdf_parser import PageText

logger = logging.getLogger(__name__)


class Tokenizer(Protocol):
    """Minimal tokenizer interface used by the chunker."""

    def encode(self, text: str) -> list[Any]:
        """Split text into tokens."""
        ...

    def decode(self, tokens: list[Any]) -> str:
        """Join tokens back into text."""
        ...


class WordTokenizer:
    """Whitespace tokenizer. Deterministic and offline. Used by tests and as a fallback."""

    def encode(self, text: str) -> list[str]:
        """Split on whitespace."""
        return text.split()

    def decode(self, tokens: list[Any]) -> str:
        """Join with single spaces."""
        return " ".join(str(token) for token in tokens)


class TiktokenTokenizer:
    """cl100k_base BPE tokenizer, the unit the 800/100 token spec refers to."""

    def __init__(self, encoding_name: str = "cl100k_base") -> None:
        import tiktoken

        self._encoding = tiktoken.get_encoding(encoding_name)

    def encode(self, text: str) -> list[int]:
        """Encode text to BPE token ids."""
        return self._encoding.encode(text, disallowed_special=())

    def decode(self, tokens: list[Any]) -> str:
        """Decode BPE token ids to text."""
        return self._encoding.decode(tokens)


def default_tokenizer() -> Tokenizer:
    """Return the tiktoken tokenizer, or a whitespace tokenizer if tiktoken cannot load (for example offline)."""
    try:
        return TiktokenTokenizer()
    except Exception as exc:
        logger.warning("tiktoken unavailable (%s); falling back to whitespace tokens", exc)
        return WordTokenizer()


@dataclass(frozen=True)
class Chunk:
    """A retrievable slice of one page."""

    chunk_id: str
    doc_id: str
    page: int
    index: int
    text: str


def chunk_pages(
    doc_id: str,
    pages: Iterable[PageText],
    *,
    size: int = 800,
    overlap: int = 100,
    tokenizer: Tokenizer | None = None,
) -> list[Chunk]:
    """Split pages into overlapping token windows.

    Each window holds up to ``size`` tokens, and consecutive windows share ``overlap`` tokens. A short
    tail that is already covered by the previous window's overlap is dropped. Chunk IDs look like
    ``p4-c0`` and are unique within a document.

    Raises ``ValueError`` if ``overlap`` is not in ``[0, size)``.
    """
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Require 0 <= overlap < size")

    tok = tokenizer or default_tokenizer()
    step = size - overlap
    chunks: list[Chunk] = []

    for page in pages:
        text = page.text.strip()
        if not text:
            continue
        tokens = tok.encode(text)
        for index, start in enumerate(range(0, len(tokens), step)):
            window = tokens[start : start + size]
            if start > 0 and len(window) <= overlap:
                break
            chunks.append(
                Chunk(
                    chunk_id=f"p{page.page}-c{index}",
                    doc_id=doc_id,
                    page=page.page,
                    index=index,
                    text=tok.decode(window).strip(),
                )
            )
    return chunks
