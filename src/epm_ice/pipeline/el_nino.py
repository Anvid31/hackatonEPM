"""
Simulador de impacto ante el Fenómeno de El Niño:
Cuantifica ahorro en kWh, MW en hora punta (18h-21h) y GWh anuales proyectados a escala EPM.
"""
from __future__ import annotations

import pandas as pd


def simular_impacto_el_nino(
    ice_df: pd.DataFrame,
    red_base_pct: float = 0.15,
    red_punta_pct: float = 0.20,
    hogares_escala_epm: int = 100_000,
    tarifa_cop_kwh: float = 765.0,
) -> tuple[pd.DataFrame, dict]:
    """Calcula el ahorro potencial por hogar y su proyección a escala EPM."""
    df = ice_df[
        [
            "id_service",
            "ICE",
            "arquetipo",
            "dias_activos",
            "cons_total_kwh",
            "carga_base_kwh",
            "cons_punta_kwh",
            "cobro_reactiva_cop",
        ]
    ].copy()

    factor_anio = 365.0 / df["dias_activos"].clip(lower=1)
    df["cons_anual_kwh"] = df["cons_total_kwh"] * factor_anio
    df["base_anual_kwh"] = df["carga_base_kwh"] * factor_anio
    df["punta_anual_kwh"] = df["cons_punta_kwh"] * factor_anio

    df["ahorro_base_kwh_anio"] = (df["base_anual_kwh"] * red_base_pct).round(1)
    df["ahorro_punta_kwh_anio"] = (df["punta_anual_kwh"] * red_punta_pct).round(1)
    df["ahorro_total_kwh_anio"] = (df["ahorro_base_kwh_anio"] + df["ahorro_punta_kwh_anio"]).round(1)
    df["pct_ahorro_hogar"] = (
        df["ahorro_total_kwh_anio"] / df["cons_anual_kwh"].replace(0, 1) * 100
    ).round(2)

    df["demanda_punta_kw"] = (df["cons_punta_kwh"] / df["dias_activos"].clip(lower=1)) / 4.0
    df["kw_punta_evitados"] = (df["demanda_punta_kw"] * red_punta_pct).round(4)
    df["ahorro_cop_anio"] = (df["ahorro_total_kwh_anio"] * tarifa_cop_kwh).round(0)

    n = max(len(df), 1)
    ahorro_piloto_kwh = float(df["ahorro_total_kwh_anio"].sum())
    kw_punta_piloto = float(df["kw_punta_evitados"].sum())

    gwh_anio_escala = (ahorro_piloto_kwh / n) * hogares_escala_epm / 1_000_000.0
    mw_punta_escala = (kw_punta_piloto / n) * hogares_escala_epm / 1_000.0

    resumen = {
        "hogares_piloto": len(df),
        "ahorro_piloto_kwh_anio": round(ahorro_piloto_kwh, 1),
        "kw_punta_evitados_piloto": round(kw_punta_piloto, 3),
        "hogares_escala_epm": hogares_escala_epm,
        "gwh_anio_escala": round(gwh_anio_escala, 2),
        "mw_punta_escala": round(mw_punta_escala, 2),
        "ahorro_promedio_pct": round(float(df["pct_ahorro_hogar"].mean()), 2),
        "ahorro_piloto_cop_anio": round(ahorro_piloto_kwh * tarifa_cop_kwh, 0),
    }
    return df, resumen
