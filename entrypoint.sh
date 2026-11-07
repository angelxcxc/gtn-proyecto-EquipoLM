#!/bin/sh
# Script de arranque del contenedor:
#   1) aplica las migraciones pendientes de la base de datos (espera a que la BD esté lista)
#   2) arranca la API
set -e

python -m app.migrate

# "exec" hace que uvicorn reciba directamente las señales de parada (docker stop, AWS al reemplazar instancias).
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers
