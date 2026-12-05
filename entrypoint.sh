#!/bin/sh
# Aplica migraciones pendientes y arranca la API.
set -e

python -m app.migrate

# "exec" para que uvicorn reciba directo las señales de parada.
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers
