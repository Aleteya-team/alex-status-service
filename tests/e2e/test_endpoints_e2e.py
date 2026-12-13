"""Сквозные (E2E) проверки контракта сервиса для Blackbox и Grafana/Loki."""

from fastapi.testclient import TestClient

from alex_status_service.main import app


def test_e2e_health_and_root_contract() -> None:
    """Проверяет полный цикл доступности корневого и healthcheck-маршрутов."""
    client = TestClient(app)
    health_resp = client.get("/health")
    root_resp = client.get("/")

    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "ok"
    assert root_resp.status_code == 200
    body = root_resp.json()
    assert body["service"] == "alex-status-service"
    assert isinstance(body["version"], str) and len(body["version"]) > 0
