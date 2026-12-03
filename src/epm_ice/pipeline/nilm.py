"""
Desagregación no intrusiva de cargas (NILM híbrido sobre lecturas horarias AMI):
  1. Descomposición aditiva 100% coherente con `cons` (5 usos, error ~0 kWh).
  2. Detección física de señales de electrodomésticos por hogar usando Factor de Potencia (PF),
     corriente pico (ia/ib), energía reactiva inductiva/capacitiva e inyección solar.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd


def _detectar_firmas_hogar(g: pd.DataFrame, base_ref: float) -> tuple[float, list[dict]]:
    """Analiza firmas eléctricas reales (PF, corriente, reactiva, solar) para justificar cargas."""
    q_tot = g["reactive_in"] + g["reactive_cap"]
    s_app = np.sqrt(g["cons"] ** 2 + q_tot ** 2)
    pf_series = np.where(s_app > 0.01, g["cons"] / s_app, 1.0)
    g = g.assign(pf=pf_series, i_max=np.maximum(g["ia"], g["ib"]))

    valid_pf = g[g["cons"] > 0.05]["pf"]
    pf_prom = round(float(valid_pf.mean()), 3) if len(valid_pf) else 1.0

    mad = g[g["hour"].isin([1, 2, 3, 4])]
    rin_mad = float(mad["reactive_in"].median()) if len(mad) else 0.0
    rcap_mad = float(mad["reactive_cap"].median()) if len(mad) else 0.0

    man = g[g["hour"].between(5, 9)]
    ducha_hrs = int(((man["cons"] >= 0.70) & (man["pf"] >= 0.94)).sum())
    i_p99 = float(g["i_max"].quantile(0.99))

    dia = g[g["hour"].between(9, 17)]
    lav_hrs = int(((dia["cons"] >= 0.45) & (dia["reactive_in"] >= 0.12)).sum())

    noc = g[g["hour"].between(18, 23)]
    elec_noc = float(noc["reactive_cap"].mean()) if len(noc) else 0.0
    cons_noc = float(noc["cons"].mean()) if len(noc) else 0.0

    injec_tot = float(g["injec"].sum())

    firmas: list[dict] = []

    if base_ref >= 0.10 or rin_mad >= 0.09:
        firmas.append(
            {
                "equipo": "Nevera / Compresor continuo (carga base elevada)",
                "confianza": "Alta",
                "evidencia": f"Piso 01-04h de {base_ref:.2f} kWh/h y reactiva inductiva nocturna mediana de {rin_mad:.2f} kVArh.",
            }
        )
    else:
        firmas.append(
            {
                "equipo": "Nevera + Standby eficiente",
                "confianza": "Alta",
                "evidencia": f"Piso estable de madrugada de {base_ref:.2f} kWh/h con baja reactiva inductiva ({rin_mad:.2f} kVArh).",
            }
        )

    if ducha_hrs >= 50 or (ducha_hrs >= 15 and i_p99 >= 15.0):
        firmas.append(
            {
                "equipo": "Ducha eléctrica / carga resistiva matutina",
                "confianza": "Alta",
                "evidencia": f"{ducha_hrs} horas en 05-09h con picos >=0.70 kWh y PF resistivo >=0.94 (corriente P99: {i_p99:.1f} A).",
            }
        )
    elif ducha_hrs >= 5:
        firmas.append(
            {
                "equipo": "Carga resistiva moderada en mañana (cafetera/ducha ocasional)",
                "confianza": "Media",
                "evidencia": f"{ducha_hrs} eventos resistivos en 05-09h (PF >=0.94, corriente P99: {i_p99:.1f} A).",
            }
        )

    if lav_hrs >= 150:
        firmas.append(
            {
                "equipo": "Lavadora / motores diurnos frecuentes",
                "confianza": "Alta",
                "evidencia": f"{lav_hrs} horas en 09-17h con consumo >=0.45 kWh y reactiva inductiva >=0.12 kVArh.",
            }
        )
    elif lav_hrs >= 15:
        firmas.append(
            {
                "equipo": "Lavadora / motor diurno moderado",
                "confianza": "Media",
                "evidencia": f"{lav_hrs} horas diurnas con firma inductiva de motor (>=0.12 kVArh).",
            }
        )

    if elec_noc >= 0.025:
        firmas.append(
            {
                "equipo": "Iluminación LED / electrónica capacitiva nocturna",
                "confianza": "Alta",
                "evidencia": f"Reactiva capacitiva media en 18-23h de {elec_noc:.3f} kVArh (consumo medio {cons_noc:.2f} kWh/h).",
            }
        )
    else:
        firmas.append(
            {
                "equipo": "Iluminación y TV nocturna estándar",
                "confianza": "Media",
                "evidencia": f"Consumo medio nocturno (18-23h) de {cons_noc:.2f} kWh/h con PF medio {pf_prom:.2f}.",
            }
        )

    if injec_tot > 0:
        firmas.append(
            {
                "equipo": "Paneles solares + inversor (autogeneración)",
                "confianza": "Confirmada",
                "evidencia": f"Inyección real de {injec_tot:.1f} kWh a la red; reactiva capacitiva en madrugada de {rcap_mad:.2f} kVArh sugiere revisión del inversor.",
            }
        )

    return pf_prom, firmas


def estimar_usos_hogar(consumos: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Descompone `cons` (kWh) por hora en 5 usos aditivos y coherentes con el total,
    y añade detección física de electrodomésticos + Factor de Potencia (PF) por hogar.
    """
    df = consumos.copy()

    madrugada = df[df["hour"].isin([1, 2, 3, 4])]
    base_por_hogar = madrugada.groupby("id_service")["cons"].quantile(0.10).rename("base_ref_kwh")
    df = df.merge(base_por_hogar, on="id_service", how="left")
    df["base_ref_kwh"] = df["base_ref_kwh"].fillna(0.0)

    df["carga_base_kwh"] = np.minimum(df["cons"], df["base_ref_kwh"])
    exceso = np.maximum(0.0, df["cons"] - df["carga_base_kwh"])

    h = df["hour"]
    df["ducha_coccion_manana_kwh"] = np.where(h.between(5, 9), exceso, 0.0)
    df["actividad_diurna_lavado_kwh"] = np.where(h.between(10, 17), exceso, 0.0)
    df["iluminacion_tv_noche_kwh"] = np.where(h.between(18, 23), exceso, 0.0)
    df["otras_madrugada_kwh"] = np.where(h.between(0, 4), exceso, 0.0)

    suma_usos = (
        df["carga_base_kwh"]
        + df["ducha_coccion_manana_kwh"]
        + df["actividad_diurna_lavado_kwh"]
        + df["iluminacion_tv_noche_kwh"]
        + df["otras_madrugada_kwh"]
    )
    df["error_coherencia_kwh"] = np.abs(df["cons"] - suma_usos)

    resumen = (
        df.groupby("id_service")
        .agg(
            cons_total_kwh=("cons", "sum"),
            carga_base_kwh=("carga_base_kwh", "sum"),
            ducha_coccion_manana_kwh=("ducha_coccion_manana_kwh", "sum"),
            actividad_diurna_lavado_kwh=("actividad_diurna_lavado_kwh", "sum"),
            iluminacion_tv_noche_kwh=("iluminacion_tv_noche_kwh", "sum"),
            otras_madrugada_kwh=("otras_madrugada_kwh", "sum"),
            injec_solar_kwh=("injec", "sum"),
            max_error_coherencia=("error_coherencia_kwh", "max"),
        )
        .reset_index()
    )

    for col in [
        "carga_base_kwh",
        "ducha_coccion_manana_kwh",
        "actividad_diurna_lavado_kwh",
        "iluminacion_tv_noche_kwh",
        "otras_madrugada_kwh",
    ]:
        pct_col = col.replace("_kwh", "_pct")
        denom = resumen["cons_total_kwh"].replace(0, np.nan)
        resumen[pct_col] = (resumen[col] / denom * 100).fillna(0.0).round(2)

    pf_map: dict[str, float] = {}
    firmas_map: dict[str, str] = {}
    for hid, grp in df.groupby("id_service"):
        base_ref = float(base_por_hogar.get(hid, 0.0))
        pf_val, firmas = _detectar_firmas_hogar(grp, base_ref)
        pf_map[str(hid)] = pf_val
        firmas_map[str(hid)] = json.dumps(firmas, ensure_ascii=False)

    resumen["pf_promedio"] = resumen["id_service"].map(pf_map)
    resumen["firmas_nilm_json"] = resumen["id_service"].map(firmas_map)

    return df, resumen
