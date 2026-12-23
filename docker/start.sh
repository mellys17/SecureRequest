#!/bin/sh
set -eu

python -m flask --app app:create_app init-db

exec gunicorn --no-control-socket --bind "0.0.0.0:${PORT:-8000}" --workers 2 --threads 2 --timeout 30 'app:create_app()'
