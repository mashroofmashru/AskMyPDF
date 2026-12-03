"""Pydantic response schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    """Returned by POST /upload once the file is stored."""

    document_id: str
    status: str


class Turn(BaseModel):
    """One message in the chat history sent by the client."""

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    """Body of POST /chat."""

    document_id: str = Field(min_length=1, max_length=64)
    question: str = Field(min_length=1, max_length=2000)
    history: list[Turn] = Field(default_factory=list, max_length=50)


class DocumentStatus(BaseModel):
    """Indexing progress and metadata returned by GET /documents/{id}/status."""

    document_id: str
    filename: str
    status: Literal["processing", "ready", "error"]
    stage: str
    progress: float = Field(ge=0.0, le=1.0)
    page_count: int | None = None
    summary: str = ""
    starter_questions: list[str] = Field(default_factory=list)
    error_code: str | None = None
    error_message: str | None = None
