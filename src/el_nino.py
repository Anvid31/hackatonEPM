"""
Simulador de impacto ante el Fenómeno de El Niño:
Cuantifica ahorro en kWh, MW en hora punta (18h-21h) y GWh anuales proyectados a escala EPM.
"""
import pandas as pd


def simular_impacto_el_nino(
    ice_df: pd.DataFrame,
    red_base_pct: float = 0.15,
    red_punta_pct: float = 0.20,
    hogares_escala_epm: int = 100_000,
) -> tuple[pd.DataFrame, dict]:
    """
    Calcula el ahorro potencial por hogar (22 hogares) y su proyección a escala EPM.
    - red_base_pct: % de reducción en carga base (nevera / standby).
    - red_punta_pct: % de recorte/desplazamiento en hora punta (18h-21h).
    - hogares_escala_epm: cantidad de hogares similares estrato 1-3 para proyección.
    """
    df = ice_df[[
        "id_service", "ICE", "arquetipo", "dias_activos",
        "cons_total_kwh", "carga_base_kwh", "cons_punta_kwh",
        "cobro_reactiva_cop",
    ]].copy()

    # Anualización por hogar según sus días activos reales
    factor_anio = 365.0 / df["dias_activos"]
    df["cons_anual_kwh"] = df["cons_total_kwh"] * factor_anio
    df["base_anual_kwh"] = df["carga_base_kwh"] * factor_anio
    df["punta_anual_kwh"] = df["cons_punta_kwh"] * factor_anio

    # Ahorro anual estimado (kWh/año)
    df["ahorro_base_kwh_anio"] = (df["base_anual_kwh"] * red_base_pct).round(1)
    df["ahorro_punta_kwh_anio"] = (df["punta_anual_kwh"] * red_punta_pct).round(1)
    df["ahorro_total_kwh_anio"] = (df["ahorro_base_kwh_anio"] + df["ahorro_punta_kwh_anio"]).round(1)
    df["pct_ahorro_hogar"] = (df["ahorro_total_kwh_anio"] / df["cons_anual_kwh"] * 100).round(2)

    # Potencia promedio en hora punta (4 horas/día: 18h-21h) y kW evitados
    df["demanda_punta_kw"] = (df["cons_punta_kwh"] / df["dias_activos"]) / 4.0
    df["kw_punta_evitados"] = (df["demanda_punta_kw"] * red_punta_pct).round(4)

    # Tarifa promedio aproximada (~765 COP/kWh) para estimar ahorro económico anual
    df["ahorro_cop_anio"] = (df["ahorro_total_kwh_anio"] * 765.0).round(0)

    n = len(df)
    ahorro_22_kwh_anio = float(df["ahorro_total_kwh_anio"].sum())
    kw_punta_22 = float(df["kw_punta_evitados"].sum())

    # Escalado a N hogares EPM
    gwh_anio_escala = (ahorro_22_kwh_anio / n) * hogares_escala_epm / 1_000_000.0
    mw_punta_escala = (kw_punta_22 / n) * hogares_escala_epm / 1_000.0

    resumen = {
        "hogares_piloto": n,
        "ahorro_piloto_kwh_anio": round(ahorro_22_kwh_anio, 1),
        "kw_punta_evitados_piloto": round(kw_punta_22, 3),
        "hogares_escala_epm": hogares_escala_epm,
        "gwh_anio_escala": round(gwh_anio_escala, 2),
        "mw_punta_escala": round(mw_punta_escala, 2),
        "ahorro_promedio_pct": round(float(df["pct_ahorro_hogar"].mean()), 2),
    }
    return df, resumen
