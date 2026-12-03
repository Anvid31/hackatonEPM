"""
Motor de recomendación de Portafolio EPM (con Propensity Scoring 0-100%)
y propuesta de Nuevos Negocios basados en el ICE.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

NUEVOS_NEGOCIOS: list[dict[str, str]] = [
    {
        "codigo": "REACTIVA_CERO",
        "nombre": "Bono Reactiva Cero (Micro-corrector de Factor de Potencia)",
        "dirigido_a": "Hogares con cobros recurrentes de energía reactiva en exceso (ej. H15, H09, H20).",
        "propuesta_valor": (
            "Instalación financiada en la factura de un supresor/corrector residencial o revisión de "
            "inversor solar vía EPM a tu puerta. El ahorro en multas de reactiva paga el servicio en <6 meses."
        ),
    },
    {
        "codigo": "PREPAGO_FLEX_NINO",
        "nombre": "Prepago Inteligente + Alerta El Niño",
        "dirigido_a": "Hogares con mora recurrente (>30 días) y alta carga base.",
        "propuesta_valor": (
            "Transición asistida a Energía Prepago sin corte traumático, combinada con bonos de kWh gratis "
            "si el hogar reduce su consumo en hora punta (18h-21h) durante alertas de El Niño."
        ),
    },
    {
        "codigo": "VPP_ESTRATO_123",
        "nombre": "Comunidad Solar & Respuesta de la Demanda (VPP Barrial)",
        "dirigido_a": "Hogares de alto consumo en punta sin techo apto o sin capital para paneles.",
        "propuesta_valor": (
            "Suscripción a energía solar comunitaria con tarifa diferencial en horas valle y retos "
            "semanales de desplazamiento de lavado/planchado fuera de las 18h-21h."
        ),
    },
]


def _calcular_propensiones(r: pd.Series) -> dict[str, int]:
    p_eficiencia = int(np.clip(35 + (100 - r["score_eficiencia_base"]) * 0.65, 10, 99))
    p_solar = int(np.clip(20 + (r["cons_diario_prom"] / 8.0) * 65 - (40 if r["injec_solar_kwh"] > 0 else 0), 5, 95))
    p_vpp = int(np.clip(30 + (100 - r["score_gestion_punta"]) * 0.65, 15, 98))
    p_baterias = int(np.clip(95 if r["injec_solar_kwh"] > 0 else 15 + (r["pct_punta"] * 1.4), 10, 98))
    p_puerta = int(np.clip(20 + min(r["cobro_reactiva_cop"] / 5000.0, 75), 10, 99))
    p_prepago = int(np.clip(10 + r["facturas_mora"] * 18 + min(r["max_dias_mora"] / 5.0, 45), 5, 99))
    return {
        "EFICIENCIA": p_eficiencia,
        "SOLAR": p_solar,
        "SOLAR_COMUNITARIA": p_vpp,
        "SOLAR_BATERIAS": p_baterias,
        "EPM_A_TU_PUERTA": p_puerta,
        "PREPAGO": p_prepago,
    }


def recomendar_portafolio(ice_df: pd.DataFrame, portafolio: pd.DataFrame) -> pd.DataFrame:
    """Asigna producto principal, secundario, matriz de propensión (0-100%) y nuevo negocio."""
    prod_map = portafolio.set_index("codigo")["producto"].to_dict()
    recomendaciones: list[dict] = []

    for _, r in ice_df.iterrows():
        props = _calcular_propensiones(r)
        ranking = sorted(props.items(), key=lambda x: x[1], reverse=True)
        principal = ranking[0][0]
        secundario = ranking[1][0]

        if r["cobro_reactiva_cop"] >= 150_000 or r["injec_solar_kwh"] > 0:
            nuevo_neg = "REACTIVA_CERO"
        elif r["facturas_mora"] >= 2 or r["max_dias_mora"] >= 60:
            nuevo_neg = "PREPAGO_FLEX_NINO"
        else:
            nuevo_neg = "VPP_ESTRATO_123"

        justificacion = (
            f"Afinidad top: {prod_map.get(principal, principal)} ({props[principal]}%) "
            f"y {prod_map.get(secundario, secundario)} ({props[secundario]}%). "
            f"Consumo {r['cons_diario_prom']:.2f} kWh/día ({r['pct_punta']:.1f}% en punta), "
            f"reactiva facturada ${r['cobro_reactiva_cop']:,.0f} COP."
        )

        recomendaciones.append(
            {
                "id_service": r["id_service"],
                "producto_principal_cod": principal,
                "producto_principal": prod_map.get(principal, principal),
                "propension_principal_pct": props[principal],
                "producto_secundario_cod": secundario,
                "producto_secundario": prod_map.get(secundario, secundario),
                "propension_secundario_pct": props[secundario],
                "propensiones_json": props,
                "nuevo_negocio_sugerido": nuevo_neg,
                "justificacion_comercial": justificacion,
            }
        )

    return pd.DataFrame(recomendaciones)
