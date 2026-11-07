"""Conexión a la base de datos (SQLAlchemy).

`engine` mantiene un pequeño grupo de conexiones abiertas a PostgreSQL y las reutiliza;
abrir una conexión nueva por cada petición sería lento el día de boletines.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app import config


class Base(DeclarativeBase):
    pass


engine = create_engine(
    config.DATABASE_URL,
    pool_size=5,
    max_overflow=5,
    pool_pre_ping=True,  # comprueba que la conexión sigue viva antes de usarla
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    """Entrega una sesión por petición y la cierra al terminar (FastAPI la inyecta)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
