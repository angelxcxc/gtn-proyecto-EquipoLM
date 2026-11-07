"""Ejecutor de migraciones: aplica, en orden, los archivos db/migrations/V###__*.sql.

Cómo funciona (de cero):
  1. Se crea una tabla `schema_migrations` que anota qué versiones ya se aplicaron.
  2. Se leen los archivos V001, V002... y se aplican SOLO los que faltan.
  3. Cada archivo se aplica en una transacción: o queda completo o no queda nada.
  4. Un "candado" de PostgreSQL evita que dos instancias de la app migren a la vez
     (en AWS puede haber varias instancias arrancando al mismo tiempo).

Se ejecuta con:  python -m app.migrate
"""
import os
import pathlib
import sys
import time

import psycopg

from app import config

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CARPETA = pathlib.Path(os.environ.get("MIGRATIONS_DIR", RAIZ / "db" / "migrations"))
ID_CANDADO = 727274  # número cualquiera, pero igual en todas las instancias


def _url_psycopg(url: str) -> str:
    # SQLAlchemy usa "postgresql+psycopg://", psycopg espera "postgresql://".
    return url.replace("postgresql+psycopg://", "postgresql://", 1)


def conectar(url: str, intentos: int = 30, espera: float = 2.0) -> psycopg.Connection:
    """La base de datos puede tardar en estar lista; se reintenta antes de rendirse."""
    ultimo_error = None
    for n in range(1, intentos + 1):
        try:
            return psycopg.connect(_url_psycopg(url), connect_timeout=5)
        except psycopg.OperationalError as e:
            ultimo_error = e
            print(f"[migrate] BD no disponible (intento {n}/{intentos}); reintento en {espera}s")
            time.sleep(espera)
    raise RuntimeError(f"No se pudo conectar a la base de datos: {ultimo_error}")


def migrar(url: str | None = None, carpeta: pathlib.Path | None = None) -> list[str]:
    url = url or config.DATABASE_URL
    carpeta = carpeta or CARPETA
    archivos = sorted(carpeta.glob("V*__*.sql"))
    aplicadas: list[str] = []

    with conectar(url) as conn:
        conn.execute("SELECT pg_advisory_lock(%s)", (ID_CANDADO,))
        try:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS schema_migrations (
                       version     VARCHAR(200) PRIMARY KEY,
                       aplicada_en TIMESTAMPTZ  NOT NULL DEFAULT now())"""
            )
            conn.commit()
            ya = {r[0] for r in conn.execute("SELECT version FROM schema_migrations")}

            for archivo in archivos:
                if archivo.name in ya:
                    continue
                print(f"[migrate] aplicando {archivo.name}")
                with conn.transaction():
                    conn.execute(archivo.read_text(encoding="utf-8"))
                    conn.execute(
                        "INSERT INTO schema_migrations (version) VALUES (%s)", (archivo.name,)
                    )
                aplicadas.append(archivo.name)
        finally:
            conn.execute("SELECT pg_advisory_unlock(%s)", (ID_CANDADO,))
            conn.commit()

    if not aplicadas:
        print("[migrate] esquema al día, nada que aplicar")
    return aplicadas


if __name__ == "__main__":
    try:
        migrar()
    except Exception as e:  # noqa: BLE001
        print(f"[migrate] ERROR: {e}", file=sys.stderr)
        sys.exit(1)
