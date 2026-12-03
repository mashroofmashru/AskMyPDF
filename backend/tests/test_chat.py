"""Chat endpoint: streamed answer, sources, citation map, follow-up rewriting, errors and rate limiting."""

import json
import time

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.answering import build_citation_map
from app.services.chunker import WordTokenizer
from app.services.vector_store import RetrievedChunk
from tests.fakes import FailingEmbedder, FakeEmbedder, FakeLLM


def _wait_until_ready(client, doc_id: str, timeout: float = 15.0) -> dict:
    deadline = time.time() + timeout
    body: dict = {}
    while time.time() < deadline:
        body = client.get(f"/documents/{doc_id}/status").json()
        if body["status"] != "processing":
            return body
        time.sleep(0.05)
    raise AssertionError(f"indexing did not finish: {body}")


def _parse_sse(body: str) -> list[tuple[str, dict]]:
    events = []
    for block in body.strip().split("\n\n"):
        name, data = None, None
        for line in block.splitlines():
            if line.startswith("event: "):
                name = line[len("event: ") :]
            elif line.startswith("data: "):
                data = json.loads(line[len("data: ") :])
        if name and data is not None:
            events.append((name, data))
    return events


def _upload_ready(client, pdf: bytes) -> str:
    doc_id = client.post("/upload", files={"file": ("a.pdf", pdf, "application/pdf")}).json()["document_id"]
    assert _wait_until_ready(client, doc_id)["status"] == "ready"
    return doc_id


def test_answer_streams_sources_tokens_and_citation_map(client, sample_pdf_bytes):
    doc_id = _upload_ready(client, sample_pdf_bytes)

    response = client.post(
        "/chat", json={"document_id": doc_id, "question": "What is the refund policy?", "history": []}
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = _parse_sse(response.text)
    names = [name for name, _ in events]
    assert names[0] == "sources"
    assert names[-1] == "done"
    assert "token" in names

    sources = events[0][1]["sources"]
    assert sources, "retrieval should return chunks"
    answer = "".join(data["text"] for name, data in events if name == "token")
    assert "[p. 1]" in answer

    citation_map = events[-1][1]["citation_map"]
    assert "1" in citation_map
    assert set(citation_map["1"]) <= {s["chunk_id"] for s in sources}


def test_follow_up_question_is_rewritten_with_history(client, sample_pdf_bytes):
    doc_id = _upload_ready(client, sample_pdf_bytes)
    llm = client.app.state.services.llm
    rewrites_before = sum(1 for call in llm.complete_calls if call.startswith("Rewrite"))
    body = {
        "document_id": doc_id,
        "question": "And what about shipping?",
        "history": [
            {"role": "user", "content": "What is the refund policy?"},
            {"role": "assistant", "content": "Items can be returned within thirty days [p. 1]."},
        ],
    }

    events = _parse_sse(client.post("/chat", json=body).text)

    assert events[0][1]["standalone_question"] == "And what about shipping?"
    rewrites_after = sum(1 for call in llm.complete_calls if call.startswith("Rewrite"))
    assert rewrites_after - rewrites_before == 1


def test_first_question_skips_the_rewrite_call(client, sample_pdf_bytes):
    doc_id = _upload_ready(client, sample_pdf_bytes)
    llm = client.app.state.services.llm
    calls_before = len(llm.complete_calls)

    client.post("/chat", json={"document_id": doc_id, "question": "refund?", "history": []})

    assert len(llm.complete_calls) == calls_before


def test_chat_on_unknown_document_is_404(client):
    response = client.post(
        "/chat", json={"document_id": "00000000-0000-4000-8000-000000000000", "question": "hi", "history": []}
    )

    assert response.status_code == 404


def test_chat_before_indexing_finishes_is_409(client):
    record_id = "11111111-1111-4111-8111-111111111111"
    client.app.state.services.registry.create(
        {
            "id": record_id,
            "filename": "x.pdf",
            "created_at": time.time(),
            "status": "processing",
            "stage": "Queued",
            "progress": 0.0,
            "page_count": None,
            "summary": "",
            "starter_questions": [],
            "error_code": None,
            "error_message": None,
        }
    )

    response = client.post("/chat", json={"document_id": record_id, "question": "hi", "history": []})

    assert response.status_code == 409


def test_llm_outage_is_reported_as_an_error_event(tmp_path, sample_pdf_bytes):
    from tests.fakes import FailingLLM

    settings = Settings(data_dir=tmp_path / "data", trust_proxy=False)
    app = create_app(settings, embedder=FakeEmbedder(), llm=FailingLLM(), tokenizer=WordTokenizer())
    with TestClient(app) as client:
        doc_id = _upload_ready(client, sample_pdf_bytes)

        events = _parse_sse(
            client.post("/chat", json={"document_id": doc_id, "question": "refund?", "history": []}).text
        )

    assert events[-1][0] == "error"
    assert events[-1][1]["code"] == "api_failure"


def test_chat_rate_limit_returns_429(tmp_path, sample_pdf_bytes):
    limited = Settings(data_dir=tmp_path / "data", chat_rate_limit_per_minute=2, trust_proxy=False)
    app = create_app(limited, embedder=FakeEmbedder(), llm=FakeLLM(), tokenizer=WordTokenizer())
    with TestClient(app) as client:
        doc_id = _upload_ready(client, sample_pdf_bytes)
        body = {"document_id": doc_id, "question": "refund?", "history": []}

        assert client.post("/chat", json=body).status_code == 200
        assert client.post("/chat", json=body).status_code == 200
        blocked = client.post("/chat", json=body)

    assert blocked.status_code == 429
    assert blocked.headers["retry-after"] == "60"


def test_citation_map_links_only_retrieved_pages():
    chunks = [
        RetrievedChunk(chunk_id="p1-c0", page=1, text="a", score=0.9),
        RetrievedChunk(chunk_id="p2-c0", page=2, text="b", score=0.8),
    ]

    mapping = build_citation_map("Yes [p. 2]. Also see [p. 9] and [p. 1].", chunks)

    assert mapping == {"1": ["p1-c0"], "2": ["p2-c0"]}  # p. 9 was never retrieved, so it is dropped
