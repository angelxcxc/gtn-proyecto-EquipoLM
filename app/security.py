"""Contraseñas y tokens.

- Las contraseñas NUNCA se guardan: se guarda su "hash" (una huella irreversible, bcrypt).
- Tras el login se entrega un token JWT firmado. El cliente lo envía en cada petición
  (cabecera `Authorization: Bearer <token>`) y así la API sabe quién es sin volver a pedir la clave.
"""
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


# Hash de relleno: si el correo no existe igual se calcula un bcrypt, para que
# la respuesta tarde lo mismo y nadie pueda adivinar qué correos están registrados.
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
