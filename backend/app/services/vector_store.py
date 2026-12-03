"""ChromaDB persistence. One collection per uploaded document, named ``doc_{document_id}``."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.services.chunker import Chunk

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RetrievedChunk:
    """A chunk returned from similarity search. ``score`` is cosine similarity (higher is better)."""

    chunk_id: str
    page: int
    text: str
    score: float
    embedding: list[float] = field(default_factory=list, repr=False)


class VectorStore:
    """Thin wrapper over a persistent ChromaDB client."""

    _WRITE_BATCH = 500

    def __init__(self, path: Path) -> None:
        import chromadb

        path.mkdir(parents=True, exist_ok=True)
        self._client: Any = chromadb.PersistentClient(path=str(path))

    @staticmethod
    def collection_name(doc_id: str) -> str:
        """Name of the collection that holds one document's chunks."""
        return f"doc_{doc_id}"

    def replace_chunks(self, doc_id: str, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        """Store chunks and their vectors for a document, replacing any previous contents."""
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length")
        self.delete(doc_id)
        collection = self._client.get_or_create_collection(
            name=self.collection_name(doc_id), metadata={"hnsw:space": "cosine"}
        )
        for start in range(0, len(chunks), self._WRITE_BATCH):
            batch = chunks[start : start + self._WRITE_BATCH]
            collection.add(
                ids=[c.chunk_id for c in batch],
                documents=[c.text for c in batch],
                embeddings=embeddings[start : start + self._WRITE_BATCH],
                metadatas=[{"page": c.page, "chunk_index": c.index} for c in batch],
            )

    def query(self, doc_id: str, embedding: list[float], n_results: int) -> list[RetrievedChunk]:
        """Return up to ``n_results`` nearest chunks, including their vectors for MMR."""
        collection = self._get_collection(doc_id)
        if collection is None:
            return []
        count = collection.count()
        if count == 0:
            return []
        result = collection.query(
            query_embeddings=[embedding],
            n_results=min(n_results, count),
            include=["documents", "metadatas", "distances", "embeddings"],
        )
        retrieved: list[RetrievedChunk] = []
        rows = zip(
            result["ids"][0],
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
            result["embeddings"][0],
        )
        for chunk_id, text, meta, distance, vector in rows:
            retrieved.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    page=int(meta["page"]),
                    text=text,
                    score=1.0 - float(distance),
                    embedding=[float(x) for x in vector],
                )
            )
        return retrieved

    def delete(self, doc_id: str) -> None:
        """Drop a document's collection. Does nothing if it does not exist."""
        try:
            self._client.delete_collection(name=self.collection_name(doc_id))
        except Exception:  # ChromaDB raises NotFoundError; treat as already deleted
            logger.debug("No collection to delete for %s", doc_id)

    def _get_collection(self, doc_id: str) -> Any | None:
        try:
            return self._client.get_collection(name=self.collection_name(doc_id))
        except Exception:
            return None
