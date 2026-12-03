"""PDF text extraction with PyMuPDF and an OCR fallback for pages without a text layer."""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from pathlib import Path

import pymupdf as fitz  # PyMuPDF. `pymupdf` is the non-deprecated import name.

from app.errors import CorruptedPDFError, ScannedPDFError

logger = logging.getLogger(__name__)

OCR_DPI = 200


@dataclass(frozen=True)
class PageText:
    """Text of one page. ``page`` is 1-based, matching what users see in the viewer."""

    page: int
    text: str
    used_ocr: bool = False


def extract_pages(path: Path, *, ocr_min_chars: int = 25, ocr_enabled: bool = True) -> list[PageText]:
    """Extract text from every page of a PDF.

    A page whose text layer has fewer than ``ocr_min_chars`` characters is rendered and passed through
    Tesseract. Raises ``CorruptedPDFError`` if the file cannot be parsed and ``ScannedPDFError`` if no
    text is found on any page, even after OCR.
    """
    try:
        document = fitz.open(path)
    except Exception as exc:  # PyMuPDF raises several exception types for broken files
        raise CorruptedPDFError("The file could not be opened as a PDF.") from exc

    pages: list[PageText] = []
    with document:
        if document.is_encrypted:
            raise CorruptedPDFError("Password-protected PDFs are not supported.")
        if document.page_count == 0:
            raise CorruptedPDFError("The PDF has no readable pages.")

        for index in range(document.page_count):
            page = document.load_page(index)
            text = page.get_text("text").strip()
            used_ocr = False
            if ocr_enabled and len(text) < ocr_min_chars:
                ocr_text = _ocr_page(page, index + 1)
                if len(ocr_text) > len(text):
                    text, used_ocr = ocr_text, True
            pages.append(PageText(page=index + 1, text=text, used_ocr=used_ocr))

    if not any(p.text for p in pages):
        raise ScannedPDFError("No text could be extracted, even with OCR.")
    return pages


def _ocr_page(page: fitz.Page, page_number: int) -> str:
    """Run Tesseract on a rendered page. Returns an empty string if OCR is unavailable or fails."""
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        return ""
    try:
        pixmap = page.get_pixmap(dpi=OCR_DPI)
        image = Image.open(io.BytesIO(pixmap.tobytes("png")))
        return pytesseract.image_to_string(image).strip()
    except Exception as exc:  # e.g. TesseractNotFoundError when the binary is missing
        logger.warning("OCR failed on page %s: %s", page_number, exc)
        return ""
