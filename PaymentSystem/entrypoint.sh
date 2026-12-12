#!/bin/sh
set -eu
if [ "${1:-}" = "gunicorn" ]; then
    fresh=0
    if [ ! -e /app/db.sqlite3 ]; then fresh=1; fi
    python manage.py migrate --noinput
    if [ "$fresh" = 1 ]; then python manage.py loaddata catalog; fi
fi
exec "$@"
