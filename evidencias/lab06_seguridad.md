# Lab 06 — Auditoría de seguridad del proyecto

**Fecha:** 2026-12-05

## Revisión realizada

| Aspecto revisado | Comando usado | Resultado |
|---|---|---|
| Security Groups (puertos abiertos) | `aws ec2 describe-security-groups` | Mínimo privilegio confirmado: solo el ALB es público (puerto 80, `0.0.0.0/0`); la API (puerto 8000) solo acepta tráfico del ALB; la base de datos (puerto 5432) solo acepta tráfico de la API. Ver `08_security_groups.txt`. |
| Credenciales hardcodeadas en el código | `Get-ChildItem ... Select-String -Pattern "password ="` | No se encontraron contraseñas escritas directamente en el código. La única coincidencia (`app/config.py`) lee la credencial desde una variable de entorno conectada a Secrets Manager. Ver `09_sin_credenciales_hardcodeadas.txt`. |
| Encriptación en reposo de la base de datos (RDS) | `aws rds describe-db-instances` | **Hallazgo:** la base de datos desplegada tenía `StorageEncrypted: False`. Ver `10_encriptacion_rds.txt`. |
| Encriptación en tránsito | — (revisión manual) | El tráfico API↔RDS viaja dentro de la VPC privada, sin salir a internet. El tráfico navegador↔ALB es HTTP sin TLS (limitación conocida y aceptada: un certificado HTTPS real no es viable dentro del presupuesto de 15 USD/mes de este proyecto académico). |

## Hallazgo → Corrección

| Hallazgo | Causa | Corrección | Evidencia de la corrección |
|---|---|---|---|
| La instancia RDS no está cifrada en reposo (`StorageEncrypted: False`) | El parámetro `CifrarBD` en `iac/main.yaml` tenía `Default: 'false'`, dejado así desde la plantilla original a la espera de confirmar si el Learner Lab permitía cifrado con KMS | Se cambió `Default: 'false'` a `Default: 'true'` en `iac/main.yaml` (parámetro `CifrarBD`). El cambio se valida automáticamente con `cfn-lint` vía GitHub Actions en el Pull Request de esta rama, y se aplicará en el próximo despliegue desde cero del stack. | Pull Request de la rama `angel/fix-seguridad-cifrado-rds` (ver GitHub Actions para la validación de `cfn-lint`) |

## Conclusión

La auditoría no encontró problemas de permisos de IAM (el proyecto usa el `LabRole` del Learner Lab, sin crear roles ni políticas adicionales) ni credenciales expuestas. El único hallazgo real fue la encriptación en reposo deshabilitada por defecto, corregido en esta misma revisión.
