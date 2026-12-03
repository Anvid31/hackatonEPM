"""Configuración centralizada del proyecto EPM ICE (sobrescribible por variables de entorno)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]


def _env_path(name: str, default: Path) -> Path:
    raw = os.getenv(name)
    return Path(raw).resolve() if raw else default


@dataclass(frozen=True)
class ICEWeights:
    """Pesos oficiales de los 5 sub-índices del ICE (suman 1.0)."""

    eficiencia_base: float = 0.25
    gestion_punta: float = 0.25
    calidad_electrica: float = 0.20
    salud_pago: float = 0.20
    estabilidad_solar: float = 0.10


@dataclass(frozen=True)
class Settings:
    """Parámetros de ejecución, rutas y conexión a base de datos.

    Variables de entorno soportadas: DATA_DIR, OUTPUT_DIR, PORTFOLIO_PATH,
    FRONTEND_DIST_DIR, DATABASE_URL.
    """

    base_dir: Path = BASE_DIR
    data_dir: Path = field(default_factory=lambda: _env_path("DATA_DIR", BASE_DIR / "datos"))
    output_dir: Path = field(default_factory=lambda: _env_path("OUTPUT_DIR", BASE_DIR / "outputs"))
    portfolio_path: Path = field(
        default_factory=lambda: _env_path("PORTFOLIO_PATH", BASE_DIR / "portafolio.csv")
    )
    frontend_dist_dir: Path = field(
        default_factory=lambda: _env_path("FRONTEND_DIST_DIR", BASE_DIR / "frontend" / "dist")
    )
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL",
            f"sqlite:///{(_env_path('OUTPUT_DIR', BASE_DIR / 'outputs') / 'epm_ice.db').as_posix()}",
        )
    )
    tarifa_promedio_cop_kwh: float = 765.0
    dias_test_forecast: int = 30
    jwt_secret: str = field(
        default_factory=lambda: os.getenv("JWT_SECRET", "epm-ice-hackathon-2026-dev-secret-change-in-prod")
    )
    token_ttl_hours: int = 12
    weights: ICEWeights = field(default_factory=ICEWeights)


def get_settings() -> Settings:
    """Retorna la configuración activa del entorno."""
    return Settings()
