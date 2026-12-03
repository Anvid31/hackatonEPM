"""Pruebas unitarias de ETL, NILM, ICE, El Niño y persistencia SQLAlchemy."""
from __future__ import annotations

import pandas as pd

from epm_ice.infrastructure.database import create_db_engine, create_session_factory
from epm_ice.infrastructure.repository import ICERepository
from epm_ice.pipeline.el_nino import simular_impacto_el_nino
from epm_ice.pipeline.etl import desglosar_conceptos, resumen_pagos_facturas
from epm_ice.pipeline.ice import calcular_ice
from epm_ice.pipeline.nilm import estimar_usos_hogar
from epm_ice.reports.cards import export_all_household_cards
from epm_ice.config import Settings


def test_deduplicacion_3x_conceptos_factura(synthetic_tables: dict[str, pd.DataFrame]) -> None:
    conceptos = desglosar_conceptos(synthetic_tables["facturas"])
    # 4 hogares × 3 conceptos únicos = 12 filas (no 36 triplicadas)
    assert len(conceptos) == 12
    ea_h01 = conceptos[(conceptos["id_service"] == "H01") & (conceptos["concept"] == "Energía activa")]["total"].sum()
    assert ea_h01 == 91800.0


def test_nilm_coherencia_exacta(synthetic_tables: dict[str, pd.DataFrame]) -> None:
    consumos_nilm, nilm_resumen = estimar_usos_hogar(synthetic_tables["consumos"])
    assert float(nilm_resumen["max_error_coherencia"].max()) < 1e-9
    assert (consumos_nilm["error_coherencia_kwh"] < 1e-9).all()
    assert len(nilm_resumen) == 4


def test_ice_rangos_y_arquetipos(synthetic_tables: dict[str, pd.DataFrame]) -> None:
    conceptos = desglosar_conceptos(synthetic_tables["facturas"])
    pagos = resumen_pagos_facturas(synthetic_tables["facturas"])
    consumos_nilm, nilm_resumen = estimar_usos_hogar(synthetic_tables["consumos"])
    ice_df = calcular_ice(
        consumos_nilm, nilm_resumen, pagos, synthetic_tables["mora_hogar"], conceptos
    )
    assert (ice_df["ICE"] >= 0).all() and (ice_df["ICE"] <= 100).all()
    assert set(ice_df["calificacion_letra"]).issubset({"A", "B", "C", "D"})
    # H03 inyecta solar -> debe clasificarse como Prosumidor
    h03 = ice_df[ice_df["id_service"] == "H03"].iloc[0]
    assert "Prosumidor" in h03["arquetipo"]
    # H02 tiene 2 facturas en mora y 95 días -> Vulnerable en Mora
    h02 = ice_df[ice_df["id_service"] == "H02"].iloc[0]
    assert h02["arquetipo"] == "Vulnerable en Mora"


def test_simulador_el_nino_escalable(synthetic_tables: dict[str, pd.DataFrame]) -> None:
    conceptos = desglosar_conceptos(synthetic_tables["facturas"])
    pagos = resumen_pagos_facturas(synthetic_tables["facturas"])
    consumos_nilm, nilm_resumen = estimar_usos_hogar(synthetic_tables["consumos"])
    ice_df = calcular_ice(
        consumos_nilm, nilm_resumen, pagos, synthetic_tables["mora_hogar"], conceptos
    )
    _, res_100k = simular_impacto_el_nino(ice_df, hogares_escala_epm=100_000)
    _, res_200k = simular_impacto_el_nino(ice_df, hogares_escala_epm=200_000)
    assert res_100k["gwh_anio_escala"] > 0
    assert abs(res_200k["gwh_anio_escala"] - 2 * res_100k["gwh_anio_escala"]) <= 0.05


def test_repository_roundtrip_sqlite(seeded_db_url: str) -> None:
    engine = create_db_engine(seeded_db_url)
    session_factory = create_session_factory(engine)
    with session_factory() as session:
        repo = ICERepository(session)
        assert repo.count_households() == 4
        h01 = repo.get_household("H01")
        assert h01 is not None
        assert len(h01.curva_24h) == 24
        assert len(h01.propensiones) == 6
        overview = repo.get_overview()
        assert len(overview.households) == 4
        assert len(overview.portfolio) == 6
    engine.dispose()


def test_export_household_cards(seeded_db_url: str, tmp_path) -> None:
    out_dir = tmp_path / "fichas"
    paths = export_all_household_cards(settings=Settings(database_url=seeded_db_url), output_dir=out_dir)
    # 4 hogares + index.html = 5 archivos
    assert len(paths) == 5
    assert (out_dir / "index.html").exists()
    assert (out_dir / "ficha_H01.html").exists()
