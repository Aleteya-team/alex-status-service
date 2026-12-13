# Инструкция по развёртыванию и эксплуатации

## Переменные окружения (`.env` на `vps-us-2`)
- `APP_IMAGE_TAG` - SHA коммита образа в GHCR (`ghcr.io/aleteya-team/alex-status-service:<sha>`).
- `APP_PUBLIC_PORT` - активный публичный TCP-порт (`8080` или `18080`).

## Переменные и секреты GitHub Actions
- `DEPLOY_HOST`: Tailscale IP `vps-us-2` (`100.99.120.4`).
- `DEPLOY_PUBLIC_HOST`: публичный IPv4 `vps-us-2` (`198.84.98.5`).
- `DEPLOY_USER`: `deploy`.
- `DEPLOY_SSH_KEY` / `DEPLOY_KNOWN_HOSTS`: приватный SSH-ключ и отпечаток хоста.
- `GHCR_READ_USER` / `GHCR_READ_TOKEN`: учётные данные read-only для `docker pull` на сервере (не записываются в `.env` контейнера).

## Откат (Rollback)
Запустить `workflow_dispatch` на нужном коммите или выполнить на `vps-us-2` с предыдущим `APP_IMAGE_TAG`:
```bash
cd /opt/alex-status-service
docker compose -p alex-status-service up -d --no-deps --force-recreate app
```
