"""Punto de entrada de la API. Arranca con:  uvicorn app.main:app"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from sqlalchemy import select, text

from app import config
from app.db import SessionLocal
from app.models import Usuario
from app.routers import auth, cursos, notas, usuarios
from app.security import hash_password


def crear_admin_inicial() -> None:
    """Crea el administrador inicial si ADMIN_EMAIL/ADMIN_PASSWORD están definidos y no existe."""
    if not (config.ADMIN_EMAIL and config.ADMIN_PASSWORD):
        return
    with SessionLocal() as db:
        existe = db.scalar(select(Usuario).where(Usuario.email == config.ADMIN_EMAIL.lower()))
        if existe is None:
            db.add(
                Usuario(
                    email=config.ADMIN_EMAIL.lower(),
                    nombre="Administrador académico",
                    rol="admin",
                    password_hash=hash_password(config.ADMIN_PASSWORD),
                )
            )
            db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    config.validar()  # sin JWT_SECRET la app se niega a arrancar
    crear_admin_inicial()
    yield


app = FastAPI(
    title="API de evaluaciones",
    description="Registro y consulta de notas por curso (proyecto GTN-2026-2, enunciado 02).",
    version=config.VERSION,
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(cursos.router)
app.include_router(notas.router)


@app.get("/health", tags=["salud"])
def health():
    """Chequeo superficial: ¿el proceso está vivo? Es el que usará el balanceador (ALB).

    A propósito NO toca la base de datos: si la BD se cae un momento, no queremos que el
    ALB marque todas las instancias como muertas y las reemplace en bucle.
    """
    return {"status": "ok", "version": config.VERSION}


@app.get("/health/db", tags=["salud"])
def health_db():
    """Chequeo profundo: ¿la app logra hablar con la base de datos?"""
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Base de datos no disponible")
    return {"status": "ok", "db": "up"}
