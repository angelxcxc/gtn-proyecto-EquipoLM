from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.db import get_db
from app.models import Usuario
from app.schemas import LoginIn, TokenOut
from app.security import HASH_RELLENO, crear_token, verify_password

router = APIRouter(prefix="/auth", tags=["autenticación"])


@router.post("/login", response_model=TokenOut)
def login(datos: LoginIn, db: Session = Depends(get_db)):
    usuario = db.scalar(select(Usuario).where(Usuario.email == datos.email.lower()))
    # Siempre se verifica un hash (el real o el de relleno) para que el tiempo de respuesta
    # no delate si el correo existe.
    ok = verify_password(datos.password, usuario.password_hash if usuario else HASH_RELLENO)
    if not usuario or not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Correo o contraseña incorrectos")
    return TokenOut(
        access_token=crear_token(usuario.id, usuario.rol),
        expires_in=config.JWT_MINUTOS * 60,
    )
