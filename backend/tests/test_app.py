"""Skeleton tests: the app starts, answers health checks and reads its settings."""

from app.config import Settings


def test_health_endpoint_reports_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_cors_origins_are_parsed_from_a_comma_list():
    settings = Settings(cors_origins="http://a.test, http://b.test ,")

    assert settings.cors_origin_list == ["http://a.test", "http://b.test"]


def test_upload_limit_is_expressed_in_bytes():
    assert Settings(max_upload_mb=50).max_upload_bytes == 50 * 1024 * 1024
