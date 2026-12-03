"""FastAPI dependencies: service access, document ID validation and chat rate limiting."""

from __future__ import annotations

import uuid

from fastapi import Depends, HTTPException, Request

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


def client_key(request: Request, trust_proxy: bool) -> str:
    """Identify the caller for rate limiting. Uses nginx's X-Real-IP when the proxy is trusted."""
    if trust_proxy:
        forwarded = request.headers.get("x-real-ip", "").strip()
        if forwarded:
            return forwarded
    return request.client.host if request.client else "unknown"


def enforce_chat_rate_limit(request: Request, services: Services = Depends(get_services)) -> None:
    """Raise 429 when the caller exceeds CHAT_RATE_LIMIT_PER_MINUTE."""
    key = client_key(request, services.settings.trust_proxy)
    if not services.rate_limiter.allow(key):
        raise HTTPException(
            status_code=429,
            detail="Too many questions. Please wait a minute and try again.",
            headers={"Retry-After": "60"},
        )
