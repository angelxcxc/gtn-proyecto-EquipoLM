"""Configuración de la app. Todo viene de variables de entorno.

Así el MISMO contenedor funciona en tu PC (docker compose) y en AWS: lo único que
cambia son los valores de las variables, no el código.
"""
import os

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/notas"
)

# Secreto con el que se firman los tokens. En AWS vendrá de Secrets Manager / SSM.
# No tiene valor por defecto a propósito: arrancar sin secreto sería un hueco de seguridad.
JWT_SECRET = os.environ.get("JWT_SECRET", "")
JWT_MINUTOS = int(os.environ.get("JWT_MINUTOS", "60"))

# Costo de calcular el hash de contraseñas. 12 es un valor sano; las pruebas usan 4 para ir rápido.
BCRYPT_ROUNDS = int(os.environ.get("BCRYPT_ROUNDS", "12"))

# Si se definen, al arrancar se crea este administrador (solo si no existe todavía).
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

VERSION = os.environ.get("APP_VERSION", "1.0.0")


def validar() -> None:
    if len(JWT_SECRET) < 32:
        raise RuntimeError(
            "Falta la variable JWT_SECRET (mínimo 32 caracteres). "
            "Defínela antes de arrancar la API."
        )
