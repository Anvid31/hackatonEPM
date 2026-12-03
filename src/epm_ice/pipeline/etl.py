"""ETL y preparación de datos para los hogares (datos AMI, facturación, mora y portafolio)."""
from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd

from epm_ice.config import get_settings

_SETTINGS = get_settings()
DATA_DIR = _SETTINGS.data_dir
PORTAFOLIO_PATH = _SETTINGS.portfolio_path


def asignar_franja(hour: int) -> str:
    """Clasifica la hora del día en franjas operativas del sistema eléctrico colombiano."""
    if 0 <= hour <= 5:
        return "Valle (00-05h)"
    if 6 <= hour <= 11:
        return "Mañana (06-11h)"
    if 12 <= hour <= 17:
        return "Tarde (12-17h)"
    if 18 <= hour <= 21:
        return "Punta (18-21h)"
    return "Noche (22-23h)"


def cargar_tablas(
    data_dir: Path | None = None, portfolio_path: Path | None = None
) -> dict[str, pd.DataFrame]:
    """Carga los 5 CSV del reto y el portafolio de productos EPM."""
    d_dir = Path(data_dir) if data_dir is not None else DATA_DIR
    p_path = Path(portfolio_path) if portfolio_path is not None else PORTAFOLIO_PATH

    consumos = pd.read_csv(d_dir / "consumos.csv")
    facturas = pd.read_csv(d_dir / "facturas.csv")
    dias_mora = pd.read_csv(d_dir / "dias_mora.csv")
    fecha_pago = pd.read_csv(d_dir / "fecha_pago.csv")
    cuentas = pd.read_csv(d_dir / "cuentas.csv")
    portafolio = pd.read_csv(p_path)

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

    mora_con_hogar = dias_mora.merge(fecha_pago, on="id_bill", how="left")

    return {
        "consumos": consumos,
        "facturas": facturas,
        "dias_mora": dias_mora,
        "fecha_pago": fecha_pago,
        "mora_hogar": mora_con_hogar,
        "cuentas": cuentas,
        "portafolio": portafolio,
    }


def desglosar_conceptos(facturas: pd.DataFrame) -> pd.DataFrame:
    """
    Expande la columna `concepts` (lista de dicts) en una tabla plana por concepto.
    Deduplica cada factura porque en `facturas.csv` los conceptos vienen triplicados (3x),
    verificado contra `payment_value`.
    """
    rows: list[dict] = []
    for _, row in facturas.iterrows():
        raw_concepts = row["concepts"]
        items = ast.literal_eval(raw_concepts) if isinstance(raw_concepts, str) else list(raw_concepts)
        vistos: set[tuple] = set()
        for c in items:
            clave = (
                c.get("concept", ""),
                float(c.get("quantity", 0) or 0),
                float(c.get("unit_value", 0) or 0),
                float(c.get("total", 0) or 0),
                c.get("asic_code", ""),
            )
            if clave in vistos:
                continue
            vistos.add(clave)
            rows.append(
                {
                    "id_service": row["id_service"],
                    "id_account": row["id_account"],
                    "date": row["date"],
                    "state": row["state"],
                    "concept": clave[0],
                    "quantity": clave[1],
                    "unit_value": clave[2],
                    "total": clave[3],
                    "asic_code": clave[4],
                }
            )
    return pd.DataFrame(rows)


def resumen_pagos_facturas(facturas: pd.DataFrame) -> pd.DataFrame:
    """Calcula métricas de salud de pago por hogar a partir de facturas.csv."""
    df = facturas.copy()
    df["dt_emision"] = pd.to_datetime(df["date"])
    df["dt_vence"] = pd.to_datetime(df["date_expiration"])
    df["dt_pago"] = pd.to_datetime(df["date_payment"], errors="coerce")
    df["dias_hasta_pago"] = (df["dt_pago"] - df["dt_vence"]).dt.days
    df["pago_tardio"] = df["dias_hasta_pago"] > 0
    df["uso_pse"] = df["platform_payments"].notna() & (df["platform_payments"] != "[]")

    agg = (
        df.groupby("id_service")
        .agg(
            total_facturas=("state", "count"),
            facturas_pagadas=("state", lambda s: (s == "Pagada").sum()),
            facturas_pendientes=("state", lambda s: (s == "Pendiente").sum()),
            facturas_canceladas=("state", lambda s: (s == "Cancelada").sum()),
            valor_factura_prom=("payment_value", "mean"),
            valor_factura_total=("payment_value", "sum"),
            pagos_pse=("uso_pse", "sum"),
            pagos_tardios=("pago_tardio", "sum"),
            dias_retraso_prom=(
                "dias_hasta_pago",
                lambda s: float(s[s > 0].mean()) if (s > 0).any() else 0.0,
            ),
        )
        .reset_index()
    )

    agg["pct_pagadas"] = (agg["facturas_pagadas"] / agg["total_facturas"]).round(4)
    agg["pct_pse"] = (agg["pagos_pse"] / agg["total_facturas"]).round(4)
    return agg
