# 🏷️ EquipoLM — Proyecto 02

> **Ficha del caso** — carta de presentación del equipo.

| Campo | Valor |
|---|---|
| Proyecto | 02 — API de evaluaciones (notas en línea) |
| Integrantes | Miguel Angel Gómez Lara (1042577396) · Lina Marcela Pérez Henao (1053851487) |
| Despliegue | `aws cloudformation deploy --template-file iac/main.yaml --stack-name gtn-equipolm --capabilities CAPABILITY_NAMED_IAM` |
| Costo | Ver `docs/costos.md` (objetivo: USD 15/mes operando bajo demanda) |

> El stack se crea y se destruye en cada sesión de trabajo (ver `docs/decisiones.md`, decisión 13), así que no hay una URL fija permanente. La URL de cada despliegue sale del output `UrlApi` del stack (`iac/README.md`, paso 4).

## 📖 El caso
Los docentes registran notas en Excel y las envían por correo; al cierre de semestre hay colas y errores de versión. Se construye una API que permite registrar y consultar notas por curso de forma confiable y que aguanta el pico de consultas cuando salen boletines.

## ✅ Estado de los hitos
- [x] API con `/health` y CRUD de notas, empaquetada en Docker (probada en local y en AWS)
- [x] Esquema de base de datos versionado (`db/migrations/`)
- [x] Diagrama multicapa, decisiones y revisión de los 6 pilares (`docs/`)
- [x] Servicio en línea en AWS (red, RDS, ALB, instancias)
- [x] Todo el entorno en CloudFormation (`iac/`) y pipeline CI con `cfn-lint`
- [x] Pruebas de carga y autoescalado con métricas de CloudWatch (`evidencias/06_escalado_autoscaling.txt`, `evidencias/11_scale_in_autoscaling.txt`)
- [x] Auditoría de seguridad e informe de costos real vs objetivo (`evidencias/lab06_seguridad.md`, `docs/costos.md`)

## 🏗️ Arquitectura
Diagrama en `docs/arquitectura.png` (fuente editable: `docs/arquitectura.drawio`). Explicación en `docs/arquitectura.md`.

## 🔑 Decisiones (resumen — la tabla completa en docs/decisiones.md)
| Decisión | Elegimos | Alternativa descartada | Por qué |
|---|---|---|---|
| Lenguaje y framework | Python + FastAPI | Java (Spring Boot), Node (Express) | Liviano, documentación `/docs` automática, validación incluida |
| Base de datos | PostgreSQL (RDS) | MySQL, Aurora | Permitido por el enunciado; es el motor que usamos en el curso de bases de datos |
| Versionado del esquema | SQL numerado + ejecutor propio | Alembic, Flyway | Simple de explicar; un candado evita que dos instancias migren a la vez |
| Autenticación | JWT firmado por la propia API | Cognito | Sin costo adicional; el enunciado pide aislar datos por dueño |
| `/health` | Superficial, y `/health/db` aparte | Un solo chequeo que toque la BD | Si la BD se cae un instante, el ALB no debe marcar todas las instancias como muertas |

## 🔐 Qué hace la API (historias de usuario)
| Historia | Cómo se cumple |
|---|---|
| HU-01 El docente registra la nota de una actividad con su peso | El docente crea actividades con su peso (%) y registra notas sobre ellas. La suma de pesos de un curso no pasa de 100 % |
| HU-02 El estudiante consulta sus notas y su promedio | `GET /notas`, `GET /cursos/{id}/mi-definitiva`, `GET /me/resumen` (promedio ponderado) |
| HU-03 Los datos solo son visibles para su dueño | Cada nota la ve solo el estudiante dueño y el docente del curso. El administrador gestiona cuentas, no lee notas |
| HU-04 Consultas rápidas el día de boletines | Índices, conexiones reutilizadas y tokens validados sin consultar la BD. Demostrado con autoescalado bajo carga |

Notas de 0.0 a 5.0. La definitiva parcial es el promedio ponderado sobre lo ya calificado.

## 💰 Costos
Ver `docs/costos.md` — estimado manual, enlace oficial de la calculadora de AWS y costo real de la sesión de despliegue.

## 🚀 Cómo levantar
1. **Local** (desde la carpeta principal del repo): `docker compose up --build`
   - Salud: http://localhost:8000/health
   - Documentación interactiva: http://localhost:8000/docs
   - Prueba de punta a punta: `python scripts/smoke_test.py --url http://localhost:8000 --admin-email admin@unal.edu.co --admin-password AdminLocal123`
2. **AWS**: ver `iac/README.md` (pasos 1 a 5: crear el repositorio de imágenes, subir la imagen, desplegar, comprobar, prueba de punta a punta).
