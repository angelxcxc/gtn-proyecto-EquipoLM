"""Modelos: cada clase es el reflejo en Python de una tabla creada por las migraciones.

OJO: las tablas las crea SQL (db/migrations/), no estas clases. Si cambias una tabla,
se hace una migración nueva Y se actualiza el modelo aquí.
"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    nombre: Mapped[str] = mapped_column(String(120))
    rol: Mapped[str] = mapped_column(String(12))
    password_hash: Mapped[str] = mapped_column(String(100))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Curso(Base):
    __tablename__ = "cursos"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True)
    nombre: Mapped[str] = mapped_column(String(160))
    docente_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Inscripcion(Base):
    __tablename__ = "inscripciones"
    curso_id: Mapped[int] = mapped_column(ForeignKey("cursos.id"), primary_key=True)
    estudiante_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), primary_key=True)


class Actividad(Base):
    __tablename__ = "actividades"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    curso_id: Mapped[int] = mapped_column(ForeignKey("cursos.id"))
    nombre: Mapped[str] = mapped_column(String(160))
    peso: Mapped[Decimal] = mapped_column(Numeric(5, 2))


class Nota(Base):
    __tablename__ = "notas"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    actividad_id: Mapped[int] = mapped_column(ForeignKey("actividades.id"))
    estudiante_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    valor: Mapped[Decimal] = mapped_column(Numeric(3, 1))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
