#!/usr/bin/env python3
"""Prueba de humo de punta a punta contra una API YA en marcha (local o en AWS).

Cuenta la historia completa: el admin crea un docente y dos estudiantes, el docente
registra notas, el estudiante consulta su promedio y se comprueba que nadie ve datos ajenos.
Sirve para generar evidencia: guarda su salida en la carpeta `evidencias/`.

Solo usa la librería estándar de Python (no hay que instalar nada).

Uso:
  python scripts/smoke_test.py --url http://localhost:8000 --admin-email admin@unal.edu.co --admin-password AdminLocal123
  python scripts/smoke_test.py --url http://<DNS-DEL-ALB> --admin-email ... --admin-password ...
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime


def llamar(base, metodo, ruta, cuerpo=None, token=None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(base + ruta, data=datos, method=metodo)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            texto = r.read().decode()
            return r.status, (json.loads(texto) if texto else None)
    except urllib.error.HTTPError as e:
        texto = e.read().decode()
        try:
            return e.code, json.loads(texto)
        except ValueError:
            return e.code, texto


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--admin-email", required=True)
    ap.add_argument("--admin-password", required=True)
    a = ap.parse_args()
    base = a.url.rstrip("/")
    sufijo = str(int(time.time()))
    clave = "ClaveSmoke123"
    fallos = []

    def comprobar(nombre, obtenido, esperado):
        ok = obtenido == esperado
        print(f"[{'OK' if ok else 'FALLO'}] {nombre}  (esperado={esperado!r}, obtenido={obtenido!r})")
        if not ok:
            fallos.append(nombre)

    print(f"Prueba de humo contra {base}  ·  {datetime.now().isoformat(timespec='seconds')}\n")

    comprobar("GET /health", llamar(base, "GET", "/health")[0], 200)
    comprobar("GET /health/db", llamar(base, "GET", "/health/db")[0], 200)

    def entrar(email, password):
        st, js = llamar(base, "POST", "/auth/login", {"email": email, "password": password})
        return st, (js or {}).get("access_token")

    st, admin = entrar(a.admin_email, a.admin_password)
    comprobar("login del administrador", st, 200)
    if st != 200:
        sys.exit("No se pudo entrar como administrador; revisa correo y contraseña.")

    ids, tokens = {}, {}
    for clave_u, rol in (("docente", "docente"), ("ana", "estudiante"), ("beto", "estudiante")):
        email = f"{clave_u}.{sufijo}@unal.edu.co"
        st, js = llamar(base, "POST", "/usuarios",
                        {"email": email, "nombre": clave_u.capitalize(), "rol": rol, "password": clave}, admin)
        comprobar(f"admin crea {rol} '{clave_u}'", st, 201)
        ids[clave_u] = js["id"]
        tokens[clave_u] = entrar(email, clave)[1]

    st, js = llamar(base, "POST", "/cursos",
                    {"codigo": f"SMK-{sufijo}", "nombre": "Curso de prueba", "docente_id": ids["docente"]}, admin)
    comprobar("admin crea el curso", st, 201)
    curso = js["id"]
    for quien in ("ana", "beto"):
        st, _ = llamar(base, "POST", f"/cursos/{curso}/estudiantes", {"estudiante_id": ids[quien]}, admin)
        comprobar(f"admin inscribe a {quien}", st, 201)

    acts = {}
    for nombre, peso in (("Parcial", 30), ("Taller", 20)):
        st, js = llamar(base, "POST", f"/cursos/{curso}/actividades", {"nombre": nombre, "peso": peso}, tokens["docente"])
        comprobar(f"docente crea actividad {nombre} ({peso} %)", st, 201)
        acts[nombre] = js["id"]
    comprobar("pesos que suman más de 100 % se rechazan",
              llamar(base, "POST", f"/cursos/{curso}/actividades", {"nombre": "Exceso", "peso": 60}, tokens["docente"])[0], 422)

    ids_nota = []
    for nombre, valor in (("Parcial", 4.0), ("Taller", 3.0)):
        st, js = llamar(base, "POST", "/notas",
                        {"actividad_id": acts[nombre], "estudiante_id": ids["ana"], "valor": valor}, tokens["docente"])
        comprobar(f"docente registra {nombre}={valor} a Ana", st, 201)
        ids_nota.append(js["id"])
    comprobar("nota fuera de rango (5.5) se rechaza",
              llamar(base, "POST", "/notas", {"actividad_id": acts["Parcial"], "estudiante_id": ids["beto"], "valor": 5.5}, tokens["docente"])[0], 422)

    st, js = llamar(base, "GET", "/notas", token=tokens["ana"])
    comprobar("Ana ve sus 2 notas", (st, len(js)), (200, 2))
    st, js = llamar(base, "GET", f"/cursos/{curso}/mi-definitiva", token=tokens["ana"])
    comprobar("promedio ponderado de Ana (HU-02)", (st, js["definitiva_parcial"]), (200, 3.6))

    # HU-03: cada quien ve solo lo suyo
    comprobar("sin token -> 401", llamar(base, "GET", "/notas")[0], 401)
    st, js = llamar(base, "GET", "/notas", token=tokens["beto"])
    comprobar("Beto NO ve las notas de Ana (lista vacía)", (st, js), (200, []))
    comprobar("Beto NO puede abrir la nota de Ana por id -> 404",
              llamar(base, "GET", f"/notas/{ids_nota[0]}", token=tokens["beto"])[0], 404)
    comprobar("el administrador NO lee notas -> 403", llamar(base, "GET", "/notas", token=admin)[0], 403)
    comprobar("un estudiante NO puede corregir notas -> 403",
              llamar(base, "PUT", f"/notas/{ids_nota[0]}", {"valor": 5.0}, tokens["ana"])[0], 403)

    print()
    if fallos:
        print(f"RESULTADO: {len(fallos)} comprobación(es) fallaron: {fallos}")
        sys.exit(1)
    print("RESULTADO: todas las comprobaciones pasaron")


if __name__ == "__main__":
    main()
