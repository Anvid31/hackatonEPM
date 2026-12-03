"""Endpoints REST de FastAPI con autenticación JWT y control de acceso por roles (RBAC)."""
from __future__ import annotations

from typing import Generator

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from epm_ice import __version__
from epm_ice.api.auth import create_access_token, get_current_user, require_analyst
from epm_ice.domain.schemas import (
    AnalyticsOverviewResponse,
    AuthenticatedUser,
    ClientDashboardResponse,
    DemoAccountInfo,
    ElNinoSimulationRequest,
    ElNinoSimulationResponse,
    ForecastDetailPoint,
    HealthResponse,
    HouseholdRecord,
    LoginRequest,
    LoginResponse,
    NewBusinessProposal,
    PortfolioProduct,
)
from epm_ice.infrastructure.repository import ICERepository

router = APIRouter(prefix="/api", tags=["EPM ICE API"])


def get_db_session(request: Request) -> Generator[Session, None, None]:
    session_factory = request.app.state.session_factory
    with session_factory() as session:
        yield session


def get_repository(session: Session = Depends(get_db_session)) -> ICERepository:
    return ICERepository(session)


def _assert_household_access(user: AuthenticatedUser, id_service: str) -> None:
    """Garantiza aislamiento de datos: un cliente solo puede consultar su propio hogar."""
    if user.role == "analyst":
        return
    if user.household_id != id_service:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acceso denegado: solo puedes consultar la información de tu propio hogar",
        )


# ==================== Endpoints Públicos ====================


@router.get("/health", response_model=HealthResponse, summary="Estado del servicio y base de datos")
def health(request: Request, repo: ICERepository = Depends(get_repository)) -> HealthResponse:
    engine_name = request.app.state.engine.dialect.name
    return HealthResponse(
        status="ok",
        database_engine=engine_name,
        households_loaded=repo.count_households(),
        version=__version__,
    )


@router.post("/auth/login", response_model=LoginResponse, summary="Inicio de sesión (Analista EPM o Cliente Hogar)")
def login(
    payload: LoginRequest,
    request: Request,
    repo: ICERepository = Depends(get_repository),
) -> LoginResponse:
    user = repo.authenticate_user(payload.username, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
        )
    cfg = request.app.state.settings
    token = create_access_token(user, secret=cfg.jwt_secret, ttl_hours=cfg.token_ttl_hours)
    return LoginResponse(access_token=token, user=user)


@router.get(
    "/auth/demo-accounts",
    response_model=list[DemoAccountInfo],
    summary="Directorio de cuentas demo para evaluación (Analista + 22 Hogares)",
)
def list_demo_accounts(repo: ICERepository = Depends(get_repository)) -> list[DemoAccountInfo]:
    return repo.list_demo_accounts()


# ==================== Endpoints Autenticados ====================


@router.get("/auth/me", response_model=AuthenticatedUser, summary="Perfil del usuario autenticado")
def auth_me(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    return user


@router.get(
    "/client/me",
    response_model=ClientDashboardResponse,
    summary="Portal personal del cliente autenticado (datos aislados de su hogar)",
)
def client_me(
    user: AuthenticatedUser = Depends(get_current_user),
    repo: ICERepository = Depends(get_repository),
) -> ClientDashboardResponse:
    if not user.household_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Esta cuenta no está asociada a un hogar específico",
        )
    dashboard = repo.get_client_dashboard(user.household_id)
    if dashboard is None:
        raise HTTPException(status_code=404, detail=f"Hogar '{user.household_id}' no encontrado")
    return dashboard


@router.get(
    "/households/{id_service}",
    response_model=HouseholdRecord,
    summary="Ficha detallada de un hogar (Analista: todos | Cliente: solo el propio)",
)
def get_household(
    id_service: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: ICERepository = Depends(get_repository),
) -> HouseholdRecord:
    _assert_household_access(user, id_service)
    record = repo.get_household(id_service)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Hogar '{id_service}' no encontrado")
    return record


@router.get(
    "/households/{id_service}/forecast",
    response_model=list[ForecastDetailPoint],
    summary="Serie diaria real vs. predicha (backtest 30 días) de un hogar",
)
def get_household_forecast(
    id_service: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: ICERepository = Depends(get_repository),
) -> list[ForecastDetailPoint]:
    _assert_household_access(user, id_service)
    if repo.get_household(id_service) is None:
        raise HTTPException(status_code=404, detail=f"Hogar '{id_service}' no encontrado")
    details = repo.get_forecast_details(id_service=id_service)
    return details.get(id_service, [])


# ==================== Endpoints Exclusivos Analista EPM ====================


@router.get(
    "/analytics/overview",
    response_model=AnalyticsOverviewResponse,
    summary="Snapshot analítico completo (solo Analista EPM)",
)
def analytics_overview(
    _analyst: AuthenticatedUser = Depends(require_analyst),
    repo: ICERepository = Depends(get_repository),
) -> AnalyticsOverviewResponse:
    return repo.get_overview()


@router.get(
    "/households",
    response_model=list[HouseholdRecord],
    summary="Lista de hogares ordenados por ranking ICE (solo Analista EPM)",
)
def list_households(
    arquetipo: str | None = Query(default=None, description="Filtrar por arquetipo de comportamiento"),
    categoria_ice: str | None = Query(default=None, description="Filtrar por categoría ICE"),
    _analyst: AuthenticatedUser = Depends(require_analyst),
    repo: ICERepository = Depends(get_repository),
) -> list[HouseholdRecord]:
    return repo.list_households(arquetipo=arquetipo, categoria_ice=categoria_ice)


@router.post(
    "/analytics/el-nino/simulate",
    response_model=ElNinoSimulationResponse,
    summary="Simulador dinámico de impacto ante el Fenómeno de El Niño (solo Analista EPM)",
)
def simulate_el_nino(
    payload: ElNinoSimulationRequest,
    request: Request,
    _analyst: AuthenticatedUser = Depends(require_analyst),
    repo: ICERepository = Depends(get_repository),
) -> ElNinoSimulationResponse:
    tarifa = request.app.state.settings.tarifa_promedio_cop_kwh
    return repo.simulate_el_nino_from_db(
        red_base_pct=payload.red_base_pct,
        red_punta_pct=payload.red_punta_pct,
        hogares_escala_epm=payload.hogares_escala_epm,
        tarifa_cop_kwh=tarifa,
    )


@router.get(
    "/portfolio",
    response_model=list[PortfolioProduct],
    summary="Catálogo oficial de productos EPM (solo Analista EPM)",
)
def get_portfolio(
    _analyst: AuthenticatedUser = Depends(require_analyst),
    repo: ICERepository = Depends(get_repository),
) -> list[PortfolioProduct]:
    return repo.get_portfolio()


@router.get(
    "/new-businesses",
    response_model=list[NewBusinessProposal],
    summary="Propuestas de nuevos negocios basadas en el ICE (solo Analista EPM)",
)
def get_new_businesses(
    _analyst: AuthenticatedUser = Depends(require_analyst),
    repo: ICERepository = Depends(get_repository),
) -> list[NewBusinessProposal]:
    raw = repo.get_metadata("new_businesses", [])
    return [NewBusinessProposal(**b) for b in raw]
