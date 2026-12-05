# Infraestructura como código · Proyecto 02

Todo el entorno se crea con CloudFormation, sin pasos manuales en la consola.

| Archivo | Qué crea | Cuándo se usa |
|---|---|---|
| `ecr.yaml` | El repositorio donde vive la imagen Docker | **Una sola vez** |
| `main.yaml` | Red, grupos de seguridad, secretos, base de datos RDS, balanceador, instancias con autoescalado | **En cada sesión de trabajo** (se crea y se destruye) |

`main.yaml` no crea roles de IAM: usa el `LabInstanceProfile` que ya existe en el Learner Lab. Cada recurso lleva las etiquetas `Curso`, `Equipo`, `Proyecto` y `Ambiente`.

**Costo estimado:** unos **0.08 USD por hora** mientras `main.yaml` esté desplegado (≈ 58 USD si se dejara todo el mes). Con 15 USD caben unas 182 horas. Por eso al terminar cada sesión se destruye el stack. Detalle en [`docs/costos.md`](../docs/costos.md).

## Antes de empezar

1. El Learner Lab debe estar **encendido** (círculo verde) y sus credenciales pegadas en `C:\Users\TU-USUARIO\.aws\credentials`. Las credenciales cambian cada vez que se inicia el lab.
2. Docker Desktop debe estar encendido (solo para el paso 2).
3. Abre PowerShell en la carpeta del repo y ejecuta:
   ```
   $env:AWS_DEFAULT_REGION="us-east-1"
   aws sts get-caller-identity
   ```
   Si muestra tres líneas, la conexión funciona.

## Paso 1 (una sola vez): crear el repositorio de imágenes

```
aws cloudformation deploy --template-file iac/ecr.yaml --stack-name gtn-equipolm-ecr
```

## Paso 2 (una sola vez, o cada vez que cambie el código): subir la imagen

```
$registro = aws cloudformation describe-stacks --stack-name gtn-equipolm-ecr --query "Stacks[0].Outputs[?OutputKey=='RegistroEcr'].OutputValue" --output text
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $registro
docker build --platform linux/amd64 -t gtn-api-evaluaciones .
docker tag gtn-api-evaluaciones:latest "$registro/gtn-api-evaluaciones:latest"
docker push "$registro/gtn-api-evaluaciones:latest"
```

`--platform linux/amd64` asegura que la imagen funcione en las instancias aunque tu PC tenga otro tipo de procesador.

## Paso 3 (cada sesión): desplegar

```
aws cloudformation deploy --template-file iac/main.yaml --stack-name gtn-equipolm --capabilities CAPABILITY_NAMED_IAM
```

Tarda entre 10 y 15 minutos, casi todo por la base de datos. Al final dice `Successfully created/updated stack`.

## Paso 4: comprobar que funciona

1. Ver las direcciones del stack:
   ```
   aws cloudformation describe-stacks --stack-name gtn-equipolm --query "Stacks[0].Outputs" --output table
   ```
2. **Espera 3 a 5 minutos más:** al terminar el stack, las instancias todavía están instalando Docker y arrancando la API.
3. Revisa si el balanceador ya las considera sanas:
   ```
   $tg = aws cloudformation describe-stack-resource --stack-name gtn-equipolm --logical-resource-id GrupoDestino --query "StackResourceDetail.PhysicalResourceId" --output text
   aws elbv2 describe-target-health --target-group-arn $tg --query "TargetHealthDescriptions[].TargetHealth.State" --output text
   ```
   Debe responder `healthy`. Si dice `initial`, espera un poco más.
4. Prueba la API:
   ```
   $url = aws cloudformation describe-stacks --stack-name gtn-equipolm --query "Stacks[0].Outputs[?OutputKey=='UrlApi'].OutputValue" --output text
   curl.exe "$url/health"
   ```
   Debe mostrar `{"status":"ok","version":"1.0.0"}`.

## Paso 5: prueba de punta a punta contra AWS (genera la evidencia)

La clave del administrador se genera sola y se guarda en Secrets Manager. Este bloque la lee sin mostrarla en pantalla:

```
$arn = aws cloudformation describe-stacks --stack-name gtn-equipolm --query "Stacks[0].Outputs[?OutputKey=='SecretoAdmin'].OutputValue" --output text
$adm = aws secretsmanager get-secret-value --secret-id $arn --query SecretString --output text | ConvertFrom-Json
$env:PYTHONUTF8=1
python scripts/smoke_test.py --url $url --admin-email $adm.email --admin-password $adm.password | Out-File -Encoding utf8 evidencias\05_smoke_aws.txt
Get-Content evidencias\05_smoke_aws.txt
```

Todas las líneas deben decir `[OK]`. El archivo no contiene la clave, así que se puede subir al repo. Guarda también capturas del stack en `CREATE_COMPLETE` (consola de CloudFormation, con la hora visible) y del comando `describe-target-health`.

## Detener y destruir

**Destruir todo (recomendado al terminar cada sesión):**

```
aws cloudformation delete-stack --stack-name gtn-equipolm
aws cloudformation wait stack-delete-complete --stack-name gtn-equipolm
```

Comprueba que no quedó nada cobrando; ambos comandos deben responder `[]`:

```
aws elbv2 describe-load-balancers --query "LoadBalancers[].LoadBalancerName"
aws rds describe-db-instances --query "DBInstances[].DBInstanceIdentifier"
```

El repositorio ECR **no** se borra (conserva la imagen). Los secretos quedan "programados para eliminación" durante su período de recuperación; no impiden volver a desplegar porque sus nombres son únicos en cada creación. No verifiqué si se cobran en ese período; serían centavos.

**Detener solo las instancias (ahorra poco):** deja el ALB y la base de datos encendidos, que son lo más caro, así que solo conviene para pausas muy cortas:

```
aws cloudformation deploy --template-file iac/main.yaml --stack-name gtn-equipolm --capabilities CAPABILITY_NAMED_IAM --parameter-overrides InstanciasMinimas=0
```

Para volver a encenderlas, repite el comando con `InstanciasMinimas=1`.

## Actualizar la API sin destruir el stack

1. Repite el paso 2 (construir y subir la imagen).
2. Reemplaza las instancias para que descarguen la imagen nueva:
   ```
   $asg = aws cloudformation describe-stacks --stack-name gtn-equipolm --query "Stacks[0].Outputs[?OutputKey=='NombreGrupoAutoescalado'].OutputValue" --output text
   aws autoscaling start-instance-refresh --auto-scaling-group-name $asg
   ```

## Parámetros de `main.yaml`

Todos tienen un valor por defecto, así que el comando del paso 3 funciona tal cual.

| Parámetro | Valor por defecto | Para qué sirve |
|---|---|---|
| `Curso`, `Equipo`, `Proyecto`, `Ambiente` | `GTN-2026-2`, `EquipoLM`, `02`, `lab` | Etiquetas obligatorias |
| `RepositorioEcr`, `EtiquetaImagen` | `gtn-api-evaluaciones`, `latest` | Qué imagen Docker se despliega |
| `EmailAdmin` | `admin@unal.edu.co` | Correo del administrador inicial |
| `TipoInstancia` | `t3.micro` | Tamaño de las instancias |
| `PerfilInstancia` | `LabInstanceProfile` | Perfil que ya existe en el lab |
| `InstanciasMinimas` | `1` | Instancias mínimas (el máximo es 2) |
| `ClaseBD`, `AlmacenamientoBD` | `db.t4g.micro`, `20` | Tamaño de la base de datos |
| `CifrarBD` | `true` | Cifrado en reposo de RDS (KMS); se verificó que el lab lo permite |

## Problemas frecuentes

| Síntoma | Qué hacer |
|---|---|
| `ExpiredToken` o `InvalidClientTokenId` | El lab se apagó o cambió de sesión. Enciéndelo y vuelve a pegar las credenciales. |
| El stack termina en `ROLLBACK_COMPLETE` | Mira qué recurso falló: `aws cloudformation describe-stack-events --stack-name gtn-equipolm --query "StackEvents[?contains(ResourceStatus,'FAILED')].[LogicalResourceId,ResourceStatusReason]" --output table`. Luego destruye el stack fallido con `delete-stack` antes de volver a intentar. |
| Falla la base de datos por cifrado | Prueba con `CifrarBD=false`; el lab debería permitir `true` (valor por defecto), pero si falla es la salida. |
| Las instancias nunca pasan a `healthy` | Casi siempre la imagen no está en ECR o se construyó para otro procesador. Repite el paso 2 con `--platform linux/amd64`. Las instancias reintentan descargarla durante unos 10 minutos. |
| `Unable to locate credentials` | El archivo debe llamarse exactamente `credentials`, sin `.txt`. |
