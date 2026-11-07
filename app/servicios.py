"""Lógica de negocio compartida: el cálculo de la definitiva (HU-01 y HU-02)."""
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.models import Actividad, Nota

DOS = Decimal("0.01")


def _r(x: Decimal) -> float:
    return float(x.quantize(DOS, rounding=ROUND_HALF_UP))


def calcular_definitiva(db: Session, curso_id: int, estudiante_id: int) -> dict:
    """Promedio ponderado de un estudiante en un curso.

    Ejemplo: Parcial (30 %) = 4.0 y Taller (20 %) = 3.0, y aún falta un Proyecto (50 %).
      - acumulado          = 4.0*0.30 + 3.0*0.20 = 1.80  (puntos que ya "tiene ganados" de 5.0)
      - porcentaje_evaluado = 30 + 20 = 50 %
      - definitiva_parcial  = 1.80 / 0.50 = 3.60         (su promedio sobre lo ya calificado)
    """
    filas = db.execute(
        select(Actividad.id, Actividad.nombre, Actividad.peso, Nota.valor)
        .outerjoin(
            Nota, and_(Nota.actividad_id == Actividad.id, Nota.estudiante_id == estudiante_id)
        )
        .where(Actividad.curso_id == curso_id)
        .order_by(Actividad.id)
    ).all()

    peso_total = Decimal(0)
    peso_evaluado = Decimal(0)
    suma_ponderada = Decimal(0)
    detalle = []
    for _id, nombre, peso, valor in filas:
        peso_total += peso
        aporte = None
        if valor is not None:
            peso_evaluado += peso
            suma_ponderada += valor * peso
            aporte = _r(valor * peso / 100)
        detalle.append(
            {
                "actividad": nombre,
                "peso": float(peso),
                "nota": float(valor) if valor is not None else None,
                "aporte": aporte,
            }
        )

    return {
        "curso_id": curso_id,
        "actividades": detalle,
        "porcentaje_configurado": float(peso_total),
        "porcentaje_evaluado": float(peso_evaluado),
        "acumulado": _r(suma_ponderada / 100),
        "definitiva_parcial": _r(suma_ponderada / peso_evaluado) if peso_evaluado else None,
    }
