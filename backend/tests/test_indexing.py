"""Indexing pipeline: upload triggers extraction, chunking, embedding and vector storage."""

import time

from app.config import Settings
from app.main import create_app
from app.services.chunker import WordTokenizer
from tests.fakes import FailingEmbedder, FakeEmbedder, FakeLLM


def _wait_until_done(client, doc_id: str, timeout: float = 15.0) -> dict:
    deadline = time.time() + timeout
    body: dict = {}
    while time.time() < deadline:
        body = client.get(f"/documents/{doc_id}/status").json()
        if body["status"] != "processing":
            return body
        time.sleep(0.05)
    raise AssertionError(f"indexing did not finish: {body}")


def test_indexing_reaches_ready_with_page_count(client, sample_pdf_bytes):
    doc_id = client.post("/upload", files={"file": ("a.pdf", sample_pdf_bytes, "application/pdf")}).json()["document_id"]

    body = _wait_until_done(client, doc_id)

    assert body["status"] == "ready"
    assert body["stage"] == "Ready"
    assert body["progress"] == 1.0
    assert body["page_count"] == 2


def test_vectors_are_searchable_after_indexing(client, sample_pdf_bytes):
    doc_id = client.post("/upload", files={"file": ("a.pdf", sample_pdf_bytes, "application/pdf")}).json()["document_id"]
    _wait_until_done(client, doc_id)
    services = client.app.state.services

    hits = services.store.query(doc_id, services.embedder.embed_query("refund policy"), n_results=5)

    assert hits, "indexed chunks must be retrievable"
    assert {h.page for h in hits} <= {1, 2}
    assert any(h.page == 1 for h in hits)


def test_delete_removes_vectors(client, sample_pdf_bytes):
    doc_id = client.post("/upload", files={"file": ("a.pdf", sample_pdf_bytes, "application/pdf")}).json()["document_id"]
    _wait_until_done(client, doc_id)
    services = client.app.state.services

    client.delete(f"/documents/{doc_id}")

    assert services.store.query(doc_id, services.embedder.embed_query("refund"), n_results=5) == []


def test_corrupted_pdf_reports_corrupted_error(client):
    doc_id = client.post(
        "/upload", files={"file": ("bad.pdf", b"%PDF-1.4\nnot really a pdf", "application/pdf")}
    ).json()["document_id"]

    body = _wait_until_done(client, doc_id)

    assert body["status"] == "error"
    assert body["error_code"] == "corrupted"


def test_embedding_outage_reports_api_failure(tmp_path, sample_pdf_bytes):
    from fastapi.testclient import TestClient

    settings = Settings(data_dir=tmp_path / "data", trust_proxy=False)
    app = create_app(settings, embedder=FailingEmbedder(), llm=FakeLLM(), tokenizer=WordTokenizer())
    with TestClient(app) as client:
        doc_id = client.post(
            "/upload", files={"file": ("a.pdf", sample_pdf_bytes, "application/pdf")}
        ).json()["document_id"]

        body = _wait_until_done(client, doc_id)

    assert body["status"] == "error"
    assert body["error_code"] == "api_failure"
    assert "embedding" in body["error_message"].lower()


def test_fake_embedder_is_deterministic():
    embedder = FakeEmbedder(dim=16)

    assert embedder.embed_query("same words") == embedder.embed_query("same words")
