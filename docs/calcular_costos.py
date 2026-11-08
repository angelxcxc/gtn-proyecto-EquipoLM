#!/usr/bin/env python3
"""Cálculo reproducible del costo del escenario (us-east-1, bajo demanda).

Cómo se usa:  python docs/calcular_costos.py
Si un precio cambia, se edita en la sección PRECIOS y se vuelve a correr.
Es una ESTIMACIÓN: el número oficial sale de la calculadora de AWS y de Billing.
"""

# ---------------- PRECIOS (USD, us-east-1) ----------------
P = {
    "alb_hora": 0.0225,            # por ALB-hora
    "alb_lcu_hora": 0.008,         # por LCU-hora
    "ipv4_hora": 0.005,            # por dirección IPv4 pública en uso
    "ec2_t3_micro_hora": 0.0104,   # t3.micro Linux
    "ebs_gb_mes": 0.08,            # gp3 (el lab también permite gp2)
    "rds_t4g_micro_hora": 0.016,   # db.t4g.micro PostgreSQL, una sola AZ
    "rds_gb_mes": 0.115,           # almacenamiento RDS de uso general
    "secreto_mes": 0.40,           # Secrets Manager, por secreto
    "alarma_mes": 0.10,            # alarma estándar de CloudWatch
    "ecr_gb_mes": 0.10,            # almacenamiento en ECR
    "logs_gb": 0.50,               # ingesta de logs en CloudWatch
}

# ---------------- SUPUESTOS ----------------
S = {
    "horas_mes": 730,
    "lcu_promedio": 1.0,           # carga ligera: 1 LCU por hora (prudente)
    "alb_ips": 2,                  # el ALB usa una IP pública por zona (2 zonas)
    "instancias_promedio": 1.1,    # mínimo 1, máximo 2 durante las pruebas de carga
    "ebs_gb_por_instancia": 8,
    "rds_gb": 20,
    "secretos": 3,                 # clave de la BD, secreto JWT y clave del administrador
    "alarmas": 2,                  # las 2 que crea el autoescalado por CPU
    "ecr_gb": 0.2,
    "logs_gb": 1,
    "presupuesto": 15.0,
}

H = S["horas_mes"]
n = S["instancias_promedio"]

# costo POR HORA de tener el stack encendido (lo que se prorratea por tiempo)
lineas = [
    ("ALB (hora)",                         P["alb_hora"]),
    ("ALB (LCU)",                          P["alb_lcu_hora"] * S["lcu_promedio"]),
    ("IPv4 públicas del ALB",              P["ipv4_hora"] * S["alb_ips"]),
    ("EC2 t3.micro",                       P["ec2_t3_micro_hora"] * n),
    ("IPv4 pública de EC2",                P["ipv4_hora"] * n),
    ("EBS (disco de EC2)",                 P["ebs_gb_mes"] * S["ebs_gb_por_instancia"] * n / H),
    ("RDS db.t4g.micro",                   P["rds_t4g_micro_hora"]),
    ("RDS almacenamiento",                 P["rds_gb_mes"] * S["rds_gb"] / H),
    ("Secrets Manager",                    P["secreto_mes"] * S["secretos"] / H),
    ("Alarmas CloudWatch",                 P["alarma_mes"] * S["alarmas"] / H),
]
por_hora = sum(v for _, v in lineas)

# costos fijos que no dependen de las horas encendidas
fijos = [
    ("ECR (imagen guardada)", P["ecr_gb_mes"] * S["ecr_gb"]),
    ("Logs de CloudWatch",    P["logs_gb"] * S["logs_gb"]),
]
total_fijos = sum(v for _, v in fijos)

if __name__ == "__main__":
    print(f"{'Concepto':32s} {'USD/hora':>10s} {'USD/mes 24x7':>14s}")
    for nombre, v in lineas:
        print(f"{nombre:32s} {v:10.5f} {v*H:14.2f}")
    print(f"{'TOTAL por hora encendido':32s} {por_hora:10.5f} {por_hora*H:14.2f}")
    print()
    for nombre, v in fijos:
        print(f"{nombre:32s} {'':>10s} {v:14.2f}")
    print(f"{'TOTAL fijos':32s} {'':>10s} {total_fijos:14.2f}")
    print()
    print(f"Mes completo encendido 24x7 ({H} h): USD {por_hora*H + total_fijos:.2f}")
    horas_max = (S["presupuesto"] - total_fijos) / por_hora
    print(f"Horas encendidas que caben en USD {S['presupuesto']:.0f}: {horas_max:.0f} h/mes "
          f"(~{horas_max/30:.1f} h por día en un mes de 30 días)")
    for horas in (40, 100, 150, 180):
        print(f"  {horas:4d} h encendido -> USD {por_hora*horas + total_fijos:6.2f}")
