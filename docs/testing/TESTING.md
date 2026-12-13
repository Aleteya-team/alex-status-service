# Сценарии тестирования

## Позитивные сценарии
1. `GET /` возвращает `200` и `{"service": "alex-status-service", "version": "<version>"}`.
2. `GET /health` возвращает `200` и `{"status": "ok"}`.
3. JSON-логи в stdout содержат `timestamp`, `level`, `service`, `method`, `path`, `status`, `duration_ms`.
4. При `workflow_dispatch` с `APP_PUBLIC_PORT=18080` сервис начинает отвечать на `18080`, а старый порт `8080` закрывается.

## Негативные сценарии
1. Ошибка `ruff check` на этапе `lint` блокирует сборку, скан, публикацию и деплой.
2. Попытка передать недопустимый `APP_PUBLIC_PORT` (например, `9090`) отклоняется валидатором в `deploy_exam` и `scripts/deploy.sh`.
3. Попытка `deploy_exam` с отсутствующим в GHCR тегом `${{ github.sha }}` завершается ошибкой на `docker pull` до остановки работающего контейнера.
