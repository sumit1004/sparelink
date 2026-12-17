#!/bin/sh
set -eu
case "${1:-api}" in
  migrate) exec python -m alembic upgrade head ;;
  api) exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --no-access-log ;;
  worker) exec celery -A app.workers:celery worker --loglevel=INFO --concurrency="${CELERY_CONCURRENCY:-2}" ;;
  beat) exec celery -A app.workers:celery beat --loglevel=INFO -s /tmp/sparelink-beat ;;
  *) echo 'Use api, worker, beat or migrate' >&2; exit 2 ;;
esac
