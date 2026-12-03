"""Summary and starter questions: parsing the model reply, excerpting pages, and surfacing them on the status."""

import asyncio

from app.services.pdf_parser import PageText
from app.services.summary import build_excerpt, make_summary, parse_summary
from tests.fakes import FailingLLM, FakeLLM


def test_parse_summary_reads_well_formed_json():
    raw = '{"summary": "Refunds within 30 days.", "starter_questions": ["Refund window?", "Shipping time?"]}'

    summary, starters = parse_summary(raw)

    assert summary == "Refunds within 30 days."
    assert starters == ["Refund window?", "Shipping time?"]


def test_parse_summary_tolerates_prose_around_the_json():
    raw = 'Sure! Here you go: {"summary": "Short.", "starter_questions": ["Q?"]} Hope that helps.'

    assert parse_summary(raw) == ("Short.", ["Q?"])


def test_parse_summary_returns_empty_values_for_garbage():
    assert parse_summary("not json at all") == ("", [])
    assert parse_summary("{broken json") == ("", [])
    assert parse_summary('["a list, not an object"]') == ("", [])


def test_parse_summary_caps_starters_at_four_and_drops_blanks():
    raw = '{"summary": "x", "starter_questions": ["a", "", "b", "c", "d", "e", 5]}'

    _, starters = parse_summary(raw)

    assert starters == ["a", "b", "c", "d"]


def test_build_excerpt_respects_the_budget_and_tags_pages():
    pages = [PageText(page=1, text="x" * 100), PageText(page=2, text="y" * 100)]

    excerpt = build_excerpt(pages, budget=150)

    assert excerpt.startswith("[p. 1]")
    assert len(excerpt) <= 150


def test_make_summary_uses_the_llm():
    pages = [PageText(page=1, text="Refund policy text.")]

    summary, starters = asyncio.run(make_summary(FakeLLM(), pages))

    assert summary == "A test summary."
    assert starters == ["What is this about?"]


def test_make_summary_failure_is_not_fatal():
    pages = [PageText(page=1, text="Refund policy text.")]

    assert asyncio.run(make_summary(FailingLLM(), pages)) == ("", [])


def test_status_exposes_summary_and_starters_once_ready(client, sample_pdf_bytes):
    import time

    doc_id = client.post("/upload", files={"file": ("a.pdf", sample_pdf_bytes, "application/pdf")}).json()["document_id"]
    deadline = time.time() + 15
    body = {}
    while time.time() < deadline:
        body = client.get(f"/documents/{doc_id}/status").json()
        if body["status"] != "processing":
            break
        time.sleep(0.05)

    assert body["status"] == "ready"
    assert body["summary"] == "A test summary."
    assert body["starter_questions"] == ["What is this about?"]
