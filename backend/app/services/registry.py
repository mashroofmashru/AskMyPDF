"""Small JSON-backed registry of documents. Survives restarts; written atomically."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any


class DocumentRegistry:
    """Thread-safe store of document metadata keyed by document ID."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._records: dict[str, dict[str, Any]] = self._load()

    def _load(self) -> dict[str, dict[str, Any]]:
        if not self._path.exists():
            return {}
        with self._path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self._path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as handle:
            json.dump(self._records, handle, ensure_ascii=False, indent=2)
        os.replace(tmp_path, self._path)

    def create(self, record: dict[str, Any]) -> None:
        """Insert a new record. The record must contain an ``id`` key."""
        with self._lock:
            self._records[record["id"]] = dict(record)
            self._save()

    def get(self, doc_id: str) -> dict[str, Any] | None:
        """Return a copy of the record, or ``None`` if it does not exist."""
        with self._lock:
            record = self._records.get(doc_id)
            return dict(record) if record is not None else None

    def update(self, doc_id: str, **fields: Any) -> None:
        """Merge fields into a record. Silently does nothing if the record was deleted meanwhile."""
        with self._lock:
            record = self._records.get(doc_id)
            if record is None:
                return
            record.update(fields)
            self._save()

    def delete(self, doc_id: str) -> None:
        """Remove a record if present."""
        with self._lock:
            if self._records.pop(doc_id, None) is not None:
                self._save()

    def items(self) -> list[dict[str, Any]]:
        """Return copies of all records."""
        with self._lock:
            return [dict(record) for record in self._records.values()]
