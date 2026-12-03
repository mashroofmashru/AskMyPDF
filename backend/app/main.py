"""FastAPI application factory.

Run with: ``uvicorn app.main:create_app --factory``
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.routes import documents
from app.services.container import build_services


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI app with services, CORS, routes and the health endpoint."""
    settings = settings or get_settings()

    app = FastAPI(
        title="Chat with your PDF",
        version="1.0.0",
        description="Upload a PDF, then ask questions. Answers cite page numbers.",
    )
    app.state.services = build_services(settings)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type"],
    )
    app.include_router(documents.router)

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        """Liveness probe used by Docker."""
        return {"status": "ok"}

    return app
