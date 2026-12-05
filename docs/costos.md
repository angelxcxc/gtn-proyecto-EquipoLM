# Costos · Proyecto 02

> **Qué es esto:** una **estimación** calculada a mano con tarifas públicas de AWS para `us-east-1`, bajo demanda. El número oficial para la rúbrica sale de la **calculadora de AWS** (instrucciones abajo) y, después de desplegar, de lo que muestre el panel del Learner Lab. El cálculo se puede repetir con `python docs/calcular_costos.py`.

## Resultado

| Escenario | Costo estimado |
|---|---|
| Stack encendido **las 24 horas del mes** (730 h) | **≈ 58.5 USD** (supera el objetivo de 15 USD) |
| Stack encendido **182 horas al mes** (≈ 6 h por día) | **≈ 15 USD** (el límite del objetivo) |
| 100 horas encendido | ≈ 8.47 USD |
| 40 horas encendido | ≈ 3.70 USD |

**Conclusión:** el objetivo de 15 USD se cumple operando el entorno **bajo demanda** (crear, trabajar, destruir). El costo por hora encendido es **0.079 USD**. Eso es lo que justifica la decisión 13 de [decisiones](decisiones.md).

## Desglose por hora encendida

| Concepto | USD/hora | USD/mes si estuviera 24×7 |
|---|---|---|
| ALB (cargo por hora) | 0.0225 | 16.43 |
| ALB (capacidad, 1 LCU) | 0.0080 | 5.84 |
| IP públicas del ALB (2) | 0.0100 | 7.30 |
| EC2 `t3.micro` (1.1 instancias en promedio) | 0.0114 | 8.35 |
| IP pública de EC2 | 0.0055 | 4.02 |
| Disco EBS (8 GB por instancia) | 0.0010 | 0.70 |
| RDS `db.t4g.micro` | 0.0160 | 11.68 |
| RDS almacenamiento (20 GB) | 0.0032 | 2.30 |
| Secrets Manager (3 secretos) | 0.0016 | 1.20 |
| Alarmas de CloudWatch (2) | 0.0003 | 0.20 |
| **Total** | **0.0795** | **58.02** |

Costos fijos que no dependen de las horas: ECR (≈ 0.02 USD) y logs de CloudWatch (≈ 0.50 USD) → **0.52 USD**.

## Tarifas usadas (us-east-1, bajo demanda)

| Recurso | Tarifa | Origen |
|---|---|---|
| ALB | 0.0225 USD por hora + 0.008 USD por LCU-hora | Página de precios de Elastic Load Balancing, consultada en esta sesión a través de varias fuentes |
| IPv4 pública | 0.005 USD por hora | Misma consulta |
| EC2 `t3.micro` Linux | 0.0104 USD por hora (2 vCPU, 1 GiB) | calculator.holori.com |
| RDS `db.t4g.micro` PostgreSQL | 0.016 USD por hora | sparecores.com |
| RDS almacenamiento | 0.115 USD por GB-mes | rapydo.io (guía de precios de RDS) |
| EBS gp3 | 0.08 USD por GB-mes | Tarifa pública conocida; **a confirmar en la calculadora** |
| Secrets Manager | 0.40 USD por secreto al mes | Tarifa pública conocida; **a confirmar en la calculadora** |
| Alarma de CloudWatch | 0.10 USD por alarma al mes | Tarifa pública conocida; **a confirmar en la calculadora** |
| ECR | 0.10 USD por GB-mes | Tarifa pública conocida; **a confirmar en la calculadora** |

## Supuestos

1. Región `us-east-1`, todo bajo demanda, sin descuentos por compromiso.
2. Carga ligera: 1 LCU promedio por hora en el ALB.
3. El grupo de autoescalado tiene en promedio 1.1 instancias (siempre 1, y 2 durante las pruebas de carga).
4. El ALB usa 2 direcciones IPv4 públicas (una por zona) y cada instancia, 1.
5. RDS con 20 GB, una sola zona, sin copias de seguridad adicionales.
6. 1 GB de logs al mes y una imagen de 0.2 GB en ECR.
7. Transferencia de datos hacia internet dentro de la capa gratuita (se espera muy poco tráfico).
8. Sin NAT Gateway (ver decisión 4).
9. Los créditos o el presupuesto del Learner Lab **no** se descuentan: el estimado es el costo real de operar.

## Cómo generar la estimación oficial con la calculadora de AWS

1. Entra a `calculator.aws` y pulsa **Create estimate**. Elige la región **US East (N. Virginia)**.
2. Agrega estos servicios con estos valores:
   - **Amazon EC2:** 1 instancia `t3.micro`, Linux, bajo demanda. Uso: 182 horas al mes. Almacenamiento: 8 GB gp3.
   - **Amazon RDS for PostgreSQL:** `db.t4g.micro`, Single-AZ, bajo demanda. Uso: 182 horas al mes. Almacenamiento: 20 GB de uso general.
   - **Elastic Load Balancing:** 1 Application Load Balancer, 1 GB procesado por hora, 182 horas.
   - **Public IPv4 Address:** 3 direcciones durante 182 horas.
   - **AWS Secrets Manager:** 3 secretos.
   - **Amazon CloudWatch:** 2 alarmas y 1 GB de logs.
   - **Amazon ECR:** 1 GB almacenado.
3. Pulsa **Save and share** y pega el enlace aquí:

   Enlace de la estimación: `[https://calculator.aws/#/estimate?id=9df2262ef24f1a747c49bc6f053f4983e0c21275]`

4. Si el total de la calculadora difiere de este documento, **gana la calculadora**: se actualiza este archivo y se explica la diferencia.
**Diferencia encontrada (2026-12-05):** la calculadora dio un total de **42.48 USD/mes**, mayor a los ~15 USD del escenario de 182 horas. La causa es el Elastic Load Balancing: la calculadora de AWS no permite indicar "horas de uso al mes" para el ALB, así que asume que existe el mes completo (730 horas) y lo cobra en 22.27 USD, en vez de las ~5.55 USD que le corresponderían a 182 horas (0.0305 USD/hora x 182 h). Esta es una limitación conocida de la herramienta, no un error de configuración. El resto de servicios (EC2, RDS, IPs públicas) sí se configuraron con el límite real de 182 horas/mes.

## Costo real (se llena después del despliegue)

| Fecha | Horas encendido | Costo estimado | Costo real | Evidencia |
|---|---|---|---|---|
| 2026-12-05 | ~2 horas (11:06 am a 1:05 pm, con una pausa de ~16 min de destruir/recrear para probar reproducibilidad) | ≈ 0.16 USD (2 h x 0.0795 USD/hora) | El panel del Learner Lab mostro $1.6 de $50 tanto antes como después de la sesion. El contador del Learner Lab no se actualiza en tiempo real (tiene retraso de varias horas), por lo que el gasto real de hoy probablemente no se reflejara hasta mas tarde | evidencias/13_gasto_antes.png, evidencias/14_gasto_despues.png |
