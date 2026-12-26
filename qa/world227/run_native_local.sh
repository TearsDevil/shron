set -eu
cd "$(dirname "$0")/../.."
PG=$(realpath ../tooling/pg17/usr/lib/postgresql/17/bin)
PY="$PWD/../tooling/venv/bin/python"
DATA=$(mktemp -d)
trap '"$PG/pg_ctl" -D "$DATA" -m immediate -w stop >/dev/null 2>&1 || true; rm -rf "$DATA"' EXIT
export LD_LIBRARY_PATH="$PG/../lib"
"$PG/initdb" -D "$DATA" -U postgres --auth=trust --encoding=UTF8 --locale=C >/dev/null
"$PG/pg_ctl" -D "$DATA" -l "$DATA/server.log" -o '-h 127.0.0.1 -p 55454 -c unix_socket_directories=""' -w start >/dev/null
"$PG/createdb" -h 127.0.0.1 -p 55454 -U postgres shron_mire063_ridge067
export APP_ENV=development BOT_TOKEN=123456:LOCAL_TEST_BOT SECRET_KEY=world227-only-synthetic-secret GAME_DATA_DIR="$PWD/game_data" PYTHONPATH="$PWD/backend" WEBAPP_URL="" REDIS_URL=unix:///tmp/world227-no-redis.sock
export DATABASE_URL=postgresql+asyncpg://postgres@127.0.0.1:55454/shron_mire063_ridge067
export SHRON_TEST_DATABASE_URL="$DATABASE_URL" MIRE063_MODE=on ENABLE_RIDGE067=true
(cd backend && "$PY" -m alembic upgrade head)
for n in shron155_remains.sql shron156_coop.sql shron157_battles.sql shron158_chronicle.sql shron196_decision_memory.sql; do "$PG/psql" -h 127.0.0.1 -p 55454 -U postgres -d shron_mire063_ridge067 -v ON_ERROR_STOP=1 -f "ops/$n" >/dev/null; done
(cd backend && "$PY" -m pytest -q tests/test_world_stories227.py)
