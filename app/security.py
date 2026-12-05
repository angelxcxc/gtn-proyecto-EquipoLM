"""Hash de contraseñas (bcrypt) y tokens JWT de sesión."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app import config

ALGORITMO = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=config.BCRYPT_ROUNDS)
    ).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


# Hash de relleno para igualar el tiempo de respuesta y no filtrar qué correos existen.
HASH_RELLENO = hash_password("relleno-para-igualar-tiempos")


def crear_token(usuario_id: int, rol: str) -> str:
    ahora = datetime.now(timezone.utc)
    carga = {
        "sub": str(usuario_id),
        "rol": rol,
        "iat": ahora,
        "exp": ahora + timedelta(minutes=config.JWT_MINUTOS),
    }
    return jwt.encode(carga, config.JWT_SECRET, algorithm=ALGORITMO)


def leer_token(token: str) -> dict:
    """Lanza jwt.InvalidTokenError si el token es falso, está alterado o venció."""
    return jwt.decode(token, config.JWT_SECRET, algorithms=[ALGORITMO])
