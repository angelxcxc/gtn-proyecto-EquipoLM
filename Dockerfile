# Imagen de la API de evaluaciones.
# Se construye con:  docker build -t api-evaluaciones .
FROM python:3.12-slim

# No generar .pyc y mostrar los logs al instante (así aparecen en `docker logs` y en CloudWatch).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

# 1) Primero solo las dependencias: Docker guarda esta capa en caché y no reinstala
#    todo cada vez que cambias una línea de tu código.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) Después el código, las migraciones y el script de arranque.
COPY app ./app
COPY db ./db
COPY entrypoint.sh .
RUN chmod +x entrypoint.sh

# 3) Usuario sin privilegios: si alguien vulnera la app, no queda como "root" dentro del contenedor.
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000

# Docker consulta /health cada 30 s; si falla 3 veces seguidas marca el contenedor como "unhealthy".
HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)" || exit 1

ENTRYPOINT ["./entrypoint.sh"]
