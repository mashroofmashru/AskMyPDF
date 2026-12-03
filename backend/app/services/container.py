"""Dependency container, built once per app. Tests inject fakes for the embedder and tokenizer."""

from __future__ import annotations

from dataclasses import dataclass

from app.config import Settings
from app.services.chunker import Tokenizer, default_tokenizer
from app.services.embeddings import Embedder, build_embedder
from app.services.registry import DocumentRegistry
from app.services.vector_store import VectorStore


@dataclass
class Services:
    """Everything a request handler or background job needs."""

    settings: Settings
    registry: DocumentRegistry
    store: VectorStore
    embedder: Embedder
    tokenizer: Tokenizer


def build_services(
    settings: Settings,
    *,
    embedder: Embedder | None = None,
    tokenizer: Tokenizer | None = None,
) -> Services:
    """Create storage directories and services. Providers come from settings unless injected."""
    settings.pdf_dir.mkdir(parents=True, exist_ok=True)
    return Services(
        settings=settings,
        registry=DocumentRegistry(settings.registry_path),
        store=VectorStore(settings.chroma_dir),
        embedder=embedder or build_embedder(settings),
        tokenizer=tokenizer or default_tokenizer(),
    )
