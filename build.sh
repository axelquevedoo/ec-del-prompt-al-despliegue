#!/usr/bin/env bash
# Pasos de construcción en Render: dependencias, estáticos, base de datos y usuarios demo.
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py crear_demo
