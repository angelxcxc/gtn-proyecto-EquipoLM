"""Preparación de las pruebas.

Las pruebas usan un PostgreSQL REAL (no un simulado), con una base de datos aparte
llamada `notas_test` que se borra y se recrea en cada corrida. Así también se prueba
que las migraciones SQL y los modelos de Python concuerdan.

Variable opcional: TEST_ADMIN_URL = conexión al servidor con permiso para crear bases de datos
(por defecto, el PostgreSQL del docker-compose en localhost:5432).
"""
import os

import psycopg
import pytest

SERVIDOR = os.environ.get("TEST_ADMIN_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
BASE_PRUEBAS = "notas_test"
URL_PRUEBAS = SERVIDOR.rsplit("/", 1)[0].replace("postgresql://", "postgresql+psycopg://") + "/" + BASE_PRUEBAS

# Estas variables deben fijarse ANTES de importar la app (la app las lee al importarse).
os.environ["DATABASE_URL"] = URL_PRUEBAS
os.environ["JWT_SECRET"] = "secreto-solo-para-pruebas-0123456789abcdef"
os.environ["BCRYPT_ROUNDS"] = "4"
os.environ["ADMIN_EMAIL"] = "admin@unal.edu.co"
os.environ["ADMIN_PASSWORD"] = "AdminPrueba123"


@pytest.fixture(scope="session")
def cliente():
    with psycopg.connect(SERVIDOR, autocommit=True) as conn:
        conn.execute(f"DROP DATABASE IF EXISTS {BASE_PRUEBAS} WITH (FORCE)")
        conn.execute(f"CREATE DATABASE {BASE_PRUEBAS}")

    from fastapi.testclient import TestClient

    from app.main import app
    from app.migrate import migrar

    migrar(URL_PRUEBAS)
    with TestClient(app) as c:  # el "with" ejecuta el arranque (crea el admin inicial)
        yield c


def _login(cliente, email, password):
    r = cliente.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin(cliente):
    return _login(cliente, "admin@unal.edu.co", "AdminPrueba123")


@pytest.fixture(scope="session")
def crear_y_entrar(cliente, admin):
    """Devuelve una función que crea un usuario (como admin) y entrega su cabecera de login y su id."""

    def _crear(email, nombre, rol, password="Clave12345"):
        r = cliente.post(
            "/usuarios",
            json={"email": email, "nombre": nombre, "rol": rol, "password": password},
            headers=admin,
        )
        assert r.status_code == 201, r.text
        return _login(cliente, email, password), r.json()["id"]

    return _crear
