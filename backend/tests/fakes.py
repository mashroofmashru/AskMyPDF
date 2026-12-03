"""Deterministic stand-ins for network providers, so the test suite needs no API keys."""

from __future__ import annotations

import re
import zlib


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


class FailingEmbedder:
    """Every call raises, to exercise the api_failure path."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise RuntimeError("simulated provider outage")

    def embed_query(self, text: str) -> list[float]:
        raise RuntimeError("simulated provider outage")
