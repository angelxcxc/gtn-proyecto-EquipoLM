
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.security import leer_token

esquema = HTTPBearer(auto_error=False)


@dataclass
class Sesion:
    id: int
    rol: str


def usuario_actual(cred: HTTPAuthorizationCredentials | None = Depends(esquema)) -> Sesion:
    """Lee el token (401 si falta o es inválido); el rol viene del propio token (ver decisión 11)."""
    if cred is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta el token de acceso",
                            headers={"WWW-Authenticate": "Bearer"})
    try:
        datos = leer_token(cred.credentials)
        return Sesion(id=int(datos["sub"]), rol=datos["rol"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido o vencido",
                            headers={"WWW-Authenticate": "Bearer"})


def requiere_rol(*roles: str):
    """Permite el paso solo a los roles indicados (si no, 403)."""

    def comprobar(sesion: Sesion = Depends(usuario_actual)) -> Sesion:
        if sesion.rol not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Tu rol no permite esta operación")
        return sesion

    return comprobar
