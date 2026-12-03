"""Patrón Repository para persistir y consultar resultados del sistema EPM ICE."""
from __future__ import annotations

import json
import math
from typing import Any

import pandas as pd
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from epm_ice.api.auth import (
    DEFAULT_ANALYST_PASSWORD,
    DEFAULT_ANALYST_USER,
    DEFAULT_CLIENT_PASSWORD,
    hash_password,
    verify_password,
)
from epm_ice.domain.schemas import (
    AnalyticsOverviewResponse,
    AuthenticatedUser,
    ClientDashboardResponse,
    DemoAccountInfo,
    ElNinoSimulationResponse,
    ForecastDetailPoint,
    ForecastSummary,
    HouseholdRecord,
    MonthlySeasonalityItem,
    NewBusinessProposal,
    NILMSignature,
    PortfolioProduct,
)
from epm_ice.infrastructure.models import (
    AnalyticsMetadataModel,
    CorrelationModel,
    ForecastDetailModel,
    HouseholdModel,
    HourlyCurveModel,
    MonthlySeasonalityModel,
    PortfolioProductModel,
    UserModel,
)


def _clean_float(val: Any, default: float | None = 0.0) -> float | None:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return default
    try:
        f = float(val)
        return default if math.isnan(f) else f
    except (TypeError, ValueError):
        return default


def _clean_int(val: Any, default: int = 0) -> int:
    f = _clean_float(val, float(default))
    return int(round(f)) if f is not None else default


class ICERepository:
    """Repositorio transaccional que abstrae SQLAlchemy para el pipeline y la API."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def save_pipeline_snapshot(
        self,
        maestra: pd.DataFrame,
        curvas: pd.DataFrame,
        mensual_df: pd.DataFrame,
        corr_df: pd.DataFrame,
        pred_detalle: pd.DataFrame,
        pred_resumen: dict[str, Any],
        nino_resumen: dict[str, Any],
        portafolio_df: pd.DataFrame,
        nuevos_negocios: list[dict[str, Any]],
    ) -> None:
        """Reemplaza atómicamente todos los resultados analíticos en la base de datos."""
        for model in (
            UserModel,
            ForecastDetailModel,
            HourlyCurveModel,
            HouseholdModel,
            MonthlySeasonalityModel,
            CorrelationModel,
            PortfolioProductModel,
            AnalyticsMetadataModel,
        ):
            self.session.execute(delete(model))

        # 1. Hogares + curvas horarias
        for _, r in maestra.iterrows():
            hid = str(r["id_service"])
            prop_raw = r.get("propensiones_json", "{}")
            prop_str = (
                json.dumps(prop_raw, ensure_ascii=False)
                if isinstance(prop_raw, dict)
                else str(prop_raw or "{}")
            )
            firmas_raw = r.get("firmas_nilm_json", "[]")
            firmas_str = (
                json.dumps(firmas_raw, ensure_ascii=False)
                if isinstance(firmas_raw, list)
                else str(firmas_raw or "[]")
            )

            hh = HouseholdModel(
                id_service=hid,
                ranking_ice=_clean_int(r["ranking_ice"]),
                ICE=float(_clean_float(r["ICE"], 0.0) or 0.0),
                categoria_ice=str(r["categoria_ice"]),
                calificacion_letra=str(r["calificacion_letra"]),
                arquetipo=str(r["arquetipo"]),
                cluster_id=_clean_int(r["cluster_id"]),
                tipo_conexion=str(r["tipo_conexion"]),
                dias_activos=_clean_int(r["dias_activos"]),
                score_eficiencia_base=float(_clean_float(r["score_eficiencia_base"], 0.0) or 0.0),
                score_gestion_punta=float(_clean_float(r["score_gestion_punta"], 0.0) or 0.0),
                score_calidad_electrica=float(_clean_float(r["score_calidad_electrica"], 0.0) or 0.0),
                score_salud_pago=float(_clean_float(r["score_salud_pago"], 0.0) or 0.0),
                score_estabilidad_solar=float(_clean_float(r["score_estabilidad_solar"], 0.0) or 0.0),
                cons_total_kwh=float(_clean_float(r["cons_total_kwh"], 0.0) or 0.0),
                cons_diario_prom=float(_clean_float(r["cons_diario_prom"], 0.0) or 0.0),
                cons_diario_std=float(_clean_float(r["cons_diario_std"], 0.0) or 0.0),
                cv_diario=float(_clean_float(r["cv_diario"], 0.0) or 0.0),
                cons_punta_kwh=float(_clean_float(r["cons_punta_kwh"], 0.0) or 0.0),
                pct_punta=float(_clean_float(r["pct_punta"], 0.0) or 0.0),
                carga_base_kwh=float(_clean_float(r["carga_base_kwh"], 0.0) or 0.0),
                carga_base_pct=float(_clean_float(r["carga_base_pct"], 0.0) or 0.0),
                ducha_coccion_manana_kwh=float(_clean_float(r["ducha_coccion_manana_kwh"], 0.0) or 0.0),
                ducha_coccion_manana_pct=float(_clean_float(r["ducha_coccion_manana_pct"], 0.0) or 0.0),
                actividad_diurna_lavado_kwh=float(_clean_float(r["actividad_diurna_lavado_kwh"], 0.0) or 0.0),
                actividad_diurna_lavado_pct=float(_clean_float(r["actividad_diurna_lavado_pct"], 0.0) or 0.0),
                iluminacion_tv_noche_kwh=float(_clean_float(r["iluminacion_tv_noche_kwh"], 0.0) or 0.0),
                iluminacion_tv_noche_pct=float(_clean_float(r["iluminacion_tv_noche_pct"], 0.0) or 0.0),
                otras_madrugada_kwh=float(_clean_float(r["otras_madrugada_kwh"], 0.0) or 0.0),
                otras_madrugada_pct=float(_clean_float(r["otras_madrugada_pct"], 0.0) or 0.0),
                injec_solar_kwh=float(_clean_float(r["injec_solar_kwh"], 0.0) or 0.0),
                max_error_coherencia=float(_clean_float(r["max_error_coherencia"], 0.0) or 0.0),
                pf_promedio=float(_clean_float(r["pf_promedio"], 1.0) or 1.0),
                firmas_nilm_json=firmas_str,
                reactive_ex_total=float(_clean_float(r["reactive_ex_total"], 0.0) or 0.0),
                ratio_reactiva_cons=float(_clean_float(r["ratio_reactiva_cons"], 0.0) or 0.0),
                horas_sin_voltaje=_clean_int(r["horas_sin_voltaje"]),
                va_mean=float(_clean_float(r["va_mean"], 0.0) or 0.0),
                va_std=float(_clean_float(r["va_std"], 0.0) or 0.0),
                vb_mean=float(_clean_float(r["vb_mean"], 0.0) or 0.0),
                desv_voltaje_pct=float(_clean_float(r["desv_voltaje_pct"], 0.0) or 0.0),
                fragilidad_red_score=float(_clean_float(r["fragilidad_red_score"], 0.0) or 0.0),
                total_facturas=_clean_int(r["total_facturas"]),
                facturas_pagadas=_clean_int(r["facturas_pagadas"]),
                facturas_pendientes=_clean_int(r["facturas_pendientes"]),
                facturas_canceladas=_clean_int(r["facturas_canceladas"]),
                pct_pagadas=float(_clean_float(r["pct_pagadas"], 0.0) or 0.0),
                pagos_pse=_clean_int(r["pagos_pse"]),
                pct_pse=float(_clean_float(r["pct_pse"], 0.0) or 0.0),
                pagos_tardios=_clean_int(r["pagos_tardios"]),
                dias_retraso_prom=float(_clean_float(r["dias_retraso_prom"], 0.0) or 0.0),
                facturas_mora=_clean_int(r["facturas_mora"]),
                max_dias_mora=_clean_int(r["max_dias_mora"]),
                riesgo_mora_pct=float(_clean_float(r["riesgo_mora_pct"], 0.0) or 0.0),
                valor_factura_prom=float(_clean_float(r["valor_factura_prom"], 0.0) or 0.0),
                valor_factura_total=float(_clean_float(r["valor_factura_total"], 0.0) or 0.0),
                energia_activa_cop=float(_clean_float(r["energia_activa_cop"], 0.0) or 0.0),
                subsidios_cop=float(_clean_float(r["subsidios_cop"], 0.0) or 0.0),
                cobro_reactiva_cop=float(_clean_float(r["cobro_reactiva_cop"], 0.0) or 0.0),
                alumbrado_cop=float(_clean_float(r["alumbrado_cop"], 0.0) or 0.0),
                intereses_mora_cop=float(_clean_float(r["intereses_mora_cop"], 0.0) or 0.0),
                meta_zona_eficiencia_kwh_dia=float(_clean_float(r["meta_zona_eficiencia_kwh_dia"], 0.0) or 0.0),
                ahorro_zona_eficiencia_kwh_anio=float(_clean_float(r["ahorro_zona_eficiencia_kwh_anio"], 0.0) or 0.0),
                delta_cons_30d_pct=float(_clean_float(r["delta_cons_30d_pct"], 0.0) or 0.0),
                delta_reac_30d_pct=float(_clean_float(r["delta_reac_30d_pct"], 0.0) or 0.0),
                alerta_proactiva=str(r["alerta_proactiva"]),
                ahorro_total_kwh_anio=float(_clean_float(r["ahorro_total_kwh_anio"], 0.0) or 0.0),
                pct_ahorro_hogar=float(_clean_float(r["pct_ahorro_hogar"], 0.0) or 0.0),
                kw_punta_evitados=float(_clean_float(r["kw_punta_evitados"], 0.0) or 0.0),
                ahorro_cop_anio=float(_clean_float(r["ahorro_cop_anio"], 0.0) or 0.0),
                real_30d_prom_kwh=_clean_float(r.get("real_30d_prom_kwh"), None),
                pred_30d_prom_kwh=_clean_float(r.get("pred_30d_prom_kwh"), None),
                mae_kwh_dia=_clean_float(r.get("mae_kwh_dia"), None),
                rmse_kwh_dia=_clean_float(r.get("rmse_kwh_dia"), None),
                wape_pct=_clean_float(r.get("wape_pct"), None),
                mape_pct=_clean_float(r.get("mape_pct"), None),
                producto_principal_cod=str(r["producto_principal_cod"]),
                producto_principal=str(r["producto_principal"]),
                propension_principal_pct=_clean_int(r["propension_principal_pct"]),
                producto_secundario_cod=str(r["producto_secundario_cod"]),
                producto_secundario=str(r["producto_secundario"]),
                propension_secundario_pct=_clean_int(r["propension_secundario_pct"]),
                propensiones_json=prop_str,
                nuevo_negocio_sugerido=str(r["nuevo_negocio_sugerido"]),
                justificacion_comercial=str(r["justificacion_comercial"]),
            )
            self.session.add(hh)

            if hid in curvas.index:
                row_c = curvas.loc[hid]
                for h in range(24):
                    val = float(row_c.get(h, row_c.get(str(h), 0.0)))
                    self.session.add(HourlyCurveModel(id_service=hid, hour=h, avg_kwh=round(val, 4)))

        # 2. Forecast detalle 30 días
        if not pred_detalle.empty:
            for _, row in pred_detalle.iterrows():
                self.session.add(
                    ForecastDetailModel(
                        id_service=str(row["id_service"]),
                        date=str(row["date"]),
                        real_kwh=float(row["real_kwh"]),
                        pred_kwh=float(row["pred_kwh"]),
                    )
                )

        # 3. Estacionalidad mensual
        for _, row in mensual_df.iterrows():
            self.session.add(
                MonthlySeasonalityModel(
                    month=str(row["month"]),
                    cons_diario_prom_hogar=float(row["cons_diario_prom_hogar"]),
                    hogares_activos=int(row["hogares_activos"]),
                )
            )

        # 4. Correlaciones con el ICE
        if "ICE" in corr_df.columns:
            for var_name, corr_val in corr_df["ICE"].items():
                self.session.add(
                    CorrelationModel(
                        variable=str(var_name),
                        corr_with_ice=float(_clean_float(corr_val, 0.0) or 0.0),
                    )
                )

        # 5. Portafolio EPM
        for _, row in portafolio_df.iterrows():
            self.session.add(
                PortfolioProductModel(
                    codigo=str(row["codigo"]),
                    producto=str(row["producto"]),
                    categoria=str(row.get("categoria", "") or ""),
                    descripcion=str(row.get("descripcion", "") or ""),
                )
            )

        # 6. Metadatos agregados
        meta_entries = {
            "forecast_summary": pred_resumen,
            "el_nino_summary": nino_resumen,
            "new_businesses": nuevos_negocios,
        }
        for key, payload in meta_entries.items():
            self.session.add(
                AnalyticsMetadataModel(
                    key=key,
                    payload_json=json.dumps(payload, ensure_ascii=False),
                )
            )

        # 7. Cuentas de usuario (1 Analista EPM + 1 usuario cliente por hogar)
        self.session.flush()
        self._seed_users_in_session([str(h) for h in maestra["id_service"].tolist()])
        self.session.commit()

    def _seed_users_in_session(self, household_ids: list[str]) -> None:
        self.session.add(
            UserModel(
                username=DEFAULT_ANALYST_USER,
                display_name="Analista Corporativo EPM",
                role="analyst",
                household_id=None,
                password_hash=hash_password(DEFAULT_ANALYST_PASSWORD),
            )
        )
        client_hash = hash_password(DEFAULT_CLIENT_PASSWORD)
        for hid in sorted(household_ids):
            self.session.add(
                UserModel(
                    username=f"{hid.lower()}@epm.demo",
                    display_name=f"Hogar {hid}",
                    role="client",
                    household_id=hid,
                    password_hash=client_hash,
                )
            )

    def ensure_default_users(self) -> None:
        """Crea las cuentas por defecto si la tabla users está vacía (retrocompatible con DBs existentes)."""
        existing = self.session.scalars(select(UserModel.username)).all()
        if existing:
            return
        hids = list(self.session.scalars(select(HouseholdModel.id_service)).all())
        self._seed_users_in_session(hids)
        self.session.commit()

    def authenticate_user(self, username: str, password: str) -> AuthenticatedUser | None:
        """Valida credenciales aceptando correo completo o código corto de hogar (ej. 'H12')."""
        self.ensure_default_users()
        normalized = username.strip().lower()
        user = self.session.get(UserModel, normalized)
        if user is None and "@" not in normalized:
            user = self.session.get(UserModel, f"{normalized}@epm.demo")
        if user is None or not verify_password(password, user.password_hash):
            return None
        return AuthenticatedUser(
            username=user.username,
            display_name=user.display_name,
            role=user.role,
            household_id=user.household_id,
        )

    def list_demo_accounts(self) -> list[DemoAccountInfo]:
        """Lista cuentas demo disponibles para facilitar la evaluación de la hackatón."""
        self.ensure_default_users()
        users = self.session.scalars(select(UserModel).order_by(UserModel.role.asc(), UserModel.username.asc())).all()
        hh_map = {
            h.id_service: (h.arquetipo, h.ICE)
            for h in self.session.scalars(select(HouseholdModel)).all()
        }
        items: list[DemoAccountInfo] = []
        for u in users:
            arq, ice_score = hh_map.get(u.household_id or "", (None, None))
            items.append(
                DemoAccountInfo(
                    username=u.username,
                    display_name=u.display_name,
                    role=u.role,
                    household_id=u.household_id,
                    arquetipo=arq,
                    ice_score=ice_score,
                    demo_password=DEFAULT_ANALYST_PASSWORD if u.role == "analyst" else DEFAULT_CLIENT_PASSWORD,
                )
            )
        return items

    def get_client_dashboard(self, household_id: str) -> ClientDashboardResponse | None:
        """Retorna exclusivamente los datos de un hogar + promedio agregado de vecinos similares."""
        hh = self.get_household(household_id)
        if hh is None:
            return None
        all_rows = self.session.scalars(select(HouseholdModel)).all()
        peers = [r.cons_diario_prom for r in all_rows if r.tipo_conexion == hh.tipo_conexion]
        peer_avg = round(sum(peers) / len(peers), 2) if peers else hh.cons_diario_prom
        forecast = self.get_forecast_details(id_service=household_id).get(household_id, [])
        return ClientDashboardResponse(
            household=hh,
            peer_avg_kwh_dia=peer_avg,
            total_households=len(all_rows),
            forecast_series=forecast,
        )

    def _to_household_record(self, model: HouseholdModel) -> HouseholdRecord:
        curva_map = {c.hour: c.avg_kwh for c in model.hourly_curves}
        curva_24h = [curva_map.get(h, 0.0) for h in range(24)]
        firmas_raw = json.loads(model.firmas_nilm_json) if model.firmas_nilm_json else []
        propensiones = json.loads(model.propensiones_json) if model.propensiones_json else {}

        data = {
            col.name: getattr(model, col.name)
            for col in HouseholdModel.__table__.columns
            if col.name not in {"firmas_nilm_json", "propensiones_json"}
        }
        data["firmas_nilm"] = [NILMSignature(**item) for item in firmas_raw]
        data["propensiones"] = {str(k): int(v) for k, v in propensiones.items()}
        data["curva_24h"] = curva_24h
        return HouseholdRecord(**data)

    def count_households(self) -> int:
        return len(self.session.scalars(select(HouseholdModel.id_service)).all())

    def list_households(
        self,
        arquetipo: str | None = None,
        categoria_ice: str | None = None,
    ) -> list[HouseholdRecord]:
        stmt = (
            select(HouseholdModel)
            .options(selectinload(HouseholdModel.hourly_curves))
            .order_by(HouseholdModel.ranking_ice.asc())
        )
        if arquetipo and arquetipo != "ALL":
            stmt = stmt.where(HouseholdModel.arquetipo == arquetipo)
        if categoria_ice and categoria_ice != "ALL":
            stmt = stmt.where(HouseholdModel.categoria_ice == categoria_ice)
        rows = self.session.scalars(stmt).all()
        return [self._to_household_record(r) for r in rows]

    def get_household(self, id_service: str) -> HouseholdRecord | None:
        stmt = (
            select(HouseholdModel)
            .options(selectinload(HouseholdModel.hourly_curves))
            .where(HouseholdModel.id_service == id_service)
        )
        row = self.session.scalars(stmt).first()
        return self._to_household_record(row) if row else None

    def get_seasonality(self) -> list[MonthlySeasonalityItem]:
        rows = self.session.scalars(
            select(MonthlySeasonalityModel).order_by(MonthlySeasonalityModel.month.asc())
        ).all()
        return [
            MonthlySeasonalityItem(
                month=r.month,
                cons_diario_prom_hogar=r.cons_diario_prom_hogar,
                hogares_activos=r.hogares_activos,
            )
            for r in rows
        ]

    def get_correlations(self) -> dict[str, float]:
        rows = self.session.scalars(select(CorrelationModel)).all()
        return {r.variable: r.corr_with_ice for r in rows}

    def get_forecast_details(self, id_service: str | None = None) -> dict[str, list[ForecastDetailPoint]]:
        stmt = select(ForecastDetailModel).order_by(
            ForecastDetailModel.id_service.asc(), ForecastDetailModel.date.asc()
        )
        if id_service:
            stmt = stmt.where(ForecastDetailModel.id_service == id_service)
        rows = self.session.scalars(stmt).all()
        grouped: dict[str, list[ForecastDetailPoint]] = {}
        for r in rows:
            grouped.setdefault(r.id_service, []).append(
                ForecastDetailPoint(date=r.date, real_kwh=r.real_kwh, pred_kwh=r.pred_kwh)
            )
        return grouped

    def get_portfolio(self) -> list[PortfolioProduct]:
        rows = self.session.scalars(select(PortfolioProductModel)).all()
        return [
            PortfolioProduct(
                codigo=r.codigo,
                producto=r.producto,
                categoria=r.categoria,
                descripcion=r.descripcion,
            )
            for r in rows
        ]

    def get_metadata(self, key: str, default: Any = None) -> Any:
        row = self.session.get(AnalyticsMetadataModel, key)
        if not row:
            return default
        return json.loads(row.payload_json)

    def simulate_el_nino_from_db(
        self,
        red_base_pct: float = 15.0,
        red_punta_pct: float = 20.0,
        hogares_escala_epm: int = 100_000,
        tarifa_cop_kwh: float = 765.0,
    ) -> ElNinoSimulationResponse:
        """Ejecuta la simulación El Niño en vivo sobre los hogares almacenados en DB."""
        rows = self.session.scalars(select(HouseholdModel)).all()
        n = len(rows)
        if n == 0:
            return ElNinoSimulationResponse(
                hogares_piloto=0,
                ahorro_piloto_kwh_anio=0.0,
                kw_punta_evitados_piloto=0.0,
                hogares_escala_epm=hogares_escala_epm,
                gwh_anio_escala=0.0,
                mw_punta_escala=0.0,
                ahorro_promedio_pct=0.0,
                ahorro_piloto_cop_anio=0.0,
            )

        rb = red_base_pct / 100.0
        rp = red_punta_pct / 100.0

        ahorro_total_kwh = 0.0
        kw_punta_total = 0.0
        pct_ahorros: list[float] = []

        for r in rows:
            dias = max(r.dias_activos, 1)
            factor_anio = 365.0 / dias
            cons_anual = r.cons_total_kwh * factor_anio
            ahorro_hogar = (r.carga_base_kwh * factor_anio * rb) + (r.cons_punta_kwh * factor_anio * rp)
            ahorro_total_kwh += ahorro_hogar
            kw_punta_total += ((r.cons_punta_kwh / dias) / 4.0) * rp
            pct_ahorros.append((ahorro_hogar / cons_anual * 100.0) if cons_anual > 0 else 0.0)

        gwh_escala = (ahorro_total_kwh / n) * hogares_escala_epm / 1_000_000.0
        mw_escala = (kw_punta_total / n) * hogares_escala_epm / 1_000.0

        return ElNinoSimulationResponse(
            hogares_piloto=n,
            ahorro_piloto_kwh_anio=round(ahorro_total_kwh, 1),
            kw_punta_evitados_piloto=round(kw_punta_total, 3),
            hogares_escala_epm=hogares_escala_epm,
            gwh_anio_escala=round(gwh_escala, 2),
            mw_punta_escala=round(mw_escala, 2),
            ahorro_promedio_pct=round(sum(pct_ahorros) / n, 2),
            ahorro_piloto_cop_anio=round(ahorro_total_kwh * tarifa_cop_kwh, 0),
        )

    def get_overview(self) -> AnalyticsOverviewResponse:
        households = self.list_households()
        seasonality = self.get_seasonality()
        correlations = self.get_correlations()
        forecast_raw = self.get_metadata(
            "forecast_summary",
            {
                "modelo": "Ridge Regression Temporal",
                "ventana_test_dias": 30,
                "mae_promedio_kwh_dia": 0.0,
                "rmse_promedio_kwh_dia": 0.0,
                "wape_global_pct": 0.0,
                "mape_promedio_pct": 0.0,
            },
        )
        nino_sim = self.simulate_el_nino_from_db()
        new_biz_raw = self.get_metadata("new_businesses", [])

        return AnalyticsOverviewResponse(
            households=households,
            seasonality=seasonality,
            correlations_with_ice=correlations,
            forecast_summary=ForecastSummary(**forecast_raw),
            forecast_details=self.get_forecast_details(),
            el_nino_summary=nino_sim,
            portfolio=self.get_portfolio(),
            new_businesses=[NewBusinessProposal(**b) for b in new_biz_raw],
        )
