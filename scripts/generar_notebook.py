"""
Genera el Jupyter Notebook reproducible (notebooks/analisis_ice_epm.ipynb)
con el MVP completo: ETL, NILM, ICE, Zona de Eficiencia, Pronóstico (Backtest 30d),
Simulador El Niño y Portafolio + Nuevos Negocios.
"""
import json
from pathlib import Path

NB_DIR = Path("notebooks")
NB_PATH = NB_DIR / "analisis_ice_epm.ipynb"


def md_cell(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": [line + "\n" for line in text.strip().splitlines()]}


def code_cell(code: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in code.strip().splitlines()],
    }


def main():
    NB_DIR.mkdir(exist_ok=True)
    cells = [
        md_cell(
            "# Hackatón Innóvate Grupo EPM 2026 · MVP Índice de Comportamiento Energético (ICE)\n"
            "Pipeline reproducible y auditado:\n"
            "1. **ETL y Auditoría de Calidad** (AMI horarios, facturación con **deduplicación 3× de `concepts`**, filtrado de voltaje `va > 0`, mora y portafolio EPM).\n"
            "2. **NILM heurístico** con verificación de coherencia exacta (100% de `cons`).\n"
            "3. **ICE (0–100)**, Arquetipos, **Zona de Eficiencia (Opower)** y **Explicador de Factura (Bidgely)**.\n"
            "4. **Modelo Predictivo (Ridge Temporal)** con validación en los últimos 30 días (`MAE`, `RMSE`, `WAPE` global robusto).\n"
            "5. **Correlaciones y Estacionalidad**.\n"
            "6. **Simulador Fenómeno de El Niño** (`kWh`, `MW` en punta, `GWh`) y **Portafolio + Nuevos Negocios**."
        ),
        code_cell(
            "import sys\nfrom pathlib import Path\nsys.path.append(str(Path('..').resolve()))\n\n"
            "import pandas as pd\nimport matplotlib.pyplot as plt\n"
            "from src.etl import cargar_tablas, desglosar_conceptos, resumen_pagos_facturas\n"
            "from src.nilm import estimar_usos_hogar\nfrom src.ice import calcular_ice\n"
            "from src.forecasting import evaluar_modelo_predictivo, calcular_estacionalidad_y_correlaciones\n"
            "from src.el_nino import simular_impacto_el_nino\nfrom src.recomendador import recomendar_portafolio"
        ),
        md_cell("## 1. ETL y Desagregación NILM (100% coherente)"),
        code_cell(
            "tablas = cargar_tablas(Path('../datos'))\ntablas['portafolio'] = pd.read_csv('../portafolio.csv')\n"
            "conceptos = desglosar_conceptos(tablas['facturas'])\npagos = resumen_pagos_facturas(tablas['facturas'])\n"
            "consumos_nilm, nilm_resumen = estimar_usos_hogar(tablas['consumos'])\n"
            "print('Error máximo de coherencia NILM (kWh):', nilm_resumen['max_error_coherencia'].max())"
        ),
        md_cell("## 2. ICE, Arquetipos, Zona de Eficiencia y Explicador de Factura"),
        code_cell(
            "ice_df = calcular_ice(consumos_nilm, nilm_resumen, pagos, tablas['mora_hogar'], conceptos)\n"
            "ice_df[['id_service', 'ICE', 'categoria_ice', 'arquetipo', 'meta_zona_eficiencia_kwh_dia', 'cobro_reactiva_cop', 'alerta_proactiva']]"
        ),
        md_cell("## 3. Validación del Modelo Predictivo (Backtest 30 días) y Correlaciones"),
        code_cell(
            "pred_df, pred_resumen = evaluar_modelo_predictivo(consumos_nilm, dias_test=30)\n"
            "print('Métricas globales de pronóstico:', pred_resumen)\n"
            "mensual_df, corr_df = calcular_estacionalidad_y_correlaciones(consumos_nilm, ice_df)\n"
            "corr_df['ICE'].sort_values()"
        ),
        md_cell("## 4. Simulador El Niño y Portafolio Recomendado"),
        code_cell(
            "nino_df, nino_resumen = simular_impacto_el_nino(ice_df)\n"
            "rec_df = recomendar_portafolio(ice_df, tablas['portafolio'])\n"
            "print('Impacto El Niño:', nino_resumen)\n"
            "rec_df[['id_service', 'producto_principal_cod', 'propension_principal_pct', 'nuevo_negocio_sugerido']]"
        ),
        md_cell(
            "## 5. Declaración de Uso de IA y Privacidad de Datos (T&C)\n"
            "- **Privacidad:** Los archivos CSV crudos de `datos/` permanecen locales y excluidos de Git (`.gitignore`); solo se publican código, metodología y resultados agregados.\n"
            "- **Uso de IA:** Se utilizó asistencia de IA para estructuración de código, auditoría de calidad de datos (detección de triplicación 3× en `concepts` y lecturas `va == 0`) y diseño UX del dashboard, con verificación numérica sobre los datos reales."
        ),
    ]
    nb = {
        "cells": cells,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python", "version": "3.11"}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    NB_PATH.write_text(json.dumps(nb, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Notebook MVP generado en {NB_PATH}")


if __name__ == "__main__":
    main()
