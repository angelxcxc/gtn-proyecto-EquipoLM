# Decisiones de diseño · Proyecto 02

Formato exigido: **alternativa vs elegida vs por qué**. La última columna deja por escrito lo que cada decisión nos cuesta o nos arriesga.

| # | Decisión | Elegimos | Alternativas descartadas | Por qué | Costo o riesgo asumido |
|---|---|---|---|---|---|
| 1 | Cómputo | EC2 con Auto Scaling Group + Docker | ECS Fargate, Lambda | El enunciado pide EC2 o ECS. EC2 `t3.micro` es el más barato y el autoescalado es fácil de explicar y de probar con CloudWatch | Hay que administrar las instancias (Docker, arranque) |
| 2 | Balanceador | Application Load Balancer | Network Load Balancer, sin balanceador | Lo pide el enunciado; entiende HTTP y revisa `/health` | Cuesta unos 16.43 USD/mes solo por existir, más sus IP públicas |
| 3 | Base de datos | RDS PostgreSQL `db.t4g.micro`, una zona | Aurora, MySQL, DynamoDB, BD dentro de EC2 | Relacional (notas, pesos, cursos), motor que ya usamos en el curso de bases de datos. El enunciado prohíbe la BD dentro del contenedor | Sin Multi-AZ (el lab no lo permite): una caída de zona deja la API sin base de datos |
| 4 | Red | 2 zonas; ALB y API en subredes públicas, BD en subred privada | Todo privado con NAT Gateway; todo público | La NAT cuesta unos 0.045 USD/hora (tarifa pública, a confirmar) y no cabe en 15 USD. La BD sí queda sin IP pública | La API tiene IP pública. Se mitiga con el grupo de seguridad |
| 5 | Seguridad de red | Un grupo de seguridad por capa, encadenados: internet → ALB → API → BD | Un solo grupo para todo | Lo pide el enunciado y reduce lo que un atacante puede alcanzar | Más reglas que mantener |
| 6 | Secretos | Secrets Manager (clave de la BD generada automáticamente + secreto JWT) | Variables de entorno escritas en la plantilla, parámetros en texto plano | Ninguna clave queda en el repo ni en la plantilla | Unos 0.40 USD/mes por secreto |
| 7 | Imagen Docker | ECR | Docker Hub | Todo dentro de AWS y sin límites de descarga | Una imagen debe subirse antes de crear las instancias (paso extra en el despliegue) |
| 8 | Permisos IAM | `LabRole` y `LabInstanceProfile` ya existentes | Crear roles propios con permisos mínimos | El Learner Lab no deja crear roles (según su documentación) | Permisos más amplios de lo ideal; lo documentamos en la auditoría de permisos |
| 9 | Infraestructura como código | CloudFormation, empezando con un `main.yaml` y separándolo por capas después | Terraform, creación manual en la consola | Lo exige el curso. Un solo archivo al principio permite usar el comando `aws cloudformation deploy` tal cual | Un archivo grande al inicio; se divide en red, datos y cómputo cuando esté estable |
| 10 | Protocolo | HTTP en el puerto 80 | HTTPS con certificado | No hay dominio ni certificado disponible en el lab | Las claves viajan sin cifrar: solo se usan datos de prueba |
| 11 | Autenticación | JWT firmado por la propia API; solo el administrador crea cuentas | Cognito, registro libre | Sin costo extra; nadie se autoasigna el rol de docente | Un cambio de rol tarda hasta 60 minutos en aplicarse (duración del token) |
| 12 | Autoescalado | Mín. 1 y máx. 2 instancias, por CPU promedio | Más instancias, escalado por peticiones | Cada instancia extra encarece el mes; 2 bastan para demostrar el autoescalado con métricas | Capacidad máxima limitada |
| 13 | Operación | Encender para trabajar y destruir al terminar | Dejarlo encendido 24 h | Encendido todo el mes costaría unos 58 USD; bajo demanda caben unas 183 horas en 15 USD (ver [costos](costos.md)) | Hay que crear el entorno de nuevo en cada sesión. Por eso importa que CloudFormation lo recree sin pasos manuales |
| 14 | Migraciones de BD | Archivos SQL numerados que se aplican al arrancar el contenedor, con un candado | Alembic, Flyway, ejecutarlas a mano | Fácil de explicar; el candado evita que dos instancias migren a la vez | Todas las instancias intentan migrar al arrancar (la segunda no hace nada) |
| 15 | `/health` | Superficial (`/health`) y profundo aparte (`/health/db`) | Un solo chequeo que toque la BD | Si la BD tiene un fallo breve, el ALB no debe marcar todas las instancias como muertas | `/health` no detecta una BD caída; para eso está `/health/db` |
