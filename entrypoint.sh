#!/bin/sh
set -eu

DATA_DIR="${DJANGO_DATA_DIR:-/app}"
DB_FILE="$DATA_DIR/db.sqlite3"
NEED_SEED=0

if [ ! -f "$DB_FILE" ]; then
  NEED_SEED=1
fi

mkdir -p "$DATA_DIR"

python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "$NEED_SEED" = "1" ] || [ "${SEED_DEMO_DATA:-0}" = "1" ]; then
  python manage.py seed_data
fi

exec gunicorn dorm_system.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-2}" \
  --timeout 120
