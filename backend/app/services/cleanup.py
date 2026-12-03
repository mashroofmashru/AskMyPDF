"""Removing documents, and the retention sweep that deletes them after RETENTION_HOURS."""

from __future__ import annotations

import asyncio
import logging
import time

from app.services.container import Services

logger = logging.getLogger(__name__)


def delete_document(services: Services, doc_id: str) -> None:
    """Remove everything stored for one document. Safe to call for a document that is already gone."""
    (services.settings.pdf_dir / f"{doc_id}.pdf").unlink(missing_ok=True)
    services.store.delete(doc_id)
    services.registry.delete(doc_id)


def sweep_expired(services: Services, now: float | None = None) -> int:
    """Delete every document older than the retention window. Returns how many were removed."""
    current = time.time() if now is None else now
    cutoff = current - services.settings.retention_hours * 3600
    expired = [r["id"] for r in services.registry.items() if r.get("created_at", current) < cutoff]
    for doc_id in expired:
        delete_document(services, doc_id)
    if expired:
        logger.info("Retention sweep removed %d document(s)", len(expired))
    return len(expired)


async def cleanup_loop(services: Services) -> None:
    """Run ``sweep_expired`` now and then every ``CLEANUP_INTERVAL_SECONDS``. Cancel the task to stop it."""
    interval = services.settings.cleanup_interval_seconds
    while True:
        try:
            await asyncio.to_thread(sweep_expired, services)
        except Exception:
            logger.exception("Retention sweep failed")
        await asyncio.sleep(interval)
