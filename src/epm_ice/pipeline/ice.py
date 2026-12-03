"""
Cálculo del Índice de Comportamiento Energético (ICE, 0-100), segmentación,
Zona de Eficiencia (Opower), Explicador de Factura y Alertas de Anomalías (Bidgely).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from epm_ice.config import ICEWeights


def _minmax_inv(s: pd.Series) -> pd.Series:
    rng = s.max() - s.min()
    if rng == 0:
        return pd.Series(100.0, index=s.index)
    return 100.0 * (s.max() - s) / rng


def _escala_inversa(s: pd.Series, optimo: float, critico: float) -> pd.Series:
    return np.clip(100.0 * (critico - s) / (critico - optimo), 0.0, 100.0)


def _escala_directa(s: pd.Series, critico: float, optimo: float) -> pd.Series:
    return np.clip(100.0 * (s - critico) / (optimo - critico), 0.0, 100.0)


def _kmeans_numpy(X: np.ndarray, k: int = 4, seed: int = 42, iters: int = 50) -> np.ndarray:
    n_samples = len(X)
    k_eff = min(k, max(1, n_samples))
    rng = np.random.default_rng(seed)
    idx = rng.choice(n_samples, size=k_eff, replace=False)
    centroids = X[idx].copy()
    labels = np.zeros(n_samples, dtype=int)
    for _ in range(iters):
        dists = np.linalg.norm(X[:, None, :] - centroids[None, :, :], axis=2)
        new_labels = np.argmin(dists, axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for c in range(k_eff):
            mask = labels == c
            if mask.any():
                centroids[c] = X[mask].mean(axis=0)
    return labels


def _asignar_arquetipo(row: pd.Series, med_cons: float, med_punta: float) -> str:
    if row["injec_solar_kwh"] > 0:
        return "Prosumidor / Alerta Reactiva y Mora"
    if row["facturas_mora"] >= 2 or row["max_dias_mora"] >= 90:
        return "Vulnerable en Mora"
    if row["cons_diario_prom"] >= med_cons and row["pct_punta"] >= med_punta:
        return "Alto Consumo en Punta"
    if row["cons_diario_prom"] >= med_cons:
        return "Alto Consumo Base"
    return "Eficiente / Estable"


def _detectar_anomalias_recientes(consumos: pd.DataFrame) -> pd.DataFrame:
    max_dt = consumos["dt"].max()
    corte = max_dt - pd.Timedelta(days=30)
    reciente = consumos[consumos["dt"] > corte]
    previo = consumos[consumos["dt"] <= corte]

    r_agg = reciente.groupby("id_service").agg(cons_30d=("cons", "mean"), reac_30d=("reactive_ex", "mean"))
    p_agg = previo.groupby("id_service").agg(cons_prev=("cons", "mean"), reac_prev=("reactive_ex", "mean"))
    m = r_agg.join(p_agg, how="outer").fillna(0).reset_index()
    m["delta_cons_30d_pct"] = np.where(
        m["cons_prev"] > 0, ((m["cons_30d"] - m["cons_prev"]) / m["cons_prev"]) * 100, 0.0
    ).round(1)
    m["delta_reac_30d_pct"] = np.where(
        m["reac_prev"] > 0, ((m["reac_30d"] - m["reac_prev"]) / m["reac_prev"]) * 100, 0.0
    ).round(1)
    return m[["id_service", "delta_cons_30d_pct", "delta_reac_30d_pct"]]


def calcular_ice(
    consumos: pd.DataFrame,
    nilm_resumen: pd.DataFrame,
    pagos_resumen: pd.DataFrame,
    mora_hogar: pd.DataFrame,
    conceptos: pd.DataFrame,
    weights: ICEWeights | None = None,
) -> pd.DataFrame:
    """Construye la tabla maestra de indicadores, ICE (0-100), Zona de Eficiencia y Explicador."""
    w = weights or ICEWeights()

    diario = consumos.groupby(["id_service", "date_only"])["cons"].sum().reset_index()
    estab = (
        diario.groupby("id_service")["cons"]
        .agg(cons_diario_prom="mean", cons_diario_std="std", dias_activos="count")
        .reset_index()
    )
    estab["cons_diario_std"] = estab["cons_diario_std"].fillna(0.0)
    estab["cv_diario"] = np.where(
        estab["cons_diario_prom"] > 0, estab["cons_diario_std"] / estab["cons_diario_prom"], 0.0
    )

    punta = (
        consumos[consumos["hour"].isin([18, 19, 20, 21])]
        .groupby("id_service")["cons"]
        .sum()
        .rename("cons_punta_kwh")
    )

    reac = (
        consumos.groupby("id_service")
        .agg(
            reactive_ex_total=("reactive_ex", "sum"),
            horas_sin_voltaje=("va", lambda s: int((s == 0).sum())),
            vb_mean=("vb", lambda s: float(s[s > 0].mean()) if (s > 0).any() else 0.0),
        )
        .reset_index()
    )
    volt_valido = (
        consumos[consumos["va"] > 0]
        .groupby("id_service")["va"]
        .agg(va_mean="mean", va_std="std")
        .reset_index()
    )
    reac = reac.merge(volt_valido, on="id_service", how="left")
    reac["va_mean"] = reac["va_mean"].fillna(0).round(2)
    reac["va_std"] = reac["va_std"].fillna(0).round(2)
    reac["tipo_conexion"] = np.where(reac["vb_mean"] < 10, "Monofásica 220V", "Bifásica 120V")
    v_nom = np.where(reac["vb_mean"] < 10, 220.0, 120.0)
    reac["desv_voltaje_pct"] = (np.abs(reac["va_mean"] - v_nom) / v_nom * 100).round(2)

    if len(mora_hogar):
        mora_agg = (
            mora_hogar.groupby("id_service")
            .agg(facturas_mora=("id_bill", "count"), max_dias_mora=("days", "max"))
            .reset_index()
        )
    else:
        mora_agg = pd.DataFrame(columns=["id_service", "facturas_mora", "max_dias_mora"])

    def _sum_concept(nombre: str, out_col: str) -> pd.DataFrame:
        if len(conceptos) == 0:
            return pd.DataFrame(columns=["id_service", out_col])
        return (
            conceptos[conceptos["concept"] == nombre]
            .groupby("id_service")["total"]
            .sum()
            .rename(out_col)
            .reset_index()
        )

    ea_cop = _sum_concept("Energía activa", "energia_activa_cop")
    sub_cop = _sum_concept("Subsidios", "subsidios_cop")
    reac_cop = _sum_concept("Energía reactiva en exceso", "cobro_reactiva_cop")
    alumb_cop = _sum_concept("Alumbrado público", "alumbrado_cop")
    mora_cop = _sum_concept("Intereses mora", "intereses_mora_cop")

    anomalias = _detectar_anomalias_recientes(consumos)

    df = (
        nilm_resumen.merge(estab, on="id_service", how="left")
        .merge(punta, on="id_service", how="left")
        .merge(reac, on="id_service", how="left")
        .merge(pagos_resumen, on="id_service", how="left")
        .merge(mora_agg, on="id_service", how="left")
        .merge(ea_cop, on="id_service", how="left")
        .merge(sub_cop, on="id_service", how="left")
        .merge(reac_cop, on="id_service", how="left")
        .merge(alumb_cop, on="id_service", how="left")
        .merge(mora_cop, on="id_service", how="left")
        .merge(anomalias, on="id_service", how="left")
    )

    for col in [
        "cons_punta_kwh",
        "facturas_mora",
        "max_dias_mora",
        "energia_activa_cop",
        "subsidios_cop",
        "cobro_reactiva_cop",
        "alumbrado_cop",
        "intereses_mora_cop",
        "delta_cons_30d_pct",
        "delta_reac_30d_pct",
    ]:
        df[col] = df[col].fillna(0)

    denom_total = df["cons_total_kwh"].replace(0, np.nan)
    df["pct_punta"] = (df["cons_punta_kwh"] / denom_total * 100).fillna(0.0).round(2)
    df["ratio_reactiva_cons"] = (df["reactive_ex_total"] / denom_total).fillna(0.0).round(4)

    # 5 Sub-índices normativos (0-100)
    s_cons_dia = _escala_inversa(df["cons_diario_prom"], optimo=3.5, critico=8.5)
    s_base_pct = _escala_inversa(df["carga_base_pct"], optimo=20.0, critico=65.0)
    df["score_eficiencia_base"] = (0.5 * s_base_pct + 0.5 * s_cons_dia).round(1)

    df["score_gestion_punta"] = _escala_inversa(df["pct_punta"], optimo=17.0, critico=32.0).round(1)

    s_pf = _escala_directa(df["pf_promedio"], critico=0.75, optimo=0.96)
    s_reac = _escala_inversa(df["ratio_reactiva_cons"], optimo=0.02, critico=0.35)
    df["score_calidad_electrica"] = (0.5 * s_pf + 0.5 * s_reac).round(1)

    penal_mora = np.clip(df["max_dias_mora"] / 365.0, 0, 1) * 50.0
    score_pago = (df["pct_pagadas"] * 85.0 + df["pct_pse"] * 15.0 - penal_mora).clip(0, 100)
    df["score_salud_pago"] = score_pago.round(1)

    solar_bonus = np.where(df["injec_solar_kwh"] > 0, 15.0, 0.0)
    s_cv = _escala_inversa(df["cv_diario"], optimo=0.15, critico=0.60)
    df["score_estabilidad_solar"] = (s_cv * 0.85 + solar_bonus).clip(0, 100).round(1)

    df["ICE"] = (
        w.eficiencia_base * df["score_eficiencia_base"]
        + w.gestion_punta * df["score_gestion_punta"]
        + w.calidad_electrica * df["score_calidad_electrica"]
        + w.salud_pago * df["score_salud_pago"]
        + w.estabilidad_solar * df["score_estabilidad_solar"]
    ).round(1)

    df["categoria_ice"] = pd.cut(
        df["ICE"],
        bins=[-1, 49.9, 64.9, 79.9, 100],
        labels=["Crítico", "Por mejorar", "Moderado", "Eficiente"],
    ).astype(str)

    df["calificacion_letra"] = pd.cut(
        df["ICE"],
        bins=[-1, 49.9, 64.9, 79.9, 100],
        labels=["D", "C", "B", "A"],
    ).astype(str)

    feat_cols = ["cons_diario_prom", "pct_punta", "ratio_reactiva_cons", "score_salud_pago"]
    X = df[feat_cols].to_numpy(dtype=float)
    X_std = (X - X.mean(axis=0)) / np.where(X.std(axis=0) == 0, 1, X.std(axis=0))
    df["cluster_id"] = _kmeans_numpy(X_std, k=4, seed=42)

    med_cons = float(df["cons_diario_prom"].median())
    med_punta = float(df["pct_punta"].median())
    df["arquetipo"] = df.apply(_asignar_arquetipo, axis=1, med_cons=med_cons, med_punta=med_punta)

    top20_ref = df.groupby("tipo_conexion")["cons_diario_prom"].transform(lambda s: s.quantile(0.20))
    df["meta_zona_eficiencia_kwh_dia"] = top20_ref.round(2)
    exceso_dia = np.maximum(0.0, df["cons_diario_prom"] - df["meta_zona_eficiencia_kwh_dia"])
    df["ahorro_zona_eficiencia_kwh_anio"] = (exceso_dia * 365.0).round(1)

    df["fragilidad_red_score"] = (
        0.5 * (100 - _minmax_inv(df["desv_voltaje_pct"]))
        + 0.5 * (100 - _minmax_inv(df["ratio_reactiva_cons"]))
    ).round(1)
    df["riesgo_mora_pct"] = np.clip(
        df["facturas_mora"] * 18 + (df["max_dias_mora"] / 450.0) * 45 + (1 - df["pct_pagadas"]) * 35,
        0,
        99,
    ).round(0)

    def _alerta(r: pd.Series) -> str:
        msgs = []
        if r["delta_cons_30d_pct"] >= 15.0:
            msgs.append(f"Consumo subió +{r['delta_cons_30d_pct']}% últimos 30 días")
        elif r["delta_cons_30d_pct"] <= -40.0:
            msgs.append(f"Consumo cayó {r['delta_cons_30d_pct']}% últimos 30 días (posible desocupación/fallo)")
        if r["delta_reac_30d_pct"] >= 20.0:
            msgs.append(f"Reactiva subió +{r['delta_reac_30d_pct']}% últimos 30 días")
        if r["facturas_mora"] > 0:
            msgs.append(f"{int(r['facturas_mora'])} factura(s) en mora (máx {int(r['max_dias_mora'])}d)")
        if r["horas_sin_voltaje"] >= 250:
            msgs.append(f"{int(r['horas_sin_voltaje'])}h con voltaje Va=0")
        return " | ".join(msgs) if msgs else "Sin anomalías críticas recientes"

    df["alerta_proactiva"] = df.apply(_alerta, axis=1)

    df = df.sort_values("ICE", ascending=False).reset_index(drop=True)
    df["ranking_ice"] = np.arange(1, len(df) + 1)
    return df
