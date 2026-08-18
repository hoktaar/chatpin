#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -f .env ]]; then
  echo "ERROR: .env fehlt. Kopiere .env.production.template nach .env und trage Twitch-Secrets ein." >&2
  exit 1
fi
set -a
source ./.env
set +a
for v in POSTGRES_PASSWORD TWITCH_CLIENT_ID TWITCH_CLIENT_SECRET EVENTSUB_SECRET TOKEN_ENCRYPTION_KEY SESSION_SECRET; do
  val="${!v:-}"
  if [[ -z "$val" || "$val" == REPLACE_WITH_* || "$val" == your_* || "$val" == change-me* ]]; then
    echo "ERROR: $v ist nicht produktiv gesetzt." >&2
    exit 1
  fi
done
if [[ "${DEV_MOCK_TWITCH:-true}" != "false" ]]; then
  echo "ERROR: DEV_MOCK_TWITCH muss für Twitch Live-Betrieb false sein." >&2
  exit 1
fi

docker network inspect chatpin-net >/dev/null 2>&1 || docker network create chatpin-net >/dev/null
mkdir -p ./postgres

docker rm -f chatpin-app chatpin-db >/dev/null 2>&1 || true

docker run -d \
  --name chatpin-db \
  --restart unless-stopped \
  --network chatpin-net \
  -e TZ="${TZ:-Europe/Berlin}" \
  -e POSTGRES_DB=chatpin \
  -e POSTGRES_USER=chatpin \
  -e POSTGRES_PASSWORD="$POSTGRES_PASSWORD" \
  -v "$(pwd)/postgres:/var/lib/postgresql/data" \
  postgres:16-alpine >/dev/null

printf 'Warte auf Postgres'
for i in {1..60}; do
  if docker exec chatpin-db pg_isready -U chatpin -d chatpin >/dev/null 2>&1; then echo; break; fi
  printf '.'; sleep 1
  if [[ "$i" == 60 ]]; then echo; docker logs --tail 80 chatpin-db; exit 1; fi
done

docker build -t chatpin:local .

docker run -d \
  --name chatpin-app \
  --restart unless-stopped \
  --network chatpin-net \
  -p 5180:5180 \
  --env-file .env \
  -e TZ="${TZ:-Europe/Berlin}" \
  -e DATABASE_URL="postgresql+psycopg://chatpin:${POSTGRES_PASSWORD}@chatpin-db:5432/chatpin" \
  chatpin:local >/dev/null

printf 'Warte auf ChatPin'
for i in {1..60}; do
  if curl -fsS http://172.17.0.1:5180/health >/dev/null 2>&1 || curl -fsS http://127.0.0.1:5180/health >/dev/null 2>&1; then echo; break; fi
  printf '.'; sleep 1
  if [[ "$i" == 60 ]]; then echo; docker logs --tail 120 chatpin-app; exit 1; fi
done

echo "OK: ChatPin läuft lokal auf http://127.0.0.1:5180 und öffentlich über ${PUBLIC_BASE_URL}, sobald NPM darauf zeigt."
curl -fsS http://172.17.0.1:5180/health || curl -fsS http://127.0.0.1:5180/health; echo
