"""FastAPI application factory.

Run with: ``uvicorn app.main:create_app --factory``
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.routes import chat, documents
from app.services.chunker import Tokenizer
from app.services.cleanup import cleanup_loop
from app.services.container import build_services
from app.services.embeddings import Embedder
from app.services.llm import LLM


def create_app(
    settings: Settings | None = None,
    *,
    embedder: Embedder | None = None,
    llm: LLM | None = None,
    tokenizer: Tokenizer | None = None,
) -> FastAPI:
    """Build the FastAPI app. Tests pass fakes for ``embedder``, ``llm`` and ``tokenizer``."""
    settings = settings or get_settings()
    services = build_services(settings, embedder=embedder, llm=llm, tokenizer=tokenizer)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        sweeper = asyncio.create_task(cleanup_loop(services))
        try:
            yield
        finally:
            sweeper.cancel()

    app = FastAPI(
        title="Chat with your PDF",
        version="1.0.0",
        description="Upload a PDF, then ask questions. Answers cite page numbers.",
        lifespan=lifespan,
    )
    app.state.services = services
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )
    app.include_router(documents.router)
    app.include_router(chat.router)

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        """Liveness probe used by Docker."""
        return {"status": "ok"}

    return app
