"""Domain errors. Each carries a stable ``code`` that the frontend maps to a message."""


class DocumentError(Exception):
    """Base error for a document that cannot be indexed or answered."""

    code: str = "internal"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class CorruptedPDFError(DocumentError):
    """The file could not be opened or parsed as a PDF."""

    code = "corrupted"


class ScannedPDFError(DocumentError):
    """No text could be extracted, even after OCR."""

    code = "scanned_no_text"


class APIFailureError(DocumentError):
    """An upstream provider (LLM or embeddings) request failed."""

    code = "api_failure"
