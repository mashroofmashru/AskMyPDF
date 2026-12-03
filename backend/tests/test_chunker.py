"""Unit tests for token-window chunking and page metadata."""

import pytest

from app.services.chunker import WordTokenizer, chunk_pages
from app.services.pdf_parser import PageText


def _words(n: int, prefix: str = "w") -> str:
    return " ".join(f"{prefix}{i}" for i in range(n))


def test_chunks_respect_size_and_overlap():
    pages = [PageText(page=1, text=_words(1700))]
    chunks = chunk_pages("doc", pages, size=800, overlap=100, tokenizer=WordTokenizer())

    assert len(chunks) == 3  # starts at 0, 700, 1400
    for chunk in chunks:
        assert len(chunk.text.split()) <= 800

    first, second = chunks[0].text.split(), chunks[1].text.split()
    assert first[-100:] == second[:100], "consecutive chunks must share exactly 100 tokens"


def test_every_chunk_carries_its_page_number():
    pages = [
        PageText(page=1, text=_words(900, "a")),
        PageText(page=2, text=_words(50, "b")),
        PageText(page=3, text=_words(1600, "c")),
    ]
    chunks = chunk_pages("doc", pages, size=800, overlap=100, tokenizer=WordTokenizer())

    assert {c.page for c in chunks} == {1, 2, 3}
    page_words = {p.page: set(p.text.split()) for p in pages}
    for chunk in chunks:
        assert set(chunk.text.split()) <= page_words[chunk.page], "a chunk must not contain another page's words"


def test_chunks_never_span_pages():
    pages = [PageText(page=1, text="alpha beta"), PageText(page=2, text="gamma delta")]
    chunks = chunk_pages("doc", pages, size=800, overlap=100, tokenizer=WordTokenizer())

    assert [(c.page, c.text) for c in chunks] == [(1, "alpha beta"), (2, "gamma delta")]


def test_chunk_ids_are_unique_and_readable():
    pages = [PageText(page=4, text=_words(1600))]
    chunks = chunk_pages("doc", pages, size=800, overlap=100, tokenizer=WordTokenizer())

    assert [c.chunk_id for c in chunks] == ["p4-c0", "p4-c1", "p4-c2"]


def test_empty_and_whitespace_pages_are_skipped():
    pages = [PageText(page=1, text=""), PageText(page=2, text="   \n  "), PageText(page=3, text="real text")]
    chunks = chunk_pages("doc", pages, size=800, overlap=100, tokenizer=WordTokenizer())

    assert [c.page for c in chunks] == [3]


def test_short_tail_fully_covered_by_overlap_is_dropped():
    pages = [PageText(page=1, text=_words(750))]  # second window would hold only 50 new tokens
    chunks = chunk_pages("doc", pages, size=800, overlap=100, tokenizer=WordTokenizer())

    assert len(chunks) == 1


@pytest.mark.parametrize("size,overlap", [(0, 0), (100, 100), (100, -1)])
def test_invalid_window_configuration_is_rejected(size, overlap):
    with pytest.raises(ValueError):
        chunk_pages("doc", [PageText(page=1, text="x")], size=size, overlap=overlap, tokenizer=WordTokenizer())
