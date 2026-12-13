# ALEX Status Service

Лёгкий HTTP-сервис на FastAPI (`0.0.0.0:8000`) для демонстрации полного CI/CD-контура на GitHub Actions, публикации образов в GHCR, сканирования Trivy, переключения портов `8080` / `18080` и защищённой наблюдаемости ALEX (Prometheus + Blackbox Exporter + Loki + Alloy + Grafana с Google OAuth).

---

## Эндпоинты

- `GET /` -> HTTP `200`, JSON `{"service": "alex-status-service", "version": "<version>"}`
- `GET /health` -> HTTP `200`, JSON `{"status": "ok"}`
- Структурированные JSON-логи каждого HTTP-запроса выводятся в `stdout` (поля `timestamp`, `level`, `service`, `method`, `path`, `status`, `duration_ms`).

---

## Локальный запуск

```bash
cp .env.example .env
pip install -e ".[dev]"
ruff check src tests
pytest -q
uvicorn alex_status_service.main:app --host 0.0.0.0 --port 8000
```

Запуск через единый `compose.yaml` (строго из опубликованного образа `image:`):

```bash
docker network create alex-exam-net || true
APP_IMAGE_TAG=<commit_sha> APP_PUBLIC_PORT=8080 docker compose -p alex-status-service up -d
```

---

## Архитектура CI/CD и Self-Hosted Runner

1. **Self-hosted runner (`vps-nl-1`, отдельно от сервера приложения `vps-us-2`):**
   - Предустановлены Docker, Ruff и Trivy.
   - Присвоен персональный label `devops-ryazhskikh`; все джобы workflow запускаются на `runs-on: [self-hosted, devops-ryazhskikh]`.
   - Раннер привязан строго к репозиторию `Aleteya-team/alex-status-service` и защищённой ветке `main`.
2. **Пайплайн на `push` в `main`:**
   - `lint` (`ruff check src tests`) -> `build` (сборка `:${{ github.sha }}` без публикации + сохранение `.tar` как артефакта) -> `scan` (`trivy image --severity HIGH,CRITICAL --exit-code 1` с публикацией отчёта `if: always()`) -> `publish` (`docker load` и пуш ровно проверенного `.tar` в `ghcr.io/aleteya-team/alex-status-service:${{ github.sha }}`, без `:latest`) -> `deploy` (обновление контейнера на `vps-us-2` на порту `8080` и проверка `/health`).
   - В `scripts/deploy.sh` используется единая группа `concurrency: deploy-alex-status-service`, проверка хоста через `known_hosts`, генерация `.env` с правами `0600` (секреты SSH и `GHCR_READ_TOKEN` не попадают в `.env` контейнера).
3. **Экзаменационный режим (`workflow_dispatch`):**
   - Единственный параметр: `APP_PUBLIC_PORT` (по умолчанию `"18080"`).
   - Запускается исключительно джоб `deploy_exam` (без `lint`, `build`, `scan`, `publish`).
   - Валидирует белый список портов (`8080` или `18080`), проверяет наличие образа `:${{ github.sha }}` в GHCR и пересоздаёт только сервис `app` командой `docker compose -p alex-status-service up -d --no-deps --force-recreate app`, гарантируя остановку старого порта.

---

## Защищённая наблюдаемость (Grafana Google OAuth)

- **Вход в Grafana:** `https://grafana.leg15.com/login` (авторизация через Google OAuth2 с `allow_sign_up = false` и белым списком email владельца).
- **Prometheus и Loki** закрыты от публичного интернета (доступны только по внутренним адресам `127.0.0.1` / Tailscale).
- **Мониторинг здоровья:** `Blackbox Exporter` опрашивает фиксированный Tailscale-адрес `http://100.99.120.4:18000/health`, поэтому переключение публичного порта `8080` <-> `18080` не прерывает проверку `probe_success{service="alex-status-service"} == 1`.
- **Логи в Grafana Explore (LogQL):**
  ```logql
  {service="alex-status-service"} | json
  ```

---

## Пошаговая проверка на 3-минутном экзамене

1. Показать публичный сервис до переключения (порт `8080`):
   ```bash
   curl -i http://198.84.98.5:8080/
   curl -i http://198.84.98.5:8080/health
   ```
2. Запустить `GitHub Actions -> ALEX Status Service CI/CD -> Run workflow` на ветке `main` с `APP_PUBLIC_PORT=18080` (выполняется только `deploy_exam`).
3. Убедиться, что старый порт `8080` перестал отвечать, а новый порт `18080` работает:
   ```bash
   curl -i http://198.84.98.5:8080/health || echo "8080 закрыт - OK"
   curl -i http://198.84.98.5:18080/
   curl -i http://198.84.98.5:18080/health
   ```
4. Показать в `https://grafana.leg15.com`:
   - Дашборд `ALEX Status Service - Health & Logs`: `probe_success{service="alex-status-service"} == 1`.
   - Explore -> Loki -> `{service="alex-status-service"} | json`: свежие JSON-логи запросов `GET /` со статусом `200`.
