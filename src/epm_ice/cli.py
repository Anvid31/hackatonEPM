"""CLI unificada del proyecto EPM ICE: `python -m epm_ice.cli build | serve | export-cards | start`."""
from __future__ import annotations

import argparse
import logging
import os
import sys

import uvicorn

from epm_ice.config import get_settings
from epm_ice.infrastructure.database import create_db_engine, create_session_factory, init_db
from epm_ice.infrastructure.repository import ICERepository
from epm_ice.pipeline.runner import run_pipeline
from epm_ice.reports.cards import export_all_household_cards

logger = logging.getLogger("epm_ice.cli")

REQUIRED_DATA_FILES = ("consumos.csv", "facturas.csv", "dias_mora.csv", "fecha_pago.csv", "cuentas.csv")


def _households_in_db() -> int:
    cfg = get_settings()
    engine = create_db_engine(cfg.database_url)
    try:
        init_db(engine)
        with create_session_factory(engine)() as session:
            return ICERepository(session).count_households()
    finally:
        engine.dispose()


def _missing_data_files() -> list[str]:
    cfg = get_settings()
    missing = [f for f in REQUIRED_DATA_FILES if not (cfg.data_dir / f).exists()]
    if not cfg.portfolio_path.exists():
        missing.append(str(cfg.portfolio_path.name))
    return missing


def _cmd_build(no_files: bool) -> int:
    summary = run_pipeline(export_files=not no_files, persist_db=True)
    print(f"Pipeline completado: {summary.hogares_procesados} hogares -> {summary.database_url}")
    print(f"Coherencia NILM max error: {summary.max_error_coherencia_nilm:.6f} kWh")
    print(f"Forecast WAPE global: {summary.forecast_resumen['wape_global_pct']}%")
    print(
        f"El Niño escala ({summary.el_nino_resumen['hogares_escala_epm']:,} hogares): "
        f"{summary.el_nino_resumen['gwh_anio_escala']} GWh/año | "
        f"{summary.el_nino_resumen['mw_punta_escala']} MW punta"
    )
    return 0


def _cmd_start(host: str, port: int, force_rebuild: bool, reload: bool = False) -> int:
    """Entrypoint de contenedor: inicializa la DB si está vacía (idempotente) y levanta la API."""
    loaded = _households_in_db()
    if loaded == 0 or force_rebuild:
        missing = _missing_data_files()
        if missing:
            logger.warning(
                "DB vacía y faltan archivos de datos (%s) en %s. "
                "Monta la carpeta datos/ como volumen para poblarla. La API arrancará sin datos.",
                ", ".join(missing),
                get_settings().data_dir,
            )
        else:
            logger.info("Inicializando base de datos con el pipeline analítico...")
            _cmd_build(no_files=False)
            export_all_household_cards()
            logger.info("Fichas individuales generadas.")
    else:
        logger.info("DB ya inicializada con %d hogares (usa FORCE_REBUILD=1 para regenerar).", loaded)
        cards_index = get_settings().output_dir / "fichas" / "index.html"
        if not cards_index.exists():
            export_all_household_cards()

    reload_dirs = [str(get_settings().base_dir / "src")] if reload else None
    uvicorn.run(
        "epm_ice.api.app:app",
        host=host,
        port=port,
        reload=reload,
        reload_dirs=reload_dirs,
        proxy_headers=True,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(name)s: %(message)s")

    parser = argparse.ArgumentParser(
        prog="epm-ice",
        description="CLI oficial del sistema Índice de Comportamiento Energético (ICE) - EPM",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Ejecuta el pipeline completo y puebla la DB + outputs/")
    p_build.add_argument("--no-files", action="store_true", help="Omitir exportación de CSV/JSON en outputs/")

    p_serve = sub.add_parser("serve", help="Inicia el servidor FastAPI (Uvicorn)")
    p_serve.add_argument("--host", default="127.0.0.1", help="Host de escucha")
    p_serve.add_argument("--port", type=int, default=8000, help="Puerto HTTP")
    p_serve.add_argument("--reload", action="store_true", help="Activar recarga en caliente")

    sub.add_parser("export-cards", help="Genera las fichas individuales HTML/PDF en outputs/fichas/")

    p_start = sub.add_parser("start", help="Inicializa la DB si está vacía y levanta la API (modo contenedor)")
    p_start.add_argument("--host", default=os.getenv("HOST", "0.0.0.0"), help="Host de escucha")
    p_start.add_argument("--port", type=int, default=int(os.getenv("PORT", "8000")), help="Puerto HTTP")
    p_start.add_argument(
        "--force-rebuild",
        action="store_true",
        default=os.getenv("FORCE_REBUILD", "0") == "1",
        help="Re-ejecutar el pipeline aunque la DB ya tenga datos",
    )
    p_start.add_argument(
        "--reload",
        action="store_true",
        default=os.getenv("RELOAD", "0") == "1",
        help="Activar recarga en caliente de FastAPI (útil con bind mounts)",
    )

    args = parser.parse_args(argv)

    if args.command == "build":
        return _cmd_build(args.no_files)

    if args.command == "serve":
        uvicorn.run("epm_ice.api.app:app", host=args.host, port=args.port, reload=args.reload)
        return 0

    if args.command == "export-cards":
        paths = export_all_household_cards()
        print(f"Fichas generadas ({len(paths) - 1} hogares + index.html) en {paths[0].parent}")
        return 0

    if args.command == "start":
        return _cmd_start(args.host, args.port, args.force_rebuild, reload=args.reload)

    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
