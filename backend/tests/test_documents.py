"""Upload, status, file and delete endpoints. Indexing is covered in a later feature."""

import pytest

PDF_BYTES = b"%PDF-1.4\n% minimal test payload\n"


def _upload(client, content: bytes, filename: str = "report.pdf"):
    return client.post("/upload", files={"file": (filename, content, "application/pdf")})


def test_upload_accepts_pdf_and_returns_document_id(client):
    response = _upload(client, PDF_BYTES)

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "processing"
    assert len(body["document_id"]) == 36


def test_status_reports_the_stored_record(client):
    doc_id = _upload(client, PDF_BYTES, filename="../../evil name.pdf").json()["document_id"]

    status = client.get(f"/documents/{doc_id}/status")

    assert status.status_code == 200
    body = status.json()
    assert body["document_id"] == doc_id
    assert body["filename"] == "evil name.pdf"  # path parts removed
    assert body["status"] == "processing"


def test_file_is_served_back_unchanged(client):
    doc_id = _upload(client, PDF_BYTES).json()["document_id"]

    served = client.get(f"/documents/{doc_id}/file")

    assert served.status_code == 200
    assert served.headers["content-type"] == "application/pdf"
    assert served.content == PDF_BYTES


def test_delete_removes_file_and_record(client, settings):
    doc_id = _upload(client, PDF_BYTES).json()["document_id"]

    assert client.delete(f"/documents/{doc_id}").status_code == 204
    assert not (settings.pdf_dir / f"{doc_id}.pdf").exists()
    assert client.get(f"/documents/{doc_id}/status").status_code == 404
    assert client.get(f"/documents/{doc_id}/file").status_code == 404
    assert client.delete(f"/documents/{doc_id}").status_code == 404


def test_non_pdf_content_is_rejected(client):
    assert _upload(client, b"plain text, not a PDF").status_code == 415


def test_empty_upload_is_rejected(client):
    assert _upload(client, b"").status_code == 415


def test_oversized_upload_is_rejected_by_content_length(tmp_path):
    from fastapi.testclient import TestClient

    from app.config import Settings
    from app.main import create_app

    small = Settings(data_dir=tmp_path / "data", max_upload_mb=1, trust_proxy=False)
    with TestClient(create_app(small)) as client:
        oversized = b"%PDF-1.4\n" + b"0" * (3 * 1024 * 1024)
        assert _upload(client, oversized).status_code == 413


@pytest.mark.parametrize("bad_id", ["not-a-uuid", "../../etc/passwd"])
def test_invalid_document_ids_are_not_found(client, bad_id):
    assert client.get(f"/documents/{bad_id}/status").status_code == 404
    assert client.get(f"/documents/{bad_id}/file").status_code == 404
