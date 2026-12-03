"""Shared fixtures. Every test gets its own data directory and no network access."""

from __future__ import annotations

import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.chunker import WordTokenizer
from tests.fakes import FakeEmbedder, FakeLLM


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(data_dir=tmp_path / "data", trust_proxy=False)


@pytest.fixture
def client(settings) -> TestClient:
    app = create_app(settings, embedder=FakeEmbedder(), llm=FakeLLM(), tokenizer=WordTokenizer())
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_pdf_bytes(tmp_path) -> bytes:
    """A two-page text PDF, built on the fly."""
    document = fitz.open()
    for text in [
        "Refund policy. Customers may return any item within thirty days for a full refund.",
        "Shipping information. Orders ship within two business days and arrive in five.",
    ]:
        page = document.new_page()
        page.insert_textbox(fitz.Rect(72, 72, 520, 760), text, fontsize=12)
    path = tmp_path / "sample.pdf"
    document.save(path)
    document.close()
    return path.read_bytes()
