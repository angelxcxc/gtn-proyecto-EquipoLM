"""Pruebas de punta a punta. Cuentan una historia: un semestre con dos estudiantes y un docente."""
import pytest


# ---------- Salud ----------
def test_health(cliente):
    r = cliente.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_health_db(cliente):
    r = cliente.get("/health/db")
    assert r.status_code == 200
    assert r.json()["db"] == "up"


# ---------- Autenticación ----------
def test_login_incorrecto(cliente):
    r = cliente.post("/auth/login", json={"email": "admin@unal.edu.co", "password": "mala"})
    assert r.status_code == 401
    r = cliente.post("/auth/login", json={"email": "noexiste@unal.edu.co", "password": "x"})
    assert r.status_code == 401


def test_sin_token_o_token_falso(cliente):
    assert cliente.get("/notas").status_code == 401
    r = cliente.get("/notas", headers={"Authorization": "Bearer token-falso"})
    assert r.status_code == 401


def test_solo_admin_crea_usuarios(cliente, crear_y_entrar):
    est, _ = crear_y_entrar("intruso@unal.edu.co", "Intruso", "estudiante")
    r = cliente.post(
        "/usuarios",
        json={"email": "otro@unal.edu.co", "nombre": "Otro", "rol": "docente", "password": "Clave12345"},
        headers=est,
    )
    assert r.status_code == 403


def test_correo_duplicado(cliente, admin):
    datos = {"email": "dup@unal.edu.co", "nombre": "Dup", "rol": "estudiante", "password": "Clave12345"}
    assert cliente.post("/usuarios", json=datos, headers=admin).status_code == 201
    assert cliente.post("/usuarios", json=datos, headers=admin).status_code == 409


# ---------- Historia completa del semestre ----------
@pytest.fixture(scope="module")
def semestre(cliente, admin, crear_y_entrar):
    doc, doc_id = crear_y_entrar("docente1@unal.edu.co", "Docente Uno", "docente")
    doc2, _ = crear_y_entrar("docente2@unal.edu.co", "Docente Dos", "docente")
    ana, ana_id = crear_y_entrar("ana@unal.edu.co", "Ana", "estudiante")
    beto, beto_id = crear_y_entrar("beto@unal.edu.co", "Beto", "estudiante")

    r = cliente.post(
        "/cursos", json={"codigo": "GTN-01", "nombre": "Gestión Nube", "docente_id": doc_id}, headers=admin
    )
    assert r.status_code == 201, r.text
    curso_id = r.json()["id"]
    for est_id in (ana_id, beto_id):
        r = cliente.post(f"/cursos/{curso_id}/estudiantes", json={"estudiante_id": est_id}, headers=admin)
        assert r.status_code == 201, r.text

    acts = {}
    for nombre, peso in (("Parcial", 30), ("Taller", 20)):
        r = cliente.post(f"/cursos/{curso_id}/actividades", json={"nombre": nombre, "peso": peso}, headers=doc)
        assert r.status_code == 201, r.text
        acts[nombre] = r.json()["id"]

    return dict(doc=doc, doc2=doc2, ana=ana, ana_id=ana_id, beto=beto, beto_id=beto_id,
                curso_id=curso_id, acts=acts)


def test_pesos_no_pueden_pasar_de_100(cliente, semestre):
    # ya hay 30 + 20 = 50; sumar 60 daría 110
    r = cliente.post(f"/cursos/{semestre['curso_id']}/actividades",
                     json={"nombre": "Exceso", "peso": 60}, headers=semestre["doc"])
    assert r.status_code == 422


def test_docente_ajeno_no_puede_tocar_el_curso(cliente, semestre):
    r = cliente.post(f"/cursos/{semestre['curso_id']}/actividades",
                     json={"nombre": "Colado", "peso": 5}, headers=semestre["doc2"])
    assert r.status_code == 404


def test_registrar_notas_y_definitiva(cliente, semestre):
    s = semestre
    # HU-01: el docente registra notas
    r = cliente.post("/notas", json={"actividad_id": s["acts"]["Parcial"], "estudiante_id": s["ana_id"], "valor": 4.0}, headers=s["doc"])
    assert r.status_code == 201, r.text
    assert r.json()["peso"] == 30.0
    r = cliente.post("/notas", json={"actividad_id": s["acts"]["Taller"], "estudiante_id": s["ana_id"], "valor": 3.0}, headers=s["doc"])
    assert r.status_code == 201, r.text

    # HU-02: Ana ve sus notas y su promedio. 4.0*0.30 + 3.0*0.20 = 1.80; 1.80 / 0.50 = 3.60
    r = cliente.get(f"/cursos/{s['curso_id']}/mi-definitiva", headers=s["ana"])
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["porcentaje_evaluado"] == 50.0
    assert d["acumulado"] == 1.8
    assert d["definitiva_parcial"] == 3.6

    r = cliente.get("/me/resumen", headers=s["ana"])
    assert r.status_code == 200
    assert r.json()["promedio_general"] == 3.6

    r = cliente.get("/notas", headers=s["ana"])
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_nota_duplicada_y_valores_invalidos(cliente, semestre):
    s = semestre
    cuerpo = {"actividad_id": s["acts"]["Parcial"], "estudiante_id": s["ana_id"], "valor": 5.0}
    assert cliente.post("/notas", json=cuerpo, headers=s["doc"]).status_code == 409
    for malo in (5.5, -1, 4.55):
        r = cliente.post("/notas", json={**cuerpo, "estudiante_id": s["beto_id"], "valor": malo}, headers=s["doc"])
        assert r.status_code == 422, malo


def test_hu03_cada_quien_ve_solo_lo_suyo(cliente, semestre, admin):
    s = semestre
    nota_ana = cliente.get("/notas", headers=s["ana"]).json()[0]["id"]

    # Beto (otro estudiante) no ve la nota de Ana ni en la lista ni por id
    assert cliente.get("/notas", headers=s["beto"]).json() == []
    assert cliente.get(f"/notas/{nota_ana}", headers=s["beto"]).status_code == 404
    # El docente de otro curso tampoco
    assert cliente.get(f"/notas/{nota_ana}", headers=s["doc2"]).status_code == 404
    # El admin administra cuentas pero NO lee notas
    assert cliente.get("/notas", headers=admin).status_code == 403
    assert cliente.get(f"/notas/{nota_ana}", headers=admin).status_code == 403
    # Ana sí ve la suya; el docente del curso también
    assert cliente.get(f"/notas/{nota_ana}", headers=s["ana"]).status_code == 200
    assert cliente.get(f"/notas/{nota_ana}", headers=s["doc"]).status_code == 200
    # Un estudiante no puede registrar ni corregir notas
    r = cliente.put(f"/notas/{nota_ana}", json={"valor": 5.0}, headers=s["ana"])
    assert r.status_code == 403
    # Beto está inscrito pero aún no tiene notas: su definitiva sale vacía (no la de Ana)
    r = cliente.get(f"/cursos/{s['curso_id']}/mi-definitiva", headers=s["beto"])
    assert r.json()["definitiva_parcial"] is None


def test_estudiante_no_inscrito_no_recibe_nota(cliente, semestre, crear_y_entrar):
    s = semestre
    _, fuera_id = crear_y_entrar("fuera@unal.edu.co", "Fuera", "estudiante")
    r = cliente.post("/notas", json={"actividad_id": s["acts"]["Taller"], "estudiante_id": fuera_id, "valor": 3.0}, headers=s["doc"])
    assert r.status_code == 422


def test_corregir_y_borrar_nota(cliente, semestre):
    s = semestre
    nota_id = cliente.get("/notas", headers=s["ana"]).json()[0]["id"]
    r = cliente.put(f"/notas/{nota_id}", json={"valor": 4.5}, headers=s["doc"])
    assert r.status_code == 200
    assert r.json()["valor"] == 4.5
    assert cliente.delete(f"/notas/{nota_id}", headers=s["doc2"]).status_code == 404
    assert cliente.delete(f"/notas/{nota_id}", headers=s["doc"]).status_code == 204
    assert cliente.get(f"/notas/{nota_id}", headers=s["doc"]).status_code == 404
