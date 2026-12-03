export interface NILMSignature {
  equipo: string;
  confianza: string;
  evidencia: string;
}

export interface HouseholdRecord {
  id_service: string;
  ranking_ice: number;
  ICE: number;
  categoria_ice: string;
  calificacion_letra: string;
  arquetipo: string;
  cluster_id: number;
  tipo_conexion: string;
  dias_activos: number;

  score_eficiencia_base: number;
  score_gestion_punta: number;
  score_calidad_electrica: number;
  score_salud_pago: number;
  score_estabilidad_solar: number;

  cons_total_kwh: number;
  cons_diario_prom: number;
  cons_diario_std: number;
  cv_diario: number;
  cons_punta_kwh: number;
  pct_punta: number;
  carga_base_kwh: number;
  carga_base_pct: number;
  ducha_coccion_manana_kwh: number;
  ducha_coccion_manana_pct: number;
  actividad_diurna_lavado_kwh: number;
  actividad_diurna_lavado_pct: number;
  iluminacion_tv_noche_kwh: number;
  iluminacion_tv_noche_pct: number;
  otras_madrugada_kwh: number;
  otras_madrugada_pct: number;
  injec_solar_kwh: number;
  max_error_coherencia: number;
  pf_promedio: number;
  firmas_nilm: NILMSignature[];

  reactive_ex_total: number;
  ratio_reactiva_cons: number;
  horas_sin_voltaje: number;
  va_mean: number;
  va_std: number;
  vb_mean: number;
  desv_voltaje_pct: number;
  fragilidad_red_score: number;

  total_facturas: number;
  facturas_pagadas: number;
  facturas_pendientes: number;
  facturas_canceladas: number;
  pct_pagadas: number;
  pagos_pse: number;
  pct_pse: number;
  pagos_tardios: number;
  dias_retraso_prom: number;
  facturas_mora: number;
  max_dias_mora: number;
  riesgo_mora_pct: number;
  valor_factura_prom: number;
  valor_factura_total: number;
  energia_activa_cop: number;
  subsidios_cop: number;
  cobro_reactiva_cop: number;
  alumbrado_cop: number;
  intereses_mora_cop: number;

  meta_zona_eficiencia_kwh_dia: number;
  ahorro_zona_eficiencia_kwh_anio: number;
  delta_cons_30d_pct: number;
  delta_reac_30d_pct: number;
  alerta_proactiva: string;
  ahorro_total_kwh_anio: number;
  pct_ahorro_hogar: number;
  kw_punta_evitados: number;
  ahorro_cop_anio: number;

  real_30d_prom_kwh: number | null;
  pred_30d_prom_kwh: number | null;
  mae_kwh_dia: number | null;
  rmse_kwh_dia: number | null;
  wape_pct: number | null;
  mape_pct: number | null;

  producto_principal_cod: string;
  producto_principal: string;
  propension_principal_pct: number;
  producto_secundario_cod: string;
  producto_secundario: string;
  propension_secundario_pct: number;
  propensiones: Record<string, number>;
  nuevo_negocio_sugerido: string;
  justificacion_comercial: string;

  curva_24h: number[];
}

export interface MonthlySeasonalityItem {
  month: string;
  cons_diario_prom_hogar: number;
  hogares_activos: number;
}

export interface ForecastDetailPoint {
  date: string;
  real_kwh: number;
  pred_kwh: number;
}

export interface ForecastSummary {
  modelo: string;
  ventana_test_dias: number;
  mae_promedio_kwh_dia: number;
  rmse_promedio_kwh_dia: number;
  wape_global_pct: number;
  mape_promedio_pct: number;
}

export interface ElNinoSimulationRequest {
  red_base_pct: number;
  red_punta_pct: number;
  hogares_escala_epm: number;
}

export interface ElNinoSimulationResponse {
  hogares_piloto: number;
  ahorro_piloto_kwh_anio: number;
  kw_punta_evitados_piloto: number;
  hogares_escala_epm: number;
  gwh_anio_escala: number;
  mw_punta_escala: number;
  ahorro_promedio_pct: number;
  ahorro_piloto_cop_anio: number;
}

export interface PortfolioProduct {
  codigo: string;
  producto: string;
  categoria: string;
  descripcion: string;
}

export interface NewBusinessProposal {
  codigo: string;
  nombre: string;
  dirigido_a: string;
  propuesta_valor: string;
}

export interface AnalyticsOverviewResponse {
  households: HouseholdRecord[];
  seasonality: MonthlySeasonalityItem[];
  correlations_with_ice: Record<string, number>;
  forecast_summary: ForecastSummary;
  forecast_details: Record<string, ForecastDetailPoint[]>;
  el_nino_summary: ElNinoSimulationResponse;
  portfolio: PortfolioProduct[];
  new_businesses: NewBusinessProposal[];
}

export type UserRole = 'analyst' | 'client';

export interface AuthenticatedUser {
  username: string;
  display_name: string;
  role: UserRole;
  household_id: string | null;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: AuthenticatedUser;
}

export interface DemoAccountInfo {
  username: string;
  display_name: string;
  role: UserRole;
  household_id: string | null;
  arquetipo: string | null;
  ice_score: number | null;
  demo_password: string;
}

export interface ClientDashboardResponse {
  household: HouseholdRecord;
  peer_avg_kwh_dia: number;
  total_households: number;
  forecast_series: ForecastDetailPoint[];
}
