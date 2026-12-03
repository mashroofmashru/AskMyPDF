"""Retrieval: query rewriting, top-N similarity search for a document, then MMR down to top-k."""

from __future__ import annotations

import math
from typing import Mapping, Sequence

from app.services.embeddings import Embedder
from app.services.llm import LLM
from app.services.prompts import REWRITE_SYSTEM_PROMPT, format_history, recent_history
from app.services.vector_store import RetrievedChunk, VectorStore


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def mmr_select(
    query: Sequence[float],
    candidates: Sequence[Sequence[float]],
    k: int,
    lambda_mult: float = 0.6,
) -> list[int]:
    """Maximal Marginal Relevance.

    Greedily picks ``k`` candidate indices, scoring each one as
    ``lambda * sim(query) - (1 - lambda) * max sim(already picked)``.
    Higher ``lambda`` favours relevance, lower values favour diversity. Returns indices in pick order.
    """
    if k <= 0 or not candidates:
        return []
    relevance = [_cosine(query, vec) for vec in candidates]
    selected: list[int] = []
    remaining = list(range(len(candidates)))
    while remaining and len(selected) < k:
        best_index, best_score = remaining[0], -math.inf
        for index in remaining:
            redundancy = max((_cosine(candidates[index], candidates[j]) for j in selected), default=0.0)
            score = lambda_mult * relevance[index] - (1.0 - lambda_mult) * redundancy
            if score > best_score:
                best_index, best_score = index, score
        selected.append(best_index)
        remaining.remove(best_index)
    return selected


async def standalone_question(llm: LLM, question: str, history: Sequence[Mapping[str, str]]) -> str:
    """Rewrite a follow-up into a self-contained query. Returns the question unchanged when there is no history."""
    recent = recent_history(history)
    if not recent:
        return question
    prompt = f"CHAT HISTORY:\n{format_history(recent)}\n\nLATEST QUESTION: {question}"
    rewritten = (await llm.complete(REWRITE_SYSTEM_PROMPT, prompt)).strip().strip('"').strip()
    return rewritten or question


class Retriever:
    """Fetches the most relevant chunks for a query from one document's collection."""

    def __init__(
        self,
        embedder: Embedder,
        store: VectorStore,
        *,
        top_k: int = 6,
        candidates: int = 20,
        mmr_lambda: float = 0.6,
    ) -> None:
        self._embedder = embedder
        self._store = store
        self._top_k = top_k
        self._candidates = max(candidates, top_k)
        self._lambda = mmr_lambda

    def retrieve(self, doc_id: str, query: str) -> list[RetrievedChunk]:
        """Return up to ``top_k`` chunks in MMR pick order. Blocking, so call it from a worker thread."""
        query_vector = self._embedder.embed_query(query)
        candidates = self._store.query(doc_id, query_vector, n_results=self._candidates)
        if not candidates:
            return []
        order = mmr_select(
            query_vector,
            [c.embedding for c in candidates],
            k=self._top_k,
            lambda_mult=self._lambda,
        )
        return [candidates[index] for index in order]
