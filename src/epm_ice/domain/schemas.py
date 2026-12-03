"""Esquemas Pydantic v2 para validación de dominio y contratos de la API REST."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class NILMSignature(BaseModel):
    equipo: str
    confianza: str
    evidencia: str


class HouseholdRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_service: str
    ranking_ice: int
    ICE: float = Field(ge=0.0, le=100.0)
    categoria_ice: str
    calificacion_letra: str
    arquetipo: str
    cluster_id: int
    tipo_conexion: str
    dias_activos: int

    # Sub-índices ICE
    score_eficiencia_base: float
    score_gestion_punta: float
    score_calidad_electrica: float
    score_salud_pago: float
    score_estabilidad_solar: float

    # Consumo y NILM
    cons_total_kwh: float
    cons_diario_prom: float
    cons_diario_std: float
    cv_diario: float
    cons_punta_kwh: float
    pct_punta: float
    carga_base_kwh: float
    carga_base_pct: float
    ducha_coccion_manana_kwh: float
    ducha_coccion_manana_pct: float
    actividad_diurna_lavado_kwh: float
    actividad_diurna_lavado_pct: float
    iluminacion_tv_noche_kwh: float
    iluminacion_tv_noche_pct: float
    otras_madrugada_kwh: float
    otras_madrugada_pct: float
    injec_solar_kwh: float
    max_error_coherencia: float
    pf_promedio: float
    firmas_nilm: list[NILMSignature] = Field(default_factory=list)

    # Calidad eléctrica y red
    reactive_ex_total: float
    ratio_reactiva_cons: float
    horas_sin_voltaje: int
    va_mean: float
    va_std: float
    vb_mean: float
    desv_voltaje_pct: float
    fragilidad_red_score: float

    # Facturación y salud de pago
    total_facturas: int
    facturas_pagadas: int
    facturas_pendientes: int
    facturas_canceladas: int
    pct_pagadas: float
    pagos_pse: int
    pct_pse: float
    pagos_tardios: int
    dias_retraso_prom: float
    facturas_mora: int
    max_dias_mora: int
    riesgo_mora_pct: float
    valor_factura_prom: float
    valor_factura_total: float
    energia_activa_cop: float
    subsidios_cop: float
    cobro_reactiva_cop: float
    alumbrado_cop: float
    intereses_mora_cop: float

    # Zona de eficiencia, anomalías y El Niño
    meta_zona_eficiencia_kwh_dia: float
    ahorro_zona_eficiencia_kwh_anio: float
    delta_cons_30d_pct: float
    delta_reac_30d_pct: float
    alerta_proactiva: str
    ahorro_total_kwh_anio: float
    pct_ahorro_hogar: float
    kw_punta_evitados: float
    ahorro_cop_anio: float

    # Forecast 30d
    real_30d_prom_kwh: float | None = None
    pred_30d_prom_kwh: float | None = None
    mae_kwh_dia: float | None = None
    rmse_kwh_dia: float | None = None
    wape_pct: float | None = None
    mape_pct: float | None = None

    # Portafolio y Propensión
    producto_principal_cod: str
    producto_principal: str
    propension_principal_pct: int
    producto_secundario_cod: str
    producto_secundario: str
    propension_secundario_pct: int
    propensiones: dict[str, int] = Field(default_factory=dict)
    nuevo_negocio_sugerido: str
    justificacion_comercial: str

    # Curva horaria 24h
    curva_24h: list[float] = Field(default_factory=list)


class MonthlySeasonalityItem(BaseModel):
    month: str
    cons_diario_prom_hogar: float
    hogares_activos: int


class ForecastDetailPoint(BaseModel):
    date: str
    real_kwh: float
    pred_kwh: float


class ForecastSummary(BaseModel):
    modelo: str
    ventana_test_dias: int
    mae_promedio_kwh_dia: float
    rmse_promedio_kwh_dia: float
    wape_global_pct: float
    mape_promedio_pct: float


class ElNinoSimulationRequest(BaseModel):
    red_base_pct: float = Field(default=15.0, ge=0.0, le=50.0, description="Reducción % en carga base")
    red_punta_pct: float = Field(default=20.0, ge=0.0, le=50.0, description="Desplazamiento % en hora punta")
    hogares_escala_epm: int = Field(default=100_000, ge=1_000, le=2_000_000, description="Hogares estrato 1-3 escalados")


class ElNinoSimulationResponse(BaseModel):
    hogares_piloto: int
    ahorro_piloto_kwh_anio: float
    kw_punta_evitados_piloto: float
    hogares_escala_epm: int
    gwh_anio_escala: float
    mw_punta_escala: float
    ahorro_promedio_pct: float
    ahorro_piloto_cop_anio: float


class PortfolioProduct(BaseModel):
    codigo: str
    producto: str
    categoria: str = ""
    descripcion: str = ""


class NewBusinessProposal(BaseModel):
    codigo: str
    nombre: str
    dirigido_a: str
    propuesta_valor: str


class AnalyticsOverviewResponse(BaseModel):
    households: list[HouseholdRecord]
    seasonality: list[MonthlySeasonalityItem]
    correlations_with_ice: dict[str, float]
    forecast_summary: ForecastSummary
    forecast_details: dict[str, list[ForecastDetailPoint]]
    el_nino_summary: ElNinoSimulationResponse
    portfolio: list[PortfolioProduct]
    new_businesses: list[NewBusinessProposal]


class HealthResponse(BaseModel):
    status: str
    database_engine: str
    households_loaded: int
    version: str


class AuthenticatedUser(BaseModel):
    username: str
    display_name: str
    role: str  # "analyst" | "client"
    household_id: str | None = None


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=128)
    password: str = Field(min_length=3, max_length=128)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthenticatedUser


class DemoAccountInfo(BaseModel):
    username: str
    display_name: str
    role: str
    household_id: str | None = None
    arquetipo: str | None = None
    ice_score: float | None = None
    demo_password: str


class ClientDashboardResponse(BaseModel):
    household: HouseholdRecord
    peer_avg_kwh_dia: float
    total_households: int
    forecast_series: list[ForecastDetailPoint] = Field(default_factory=list)
