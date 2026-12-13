"""Веб-приложение FastAPI alex-status-service со структурированным JSON-логированием."""

from __future__ import annotations

import json
import logging
import os  # Намеренный F401 для демонстрации остановки CI на этапе lint (Ruff)
import sys
import time
from datetime import UTC, datetime

from fastapi import FastAPI, Request, Response

SERVICE_NAME = "alex-status-service"
SERVICE_VERSION = "1.0.0"


class _JsonLogFormatter(logging.Formatter):
    """Форматтер структурированных JSON-логов в stdout."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "service": SERVICE_NAME,
            "message": record.getMessage(),
        }
        for key in ("method", "path", "status", "duration_ms"):
            val = getattr(record, key, None)
            if val is not None:
                payload[key] = val
        return json.dumps(payload, ensure_ascii=False)


def _configure_logger() -> logging.Logger:
    log = logging.getLogger("alex_status_service.access")
    log.setLevel(logging.INFO)
    log.propagate = False
    if not log.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(_JsonLogFormatter())
        log.addHandler(handler)
    return log


access_logger = _configure_logger()


def create_app() -> FastAPI:
    """Создаёт экземпляр FastAPI-приложения alex-status-service."""
    app = FastAPI(title="ALEX Status Service", version=SERVICE_VERSION)

    @app.middleware("http")
    async def json_access_log_middleware(request: Request, call_next) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        access_logger.info(
            "%s %s -> %s",
            request.method,
            request.url.path,
            response.status_code,
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": elapsed_ms,
            },
        )
        return response

    @app.get("/")
    async def root() -> dict[str, str]:
        """Возвращает имя и версию сервиса."""
        return {"service": SERVICE_NAME, "version": SERVICE_VERSION}

    @app.get("/health")
    async def health() -> dict[str, str]:
        """Возвращает статус работоспособности сервиса."""
        return {"status": "ok"}

    return app


app = create_app()
