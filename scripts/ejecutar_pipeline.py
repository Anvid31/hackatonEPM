"""
Ejecuta el pipeline completo (ETL -> NILM -> ICE -> El Niño -> Forecast -> Recomendador)
y persiste los resultados tanto en SQLite (outputs/epm_ice.db) como en outputs/*.csv|json.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from epm_ice.pipeline.runner import run_pipeline


def main() -> None:
    summary = run_pipeline()
    print(f"Hogares procesados: {summary.hogares_procesados}")
    print(f"Base de datos: {summary.database_url}")
    print("Max error coherencia NILM (kWh):", summary.max_error_coherencia_nilm)
    print("Arquetipos:", summary.arquetipos)
    print("Forecast resumen:", summary.forecast_resumen)
    print("El Niño resumen:", summary.el_nino_resumen)


if __name__ == "__main__":
    main()
