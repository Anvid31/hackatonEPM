"""
Ejecuta el pipeline completo del MVP (ETL -> NILM -> ICE -> El Niño -> Forecast -> Recomendador)
y exporta todos los resultados agregados a outputs/.
"""
import json
from pathlib import Path
from src.etl import cargar_tablas, desglosar_conceptos, resumen_pagos_facturas
from src.nilm import estimar_usos_hogar
from src.ice import calcular_ice
from src.el_nino import simular_impacto_el_nino
from src.recomendador import recomendar_portafolio, NUEVOS_NEGOCIOS
from src.forecasting import evaluar_modelo_predictivo, calcular_estacionalidad_y_correlaciones

OUT_DIR = Path("outputs")


def main():
    OUT_DIR.mkdir(exist_ok=True)
    tablas = cargar_tablas()
    conceptos = desglosar_conceptos(tablas["facturas"])
    pagos = resumen_pagos_facturas(tablas["facturas"])

    consumos_nilm, nilm_resumen = estimar_usos_hogar(tablas["consumos"])
    ice_df = calcular_ice(
        consumos_nilm, nilm_resumen, pagos, tablas["mora_hogar"], conceptos
    )
    nino_df, nino_resumen = simular_impacto_el_nino(ice_df)
    rec_df = recomendar_portafolio(ice_df, tablas["portafolio"])
    pred_df, pred_resumen, pred_detalle = evaluar_modelo_predictivo(consumos_nilm, retornar_detalle=True)
    mensual_df, corr_df = calcular_estacionalidad_y_correlaciones(consumos_nilm, ice_df)

    # Serializar propensiones_json como string JSON para CSV limpio
    rec_save = rec_df.copy()
    rec_save["propensiones_json"] = rec_save["propensiones_json"].apply(
        lambda d: json.dumps(d, ensure_ascii=False)
    )

    maestra = (
        ice_df.merge(
            nino_df[["id_service", "ahorro_total_kwh_anio", "pct_ahorro_hogar", "kw_punta_evitados", "ahorro_cop_anio"]],
            on="id_service",
        )
        .merge(pred_df, on="id_service", how="left")
        .merge(rec_save, on="id_service")
    )

    maestra.to_csv(OUT_DIR / "tabla_ice_22_hogares.csv", index=False)

    curvas = (
        consumos_nilm.groupby(["id_service", "hour"])["cons"]
        .mean()
        .unstack(fill_value=0)
        .round(4)
    )
    curvas.to_csv(OUT_DIR / "curvas_horarias_22_hogares.csv")
    mensual_df.to_csv(OUT_DIR / "estacionalidad_mensual.csv", index=False)
    corr_df.to_csv(OUT_DIR / "correlaciones_ice.csv")
    pred_detalle.to_csv(OUT_DIR / "forecast_30d_detalle.csv", index=False)

    with open(OUT_DIR / "resumen_el_nino.json", "w", encoding="utf-8") as f:
        json.dump(nino_resumen, f, ensure_ascii=False, indent=2)

    with open(OUT_DIR / "resumen_forecast.json", "w", encoding="utf-8") as f:
        json.dump(pred_resumen, f, ensure_ascii=False, indent=2)

    with open(OUT_DIR / "nuevos_negocios.json", "w", encoding="utf-8") as f:
        json.dump(NUEVOS_NEGOCIOS, f, ensure_ascii=False, indent=2)

    print("Max error coherencia NILM (kWh):", float(nilm_resumen["max_error_coherencia"].max()))
    print("Arquetipos:", maestra["arquetipo"].value_counts().to_dict())
    print("Forecast resumen:", pred_resumen)
    print("El Niño resumen:", nino_resumen)


if __name__ == "__main__":
    main()
