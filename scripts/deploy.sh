#!/usr/bin/env bash
set -euo pipefail

: "${DEPLOY_HOST:?DEPLOY_HOST is required}"
: "${DEPLOY_PUBLIC_HOST:?DEPLOY_PUBLIC_HOST is required}"
: "${DEPLOY_USER:?DEPLOY_USER is required}"
: "${DEPLOY_SSH_KEY:?DEPLOY_SSH_KEY is required}"
: "${DEPLOY_KNOWN_HOSTS:?DEPLOY_KNOWN_HOSTS is required}"
: "${APP_IMAGE_TAG:?APP_IMAGE_TAG is required}"
: "${APP_PUBLIC_PORT:?APP_PUBLIC_PORT is required}"
: "${GHCR_READ_USER:?GHCR_READ_USER is required}"
: "${GHCR_READ_TOKEN:?GHCR_READ_TOKEN is required}"

if [ "$APP_PUBLIC_PORT" != "8080" ] && [ "$APP_PUBLIC_PORT" != "18080" ]; then
  echo "Ошибка: недопустимый порт '$APP_PUBLIC_PORT'. Разрешены только 8080 или 18080." >&2
  exit 1
fi

OTHER_PORT="18080"
if [ "$APP_PUBLIC_PORT" = "18080" ]; then
  OTHER_PORT="8080"
fi

IMAGE_REF="ghcr.io/aleteya-team/alex-status-service:${APP_IMAGE_TAG}"

KEY_FILE="$(mktemp)"
KH_FILE="$(mktemp)"
trap 'rm -f "$KEY_FILE" "$KH_FILE"' EXIT
printf '%s\n' "$DEPLOY_SSH_KEY" > "$KEY_FILE"
chmod 600 "$KEY_FILE"
printf '%s\n' "$DEPLOY_KNOWN_HOSTS" > "$KH_FILE"
chmod 600 "$KH_FILE"

SSH_OPTS=(-i "$KEY_FILE" -o "UserKnownHostsFile=$KH_FILE" -o StrictHostKeyChecking=yes -o BatchMode=yes)

# Копируем единый compose.yaml на целевой хост без передачи секретов в окружение контейнера
ssh "${SSH_OPTS[@]}" "${DEPLOY_USER}@${DEPLOY_HOST}" "mkdir -p /opt/alex-status-service"
scp "${SSH_OPTS[@]}" compose.yaml "${DEPLOY_USER}@${DEPLOY_HOST}:/opt/alex-status-service/compose.yaml"

# Авторизация в GHCR с read-only токеном только для скачивания образа (вне .env приложения)
printf '%s' "$GHCR_READ_TOKEN" | ssh "${SSH_OPTS[@]}" "${DEPLOY_USER}@${DEPLOY_HOST}" \
  "docker login ghcr.io -u '$GHCR_READ_USER' --password-stdin >/dev/null"

cleanup_remote_login() {
  ssh "${SSH_OPTS[@]}" "${DEPLOY_USER}@${DEPLOY_HOST}" "docker logout ghcr.io >/dev/null 2>&1 || true"
}
trap 'cleanup_remote_login; rm -f "$KEY_FILE" "$KH_FILE"' EXIT

ssh "${SSH_OPTS[@]}" "${DEPLOY_USER}@${DEPLOY_HOST}" bash -s <<EOF
set -euo pipefail
cd /opt/alex-status-service

# Проверяем доступность тега образа в GHCR до замены запущенного контейнера
docker pull -q "$IMAGE_REF"

umask 0177
cat > .env <<ENVFILE
APP_IMAGE_TAG=${APP_IMAGE_TAG}
APP_PUBLIC_PORT=${APP_PUBLIC_PORT}
ENVFILE
chmod 600 .env

docker compose -p alex-status-service up -d --no-deps --force-recreate app
EOF

# Проверяем, что новый порт отвечает /health 200, а старый порт закрыт
READY=0
for i in $(seq 1 20); do
  if curl -fsS --max-time 3 "http://${DEPLOY_PUBLIC_HOST}:${APP_PUBLIC_PORT}/health" >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 2
done

if [ "$READY" -ne 1 ]; then
  echo "Ошибка: сервис не прошёл проверку /health на http://${DEPLOY_PUBLIC_HOST}:${APP_PUBLIC_PORT}/health" >&2
  exit 1
fi

if curl -fsS --max-time 2 "http://${DEPLOY_PUBLIC_HOST}:${OTHER_PORT}/health" >/dev/null 2>&1; then
  echo "Ошибка: старый порт ${OTHER_PORT} всё ещё отвечает после переключения на ${APP_PUBLIC_PORT}" >&2
  exit 1
fi

echo "Деплой успешен: образ ${APP_IMAGE_TAG} работает на порту ${APP_PUBLIC_PORT}, порт ${OTHER_PORT} отключён."
