"""Dependency container, built once per app. Later features add their services here."""

from __future__ import annotations

from dataclasses import dataclass

from app.config import Settings
from app.services.registry import DocumentRegistry


@dataclass
class Services:
    """Everything a request handler or background job needs."""

    settings: Settings
    registry: DocumentRegistry


def build_services(settings: Settings) -> Services:
    """Create storage directories and the services for this feature set."""
    settings.pdf_dir.mkdir(parents=True, exist_ok=True)
    return Services(settings=settings, registry=DocumentRegistry(settings.registry_path))
