"""Retention: documents older than RETENTION_HOURS are removed with their PDF and vectors."""

import time

from app.config import Settings
from app.main import create_app
from app.services.chunker import WordTokenizer
from app.services.cleanup import sweep_expired
from tests.fakes import FakeEmbedder, FakeLLM


def _record(doc_id: str, created_at: float) -> dict:
    return {
        "id": doc_id,
        "filename": "a.pdf",
        "created_at": created_at,
        "status": "ready",
        "stage": "Ready",
        "progress": 1.0,
        "page_count": 1,
        "summary": "",
        "starter_questions": [],
        "error_code": None,
        "error_message": None,
    }


def test_sweep_removes_only_documents_past_the_retention_window(client):
    services = client.app.state.services
    now = time.time()
    old_id = "22222222-2222-4222-8222-222222222222"
    new_id = "33333333-3333-4333-8333-333333333333"
    services.registry.create(_record(old_id, now - 25 * 3600))  # older than 24 hours
    services.registry.create(_record(new_id, now - 1 * 3600))
    (services.settings.pdf_dir / f"{old_id}.pdf").write_bytes(b"%PDF-1.4 old")
    (services.settings.pdf_dir / f"{new_id}.pdf").write_bytes(b"%PDF-1.4 new")

    removed = sweep_expired(services, now=now)

    assert removed == 1
    assert services.registry.get(old_id) is None
    assert not (services.settings.pdf_dir / f"{old_id}.pdf").exists()
    assert services.registry.get(new_id) is not None
    assert (services.settings.pdf_dir / f"{new_id}.pdf").exists()


def test_retention_window_is_configurable(tmp_path):
    settings = Settings(data_dir=tmp_path / "data", retention_hours=0.5, trust_proxy=False)
    app = create_app(settings, embedder=FakeEmbedder(), llm=FakeLLM(), tokenizer=WordTokenizer())
    services = app.state.services
    now = time.time()
    services.registry.create(_record("44444444-4444-4444-8444-444444444444", now - 40 * 60))  # 40 minutes old

    assert sweep_expired(services, now=now) == 1
