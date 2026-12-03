"""Tests for PDF text extraction and the scanned and corrupted error states."""

import pymupdf as fitz
import pytest

from app.errors import CorruptedPDFError, ScannedPDFError
from app.services.pdf_parser import extract_pages


def _write_pdf(path, page_texts):
    document = fitz.open()
    for text in page_texts:
        page = document.new_page()
        if text:
            page.insert_textbox(fitz.Rect(72, 72, 520, 760), text, fontsize=12)
    document.save(path)
    document.close()
    return path


def test_extracts_text_with_one_based_page_numbers(tmp_path):
    path = _write_pdf(tmp_path / "two.pdf", ["First page words here", "Second page words here"])

    pages = extract_pages(path, ocr_min_chars=5, ocr_enabled=False)

    assert [p.page for p in pages] == [1, 2]
    assert "First page" in pages[0].text
    assert "Second page" in pages[1].text
    assert not any(p.used_ocr for p in pages)


def test_blank_pdf_without_text_is_reported_as_scanned(tmp_path):
    path = _write_pdf(tmp_path / "blank.pdf", [None, None])

    with pytest.raises(ScannedPDFError) as excinfo:
        extract_pages(path, ocr_min_chars=25, ocr_enabled=False)

    assert excinfo.value.code == "scanned_no_text"


def test_unparseable_file_is_reported_as_corrupted(tmp_path):
    path = tmp_path / "broken.pdf"
    path.write_bytes(b"%PDF-1.4\nnot really a pdf")

    with pytest.raises(CorruptedPDFError) as excinfo:
        extract_pages(path)

    assert excinfo.value.code == "corrupted"
