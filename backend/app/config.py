"""Application settings, loaded from environment variables and an optional ``.env`` file."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Each field maps to an upper-case environment variable of the same name."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- LLM: answers, query rewriting and summaries ---
    llm_provider: Literal["gemini", "anthropic", "openai"] = "gemini"
    llm_model: str = "gemini-2.5-flash"
    gemini_api_key: str = ""
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    # --- Embeddings ---
    # openai -> OPENAI_API_KEY, gemini -> GEMINI_API_KEY, local -> sentence-transformers model name.
    embedding_provider: Literal["openai", "gemini", "local"] = "openai"
    embedding_model: str = "text-embedding-3-small"

    # --- Upload, retention and rate limiting ---
    max_upload_mb: int = 50
    retention_hours: float = 24.0
    cleanup_interval_seconds: int = 3600
    chat_rate_limit_per_minute: int = 20
    # When true, the client key for rate limiting comes from the X-Real-IP header set by nginx.
    trust_proxy: bool = True

    # --- Chunking and retrieval ---
    chunk_tokens: int = 800
    chunk_overlap: int = 100
    ocr_min_chars: int = 25
    top_k: int = 6
    retrieval_candidates: int = 20
    mmr_lambda: float = 0.6

    # --- Storage and HTTP ---
    data_dir: Path = Path("data")
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def max_upload_bytes(self) -> int:
        """Upload size cap in bytes."""
        return self.max_upload_mb * 1024 * 1024

    @property
    def pdf_dir(self) -> Path:
        """Directory holding the uploaded PDFs, named ``{document_id}.pdf``."""
        return self.data_dir / "pdfs"

    @property
    def chroma_dir(self) -> Path:
        """Directory for the persistent ChromaDB store."""
        return self.data_dir / "chroma"

    @property
    def registry_path(self) -> Path:
        """JSON file that tracks document metadata and indexing status."""
        return self.data_dir / "registry.json"

    @property
    def cors_origin_list(self) -> list[str]:
        """Parsed CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings object."""
    return Settings()
