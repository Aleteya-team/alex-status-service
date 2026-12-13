"""Модульные тесты базовых эндпоинтов и JSON-форматтера логов."""

import json
import logging

from fastapi.testclient import TestClient

from alex_status_service.main import SERVICE_NAME, SERVICE_VERSION, _JsonLogFormatter, app


def test_root_returns_service_and_version() -> None:
    """GET / возвращает HTTP 200 и JSON с именем и версией сервиса."""
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json() == {"service": SERVICE_NAME, "version": SERVICE_VERSION}


def test_health_returns_ok() -> None:
    """GET /health возвращает HTTP 200 и {'status': 'ok'}."""
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_json_formatter_contains_required_fields() -> None:
    """Форматтер логов формирует валидный JSON с обязательными полями."""
    formatter = _JsonLogFormatter()
    record = logging.LogRecord(
        name="alex_status_service.access",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="GET / -> 200",
        args=(),
        exc_info=None,
    )
    record.method = "GET"
    record.path = "/"
    record.status = 200
    record.duration_ms = 1.25

    parsed = json.loads(formatter.format(record))
    assert "timestamp" in parsed
    assert parsed["service"] == SERVICE_NAME
    assert parsed["method"] == "GET"
    assert parsed["path"] == "/"
    assert parsed["status"] == 200
