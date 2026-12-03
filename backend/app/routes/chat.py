"""POST /chat: streams a grounded answer with sources over Server-Sent Events."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.deps import enforce_chat_rate_limit, get_services, validate_document_id
from app.models import ChatRequest
from app.services.answering import stream_answer
from app.services.container import Services

router = APIRouter(tags=["chat"])


@router.post("/chat", dependencies=[Depends(enforce_chat_rate_limit)])
async def chat(body: ChatRequest, services: Services = Depends(get_services)) -> StreamingResponse:
    """Answer a question about one document.

    The stream emits ``sources`` (retrieved chunks), then ``token`` events, then ``done`` with a
    ``citation_map`` from page numbers to chunk IDs. On failure it emits ``error`` instead.
    """
    doc_id = validate_document_id(body.document_id)
    record = services.registry.get(doc_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if record["status"] != "ready":
        raise HTTPException(status_code=409, detail="Document is not ready for questions yet.")

    history = [turn.model_dump() for turn in body.history]
    return StreamingResponse(
        stream_answer(services, doc_id, body.question, history),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
