# Архитектура: ALEX Status Service

## Назначение и цели
Микросервис `alex-status-service` предоставляет минимальный эталонный HTTP-фасад (`GET /` и `GET /health`) с потоковым JSON-логированием в `stdout` для проверки полного жизненного цикла CI/CD (Ruff, Docker Build, Trivy Scan, GHCR Publish, Deploy) и интеграции с централизованным стеком наблюдаемости ALEX.

## Схема компонентов и развёртывания

```plantuml
@startuml
actor Owner as "Владелец / Экзаменатор"
node "GitHub Actions\nSelf-Hosted Runner (vps-nl-1)" as runner
database "GHCR\nghcr.io/aleteya-team/alex-status-service" as ghcr
node "App Host (vps-us-2: 198.84.98.5)" as us2 {
  component "alex-status-service\n(:8080 или :18080 -> :8000\n+ Tailscale :18000)" as app
  component "alex-us2-alloy" as alloy
}
node "Observability Hub (ryazhskikhds-1)" as obs {
  component "Loki (:3100 TS)" as loki
  component "Prometheus + Blackbox" as prom
  component "Grafana (:3000 TS)" as graf
}
node "Ingress (vps-us-1 Caddy)" as caddy

runner --> ghcr : push :sha
runner --> app : SSH deploy (scripts/deploy.sh)
alloy --> loki : JSON logs via Tailscale
prom --> app : HTTP /health via TS :18000
Owner --> app : HTTP :8080 / :18080
Owner --> caddy : HTTPS grafana.leg15.com (Google OAuth)
caddy --> graf : Reverse proxy via Tailscale
@enduml
```
