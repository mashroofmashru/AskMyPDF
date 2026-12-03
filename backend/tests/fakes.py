"""Deterministic stand-ins for network providers, so the test suite needs no API keys."""

from __future__ import annotations

import re
import zlib
from typing import AsyncIterator


class FakeEmbedder:
    """Hashes words into a fixed-size bag-of-words vector. Texts sharing words get similar vectors."""

    def __init__(self, dim: int = 64) -> None:
        self.dim = dim

    def _vector(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            vec[zlib.crc32(word.encode()) % self.dim] += 1.0
        if not any(vec):
            vec[0] = 1.0
        norm = sum(x * x for x in vec) ** 0.5
        return [x / norm for x in vec]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


class FakeLLM:
    """Answers from the context it is given, citing the first retrieved page. Counts rewrite calls."""

    def __init__(self) -> None:
        self.complete_calls: list[str] = []

    async def complete(self, system: str, user: str) -> str:
        self.complete_calls.append(system)
        if system.startswith("Rewrite the user's latest question"):
            return user.split("LATEST QUESTION:")[-1].strip()
        if "summarize documents" in system:
            return '{"summary": "A test summary.", "starter_questions": ["What is this about?"]}'
        return "fake"

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        pages = re.findall(r"\| p\. (\d+)\]", user)
        if pages:
            text = f"The document says the answer is here [p. {pages[0]}]."
        else:
            text = "I couldn't find that in the document."
        for word in text.split(" "):
            yield word + " "


class FailingLLM:
    """Every call raises, to exercise the chat error path."""

    async def complete(self, system: str, user: str) -> str:
        raise RuntimeError("simulated LLM outage")

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        raise RuntimeError("simulated LLM outage")
        yield  # pragma: no cover  (makes this an async generator)


class FailingEmbedder:
    """Every call raises, to exercise the api_failure path."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise RuntimeError("simulated provider outage")

    def embed_query(self, text: str) -> list[float]:
        raise RuntimeError("simulated provider outage")
