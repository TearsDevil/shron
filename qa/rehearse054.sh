#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${CHROME:?Set CHROME to a local Chromium executable}"
test -x "$CHROME"
test -f frontend/dist/index.html
# New PostgreSQL container per session. No volumes or real game credentials.
pg=$(docker run --rm -d -e POSTGRES_PASSWORD=rehearse -e POSTGRES_DB=shron_rehearsal -p 127.0.0.1::5432 postgres:16)
cleanup() {
  if [[ -n "${server:-}" ]]; then kill "$server" 2>/dev/null || true; fi
  docker stop "$pg" >/dev/null
}
trap cleanup EXIT
port=$(docker port "$pg" 5432/tcp | cut -d: -f2)
export DATABASE_URL="postgresql+asyncpg://postgres:rehearse@127.0.0.1:$port/shron_rehearsal"
export BOT_TOKEN=123456:LOCAL_TEST_BOT APP_ENV=test GAME_DATA_DIR="$PWD/game_data"
export DATABASE_SESSION_POOLER_HOST="" WEBAPP_URL="" SECRET_KEY=offline-rehearsal-only-no-live-credentials ADMIN_RELOAD_TOKEN=rehearsal-only
export REDIS_URL=redis://127.0.0.1:1/0
for i in {1..40}; do docker exec "$pg" pg_isready -h 127.0.0.1 -U postgres >/dev/null && break; sleep 1; done
(cd backend && alembic upgrade head)
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 58000 &
server=$!
for i in {1..30}; do
  sleep 1
  kill -0 "$server"
  if curl -fsS http://127.0.0.1:58000/ready >/dev/null; then
    kill -0 "$server"
    node qa/craft.mjs 390 --rehearse
    exit
  fi
done
exit 1
