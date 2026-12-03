"""Fixtures compartidas de pytest: dataset sintético realista + SQLite en memoria."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from epm_ice.api.app import create_app
from epm_ice.config import Settings
from epm_ice.infrastructure.database import create_db_engine, create_session_factory, init_db
from epm_ice.infrastructure.repository import ICERepository
from epm_ice.pipeline.el_nino import simular_impacto_el_nino
from epm_ice.pipeline.etl import asignar_franja, desglosar_conceptos, resumen_pagos_facturas
from epm_ice.pipeline.forecasting import (
    calcular_estacionalidad_y_correlaciones,
    evaluar_modelo_predictivo,
)
from epm_ice.pipeline.ice import calcular_ice
from epm_ice.pipeline.nilm import estimar_usos_hogar
from epm_ice.pipeline.recomendador import NUEVOS_NEGOCIOS, recomendar_portafolio


@pytest.fixture(scope="session")
def synthetic_tables() -> dict[str, pd.DataFrame]:
    """Genera 4 hogares sintéticos con 50 días de lecturas horarias (sin tocar datos/ reales)."""
    rng = np.random.default_rng(123)
    dates = pd.date_range("2026-07-01", periods=50 * 24, freq="h")
    rows = []
    profiles = [
        ("H01", 0.12, 0.45, 0.0, 120.0),
        ("H02", 0.25, 0.90, 0.0, 0.0),
        ("H03", 0.18, 0.65, 0.3, 120.0),
        ("H04", 0.08, 0.30, 0.0, 120.0),
    ]
    for hid, base, peak_amp, solar, vb_val in profiles:
        for dt in dates:
            h = dt.hour
            extra = peak_amp if 18 <= h <= 21 else (0.35 if 6 <= h <= 8 else 0.15)
            cons = max(0.02, base + extra * float(rng.uniform(0.7, 1.3)))
            injec = solar if (solar > 0 and 10 <= h <= 15) else 0.0
            rows.append(
                {
                    "id_service": hid,
                    "date": dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "cons": round(cons, 4),
                    "injec": injec,
                    "reactive_in": round(cons * 0.15, 4),
                    "reactive_cap": round(cons * 0.03, 4),
                    "reactive_ex": round(cons * 0.05 if hid == "H02" else 0.0, 4),
                    "va": 220.0 if vb_val == 0 else 120.5,
                    "vb": vb_val,
                    "ia": round(cons * 4.0, 2),
                    "ib": round(cons * 2.0, 2) if vb_val > 0 else 0.0,
                }
            )
    consumos = pd.DataFrame(rows)
    consumos["dt"] = pd.to_datetime(consumos["date"])
    consumos["hour"] = consumos["dt"].dt.hour
    consumos["date_only"] = consumos["dt"].dt.date
    consumos["month"] = consumos["dt"].dt.to_period("M").astype(str)
    consumos["dow"] = consumos["dt"].dt.dayofweek
    consumos["is_weekend"] = consumos["dow"] >= 5
    consumos["franja"] = consumos["hour"].map(asignar_franja)
    consumos["tipo_conexion"] = consumos["vb"].apply(
        lambda v: "Monofásica 220V" if v == 0 else "Bifásica 120V"
    )

    # Facturas con conceptos triplicados (3x) para probar la deduplicación del ETL
    concepto_base = [
        {"concept": "Energía activa", "quantity": 120, "unit_value": 765, "total": 91800, "asic_code": "EA"},
        {"concept": "Subsidios", "quantity": 1, "unit_value": -30000, "total": -30000, "asic_code": "SUB"},
        {"concept": "Energía reactiva en exceso", "quantity": 10, "unit_value": 765, "total": 7650, "asic_code": "RE"},
    ]
    facturas = pd.DataFrame(
        [
            {
                "id_service": hid,
                "id_account": f"ACC-{hid}",
                "date": "2026-08-01",
                "date_expiration": "2026-08-15",
                "date_payment": "2026-08-12" if hid != "H02" else "2026-08-25",
                "state": "Pagada" if hid != "H02" else "Pendiente",
                "payment_value": 69450.0,
                "platform_payments": "['PSE']" if hid in {"H01", "H04"} else "[]",
                "concepts": repr(concepto_base * 3),  # Triplicado intencionalmente
            }
            for hid, *_ in profiles
        ]
    )

    mora_hogar = pd.DataFrame(
        [
            {"id_bill": "B1", "id_service": "H02", "days": 95},
            {"id_bill": "B2", "id_service": "H02", "days": 45},
        ]
    )

    portafolio = pd.DataFrame(
        [
            {"codigo": "EFICIENCIA", "producto": "Eficiencia Energética", "categoria": "Ahorro", "descripcion": "Diagnóstico"},
            {"codigo": "SOLAR", "producto": "Energía Solar", "categoria": "Renovable", "descripcion": "Paneles"},
            {"codigo": "SOLAR_COMUNITARIA", "producto": "Solar Comunitaria", "categoria": "Renovable", "descripcion": "Comunidad"},
            {"codigo": "SOLAR_BATERIAS", "producto": "Solar + Baterías", "categoria": "Almacenamiento", "descripcion": "Respaldo"},
            {"codigo": "EPM_A_TU_PUERTA", "producto": "EPM a tu Puerta", "categoria": "Servicio", "descripcion": "Mantenimiento"},
            {"codigo": "PREPAGO", "producto": "Energía Prepago", "categoria": "Flexibilidad", "descripcion": "Control"},
        ]
    )

    return {
        "consumos": consumos,
        "facturas": facturas,
        "mora_hogar": mora_hogar,
        "portafolio": portafolio,
    }


@pytest.fixture()
def seeded_db_url(tmp_path: Path, synthetic_tables: dict[str, pd.DataFrame]) -> str:
    """Crea una DB SQLite temporal poblada con el pipeline sobre datos sintéticos."""
    db_file = tmp_path / "test_epm_ice.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    conceptos = desglosar_conceptos(synthetic_tables["facturas"])
    pagos = resumen_pagos_facturas(synthetic_tables["facturas"])
    consumos_nilm, nilm_resumen = estimar_usos_hogar(synthetic_tables["consumos"])
    ice_df = calcular_ice(
        consumos_nilm, nilm_resumen, pagos, synthetic_tables["mora_hogar"], conceptos
    )
    nino_df, nino_resumen = simular_impacto_el_nino(ice_df)
    rec_df = recomendar_portafolio(ice_df, synthetic_tables["portafolio"])
    pred_df, pred_resumen, pred_detalle = evaluar_modelo_predictivo(
        consumos_nilm, dias_test=10, retornar_detalle=True
    )
    mensual_df, corr_df = calcular_estacionalidad_y_correlaciones(consumos_nilm, ice_df)

    rec_save = rec_df.copy()
    rec_save["propensiones_json"] = rec_save["propensiones_json"].apply(
        lambda d: json.dumps(d, ensure_ascii=False)
    )
    maestra = (
        ice_df.merge(
            nino_df[
                ["id_service", "ahorro_total_kwh_anio", "pct_ahorro_hogar", "kw_punta_evitados", "ahorro_cop_anio"]
            ],
            on="id_service",
        )
        .merge(pred_df, on="id_service", how="left")
        .merge(rec_save, on="id_service")
    )
    curvas = consumos_nilm.groupby(["id_service", "hour"])["cons"].mean().unstack(fill_value=0).round(4)

    engine = create_db_engine(db_url)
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
            portafolio_df=synthetic_tables["portafolio"],
            nuevos_negocios=NUEVOS_NEGOCIOS,
        )
    engine.dispose()
    return db_url


@pytest.fixture()
def api_client(seeded_db_url: str) -> TestClient:
    """Cliente de pruebas FastAPI conectado a la DB SQLite temporal."""
    settings = Settings(database_url=seeded_db_url)
    app = create_app(settings=settings)
    with TestClient(app) as client:
        yield client
