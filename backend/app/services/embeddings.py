"""Embedding providers behind one interface. Selected with EMBEDDING_PROVIDER."""

from __future__ import annotations

from typing import Protocol

from app.config import Settings


class Embedder(Protocol):
    """Turns text into vectors."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed passages for indexing."""
        ...

    def embed_query(self, text: str) -> list[float]:
        """Embed a search query."""
        ...


class OpenAIEmbedder:
    """OpenAI embeddings API. Default model: text-embedding-3-small."""

    _BATCH = 96

    def __init__(self, api_key: str, model: str) -> None:
        from openai import OpenAI

        self._client = OpenAI(api_key=api_key)
        self._model = model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed in batches to stay under the API's input limits."""
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._BATCH):
            response = self._client.embeddings.create(model=self._model, input=texts[start : start + self._BATCH])
            vectors.extend(item.embedding for item in response.data)
        return vectors

    def embed_query(self, text: str) -> list[float]:
        """Embed one query string."""
        return self.embed_documents([text])[0]


class GeminiEmbedder:
    """Google Gemini embeddings, e.g. gemini-embedding-001."""

    _BATCH = 100

    def __init__(self, api_key: str, model: str) -> None:
        from google import genai

        self._client = genai.Client(api_key=api_key)
        self._model = model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed in batches of 100."""
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self._BATCH):
            response = self._client.models.embed_content(model=self._model, contents=texts[start : start + self._BATCH])
            vectors.extend(list(item.values) for item in response.embeddings)
        return vectors

    def embed_query(self, text: str) -> list[float]:
        """Embed one query string."""
        return self.embed_documents([text])[0]


class LocalEmbedder:
    """Local sentence-transformers model. Needs requirements-local.txt."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed with L2-normalised vectors, so cosine similarity works."""
        return self._model.encode(texts, normalize_embeddings=True).tolist()

    def embed_query(self, text: str) -> list[float]:
        """Embed one query string."""
        return self.embed_documents([text])[0]


def build_embedder(settings: Settings) -> Embedder:
    """Create the embedder selected by ``EMBEDDING_PROVIDER``. Fails fast if its API key is missing."""
    if settings.embedding_provider == "openai":
        _require(settings.openai_api_key, "OPENAI_API_KEY", "openai embeddings")
        return OpenAIEmbedder(settings.openai_api_key, settings.embedding_model)
    if settings.embedding_provider == "gemini":
        _require(settings.gemini_api_key, "GEMINI_API_KEY", "gemini embeddings")
        return GeminiEmbedder(settings.gemini_api_key, settings.embedding_model)
    return LocalEmbedder(settings.embedding_model)


def _require(value: str, env_name: str, purpose: str) -> None:
    if not value:
        raise RuntimeError(f"{env_name} must be set for {purpose}. Copy .env.example to backend/.env and fill it in.")
