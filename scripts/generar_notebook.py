"""
Genera y ejecuta el Jupyter Notebook reproducible (notebooks/analisis_ice_epm.ipynb)
con salidas reales embebidas (tablas, métricas y gráficas Matplotlib en base64 PNG)
para revisión directa en GitHub y Jupyter sin dependencias externas de nbconvert.
"""
from __future__ import annotations

import ast
import base64
import contextlib
import io
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

NB_DIR = ROOT / "notebooks"
NB_PATH = NB_DIR / "analisis_ice_epm.ipynb"


def md_cell(text: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.strip().splitlines()],
    }


def code_cell(code: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in code.strip().splitlines()],
    }


def _execute_cells(cells: list[dict]) -> list[dict]:
    """Ejecuta las celdas de código en un namespace compartido y captura stdout, tablas y figuras."""
    ns: dict = {"__name__": "__main__"}
    exec_count = 0

    for cell in cells:
        if cell["cell_type"] != "code":
            continue
        exec_count += 1
        cell["execution_count"] = exec_count
        src = "".join(cell["source"])
        stdout_buf = io.StringIO()
        outputs: list[dict] = []

        plt.close("all")
        tree = ast.parse(src)
        body_stmts = list(tree.body)
        tail_expr_node = None
        if body_stmts and isinstance(body_stmts[-1], ast.Expr):
            tail_expr_node = body_stmts.pop()

        body_mod = ast.Module(body=body_stmts, type_ignores=[])
        result_obj = None

        with contextlib.redirect_stdout(stdout_buf):
            if body_stmts:
                exec(compile(body_mod, f"<cell-{exec_count}>", "exec"), ns)
            if tail_expr_node is not None:
                expr_code = ast.Expression(body=tail_expr_node.value)
                result_obj = eval(compile(expr_code, f"<cell-{exec_count}-expr>", "eval"), ns)

        text_out = stdout_buf.getvalue()
        if text_out:
            outputs.append(
                {
                    "output_type": "stream",
                    "name": "stdout",
                    "text": [line + "\n" for line in text_out.splitlines()],
                }
            )

        if result_obj is not None:
            data: dict[str, object] = {"text/plain": [repr(result_obj)]}
            if isinstance(result_obj, pd.DataFrame):
                data["text/html"] = [result_obj.to_html(max_rows=30, border=0)]
            outputs.append(
                {
                    "output_type": "execute_result",
                    "execution_count": exec_count,
                    "metadata": {},
                    "data": data,
                }
            )

        # Capturar todas las figuras activas de Matplotlib como PNG base64
        for fig_num in plt.get_fignums():
            fig = plt.figure(fig_num)
            buf = io.BytesIO()
            fig.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor="white")
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            outputs.append(
                {
                    "output_type": "display_data",
                    "metadata": {},
                    "data": {
                        "image/png": b64,
                        "text/plain": ["<Figure>"],
                    },
                }
            )
        plt.close("all")
        cell["outputs"] = outputs

    return cells


def main() -> None:
    NB_DIR.mkdir(exist_ok=True)
    cells = [
        md_cell(
            """
# Hackatón Innóvate Grupo EPM 2026 · Índice de Comportamiento Energético (ICE)

Este cuaderno documenta y ejecuta de extremo a extremo el pipeline analítico de nuestra solución **EPM Smart Energy (ICE)** sobre los datos reales de 22 hogares con medidores inteligentes AMI (estrato 1–3):

1. **ETL y Auditoría de Calidad:** carga de las 5 tablas AMI/facturación + portafolio oficial, **deduplicación 3× de conceptos de factura** (verificada contra `payment_value`) y filtrado de lecturas `va == 0`.
2. **NILM Híbrido (100% coherente):** descomposición aditiva de `cons` en 5 usos (error máximo `~0 kWh`) + detección física de electrodomésticos por Factor de Potencia (`PF`), corriente pico (`ia/ib`), energía reactiva e inyección solar.
3. **Índice de Comportamiento Energético (ICE, 0–100):** 5 sub-índices normativos calibrados con referencias UPME / CREG 015, segmentación K-Means + arquetipos explicables y **Zona de Eficiencia (Opower)**.
4. **Estacionalidad y Correlaciones:** evolución mensual 2025–2026 y correlación de Pearson frente al ICE.
5. **Modelo Predictivo (Ridge Temporal):** backtest real de los últimos 30 días (`MAE`, `RMSE`, `WAPE` global robusto).
6. **Impacto ante el Fenómeno de El Niño:** cuantificación en `kWh/año`, `MW` evitados en hora punta (18h–21h) y proyección regional a `100,000` hogares EPM (`GWh/año`).
7. **Portafolio EPM (Propensity Scoring) y Nuevos Negocios:** recomendación personalizada y 3 propuestas comerciales de alto impacto.
"""
        ),
        code_cell(
            """
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path('..').resolve() if Path('..').resolve().joinpath('src').exists() else Path('.').resolve()
if str(ROOT / 'src') not in sys.path:
    sys.path.insert(0, str(ROOT / 'src'))

from epm_ice.pipeline.etl import cargar_tablas, desglosar_conceptos, resumen_pagos_facturas
from epm_ice.pipeline.nilm import estimar_usos_hogar
from epm_ice.pipeline.ice import calcular_ice
from epm_ice.pipeline.forecasting import evaluar_modelo_predictivo, calcular_estacionalidad_y_correlaciones
from epm_ice.pipeline.el_nino import simular_impacto_el_nino
from epm_ice.pipeline.recomendador import recomendar_portafolio, NUEVOS_NEGOCIOS

plt.rcParams['figure.facecolor'] = 'white'
plt.rcParams['axes.grid'] = True
plt.rcParams['grid.alpha'] = 0.25
print('Entorno cargado correctamente desde:', ROOT)
"""
        ),
        md_cell(
            """
## 1. ETL y Auditoría de Calidad de Datos

Durante la auditoría exploratoria identificamos dos hallazgos críticos en los datos crudos que corregimos sistemáticamente en el ETL:
- **Triplicación (`3×`) en la columna `concepts` de `facturas.csv`:** cada concepto viene repetido 3 veces dentro del arreglo JSON por factura; al deduplicar, la suma de conceptos coincide exactamente con `payment_value`.
- **Lecturas con voltaje `va == 0`:** se filtran al calcular promedios y desviaciones de voltaje para evitar sesgos artificiales, manteniendo un contador explícito (`horas_sin_voltaje`) como señal de calidad de red.
"""
        ),
        code_cell(
            """
tablas = cargar_tablas(data_dir=ROOT / 'datos', portfolio_path=ROOT / 'portafolio.csv')
conceptos = desglosar_conceptos(tablas['facturas'])
pagos = resumen_pagos_facturas(tablas['facturas'])

print(f"Lecturas horarias AMI (consumos.csv): {len(tablas['consumos']):,} registros | {tablas['consumos']['id_service'].nunique()} hogares")
print(f"Rango temporal AMI: {tablas['consumos']['dt'].min()} -> {tablas['consumos']['dt'].max()}")
print(f"Facturas analizadas: {len(tablas['facturas']):,} | Conceptos únicos tras deduplicación 3x: {len(conceptos):,}")
print(f"Registros de mora: {len(tablas['mora_hogar']):,} | Productos en portafolio EPM: {len(tablas['portafolio'])}")
"""
        ),
        md_cell(
            """
## 2. Desagregación NILM Híbrida (100% Coherente) y Firmas Físicas

Nuestro modelo NILM garantiza **conservación exacta de energía** (`sum(5 usos) == cons`, error `< 1e-12 kWh`) y complementa la desagregación horaria con detección física de cargas usando Factor de Potencia (`PF`), corriente pico (`ia/ib`), energía reactiva inductiva/capacitiva e inyección solar (`injec`).
"""
        ),
        code_cell(
            """
consumos_nilm, nilm_resumen = estimar_usos_hogar(tablas['consumos'])
print(f"Error máximo de coherencia NILM: {nilm_resumen['max_error_coherencia'].max():.12f} kWh")
print(f"Factor de Potencia (PF) promedio del piloto: {nilm_resumen['pf_promedio'].mean():.3f}")

fig, ax = plt.subplots(figsize=(12, 4.5))
plot_df = nilm_resumen.sort_values('carga_base_pct', ascending=False).set_index('id_service')
cols = [
    ('carga_base_pct', 'Carga Base (Nevera/Standby)', '#00558c'),
    ('ducha_coccion_manana_pct', 'Mañana (Ducha/Cocción)', '#d97706'),
    ('actividad_diurna_lavado_pct', 'Diurno (Lavado/Motores)', '#007934'),
    ('iluminacion_tv_noche_pct', 'Noche (Iluminación/TV)', '#6cc24a'),
    ('otras_madrugada_pct', 'Otras Madrugada', '#94a3b8'),
]
bottom = np.zeros(len(plot_df))
for col, label, color in cols:
    vals = plot_df[col].to_numpy()
    ax.bar(plot_df.index, vals, bottom=bottom, label=label, color=color, width=0.72)
    bottom += vals

ax.set_title('Desagregación NILM 100% Coherente por Hogar (% del Consumo Total)', fontweight='bold')
ax.set_ylabel('% del consumo total')
ax.set_ylim(0, 105)
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=False)
plt.tight_layout()
"""
        ),
        md_cell(
            """
## 3. Índice de Comportamiento Energético (ICE 0–100) y Segmentación

El **ICE** se define con escalas normativas absolutas (escalables a millones de clientes sin recalibrar percentiles relativos) ponderando 5 dimensiones:
- **Eficiencia de Carga Base (25%):** consumo diario frente a subsistencia UPME + `%` de carga base.
- **Gestión de Hora Punta 18h–21h (25%):** concentración de consumo en franja crítica nacional.
- **Calidad Eléctrica (20%):** Factor de Potencia (CREG 015 ≥ 0.90) + ratio de energía reactiva en exceso.
- **Salud de Pago (20%):** tasa de facturas pagadas + adopción digital PSE − penalización por mora.
- **Estabilidad y Autogeneración Solar (10%):** baja variabilidad diaria + bono solar.
"""
        ),
        code_cell(
            """
ice_df = calcular_ice(consumos_nilm, nilm_resumen, pagos, tablas['mora_hogar'], conceptos)
print("Distribución por Arquetipo:")
print(ice_df['arquetipo'].value_counts().to_string())
print("\\nDistribución por Categoría ICE:")
print(ice_df['categoria_ice'].value_counts().to_string())

ice_df[[
    'ranking_ice', 'id_service', 'ICE', 'calificacion_letra', 'categoria_ice',
    'arquetipo', 'cons_diario_prom', 'pct_punta', 'pf_promedio',
    'score_salud_pago', 'cobro_reactiva_cop'
]].head(22)
"""
        ),
        code_cell(
            """
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))

# Panel A: Mapa de Priorización ICE vs Consumo Diario
palette = {
    'Eficiente / Estable': '#007934',
    'Alto Consumo Base': '#00558c',
    'Alto Consumo en Punta': '#d97706',
    'Vulnerable en Mora': '#dc2626',
    'Prosumidor / Alerta Reactiva y Mora': '#7c3aed',
}
for arq, grp in ice_df.groupby('arquetipo'):
    axes[0].scatter(
        grp['cons_diario_prom'], grp['ICE'],
        s=grp['pct_punta'] * 6.5, alpha=0.85,
        color=palette.get(arq, '#475569'), edgecolors='white', linewidth=1.2, label=arq
    )
    for _, r in grp.iterrows():
        axes[0].annotate(r['id_service'], (r['cons_diario_prom'], r['ICE'] + 1.4), fontsize=8, ha='center')

axes[0].axhline(65, color='#94a3b8', linestyle='--', linewidth=1)
axes[0].set_title('Mapa de Priorización: ICE vs. Consumo Diario', fontweight='bold')
axes[0].set_xlabel('Consumo diario promedio (kWh/día)')
axes[0].set_ylabel('ICE (0–100)')
axes[0].set_ylim(25, 102)
axes[0].legend(fontsize=7.5, loc='lower left')

# Panel B: Curva Horaria Promedio por Arquetipo (destacando Hora Punta 18h-21h)
curva_arq = (
    consumos_nilm.merge(ice_df[['id_service', 'arquetipo']], on='id_service')
    .groupby(['arquetipo', 'hour'])['cons'].mean().unstack(0)
)
axes[1].axvspan(18, 21, color='#fef3c7', alpha=0.85, label='Hora Punta (18h–21h)')
for arq in curva_arq.columns:
    axes[1].plot(curva_arq.index, curva_arq[arq], marker='o', markersize=3.5, linewidth=2,
                 color=palette.get(arq, '#475569'), label=arq)
axes[1].set_title('Perfil Horario Promedio (0h–23h) por Arquetipo', fontweight='bold')
axes[1].set_xlabel('Hora del día')
axes[1].set_ylabel('kWh promedio / hora')
axes[1].set_xticks(range(0, 24, 2))
axes[1].legend(fontsize=7.5, loc='upper left')
plt.tight_layout()
"""
        ),
        md_cell(
            """
## 4. Estacionalidad Mensual y Correlaciones con el ICE

Analizamos la evolución mensual agregada del piloto y el coeficiente de correlación de Pearson entre las principales variables operativas/financieras y el ICE.
"""
        ),
        code_cell(
            """
mensual_df, corr_df = calcular_estacionalidad_y_correlaciones(consumos_nilm, ice_df)
corr_ice = corr_df['ICE'].drop('ICE').sort_values()

fig, axes = plt.subplots(1, 2, figsize=(13, 4.2))

axes[0].plot(mensual_df['month'], mensual_df['cons_diario_prom_hogar'], marker='o', color='#007934', linewidth=2.2)
axes[0].fill_between(range(len(mensual_df)), mensual_df['cons_diario_prom_hogar'], color='#007934', alpha=0.1)
axes[0].set_title('Estacionalidad Mensual del Consumo (kWh/día por hogar)', fontweight='bold')
axes[0].set_ylabel('kWh / día promedio')
axes[0].tick_params(axis='x', rotation=45)

colors_corr = ['#dc2626' if v < 0 else '#007934' for v in corr_ice.values]
axes[1].barh(corr_ice.index, corr_ice.values, color=colors_corr)
axes[1].axvline(0, color='#334155', linewidth=1)
axes[1].set_xlim(-1, 1)
axes[1].set_title('Correlación de Pearson (r) con el ICE', fontweight='bold')
axes[1].set_xlabel('Correlación r')
plt.tight_layout()
"""
        ),
        md_cell(
            """
## 5. Modelo Predictivo de Consumo Diario (Backtest últimos 30 días reales)

Entrenamos una **Regresión Ridge Temporal** por hogar con variables autorregresivas (`lag_1`, `lag_7`, `ma_7`), calendario (`is_wknd`) y armónicos estacionales (`sin_m`, `cos_m`), evaluada con split temporal estricto sobre los últimos 30 días reales. Reportamos **WAPE global** por ser robusto ante caídas cercanas a 0 kWh.
"""
        ),
        code_cell(
            """
pred_df, pred_resumen, pred_detalle = evaluar_modelo_predictivo(consumos_nilm, dias_test=30, retornar_detalle=True)
print("Métricas globales de pronóstico (30 días):", pred_resumen)

# Visualizar 4 hogares representativos (mejor ICE, mediano, mayor consumo, prosumidor)
sample_ids = list(dict.fromkeys([
    ice_df.iloc[0]['id_service'],
    ice_df.iloc[len(ice_df)//2]['id_service'],
    ice_df.sort_values('cons_diario_prom', ascending=False).iloc[0]['id_service'],
    ice_df.iloc[-1]['id_service'],
]))[:4]

fig, axes = plt.subplots(2, 2, figsize=(13, 6.2), sharex=False)
for ax, hid in zip(axes.flat, sample_ids):
    sub = pred_detalle[pred_detalle['id_service'] == hid]
    wape_h = pred_df.loc[pred_df['id_service'] == hid, 'wape_pct'].values[0]
    ax.plot(sub['date'], sub['real_kwh'], label='Real', color='#00558c', marker='o', markersize=3)
    ax.plot(sub['date'], sub['pred_kwh'], label='Predicho Ridge', color='#007934', linestyle='--', linewidth=2)
    ax.set_title(f'Hogar {hid} · WAPE {wape_h:.1f}%', fontweight='bold', fontsize=10)
    ax.set_ylabel('kWh/día')
    ax.set_xticks(sub['date'].iloc[::7])
    ax.tick_params(axis='x', rotation=25, labelsize=8)
    ax.legend(fontsize=8)
plt.suptitle('Backtest Temporal 30 Días: Consumo Real vs. Predicho', fontweight='bold', y=1.01)
plt.tight_layout()
"""
        ),
        md_cell(
            """
## 6. Simulador de Impacto ante el Fenómeno de El Niño

Cuantificamos el ahorro anual en `kWh` y la potencia evitada en hora punta (`18h–21h`) tanto para los 22 hogares piloto como en escenarios de escalamiento masivo para EPM (estrato 1–3).
"""
        ),
        code_cell(
            """
nino_df, nino_resumen = simular_impacto_el_nino(ice_df, red_base_pct=0.15, red_punta_pct=0.20, hogares_escala_epm=100_000)
print("Resumen Escenario Base (15% base / 20% punta / 100,000 hogares):")
for k, v in nino_resumen.items():
    print(f"  - {k}: {v}")

escalas = [25_000, 50_000, 100_000, 250_000, 500_000]
escenarios = {
    'Conservador (10% base / 15% punta)': [simular_impacto_el_nino(ice_df, 0.10, 0.15, e)[1]['gwh_anio_escala'] for e in escalas],
    'Base (15% base / 20% punta)': [simular_impacto_el_nino(ice_df, 0.15, 0.20, e)[1]['gwh_anio_escala'] for e in escalas],
    'Ambicioso (25% base / 30% punta)': [simular_impacto_el_nino(ice_df, 0.25, 0.30, e)[1]['gwh_anio_escala'] for e in escalas],
}

fig, ax = plt.subplots(figsize=(10, 4.2))
for nombre, vals in escenarios.items():
    ax.plot([e / 1000 for e in escalas], vals, marker='o', linewidth=2.2, label=nombre)
ax.set_title('Escalamiento Regional ante el Fenómeno de El Niño (GWh preservados / año)', fontweight='bold')
ax.set_xlabel('Hogares estrato 1–3 intervenidos (miles)')
ax.set_ylabel('Energía preservada (GWh / año)')
ax.legend()
plt.tight_layout()
"""
        ),
        md_cell(
            """
## 7. Recomendación de Portafolio EPM (Propensity Scoring) y Nuevos Negocios

Cada hogar recibe un puntaje de afinidad (`0–100%`) sobre los 6 productos oficiales de `portafolio.csv` más la asignación a uno de los **3 nuevos negocios propuestos** (*Bono Reactiva Cero*, *Prepago Inteligente + Alerta El Niño* y *Comunidad Solar & VPP Barrial*).
"""
        ),
        code_cell(
            """
rec_df = recomendar_portafolio(ice_df, tablas['portafolio'])
print("Distribución de Producto Principal Recomendado:")
print(rec_df['producto_principal'].value_counts().to_string())
print("\\nNuevos Negocios Propuestos:")
for b in NUEVOS_NEGOCIOS:
    print(f"  * [{b['codigo']}] {b['nombre']}: {b['dirigido_a']}")

rec_df[[
    'id_service', 'producto_principal', 'propension_principal_pct',
    'producto_secundario', 'propension_secundario_pct', 'nuevo_negocio_sugerido'
]].head(22)
"""
        ),
        md_cell(
            """
## 8. Privacidad de Datos y Declaración de Uso de IA (T&C)

- **Privacidad y Términos:** Los archivos CSV crudos de `datos/`, `datos-reto.zip` y la base de datos SQLite local (`*.db`) están excluidos de control de versiones mediante `.gitignore`. Solo se publican código fuente, pruebas, metodología y resultados agregados.
- **Uso de IA:** Se empleó asistencia de IA para diseño de arquitectura de software (FastAPI, SQLAlchemy, React/TypeScript), auditoría automatizada de calidad de datos (triplicación 3× en `concepts` y lecturas `va == 0`) y generación de visualizaciones, validando todas las cifras numéricas y pruebas automatizadas (`pytest`) directamente sobre el código y los datos del reto.
"""
        ),
    ]

    executed_cells = _execute_cells(cells)
    nb = {
        "cells": executed_cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    NB_PATH.write_text(json.dumps(nb, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Notebook completo generado y ejecutado con éxito en {NB_PATH}")


if __name__ == "__main__":
    main()
