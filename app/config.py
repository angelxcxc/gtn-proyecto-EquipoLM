
import os

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/notas"
)


JWT_SECRET = os.environ.get("JWT_SECRET", "")
JWT_MINUTOS = int(os.environ.get("JWT_MINUTOS", "60"))


BCRYPT_ROUNDS = int(os.environ.get("BCRYPT_ROUNDS", "12"))


ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

VERSION = os.environ.get("APP_VERSION", "1.0.0")


def validar() -> None:
    if len(JWT_SECRET) < 32:
        raise RuntimeError(
            "Falta la variable JWT_SECRET (mínimo 32 caracteres). "
            "Defínela antes de arrancar la API."
        )
