"""Orquestador del pipeline completo: ETL -> NILM -> ICE -> El Niño -> Forecast -> Recomendador -> DB + outputs/."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

from epm_ice.config import Settings, get_settings
from epm_ice.infrastructure.database import create_db_engine, create_session_factory, init_db
from epm_ice.infrastructure.repository import ICERepository
from epm_ice.pipeline.el_nino import simular_impacto_el_nino
from epm_ice.pipeline.etl import cargar_tablas, desglosar_conceptos, resumen_pagos_facturas
from epm_ice.pipeline.forecasting import (
    calcular_estacionalidad_y_correlaciones,
    evaluar_modelo_predictivo,
)
from epm_ice.pipeline.ice import calcular_ice
from epm_ice.pipeline.nilm import estimar_usos_hogar
from epm_ice.pipeline.recomendador import NUEVOS_NEGOCIOS, recomendar_portafolio

logger = logging.getLogger(__name__)


@dataclass
class PipelineRunSummary:
    hogares_procesados: int
    max_error_coherencia_nilm: float
    arquetipos: dict[str, int]
    forecast_resumen: dict[str, Any]
    el_nino_resumen: dict[str, Any]
    database_url: str


def run_pipeline(
    settings: Settings | None = None,
    export_files: bool = True,
    persist_db: bool = True,
) -> PipelineRunSummary:
    """Ejecuta el pipeline analítico de punta a punta y persiste en SQLite + CSV/JSON."""
    cfg = settings or get_settings()
    cfg.output_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Cargando tablas desde %s", cfg.data_dir)
    tablas = cargar_tablas(data_dir=cfg.data_dir, portfolio_path=cfg.portfolio_path)
    conceptos = desglosar_conceptos(tablas["facturas"])
    pagos = resumen_pagos_facturas(tablas["facturas"])

    consumos_nilm, nilm_resumen = estimar_usos_hogar(tablas["consumos"])
    ice_df = calcular_ice(
        consumos_nilm,
        nilm_resumen,
        pagos,
        tablas["mora_hogar"],
        conceptos,
        weights=cfg.weights,
    )
    nino_df, nino_resumen = simular_impacto_el_nino(
        ice_df, tarifa_cop_kwh=cfg.tarifa_promedio_cop_kwh
    )
    rec_df = recomendar_portafolio(ice_df, tablas["portafolio"])
    pred_df, pred_resumen, pred_detalle = evaluar_modelo_predictivo(
        consumos_nilm, dias_test=cfg.dias_test_forecast, retornar_detalle=True
    )
    mensual_df, corr_df = calcular_estacionalidad_y_correlaciones(consumos_nilm, ice_df)

    rec_save = rec_df.copy()
    rec_save["propensiones_json"] = rec_save["propensiones_json"].apply(
        lambda d: json.dumps(d, ensure_ascii=False)
    )

    maestra = (
        ice_df.merge(
            nino_df[
                [
                    "id_service",
                    "ahorro_total_kwh_anio",
                    "pct_ahorro_hogar",
                    "kw_punta_evitados",
                    "ahorro_cop_anio",
                ]
            ],
            on="id_service",
        )
        .merge(pred_df, on="id_service", how="left")
        .merge(rec_save, on="id_service")
    )

    curvas = (
        consumos_nilm.groupby(["id_service", "hour"])["cons"]
        .mean()
        .unstack(fill_value=0)
        .round(4)
    )

    if persist_db:
        engine = create_db_engine(cfg.database_url)
        init_db(engine)
        session_factory = create_session_factory(engine)
        with session_factory() as session:
            repo = ICERepository(session)
            repo.save_pipeline_snapshot(
                maestra=maestra,
                curvas=curvas,
                mensual_df=mensual_df,
                corr_df=corr_df,
                pred_detalle=pred_detalle,
                pred_resumen=pred_resumen,
                nino_resumen=nino_resumen,
                portafolio_df=tablas["portafolio"],
                nuevos_negocios=NUEVOS_NEGOCIOS,
            )
        engine.dispose()
        logger.info("Snapshot persistido en DB: %s", cfg.database_url)

    if export_files:
        maestra.to_csv(cfg.output_dir / "tabla_ice_22_hogares.csv", index=False)
        curvas.to_csv(cfg.output_dir / "curvas_horarias_22_hogares.csv")
        mensual_df.to_csv(cfg.output_dir / "estacionalidad_mensual.csv", index=False)
        corr_df.to_csv(cfg.output_dir / "correlaciones_ice.csv")
        pred_detalle.to_csv(cfg.output_dir / "forecast_30d_detalle.csv", index=False)

        (cfg.output_dir / "resumen_el_nino.json").write_text(
            json.dumps(nino_resumen, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (cfg.output_dir / "resumen_forecast.json").write_text(
            json.dumps(pred_resumen, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (cfg.output_dir / "nuevos_negocios.json").write_text(
            json.dumps(NUEVOS_NEGOCIOS, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    return PipelineRunSummary(
        hogares_procesados=len(maestra),
        max_error_coherencia_nilm=float(nilm_resumen["max_error_coherencia"].max()),
        arquetipos=maestra["arquetipo"].value_counts().to_dict(),
        forecast_resumen=pred_resumen,
        el_nino_resumen=nino_resumen,
        database_url=cfg.database_url,
    )
