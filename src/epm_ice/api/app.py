"""Fábrica de aplicación FastAPI con ciclo de vida gestionado, CORS y servido opcional de frontend build."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from epm_ice import __version__
from epm_ice.api.routes import router
from epm_ice.config import Settings, get_settings
from epm_ice.infrastructure.database import create_db_engine, create_session_factory, init_db


def create_app(settings: Settings | None = None) -> FastAPI:
    """Construye la instancia de FastAPI desacoplada (facilita testing con DB en memoria)."""
    cfg = settings or get_settings()
    engine = create_db_engine(cfg.database_url)
    init_db(engine)
    session_factory = create_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        engine.dispose()

    app = FastAPI(
        title="EPM Smart Energy · API Índice de Comportamiento Energético (ICE)",
        description=(
            "API REST construida con FastAPI y SQLAlchemy (SQLite / PostgreSQL-ready) "
            "para la Hackatón Innóvate Grupo EPM 2026."
        ),
        version=__version__,
        lifespan=lifespan,
    )

    app.state.settings = cfg
    app.state.engine = engine
    app.state.session_factory = session_factory

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(router)

    # Fichas individuales imprimibles (generadas con `export-cards`) disponibles en /fichas/
    cards_dir = cfg.output_dir / "fichas"
    if cards_dir.exists():
        app.mount("/fichas", StaticFiles(directory=str(cards_dir), html=True), name="fichas")

    # Si existe el build de producción de React/Vite (frontend/dist), servirlo automáticamente en /
    if cfg.frontend_dist_dir.exists() and (cfg.frontend_dist_dir / "index.html").exists():
        app.mount("/", StaticFiles(directory=str(cfg.frontend_dist_dir), html=True), name="frontend")

    return app


app = create_app()
