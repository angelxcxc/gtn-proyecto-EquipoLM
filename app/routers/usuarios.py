from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import Sesion, requiere_rol, usuario_actual
from app.models import Usuario
from app.schemas import UsuarioIn, UsuarioOut
from app.security import hash_password

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


@router.post("", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
def crear_usuario(
    datos: UsuarioIn,
    db: Session = Depends(get_db),
    _: Sesion = Depends(requiere_rol("admin")),
):
    """Solo el administrador crea cuentas (así nadie se autoasigna el rol de docente)."""
    usuario = Usuario(
        email=datos.email.lower(),
        nombre=datos.nombre,
        rol=datos.rol,
        password_hash=hash_password(datos.password),
    )
    db.add(usuario)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un usuario con ese correo")
    return usuario


@router.get("/me", response_model=UsuarioOut)
def mi_perfil(sesion: Sesion = Depends(usuario_actual), db: Session = Depends(get_db)):
    usuario = db.get(Usuario, sesion.id)
    if usuario is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "La cuenta ya no existe")
    return usuario
