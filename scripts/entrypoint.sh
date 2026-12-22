#!/bin/sh
set -eu
python manage.py migrate --noinput
python manage.py collectstatic --noinput --verbosity 0
case "${DEMO_MODE:-False}" in
    1|true|True|TRUE) python manage.py seed_demo ;;
esac
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --no-control-socket --workers "${WEB_CONCURRENCY:-2}" --timeout 45 --error-logfile -
