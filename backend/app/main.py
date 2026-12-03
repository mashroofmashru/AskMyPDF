"""FastAPI application factory.

Run with: ``uvicorn app.main:create_app --factory``
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI app with CORS and the health endpoint."""
    settings = settings or get_settings()

    app = FastAPI(
        title="Chat with your PDF",
        version="1.0.0",
        description="Upload a PDF, then ask questions. Answers cite page numbers.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        """Liveness probe used by Docker."""
        return {"status": "ok"}

    return app
