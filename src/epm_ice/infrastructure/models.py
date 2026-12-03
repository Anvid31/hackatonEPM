"""Modelos ORM SQLAlchemy para persistir los resultados analíticos del sistema ICE."""
from __future__ import annotations

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from epm_ice.infrastructure.database import Base


class HouseholdModel(Base):
    """Tabla maestra por hogar: ICE, NILM, calidad eléctrica, salud de pago, El Niño y portafolio."""

    __tablename__ = "households"

    id_service: Mapped[str] = mapped_column(String(32), primary_key=True)
    ranking_ice: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    ICE: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    categoria_ice: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    calificacion_letra: Mapped[str] = mapped_column(String(4), nullable=False)
    arquetipo: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    cluster_id: Mapped[int] = mapped_column(Integer, nullable=False)
    tipo_conexion: Mapped[str] = mapped_column(String(32), nullable=False)
    dias_activos: Mapped[int] = mapped_column(Integer, nullable=False)

    # Sub-índices
    score_eficiencia_base: Mapped[float] = mapped_column(Float, nullable=False)
    score_gestion_punta: Mapped[float] = mapped_column(Float, nullable=False)
    score_calidad_electrica: Mapped[float] = mapped_column(Float, nullable=False)
    score_salud_pago: Mapped[float] = mapped_column(Float, nullable=False)
    score_estabilidad_solar: Mapped[float] = mapped_column(Float, nullable=False)

    # Consumo y NILM
    cons_total_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    cons_diario_prom: Mapped[float] = mapped_column(Float, nullable=False)
    cons_diario_std: Mapped[float] = mapped_column(Float, nullable=False)
    cv_diario: Mapped[float] = mapped_column(Float, nullable=False)
    cons_punta_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    pct_punta: Mapped[float] = mapped_column(Float, nullable=False)
    carga_base_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    carga_base_pct: Mapped[float] = mapped_column(Float, nullable=False)
    ducha_coccion_manana_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    ducha_coccion_manana_pct: Mapped[float] = mapped_column(Float, nullable=False)
    actividad_diurna_lavado_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    actividad_diurna_lavado_pct: Mapped[float] = mapped_column(Float, nullable=False)
    iluminacion_tv_noche_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    iluminacion_tv_noche_pct: Mapped[float] = mapped_column(Float, nullable=False)
    otras_madrugada_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    otras_madrugada_pct: Mapped[float] = mapped_column(Float, nullable=False)
    injec_solar_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    max_error_coherencia: Mapped[float] = mapped_column(Float, nullable=False)
    pf_promedio: Mapped[float] = mapped_column(Float, nullable=False)
    firmas_nilm_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")

    # Calidad eléctrica
    reactive_ex_total: Mapped[float] = mapped_column(Float, nullable=False)
    ratio_reactiva_cons: Mapped[float] = mapped_column(Float, nullable=False)
    horas_sin_voltaje: Mapped[int] = mapped_column(Integer, nullable=False)
    va_mean: Mapped[float] = mapped_column(Float, nullable=False)
    va_std: Mapped[float] = mapped_column(Float, nullable=False)
    vb_mean: Mapped[float] = mapped_column(Float, nullable=False)
    desv_voltaje_pct: Mapped[float] = mapped_column(Float, nullable=False)
    fragilidad_red_score: Mapped[float] = mapped_column(Float, nullable=False)

    # Facturación y pago
    total_facturas: Mapped[int] = mapped_column(Integer, nullable=False)
    facturas_pagadas: Mapped[int] = mapped_column(Integer, nullable=False)
    facturas_pendientes: Mapped[int] = mapped_column(Integer, nullable=False)
    facturas_canceladas: Mapped[int] = mapped_column(Integer, nullable=False)
    pct_pagadas: Mapped[float] = mapped_column(Float, nullable=False)
    pagos_pse: Mapped[int] = mapped_column(Integer, nullable=False)
    pct_pse: Mapped[float] = mapped_column(Float, nullable=False)
    pagos_tardios: Mapped[int] = mapped_column(Integer, nullable=False)
    dias_retraso_prom: Mapped[float] = mapped_column(Float, nullable=False)
    facturas_mora: Mapped[int] = mapped_column(Integer, nullable=False)
    max_dias_mora: Mapped[int] = mapped_column(Integer, nullable=False)
    riesgo_mora_pct: Mapped[float] = mapped_column(Float, nullable=False)
    valor_factura_prom: Mapped[float] = mapped_column(Float, nullable=False)
    valor_factura_total: Mapped[float] = mapped_column(Float, nullable=False)
    energia_activa_cop: Mapped[float] = mapped_column(Float, nullable=False)
    subsidios_cop: Mapped[float] = mapped_column(Float, nullable=False)
    cobro_reactiva_cop: Mapped[float] = mapped_column(Float, nullable=False)
    alumbrado_cop: Mapped[float] = mapped_column(Float, nullable=False)
    intereses_mora_cop: Mapped[float] = mapped_column(Float, nullable=False)

    # Zona de eficiencia, anomalías y El Niño
    meta_zona_eficiencia_kwh_dia: Mapped[float] = mapped_column(Float, nullable=False)
    ahorro_zona_eficiencia_kwh_anio: Mapped[float] = mapped_column(Float, nullable=False)
    delta_cons_30d_pct: Mapped[float] = mapped_column(Float, nullable=False)
    delta_reac_30d_pct: Mapped[float] = mapped_column(Float, nullable=False)
    alerta_proactiva: Mapped[str] = mapped_column(Text, nullable=False)
    ahorro_total_kwh_anio: Mapped[float] = mapped_column(Float, nullable=False)
    pct_ahorro_hogar: Mapped[float] = mapped_column(Float, nullable=False)
    kw_punta_evitados: Mapped[float] = mapped_column(Float, nullable=False)
    ahorro_cop_anio: Mapped[float] = mapped_column(Float, nullable=False)

    # Forecast 30d
    real_30d_prom_kwh: Mapped[float | None] = mapped_column(Float, nullable=True)
    pred_30d_prom_kwh: Mapped[float | None] = mapped_column(Float, nullable=True)
    mae_kwh_dia: Mapped[float | None] = mapped_column(Float, nullable=True)
    rmse_kwh_dia: Mapped[float | None] = mapped_column(Float, nullable=True)
    wape_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    mape_pct: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Recomendación comercial
    producto_principal_cod: Mapped[str] = mapped_column(String(64), nullable=False)
    producto_principal: Mapped[str] = mapped_column(String(128), nullable=False)
    propension_principal_pct: Mapped[int] = mapped_column(Integer, nullable=False)
    producto_secundario_cod: Mapped[str] = mapped_column(String(64), nullable=False)
    producto_secundario: Mapped[str] = mapped_column(String(128), nullable=False)
    propension_secundario_pct: Mapped[int] = mapped_column(Integer, nullable=False)
    propensiones_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    nuevo_negocio_sugerido: Mapped[str] = mapped_column(String(64), nullable=False)
    justificacion_comercial: Mapped[str] = mapped_column(Text, nullable=False)

    # Relaciones
    hourly_curves: Mapped[list[HourlyCurveModel]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )
    forecast_points: Mapped[list[ForecastDetailModel]] = relationship(
        back_populates="household", cascade="all, delete-orphan"
    )


class HourlyCurveModel(Base):
    """Curva horaria promedio (0..23h) por hogar."""

    __tablename__ = "hourly_curves"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_service: Mapped[str] = mapped_column(
        String(32), ForeignKey("households.id_service", ondelete="CASCADE"), index=True
    )
    hour: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_kwh: Mapped[float] = mapped_column(Float, nullable=False)

    household: Mapped[HouseholdModel] = relationship(back_populates="hourly_curves")


class ForecastDetailModel(Base):
    """Serie temporal del backtest de 30 días (real vs. predicho) por hogar."""

    __tablename__ = "forecast_details"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_service: Mapped[str] = mapped_column(
        String(32), ForeignKey("households.id_service", ondelete="CASCADE"), index=True
    )
    date: Mapped[str] = mapped_column(String(16), nullable=False)
    real_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    pred_kwh: Mapped[float] = mapped_column(Float, nullable=False)

    household: Mapped[HouseholdModel] = relationship(back_populates="forecast_points")


class MonthlySeasonalityModel(Base):
    """Estacionalidad mensual agregada del piloto."""

    __tablename__ = "monthly_seasonality"

    month: Mapped[str] = mapped_column(String(16), primary_key=True)
    cons_diario_prom_hogar: Mapped[float] = mapped_column(Float, nullable=False)
    hogares_activos: Mapped[int] = mapped_column(Integer, nullable=False)


class CorrelationModel(Base):
    """Correlación de Pearson de cada variable clave frente al ICE."""

    __tablename__ = "ice_correlations"

    variable: Mapped[str] = mapped_column(String(64), primary_key=True)
    corr_with_ice: Mapped[float] = mapped_column(Float, nullable=False)


class PortfolioProductModel(Base):
    """Catálogo oficial de productos EPM."""

    __tablename__ = "portfolio_products"

    codigo: Mapped[str] = mapped_column(String(64), primary_key=True)
    producto: Mapped[str] = mapped_column(String(128), nullable=False)
    categoria: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    descripcion: Mapped[str] = mapped_column(Text, nullable=False, default="")


class AnalyticsMetadataModel(Base):
    """Almacén clave-valor JSON para resúmenes ejecutivos (El Niño, Forecast, Nuevos Negocios)."""

    __tablename__ = "analytics_metadata"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)


class UserModel(Base):
    """Cuentas de acceso con control de roles (analyst vs client por hogar)."""

    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(128), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, index=True)  # "analyst" | "client"
    household_id: Mapped[str | None] = mapped_column(
        String(32), ForeignKey("households.id_service", ondelete="CASCADE"), nullable=True, index=True
    )
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
