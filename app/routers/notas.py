from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import Sesion, requiere_rol
from app.models import Actividad, Curso, Inscripcion, Nota
from app.schemas import NotaIn, NotaOut, NotaUpdate
from app.servicios import calcular_definitiva

router = APIRouter(tags=["notas"])

NO_EXISTE = "La nota no existe o no tienes acceso a ella"


def _consulta_base():
    return (
        select(Nota, Actividad, Curso)
        .join(Actividad, Actividad.id == Nota.actividad_id)
        .join(Curso, Curso.id == Actividad.curso_id)
    )


def _solo_visibles(q, sesion: Sesion):
    """HU-03: cada nota solo es visible para su dueño (el estudiante) y para el docente
    del curso que la registró. El administrador NO ve notas: administra cuentas, no datos."""
    if sesion.rol == "estudiante":
        return q.where(Nota.estudiante_id == sesion.id)
    return q.where(Curso.docente_id == sesion.id)


def _salida(nota: Nota, act: Actividad, curso: Curso) -> NotaOut:
    return NotaOut(
        id=nota.id,
        actividad_id=act.id,
        actividad=act.nombre,
        curso_id=curso.id,
        estudiante_id=nota.estudiante_id,
        valor=float(nota.valor),
        peso=float(act.peso),
        actualizado_en=nota.actualizado_en,
    )


def _una_visible(db: Session, nota_id: int, sesion: Sesion):
    fila = db.execute(_solo_visibles(_consulta_base(), sesion).where(Nota.id == nota_id)).first()
    if fila is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NO_EXISTE)
    return fila


@router.post("/notas", response_model=NotaOut, status_code=status.HTTP_201_CREATED)
def registrar_nota(
    datos: NotaIn,
    db: Session = Depends(get_db),
    sesion: Sesion = Depends(requiere_rol("docente")),
):
    """HU-01: el docente registra la nota de una actividad (el peso ya viene de la actividad)."""
    act = db.get(Actividad, datos.actividad_id)
    curso = db.get(Curso, act.curso_id) if act else None
    if act is None or curso is None or curso.docente_id != sesion.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "La actividad no existe o no es de tu curso")
    if db.get(Inscripcion, (curso.id, datos.estudiante_id)) is None:
        raise HTTPException(
            422, "El estudiante no está inscrito en ese curso"
        )
    nota = Nota(
        actividad_id=act.id, estudiante_id=datos.estudiante_id, valor=datos.valor
    )
    db.add(nota)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Ese estudiante ya tiene nota en esa actividad (usa PUT)"
        )
    db.refresh(nota)
    return _salida(nota, act, curso)


@router.get("/notas", response_model=list[NotaOut])
def listar_notas(
    curso_id: int | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    sesion: Sesion = Depends(requiere_rol("docente", "estudiante")),
):
    q = _solo_visibles(_consulta_base(), sesion)
    if curso_id is not None:
        q = q.where(Curso.id == curso_id)
    filas = db.execute(q.order_by(Nota.id).limit(limit).offset(offset)).all()
    return [_salida(n, a, c) for n, a, c in filas]


@router.get("/notas/{nota_id}", response_model=NotaOut)
def ver_nota(
    nota_id: int,
    db: Session = Depends(get_db),
    sesion: Sesion = Depends(requiere_rol("docente", "estudiante")),
):
    n, a, c = _una_visible(db, nota_id, sesion)
    return _salida(n, a, c)


@router.put("/notas/{nota_id}", response_model=NotaOut)
def corregir_nota(
    nota_id: int,
    datos: NotaUpdate,
    db: Session = Depends(get_db),
    sesion: Sesion = Depends(requiere_rol("docente")),
):
    n, a, c = _una_visible(db, nota_id, sesion)
    n.valor = datos.valor
    n.actualizado_en = func.now()
    db.commit()
    db.refresh(n)
    return _salida(n, a, c)


@router.delete("/notas/{nota_id}", status_code=status.HTTP_204_NO_CONTENT)
def borrar_nota(
    nota_id: int,
    db: Session = Depends(get_db),
    sesion: Sesion = Depends(requiere_rol("docente")),
):
    n, _, _ = _una_visible(db, nota_id, sesion)
    db.delete(n)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/resumen")
def mi_resumen(
    db: Session = Depends(get_db), sesion: Sesion = Depends(requiere_rol("estudiante"))
):
    """HU-02: definitiva parcial por curso y promedio general del estudiante."""
    cursos = db.scalars(
        select(Curso)
        .join(Inscripcion, Inscripcion.curso_id == Curso.id)
        .where(Inscripcion.estudiante_id == sesion.id)
        .order_by(Curso.id)
    ).all()
    por_curso = []
    parciales = []
    for c in cursos:
        d = calcular_definitiva(db, c.id, sesion.id)
        por_curso.append(
            {
                "curso_id": c.id,
                "codigo": c.codigo,
                "nombre": c.nombre,
                "porcentaje_evaluado": d["porcentaje_evaluado"],
                "definitiva_parcial": d["definitiva_parcial"],
            }
        )
        if d["definitiva_parcial"] is not None:
            parciales.append(d["definitiva_parcial"])
    promedio = round(sum(parciales) / len(parciales), 2) if parciales else None
    return {"cursos": por_curso, "promedio_general": promedio}
