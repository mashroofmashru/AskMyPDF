"""Answer pipeline for POST /chat: rewrite, retrieve, prompt, then stream tokens over SSE."""

from __future__ import annotations

import json
import logging
import re
from typing import TYPE_CHECKING, AsyncIterator, Mapping, Sequence

from starlette.concurrency import run_in_threadpool

from app.services.prompts import ANSWER_SYSTEM_PROMPT, build_context, build_user_prompt, recent_history
from app.services.retriever import standalone_question
from app.services.vector_store import RetrievedChunk

if TYPE_CHECKING:
    from app.services.container import Services

logger = logging.getLogger(__name__)

CITATION_RE = re.compile(r"\[p\.\s*(\d+)\]")
GENERIC_ERROR = "The language model request failed. Please try again."


def sse_event(event: str, data: dict) -> str:
    """Format one Server-Sent Events frame."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def build_citation_map(answer: str, chunks: Sequence[RetrievedChunk]) -> dict[str, list[str]]:
    """Map each cited page (``[p. N]``) to the chunk IDs retrieved from that page.

    Pages the model cited but that were not retrieved are dropped, so the map only links real sources.
    """
    cited = sorted({int(page) for page in CITATION_RE.findall(answer)})
    mapping: dict[str, list[str]] = {}
    for page in cited:
        ids = [chunk.chunk_id for chunk in chunks if chunk.page == page]
        if ids:
            mapping[str(page)] = ids
    return mapping


async def stream_answer(
    services: Services,
    doc_id: str,
    question: str,
    history: Sequence[Mapping[str, str]],
) -> AsyncIterator[str]:
    """Yield SSE frames: ``sources``, then one ``token`` per delta, then ``done`` (or ``error``)."""
    try:
        query = await standalone_question(services.llm, question, history)
        chunks = await run_in_threadpool(services.retriever.retrieve, doc_id, query)

        yield sse_event(
            "sources",
            {
                "standalone_question": query,
                "sources": [
                    {"chunk_id": c.chunk_id, "page": c.page, "text": c.text, "score": round(c.score, 4)}
                    for c in chunks
                ],
            },
        )

        prompt = build_user_prompt(build_context(chunks), recent_history(history), question)
        parts: list[str] = []
        async for delta in services.llm.stream(ANSWER_SYSTEM_PROMPT, prompt):
            parts.append(delta)
            yield sse_event("token", {"text": delta})

        answer = "".join(parts)
        yield sse_event("done", {"citation_map": build_citation_map(answer, chunks)})
    except Exception:
        logger.exception("Answer generation failed for document %s", doc_id)
        yield sse_event("error", {"code": "api_failure", "message": GENERIC_ERROR})
