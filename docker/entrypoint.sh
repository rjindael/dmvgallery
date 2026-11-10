#!/bin/sh
set -e

wait_for_db() {
    python - <<'PY'
import sys, time
import psycopg
from srv.config import load_env
from srv.db.connection import dsn
load_env()
for i in range(60):
    try:
        psycopg.connect(dsn(), connect_timeout=2).close()
        sys.exit(0)
    except psycopg.OperationalError:
        time.sleep(1)
print("database never came up", file=sys.stderr)
sys.exit(1)
PY
}

case "$1" in
    web)
        wait_for_db
        if [ "${MIGRATE_ON_START:-true}" = "true" ]; then
            python circus.py migrate
        fi
        exec gunicorn server:app \
            --bind "0.0.0.0:${PORT:-8000}" \
            --worker-class gthread \
            --workers "${WEB_WORKERS:-2}" \
            --threads "${WEB_THREADS:-8}" \
            --max-requests 2000 --max-requests-jitter 200 \
            --access-logfile - \
            --forwarded-allow-ips "${FORWARDED_ALLOW_IPS:-127.0.0.1}"
        ;;
    worker)
        wait_for_db
        # the web container migrates; the worker just waits so it never runs against an old schema
        if [ "${MIGRATE_ON_START:-false}" = "true" ]; then
            python circus.py migrate
        else
            python circus.py migrate:wait
        fi
        exec python circus.py queue:work --queue "${QUEUES:-default}" --schedule
        ;;
    *)
        exec "$@"
        ;;
esac
