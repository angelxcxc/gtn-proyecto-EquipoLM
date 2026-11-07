"""Formas de los datos que entran y salen por la API (validación automática con Pydantic).

Si alguien envía un dato que no cumple (nota de 7.0, peso negativo, correo mal escrito...),
FastAPI responde 422 sin que tengamos que escribir esas comprobaciones a mano.
"""
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Rol = Literal["admin", "docente", "estudiante"]


# ---------- Autenticación y usuarios ----------
class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # segundos


class UsuarioIn(BaseModel):
    email: EmailStr
    nombre: str = Field(min_length=1, max_length=120)
    rol: Rol
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def maximo_72_bytes(cls, v: str) -> str:
        # bcrypt solo mira los primeros 72 BYTES (una tilde ocupa 2 bytes).
        if len(v.encode("utf-8")) > 72:
            raise ValueError("La contraseña no puede superar 72 bytes")
        return v


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    nombre: str
    rol: str


# ---------- Cursos y actividades ----------
class CursoIn(BaseModel):
    codigo: str = Field(min_length=1, max_length=20)
    nombre: str = Field(min_length=1, max_length=160)
    docente_id: int


class CursoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    codigo: str
    nombre: str
    docente_id: int


class InscripcionIn(BaseModel):
    estudiante_id: int


class ActividadIn(BaseModel):
    nombre: str = Field(min_length=1, max_length=160)
    peso: Decimal = Field(gt=0, le=100, max_digits=5, decimal_places=2)  # porcentaje


class ActividadOut(BaseModel):
    id: int
    curso_id: int
    nombre: str
    peso: float


# ---------- Notas ----------
class NotaIn(BaseModel):
    actividad_id: int
    estudiante_id: int
    valor: Decimal = Field(ge=0, le=5, max_digits=2, decimal_places=1)  # escala 0.0 - 5.0


class NotaUpdate(BaseModel):
    valor: Decimal = Field(ge=0, le=5, max_digits=2, decimal_places=1)


class NotaOut(BaseModel):
    id: int
    actividad_id: int
    actividad: str
    curso_id: int
    estudiante_id: int
    valor: float
    peso: float
    actualizado_en: datetime
