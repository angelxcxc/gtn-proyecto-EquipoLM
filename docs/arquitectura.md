# Arquitectura · Proyecto 02 · API de evaluaciones

![Diagrama de arquitectura](arquitectura.png)

> Fuente editable del diagrama: [`arquitectura.drawio`](arquitectura.drawio) (se abre y se edita en [draw.io](https://app.diagrams.net) con los íconos de AWS). Versión alternativa en texto: [`arquitectura.mmd`](arquitectura.mmd) (Mermaid).
> **Estado:** todo el diseño descrito aquí fue desplegado y probado en AWS el 2026-12-05 (ver `evidencias/`).

## Componentes

| Componente | Qué hace | Estado |
|---|---|---|
| API FastAPI (contenedor Docker) | Login, usuarios, cursos, actividades y notas; promedio ponderado; `/health` y `/health/db` | **Hecho** (pruebas automáticas y prueba de punta a punta contra AWS, `evidencias/05_smoke_aws.txt`) |
| PostgreSQL | Guarda usuarios, cursos, inscripciones, actividades y notas. Esquema versionado en `db/migrations/` | **Hecho** en local y en RDS |
| VPC con 2 zonas | Red propia. Subredes públicas (ALB y API) y privadas (base de datos) | **Hecho** |
| ALB | Recibe el tráfico HTTP y lo reparte entre las instancias sanas, usando `/health` | **Hecho** (`evidencias/07_swagger_docs.png`) |
| Auto Scaling Group (mín. 1, máx. 2) | Mantiene las instancias EC2 y agrega una cuando sube la CPU | **Hecho**, probado con carga real: escaló de 1 a 2 instancias y volvió a 1 (`evidencias/06_escalado_autoscaling.txt`, `evidencias/11_scale_in_autoscaling.txt`) |
| RDS PostgreSQL `db.t4g.micro` | Base de datos administrada, en subred privada, con cifrado en reposo (KMS) | **Hecho** |
| ECR | Guarda la imagen Docker de la API | **Hecho** (stack `gtn-equipolm-ecr`, se conserva entre sesiones) |
| Secrets Manager | Guarda la clave de la base de datos, el secreto de los tokens y la clave del administrador | **Hecho** |
| CloudWatch | Métricas de CPU y alarmas que disparan el autoescalado | **Hecho** |
| CloudFormation | Crea todo el entorno desde `iac/` | **Hecho** (`iac/main.yaml`, `iac/ecr.yaml`) |
| GitHub + `cfn-lint` | Revisión automática de las plantillas en cada pull request | **Hecho** (`.github/workflows/cfn-lint.yml`) |

## Flujos (los números coinciden con el diagrama)

1. El usuario envía una petición HTTP al ALB por el puerto 80.
2. El ALB reenvía al puerto 8000 de una instancia sana. Considera sana a la que responde 200 en `/health`.
3. La API consulta la base de datos por el puerto 5432. Solo la API puede hablar con ella.
4. Al arrancar, la instancia descarga la imagen Docker desde ECR.
5. También lee los secretos desde Secrets Manager, para que ninguna clave quede escrita en el código ni en el repo.
6. CloudWatch mide la CPU promedio del grupo.
7. Si la CPU se mantiene alta, una alarma pide una instancia más (hasta 2). Cuando baja, vuelve a 1.

## Zonas y seguridad por capa

| Capa | Zona | Quién puede entrar |
|---|---|---|
| ALB (`SG-alb`) | Subred pública | Cualquiera, por el puerto 80 |
| API (`SG-app`) | Subred pública | **Solo el ALB**, por el puerto 8000 |
| Base de datos (`SG-db`) | Subred privada, sin IP pública | **Solo la API**, por el puerto 5432 |

Verificado en la auditoría de seguridad del 2026-12-05 (`evidencias/lab06_seguridad.md`, `evidencias/08_security_groups.txt`).

Las instancias de la API están en subred pública porque una NAT Gateway cuesta unos 0.045 USD por hora (tarifa pública), que por sí sola se comería casi la mitad del presupuesto. Se compensa con el grupo de seguridad que solo deja pasar al ALB. Ver [decisiones](decisiones.md).

## Flujo de despliegue

1. **Una sola vez:** se crea el repositorio ECR con `iac/ecr.yaml`, se construye la imagen en el PC y se sube. La imagen se conserva entre sesiones.
2. **En cada sesión:** se crea todo lo demás (red, base de datos, balanceador, instancias, secretos) con `iac/main.yaml`.
3. Se comprueba con `scripts/smoke_test.py` apuntando al DNS del ALB y se guarda la salida en `evidencias/`.
4. Al terminar la sesión de trabajo se **destruye el stack principal**, para no gastar presupuesto. El repositorio ECR no se toca.

Los comandos exactos están en [`iac/README.md`](../iac/README.md).

## Limitaciones conocidas del diseño

- **Solo HTTP.** El ALB no tiene HTTPS porque no hay dominio ni certificado. Las contraseñas y los tokens viajarían sin cifrar. Por eso la demo usa únicamente datos de prueba.
- **Base de datos en una sola zona.** El Learner Lab no permite Multi-AZ. Si esa zona cae, la API deja de funcionar hasta que vuelva.
- **Costo.** El stack encendido todo el mes superaría el objetivo de 15 USD. Se opera bajo demanda; ver [costos](costos.md).
- **Permisos de IAM más amplios de lo ideal.** Se usa `LabRole`/`LabInstanceProfile` porque el Learner Lab no permite crear roles propios con permisos mínimos (ver auditoría de seguridad).
