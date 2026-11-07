"""Dependencias reutilizables: quién es el usuario que hace la petición y qué rol tiene."""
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
    """Lee el token. Sin token o con token inválido -> 401.

    Decisión: se confía en los datos firmados dentro del token (id y rol) en vez de
    consultar la base de datos en cada petición. Es más rápido el día de boletines;
    el costo es que un cambio de rol tarda hasta JWT_MINUTOS en hacer efecto.
    """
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
    """Fábrica de dependencias: permite el paso solo a los roles indicados (si no -> 403)."""

    def comprobar(sesion: Sesion = Depends(usuario_actual)) -> Sesion:
        if sesion.rol not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Tu rol no permite esta operación")
        return sesion

    return comprobar
