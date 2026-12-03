"""Background indexing: extract, chunk, embed and store. Progress is written to the registry."""

from __future__ import annotations

import functools
import logging

from starlette.concurrency import run_in_threadpool

from app.errors import APIFailureError, DocumentError, ScannedPDFError
from app.services.chunker import chunk_pages
from app.services.container import Services
from app.services.pdf_parser import extract_pages
from app.services.summary import make_summary

logger = logging.getLogger(__name__)

EMBED_BATCH = 64


async def index_document(doc_id: str, services: Services) -> None:
    """Run the indexing pipeline for one uploaded document.

    Failures are recorded on the registry record as ``status="error"`` with an ``error_code``.
    This function never raises.
    """
    settings = services.settings
    registry = services.registry
    pdf_path = settings.pdf_dir / f"{doc_id}.pdf"

    try:
        registry.update(doc_id, status="processing", stage="Extracting text", progress=0.05)
        pages = await run_in_threadpool(
            functools.partial(extract_pages, pdf_path, ocr_min_chars=settings.ocr_min_chars)
        )
        registry.update(doc_id, page_count=len(pages), stage="Chunking", progress=0.2)

        chunks = await run_in_threadpool(
            functools.partial(
                chunk_pages,
                doc_id,
                pages,
                size=settings.chunk_tokens,
                overlap=settings.chunk_overlap,
                tokenizer=services.tokenizer,
            )
        )
        if not chunks:
            raise ScannedPDFError("The document contains no indexable text.")

        registry.update(doc_id, stage="Creating embeddings", progress=0.3)
        embeddings = await _embed_chunks(doc_id, [c.text for c in chunks], services)

        registry.update(doc_id, stage="Storing vectors", progress=0.92)
        await run_in_threadpool(services.store.replace_chunks, doc_id, chunks, embeddings)

        registry.update(doc_id, stage="Summarising", progress=0.95)
        summary, starters = await make_summary(services.llm, pages)

        registry.update(
            doc_id,
            status="ready",
            stage="Ready",
            progress=1.0,
            summary=summary,
            starter_questions=starters,
            error_code=None,
            error_message=None,
        )
        logger.info("Indexed %s: %d pages, %d chunks", doc_id, len(pages), len(chunks))
    except DocumentError as exc:
        _mark_failed(services, doc_id, exc.code, exc.message)
    except Exception:
        logger.exception("Unexpected indexing failure for %s", doc_id)
        _mark_failed(services, doc_id, "internal", "Indexing failed unexpectedly. Please try another file.")


async def _embed_chunks(doc_id: str, texts: list[str], services: Services) -> list[list[float]]:
    """Embed in batches and report progress between 0.30 and 0.90."""
    vectors: list[list[float]] = []
    for start in range(0, len(texts), EMBED_BATCH):
        batch = texts[start : start + EMBED_BATCH]
        try:
            vectors.extend(await run_in_threadpool(services.embedder.embed_documents, batch))
        except Exception as exc:
            logger.error("Embedding request failed for %s: %s", doc_id, exc)
            raise APIFailureError(
                "The embedding service request failed. Check your embedding API key and quota."
            ) from exc
        done = min(start + EMBED_BATCH, len(texts)) / len(texts)
        services.registry.update(doc_id, progress=round(0.3 + 0.6 * done, 3))
    return vectors


def _mark_failed(services: Services, doc_id: str, code: str, message: str) -> None:
    services.registry.update(doc_id, status="error", stage="Failed", error_code=code, error_message=message)
