"""Removing documents: the PDF, its vectors and its registry entry."""

from __future__ import annotations

from app.services.container import Services


def delete_document(services: Services, doc_id: str) -> None:
    """Remove everything stored for one document. Safe to call for a document that is already gone."""
    (services.settings.pdf_dir / f"{doc_id}.pdf").unlink(missing_ok=True)
    services.store.delete(doc_id)
    services.registry.delete(doc_id)
