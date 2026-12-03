"""Dependency container, built once per app. Tests inject fakes for the network providers."""

from __future__ import annotations

from dataclasses import dataclass

from app.config import Settings
from app.services.chunker import Tokenizer, default_tokenizer
from app.services.embeddings import Embedder, build_embedder
from app.services.llm import LLM, build_llm
from app.services.rate_limiter import RateLimiter
from app.services.registry import DocumentRegistry
from app.services.retriever import Retriever
from app.services.vector_store import VectorStore


@dataclass
class Services:
    """Everything a request handler or background job needs."""

    settings: Settings
    registry: DocumentRegistry
    store: VectorStore
    embedder: Embedder
    llm: LLM
    tokenizer: Tokenizer
    retriever: Retriever
    rate_limiter: RateLimiter


def build_services(
    settings: Settings,
    *,
    embedder: Embedder | None = None,
    llm: LLM | None = None,
    tokenizer: Tokenizer | None = None,
) -> Services:
    """Create storage directories and services. Providers come from settings unless injected."""
    settings.pdf_dir.mkdir(parents=True, exist_ok=True)
    embedder = embedder or build_embedder(settings)
    llm = llm or build_llm(settings)
    store = VectorStore(settings.chroma_dir)
    return Services(
        settings=settings,
        registry=DocumentRegistry(settings.registry_path),
        store=store,
        embedder=embedder,
        llm=llm,
        tokenizer=tokenizer or default_tokenizer(),
        retriever=Retriever(
            embedder,
            store,
            top_k=settings.top_k,
            candidates=settings.retrieval_candidates,
            mmr_lambda=settings.mmr_lambda,
        ),
        rate_limiter=RateLimiter(settings.chat_rate_limit_per_minute, window_seconds=60.0),
    )
