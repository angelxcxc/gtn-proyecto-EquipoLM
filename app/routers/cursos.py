from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import Sesion, requiere_rol, usuario_actual
from app.models import Actividad, Curso, Inscripcion, Usuario
from app.schemas import (ActividadIn, ActividadOut, CursoIn, CursoOut, InscripcionIn)
from app.servicios import calcular_definitiva

router = APIRouter(prefix="/cursos", tags=["cursos"])

NO_EXISTE = "El recurso no existe o no tienes acceso a él"


def _actividad_out(a: Actividad) -> ActividadOut:
    return ActividadOut(id=a.id, curso_id=a.curso_id, nombre=a.nombre, peso=float(a.peso))


def _curso_visible(db: Session, curso_id: int, sesion: Sesion) -> Curso:
    """Devuelve el curso solo si esta persona puede verlo; si no, 404.

    Se responde 404 (y no 403) a propósito: así nadie puede descubrir qué ids existen.
    """
    curso = db.get(Curso, curso_id)
    if curso is not None:
        if sesion.rol == "admin":
            return curso
        if sesion.rol == "docente" and curso.docente_id == sesion.id:
            return curso
        if sesion.rol == "estudiante" and db.get(Inscripcion, (curso_id, sesion.id)):
            return curso
    raise HTTPException(status.HTTP_404_NOT_FOUND, NO_EXISTE)


@router.post("", response_model=CursoOut, status_code=status.HTTP_201_CREATED)
def crear_curso(
    datos: CursoIn, db: Session = Depends(get_db), _: Sesion = Depends(requiere_rol("admin"))
):
    docente = db.get(Usuario, datos.docente_id)
    if docente is None or docente.rol != "docente":
        raise HTTPException(422, "docente_id no es un docente")
    curso = Curso(codigo=datos.codigo, nombre=datos.nombre, docente_id=datos.docente_id)
    db.add(curso)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un curso con ese código")
    return curso


@router.get("", response_model=list[CursoOut])
def listar_cursos(sesion: Sesion = Depends(usuario_actual), db: Session = Depends(get_db)):
    q = select(Curso).order_by(Curso.id)
    if sesion.rol == "docente":
        q = q.where(Curso.docente_id == sesion.id)
    elif sesion.rol == "estudiante":
        q = q.join(Inscripcion, Inscripcion.curso_id == Curso.id).where(
            Inscripcion.estudiante_id == sesion.id
        )
    return db.scalars(q).all()


@router.post("/{curso_id}/estudiantes", status_code=status.HTTP_201_CREATED)
def inscribir_estudiante(
    curso_id: int,
    datos: InscripcionIn,
    db: Session = Depends(get_db),
    _: Sesion = Depends(requiere_rol("admin")),
):
    if db.get(Curso, curso_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_EXISTE)
    est = db.get(Usuario, datos.estudiante_id)
    if est is None or est.rol != "estudiante":
        raise HTTPException(422, "estudiante_id no es un estudiante")
    db.add(Inscripcion(curso_id=curso_id, estudiante_id=datos.estudiante_id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "El estudiante ya está inscrito")
    return {"curso_id": curso_id, "estudiante_id": datos.estudiante_id}


@router.post(
    "/{curso_id}/actividades", response_model=ActividadOut, status_code=status.HTTP_201_CREATED
)
def crear_actividad(
    curso_id: int,
    datos: ActividadIn,
    db: Session = Depends(get_db),
    sesion: Sesion = Depends(requiere_rol("docente")),
):
    # with_for_update bloquea la fila del curso mientras dura la transacción, para que dos
    # peticiones simultáneas no sumen más de 100 % entre las dos.
    curso = db.scalar(select(Curso).where(Curso.id == curso_id).with_for_update())
    if curso is None or curso.docente_id != sesion.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_EXISTE)
    usado = db.scalar(
        select(func.coalesce(func.sum(Actividad.peso), 0)).where(Actividad.curso_id == curso_id)
    )
    if Decimal(usado) + datos.peso > 100:
        db.rollback()
        raise HTTPException(
            422,
            f"Los pesos del curso sumarían más de 100 % (ya hay {usado} %)",
        )
    act = Actividad(curso_id=curso_id, nombre=datos.nombre, peso=datos.peso)
    db.add(act)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe una actividad con ese nombre")
    return _actividad_out(act)


@router.get("/{curso_id}/actividades", response_model=list[ActividadOut])
def listar_actividades(
    curso_id: int, sesion: Sesion = Depends(usuario_actual), db: Session = Depends(get_db)
):
    _curso_visible(db, curso_id, sesion)
    acts = db.scalars(
        select(Actividad).where(Actividad.curso_id == curso_id).order_by(Actividad.id)
    ).all()
    return [_actividad_out(a) for a in acts]


@router.get("/{curso_id}/mi-definitiva")
def mi_definitiva(
    curso_id: int,
    sesion: Sesion = Depends(requiere_rol("estudiante")),
    db: Session = Depends(get_db),
):
    """HU-02: el estudiante ve sus notas del curso y su promedio ponderado."""
    _curso_visible(db, curso_id, sesion)
    return calcular_definitiva(db, curso_id, sesion.id)
