"""Интеграционные тесты HTTP-логирования в stdout в формате JSON."""

import io
import json

from fastapi.testclient import TestClient

from alex_status_service.main import access_logger, app


def test_http_requests_emit_structured_json_logs() -> None:
    """Каждый HTTP-запрос формирует валидную JSON-запись с методом, путём и статусом."""
    buf = io.StringIO()
    handler = access_logger.handlers[0]
    orig_stream = handler.stream
    handler.setStream(buf)
    try:
        client = TestClient(app)
        resp = client.get("/")
        assert resp.status_code == 200
    finally:
        handler.setStream(orig_stream)

    lines = [line.strip() for line in buf.getvalue().splitlines() if line.strip()]
    assert any(
        json.loads(line).get("method") == "GET"
        and json.loads(line).get("path") == "/"
        and json.loads(line).get("status") == 200
        for line in lines
        if line.startswith("{")
    )
