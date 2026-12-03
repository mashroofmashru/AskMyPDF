"""FastAPI dependencies: service access and document ID validation."""

from __future__ import annotations

import uuid

from fastapi import HTTPException, Request

from app.services.container import Services


def get_services(request: Request) -> Services:
    """Return the services container stored on the app at startup."""
    services: Services = request.app.state.services
    return services


def validate_document_id(raw: str) -> str:
    """Accept only canonical UUIDs, which also blocks path traversal through the ID."""
    try:
        return str(uuid.UUID(raw))
    except ValueError:
        raise HTTPException(status_code=404, detail="Document not found") from None
