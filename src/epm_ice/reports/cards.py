"""
Generador de las 22 fichas individuales por hogar (HTML autocontenido listo para PDF/impresión)
leyendo directamente desde la base de datos SQLAlchemy mediante ICERepository.
"""
from __future__ import annotations

import html
from pathlib import Path

from epm_ice.config import Settings, get_settings
from epm_ice.domain.schemas import HouseholdRecord
from epm_ice.infrastructure.database import create_db_engine, create_session_factory, init_db
from epm_ice.infrastructure.repository import ICERepository


def _badge_color(cat: str) -> tuple[str, str]:
    if cat == "Eficiente":
        return "#dcfce7", "#166534"
    if cat == "Moderado":
        return "#dbeafe", "#1e40af"
    if cat == "Por mejorar":
        return "#fef3c7", "#92400e"
    return "#fee2e2", "#991b1b"


def _render_hourly_svg(curva: list[float]) -> str:
    max_v = max(curva) if curva and max(curva) > 0 else 1.0
    bars = []
    for h, val in enumerate(curva[:24]):
        height = max(2.0, (val / max_v) * 90.0)
        x = 12 + h * 24
        y = 104 - height
        color = "#d97706" if 18 <= h <= 21 else "#007934"
        bars.append(
            f'<rect x="{x}" y="{y:.1f}" width="18" height="{height:.1f}" rx="3" fill="{color}">'
            f"<title>{h}h: {val:.3f} kWh</title></rect>"
            f'<text x="{x + 9}" y="118" text-anchor="middle" font-size="9" fill="#64748b">{h}</text>'
        )
    return (
        '<svg viewBox="0 0 600 126" width="100%" height="135" role="img" '
        'aria-label="Curva horaria 0 a 23 horas">'
        + "".join(bars)
        + "</svg>"
    )


def render_household_card_html(h: HouseholdRecord, total_households: int) -> str:
    bg_b, fg_b = _badge_color(h.categoria_ice)
    firmas_html = "".join(
        f"<li><strong>{html.escape(f.equipo)}</strong> ({html.escape(f.confianza)}): "
        f"{html.escape(f.evidencia)}</li>"
        for f in h.firmas_nilm
    )
    prop_rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td><strong>{v}%</strong></td></tr>"
        for k, v in sorted(h.propensiones.items(), key=lambda x: x[1], reverse=True)
    )
    hourly_svg = _render_hourly_svg(h.curva_24h)

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Ficha Hogar {html.escape(h.id_service)} · EPM ICE</title>
  <style>
    body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #f3f6f9; color: #0f172a; margin: 0; padding: 1.5rem; }}
    .sheet {{ max-width: 920px; margin: 0 auto; background: #fff; border-radius: 14px; border: 1px solid #e2e8f0; padding: 1.6rem 1.8rem; box-shadow: 0 4px 18px rgba(15,23,42,.06); }}
    .head {{ display: flex; justify-content: space-between; align-items: center; gap: 1rem; border-bottom: 2px solid #007934; padding-bottom: 0.9rem; margin-bottom: 1.2rem; flex-wrap: wrap; }}
    .title {{ margin: 0; font-size: 1.35rem; color: #007934; }}
    .sub {{ color: #64748b; font-size: 0.85rem; margin-top: 0.2rem; }}
    .pill {{ background: {bg_b}; color: {fg_b}; padding: 0.35rem 0.8rem; border-radius: 999px; font-weight: 700; font-size: 0.88rem; }}
    .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.75rem; margin-bottom: 1.2rem; }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1.1rem; }}
    .kpi {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 0.75rem 0.9rem; }}
    .kpi .l {{ font-size: 0.74rem; color: #64748b; font-weight: 600; }}
    .kpi .v {{ font-size: 1.2rem; font-weight: 800; margin-top: 0.15rem; }}
    .box {{ border: 1px solid #e2e8f0; border-radius: 10px; padding: 0.95rem 1.1rem; margin-bottom: 1rem; }}
    .box h3 {{ margin: 0 0 0.55rem; font-size: 0.95rem; color: #00558c; text-transform: uppercase; letter-spacing: 0.03em; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; }}
    td, th {{ padding: 0.42rem 0.5rem; border-bottom: 1px solid #e2e8f0; text-align: left; }}
    .offer {{ background: linear-gradient(125deg, #007934, #00558c); color: #fff; border-radius: 10px; padding: 1rem 1.2rem; }}
    .alert {{ background: #fef2f2; border: 1px solid #fecaca; color: #991b1b; border-radius: 8px; padding: 0.65rem 0.9rem; font-size: 0.84rem; margin-bottom: 1rem; }}
    .nav {{ max-width: 920px; margin: 0 auto 0.8rem; display: flex; justify-content: space-between; font-size: 0.85rem; }}
    .nav a {{ color: #00558c; font-weight: 600; text-decoration: none; }}
    @media print {{ body {{ background: #fff; padding: 0; }} .sheet {{ box-shadow: none; border: none; }} .nav {{ display: none; }} }}
    @media (max-width: 720px) {{ .grid-4, .grid-2 {{ grid-template-columns: 1fr 1fr; }} }}
  </style>
</head>
<body>
  <div class="nav">
    <a href="index.html">← Volver al índice de 22 hogares</a>
    <a href="javascript:window.print()">Imprimir / Guardar PDF</a>
  </div>
  <article class="sheet">
    <header class="head">
      <div>
        <h1 class="title">Ficha de Comportamiento Energético · Hogar {html.escape(h.id_service)}</h1>
        <div class="sub">Conexión {html.escape(h.tipo_conexion)} · Arquetipo: <strong>{html.escape(h.arquetipo)}</strong> · Ranking #{h.ranking_ice} / {total_households}</div>
      </div>
      <span class="pill">ICE {h.ICE:.1f} / 100 · Nota {html.escape(h.calificacion_letra)} ({html.escape(h.categoria_ice)})</span>
    </header>

    <div class="alert"><strong>Alerta proactiva:</strong> {html.escape(h.alerta_proactiva)}</div>

    <section class="grid-4">
      <div class="kpi"><div class="l">Consumo Diario</div><div class="v">{h.cons_diario_prom:.2f} kWh/d</div></div>
      <div class="kpi"><div class="l">Hora Punta (18h–21h)</div><div class="v">{h.pct_punta:.1f}%</div></div>
      <div class="kpi"><div class="l">Factor de Potencia</div><div class="v">{h.pf_promedio:.3f}</div></div>
      <div class="kpi"><div class="l">Ahorro Potencial El Niño</div><div class="v">{h.ahorro_total_kwh_anio:.0f} kWh/año</div></div>
    </section>

    <section class="box">
      <h3>Perfil Horario Promedio (0h–23h · Naranja = Hora Punta 18h–21h)</h3>
      {hourly_svg}
    </section>

    <section class="grid-2">
      <div class="box">
        <h3>Sub-índices ICE (0–100)</h3>
        <table>
          <tr><td>Eficiencia de carga base (25%)</td><td><strong>{h.score_eficiencia_base:.1f}</strong></td></tr>
          <tr><td>Gestión de hora punta (25%)</td><td><strong>{h.score_gestion_punta:.1f}</strong></td></tr>
          <tr><td>Calidad eléctrica CREG 015 (20%)</td><td><strong>{h.score_calidad_electrica:.1f}</strong></td></tr>
          <tr><td>Salud de pago y PSE (20%)</td><td><strong>{h.score_salud_pago:.1f}</strong></td></tr>
          <tr><td>Estabilidad y solar (10%)</td><td><strong>{h.score_estabilidad_solar:.1f}</strong></td></tr>
        </table>
      </div>
      <div class="box">
        <h3>Desagregación NILM (Error {h.max_error_coherencia:.6f} kWh)</h3>
        <table>
          <tr><td>Carga base (nevera / standby)</td><td><strong>{h.carga_base_pct:.1f}%</strong></td></tr>
          <tr><td>Ducha / cocción mañana (05–09h)</td><td><strong>{h.ducha_coccion_manana_pct:.1f}%</strong></td></tr>
          <tr><td>Actividad diurna / lavado (10–17h)</td><td><strong>{h.actividad_diurna_lavado_pct:.1f}%</strong></td></tr>
          <tr><td>Iluminación / TV noche (18–23h)</td><td><strong>{h.iluminacion_tv_noche_pct:.1f}%</strong></td></tr>
          <tr><td>Otras madrugada (00–04h)</td><td><strong>{h.otras_madrugada_pct:.1f}%</strong></td></tr>
        </table>
      </div>
    </section>

    <section class="grid-2">
      <div class="box">
        <h3>Firmas Físicas Detectadas (NILM)</h3>
        <ul style="margin:0; padding-left:1.1rem; font-size:0.83rem; line-height:1.5;">
          {firmas_html}
        </ul>
      </div>
      <div class="box">
        <h3>Salud Financiera y Propensión Portafolio EPM</h3>
        <div style="font-size:0.83rem; margin-bottom:0.5rem;">
          Factura prom.: <strong>${h.valor_factura_prom:,.0f} COP</strong> · Pagadas: <strong>{h.pct_pagadas * 100:.0f}%</strong> ·
          Reactiva cobrada: <strong>${h.cobro_reactiva_cop:,.0f} COP</strong> · Mora máx.: <strong>{h.max_dias_mora} días</strong>
        </div>
        <table>{prop_rows}</table>
      </div>
    </section>

    <section class="offer">
      <div style="font-size:0.76rem; opacity:0.9; font-weight:700;">OFERTA RECOMENDADA EPM · NUEVO NEGOCIO: {html.escape(h.nuevo_negocio_sugerido)}</div>
      <div style="font-size:1.08rem; font-weight:800; margin:0.2rem 0;">{html.escape(h.producto_principal)} ({h.propension_principal_pct}%) + {html.escape(h.producto_secundario)} ({h.propension_secundario_pct}%)</div>
      <div style="font-size:0.84rem; opacity:0.95;">{html.escape(h.justificacion_comercial)} Ahorro estimado El Niño: <strong>${h.ahorro_cop_anio:,.0f} COP/año</strong> ({h.kw_punta_evitados:.3f} kW evitados en punta).</div>
    </section>
  </article>
</body>
</html>
"""


def export_all_household_cards(
    settings: Settings | None = None, output_dir: Path | None = None
) -> list[Path]:
    """Genera las 22 fichas HTML individuales y un índice navegable desde la base SQLite."""
    cfg = settings or get_settings()
    target_dir = output_dir or (cfg.output_dir / "fichas")
    target_dir.mkdir(parents=True, exist_ok=True)

    engine = create_db_engine(cfg.database_url)
    init_db(engine)
    session_factory = create_session_factory(engine)
    with session_factory() as session:
        households = ICERepository(session).list_households()
    engine.dispose()

    written: list[Path] = []
    rows_index = []
    total = len(households)
    for h in households:
        fname = f"ficha_{h.id_service}.html"
        fpath = target_dir / fname
        fpath.write_text(render_household_card_html(h, total), encoding="utf-8")
        written.append(fpath)
        rows_index.append(
            f"<tr><td>#{h.ranking_ice}</td><td><strong>{html.escape(h.id_service)}</strong></td>"
            f"<td>{h.ICE:.1f} ({html.escape(h.calificacion_letra)})</td>"
            f"<td>{html.escape(h.arquetipo)}</td><td>{h.cons_diario_prom:.2f} kWh/d</td>"
            f"<td>{html.escape(h.producto_principal)} ({h.propension_principal_pct}%)</td>"
            f'<td><a href="{fname}">Abrir ficha →</a></td></tr>'
        )

    index_html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <title>Índice de {total} Fichas de Hogares · EPM ICE</title>
  <style>
    body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #f3f6f9; color: #0f172a; margin: 0; padding: 2rem; }}
    .wrap {{ max-width: 1080px; margin: 0 auto; background: #fff; border-radius: 14px; border: 1px solid #e2e8f0; padding: 1.5rem 1.8rem; }}
    h1 {{ margin: 0 0 0.3rem; color: #007934; font-size: 1.4rem; }}
    p {{ color: #64748b; margin-top: 0; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
    th, td {{ padding: 0.6rem 0.7rem; border-bottom: 1px solid #e2e8f0; text-align: left; }}
    th {{ background: #f8fafc; color: #64748b; font-size: 0.76rem; text-transform: uppercase; }}
    a {{ color: #00558c; font-weight: 700; text-decoration: none; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Fichas Individuales de Comportamiento Energético ({total} Hogares)</h1>
    <p>Entregable Hackatón Innóvate Grupo EPM 2026 · Generado automáticamente desde SQLite (SQLAlchemy).</p>
    <table>
      <thead>
        <tr><th>Ranking</th><th>Hogar</th><th>ICE</th><th>Arquetipo</th><th>Consumo</th><th>Oferta Top EPM</th><th>Ficha</th></tr>
      </thead>
      <tbody>{"".join(rows_index)}</tbody>
    </table>
  </div>
</body>
</html>
"""
    index_path = target_dir / "index.html"
    index_path.write_text(index_html, encoding="utf-8")
    written.append(index_path)
    return written
