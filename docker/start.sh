#!/bin/sh
set -eu

python -m flask --app app:create_app init-db

# Aprovisionamiento temporal de cuentas.
python -m app.bootstrap_users

# Evitar que Gunicorn herede las credenciales temporales.
unset BOOTSTRAP_ADMIN_PASSWORD
unset BOOTSTRAP_EMPLOYEE1_PASSWORD
unset BOOTSTRAP_EMPLOYEE2_PASSWORD
unset BOOTSTRAP_EMPLOYEE3_PASSWORD
unset BOOTSTRAP_EMPLOYEE4_PASSWORD

exec gunicorn --no-control-socket --bind "0.0.0.0:${PORT:-8000}" --workers 2 --threads 2 --timeout 30 'app:create_app()'
