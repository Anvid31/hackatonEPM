"""
Genera el Dashboard Corporativo EPM (dashboard_ice_epm.html) con:
  - Librería visual interactiva: Plotly.js (offline en assets/plotly.min.js) + íconos SVG + micro-animaciones CSS.
  - Rol 1: Analista EPM (Corporativo) con Mapa de Priorización ICE, Red/Forecast y Simulador El Niño.
  - Rol 2: Portal Cliente (Mi Energía EPM) estructurado en las 6 capas de Progressive Disclosure (Opower/Sense/Bidgely).
"""
import json
from pathlib import Path
import pandas as pd

OUT_DIR = Path("outputs")
HTML_OUT = Path("dashboard_ice_epm.html")


def main():
    maestra = pd.read_csv(OUT_DIR / "tabla_ice_22_hogares.csv")
    curvas = pd.read_csv(OUT_DIR / "curvas_horarias_22_hogares.csv").set_index("id_service")
    mensual = pd.read_csv(OUT_DIR / "estacionalidad_mensual.csv")
    corr = pd.read_csv(OUT_DIR / "correlaciones_ice.csv", index_col=0)
    forecast_res = json.loads((OUT_DIR / "resumen_forecast.json").read_text(encoding="utf-8"))
    fcast_det_df = pd.read_csv(OUT_DIR / "forecast_30d_detalle.csv")
    fcast_det = {}
    for hid, grp in fcast_det_df.groupby("id_service"):
        fcast_det[hid] = {
            "dates": grp["date"].tolist(),
            "real": grp["real_kwh"].tolist(),
            "pred": grp["pred_kwh"].tolist(),
        }
    nuevos_negocios = json.loads((OUT_DIR / "nuevos_negocios.json").read_text(encoding="utf-8"))
    portafolio = pd.read_csv("portafolio.csv")

    records = []
    for _, r in maestra.iterrows():
        d = r.to_dict()
        hid = d["id_service"]
        d["curva_24h"] = [float(curvas.loc[hid, str(h)]) for h in range(24)]
        d["propensiones"] = json.loads(d["propensiones_json"])
        d["firmas_nilm"] = json.loads(d["firmas_nilm_json"]) if isinstance(d.get("firmas_nilm_json"), str) else []
        records.append(d)

    template = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>EPM Smart Energy · Índice de Comportamiento Energético (ICE)</title>
  <script src="assets/plotly.min.js"></script>
  <style>
    :root {
      --bg: #f3f6f9;
      --surface: #ffffff;
      --surface-2: #f8fafc;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #64748b;
      --epm-green: #007934;
      --epm-lime: #6cc24a;
      --epm-blue: #00558c;
      --epm-grad: linear-gradient(125deg, #007934 0%, #006b5e 52%, #00558c 100%);
      --warn: #d97706;
      --danger: #dc2626;
      --shadow: 0 2px 12px rgba(15, 23, 42, 0.05);
      --shadow-hover: 0 8px 24px rgba(15, 23, 42, 0.09);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      overflow-x: hidden;
    }
    @keyframes fadeSlideUp {
      from { opacity: 0; transform: translateY(8px); }
      to { opacity: 1; transform: translateY(0); }
    }
    /* Topbar */
    .topbar {
      background: rgba(255, 255, 255, 0.94);
      backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border);
      padding: 0.8rem 2rem;
      display: flex;
      flex-wrap: wrap;
      gap: 1rem;
      justify-content: space-between;
      align-items: center;
      position: sticky;
      top: 0;
      z-index: 30;
    }
    .brand { display: flex; align-items: center; gap: 0.85rem; }
    .brand-badge {
      background: var(--epm-grad);
      color: #fff;
      font-weight: 800;
      padding: 0.45rem 0.8rem;
      border-radius: 10px;
      font-size: 0.95rem;
      box-shadow: 0 2px 8px rgba(0, 121, 52, 0.25);
    }
    .brand-title { font-weight: 700; font-size: 1.05rem; }
    .brand-sub { font-size: 0.78rem; color: var(--muted); }
    .role-switch {
      display: flex;
      background: #eaf0f6;
      padding: 0.25rem;
      border-radius: 999px;
      border: 1px solid var(--border);
      gap: 0.25rem;
    }
    .role-btn {
      border: none;
      background: transparent;
      color: var(--muted);
      padding: 0.48rem 1.1rem;
      border-radius: 999px;
      font-weight: 600;
      font-size: 0.85rem;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      transition: all 0.2s ease;
    }
    .role-btn.active {
      background: var(--surface);
      color: var(--epm-green);
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08);
    }
    .container { max-width: 1320px; margin: 0 auto; padding: 1.5rem 1.5rem 3.5rem; }
    .view { display: none; animation: fadeSlideUp 0.28s ease; }
    .view.active { display: block; }

    /* Subnav */
    .subnav {
      display: flex;
      gap: 0.5rem;
      flex-wrap: wrap;
      margin-bottom: 1.25rem;
      border-bottom: 1px solid var(--border);
      padding-bottom: 0.75rem;
    }
    .sub-btn {
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--muted);
      padding: 0.5rem 1rem;
      border-radius: 8px;
      font-weight: 600;
      font-size: 0.86rem;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .sub-btn:hover { border-color: var(--epm-green); color: var(--epm-green); }
    .sub-btn.active { background: var(--epm-green); color: #fff; border-color: var(--epm-green); }
    .subpanel { display: none; gap: 1.25rem; animation: fadeSlideUp 0.25s ease; min-width: 0; }
    .subpanel.active { display: grid; grid-template-columns: minmax(0, 1fr); }

    /* Cards & Layouts */
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 1.3rem 1.45rem;
      box-shadow: var(--shadow);
      transition: box-shadow 0.2s ease, transform 0.2s ease;
      min-width: 0;
      max-width: 100%;
    }
    .plotly-box { width: 100%; max-width: 100%; overflow: hidden; }
    .card:hover { box-shadow: var(--shadow-hover); }
    .section-eyebrow {
      font-size: 0.72rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--epm-green);
      margin-bottom: 0.2rem;
    }
    .card-title {
      margin: 0 0 0.9rem;
      font-size: 1.05rem;
      font-weight: 700;
      color: var(--text);
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 0.5rem;
    }
    .hero {
      background: var(--epm-grad);
      color: #fff;
      border-radius: 18px;
      padding: 1.6rem 1.9rem;
      display: grid;
      grid-template-columns: 1.35fr 1fr;
      gap: 1.5rem;
      align-items: center;
      box-shadow: 0 10px 28px rgba(0, 85, 140, 0.18);
    }
    @media (max-width: 900px) { .hero { grid-template-columns: 1fr; } }
    .hero-tag {
      display: inline-block;
      background: rgba(255, 255, 255, 0.16);
      padding: 0.22rem 0.75rem;
      border-radius: 999px;
      font-size: 0.76rem;
      font-weight: 600;
      margin-bottom: 0.5rem;
    }
    .hero h2 { margin: 0 0 0.4rem; font-size: 1.5rem; color: #fff; }
    .hero p { margin: 0; color: rgba(255, 255, 255, 0.9); font-size: 0.92rem; }
    .hero-metrics { display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.75rem; }
    .hero-stat {
      background: rgba(255, 255, 255, 0.13);
      border: 1px solid rgba(255, 255, 255, 0.2);
      border-radius: 12px;
      padding: 0.75rem 1rem;
    }
    .hero-stat span { display: block; font-size: 0.75rem; color: rgba(255, 255, 255, 0.84); }
    .hero-stat strong { font-size: 1.35rem; font-weight: 800; }

    .grid-2 { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 1.25rem; align-items: start; }
    .grid-2-eq { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.25rem; align-items: start; }
    .grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; }
    @media (max-width: 960px) { .grid-2, .grid-2-eq, .grid-3 { grid-template-columns: minmax(0, 1fr); } }

    .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); gap: 1rem; }
    .kpi-card { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 1rem 1.15rem; box-shadow: var(--shadow); }
    .kpi-lbl { font-size: 0.74rem; color: var(--muted); text-transform: uppercase; font-weight: 700; letter-spacing: 0.04em; }
    .kpi-num { font-size: 1.5rem; font-weight: 800; margin: 0.2rem 0; }
    .kpi-sub { font-size: 0.78rem; color: var(--muted); }

    /* Table */
    select { background: var(--surface-2); border: 1px solid var(--border); color: var(--text); padding: 0.45rem 0.8rem; border-radius: 8px; font-size: 0.86rem; font-weight: 500; }
    .table-wrap { overflow: auto; max-block-size: 440px; border: 1px solid var(--border); border-radius: 10px; }
    table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.84rem; }
    th, td { padding: 0.6rem 0.75rem; border-bottom: 1px solid var(--border); text-align: right; white-space: nowrap; }
    th:first-child, td:first-child, th:nth-child(3), td:nth-child(3) { text-align: left; }
    thead th { position: sticky; inset-block-start: 0; background: #f1f5f9; color: var(--muted); font-weight: 700; z-index: 1; }
    tbody tr:hover { background: #f8fafc; }
    .badge { display: inline-block; padding: 0.18rem 0.55rem; border-radius: 999px; font-size: 0.74rem; font-weight: 700; }
    .b-ok { background: #dcfce7; color: #166534; }
    .b-warn { background: #fef3c7; color: #92400e; }
    .b-bad { background: #fee2e2; color: #991b1b; }
    .b-info { background: #e0f2fe; color: #075985; }
    .btn-link {
      background: #eef6f0; color: var(--epm-green); border: 1px solid #bbf7d0;
      padding: 0.28rem 0.65rem; border-radius: 6px; font-weight: 600; font-size: 0.78rem; cursor: pointer;
    }
    .btn-link:hover { background: var(--epm-green); color: #fff; }

    /* Client Portal 6-Layer Architecture */
    .client-stack { display: grid; grid-template-columns: minmax(0, 1fr); gap: 1.35rem; max-width: 1120px; margin: 0 auto; }
    .context-bar {
      background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
      padding: 1rem 1.4rem; display: flex; justify-content: space-between; align-items: center;
      flex-wrap: wrap; gap: 1rem; box-shadow: var(--shadow); min-width: 0;
    }
    .hero-client {
      display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: 1.5rem; align-items: center;
    }
    @media (max-width: 820px) { .hero-client { grid-template-columns: minmax(0, 1fr); } }
    .gauge-wrap { text-align: center; padding: 0.75rem; background: var(--surface-2); border-radius: 14px; border: 1px solid var(--border); }
    .takeaway {
      background: #f0fdf4; border: 1px solid #bbf7d0; padding: 0.75rem 1rem;
      border-radius: 10px; font-size: 0.9rem; color: #14532d; font-weight: 500; margin-top: 0.6rem;
    }
    .takeaway.warn { background: #fffbeb; border-color: #fde68a; color: #78350f; }
    .action-card {
      background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px;
      padding: 1rem 1.1rem; display: flex; flex-direction: column; justify-content: space-between; gap: 0.5rem;
      transition: transform 0.18s ease, border-color 0.18s ease;
    }
    .action-card:hover { transform: translateY(-2px); border-color: var(--epm-green); }
    .action-icon {
      width: 34px; height: 34px; border-radius: 9px; background: #dcfce7; color: var(--epm-green);
      display: inline-flex; align-items: center; justify-content: center;
    }
    .offer-banner {
      background: var(--epm-grad); color: #fff; border-radius: 14px; padding: 1.25rem 1.5rem;
      display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 1rem;
      margin-top: 1rem;
    }
    .feedback-bar {
      background: var(--surface-2); border: 1px dashed #cbd5e1; border-radius: 14px;
      padding: 1rem 1.4rem; display: flex; justify-content: space-between; align-items: center;
      flex-wrap: wrap; gap: 1rem;
    }
    .chip-btn {
      background: var(--surface); border: 1px solid var(--border); padding: 0.4rem 0.85rem;
      border-radius: 999px; font-size: 0.82rem; font-weight: 600; cursor: pointer; transition: all 0.15s;
    }
    .chip-btn:hover, .chip-btn.selected { background: var(--epm-blue); color: #fff; border-color: var(--epm-blue); }
    input[type="range"] { width: 100%; accent-color: var(--epm-green); }

    /* Enlace a Guía de Datos en Topbar */
    .topbar-actions { display: flex; align-items: center; gap: 0.75rem; flex-wrap: wrap; }
    .guide-link {
      display: inline-flex; align-items: center; gap: 0.45rem;
      padding: 0.48rem 0.95rem; border-radius: 999px;
      border: 1px solid var(--border); background: var(--surface);
      color: var(--epm-blue); text-decoration: none;
      font-weight: 600; font-size: 0.84rem; transition: all 0.15s ease;
    }
    .guide-link:hover { border-color: var(--epm-blue); background: #f0f7fc; }

    /* Bandeja de Excepciones (Triaje Analista - diseño corporativo limpio) */
    .triage-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 0.85rem; }
    .triage-card {
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 12px; padding: 0.95rem 1.05rem; display: flex; flex-direction: column;
      justify-content: space-between; gap: 0.5rem; cursor: pointer;
      transition: border-color 0.15s ease, box-shadow 0.15s ease, transform 0.15s ease; text-align: left;
    }
    .triage-card:hover { border-color: var(--epm-blue); box-shadow: var(--shadow-hover); transform: translateY(-1px); }
    .triage-top { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; font-weight: 700; font-size: 0.88rem; color: var(--text); }
    .triage-id { display: inline-flex; align-items: center; gap: 0.45rem; }
    .status-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; background: var(--danger); }
    .status-dot.warn { background: var(--warn); }
    .status-dot.info { background: var(--epm-blue); }
    .triage-msg { font-size: 0.8rem; color: var(--muted); line-height: 1.45; }
    .triage-foot { display: flex; justify-content: space-between; align-items: center; font-size: 0.76rem; color: var(--epm-blue); font-weight: 600; padding-top: 0.35rem; border-top: 1px solid #f1f5f9; }

    /* Simulador personal cliente + Acordeón metodológico */
    .cli-sim-box {
      background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 14px;
      padding: 1rem 1.25rem; margin-top: 1rem; display: grid;
      grid-template-columns: 1.25fr 1fr; gap: 1.2rem; align-items: center;
    }
    @media (max-width: 820px) { .cli-sim-box { grid-template-columns: 1fr; } }
    .cli-sim-result {
      background: var(--surface); border: 1px solid #bbf7d0; border-radius: 12px;
      padding: 0.9rem 1.1rem; display: grid; gap: 0.4rem; text-align: center;
    }
    details.method-box {
      background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 0.8rem 1.1rem;
    }
    details.method-box summary {
      cursor: pointer; font-weight: 700; font-size: 0.88rem; color: var(--epm-blue); list-style: none;
      display: flex; align-items: center; gap: 0.5rem;
    }
    details.method-box summary::-webkit-details-marker { display: none; }
    details.method-box summary::before { content: "▸"; color: var(--epm-green); transition: transform 0.2s; display: inline-block; }
    details.method-box[open] summary::before { transform: rotate(90deg); }
    .btn-print {
      background: var(--epm-blue); color: #fff; border: none; padding: 0.45rem 0.9rem;
      border-radius: 8px; font-weight: 600; font-size: 0.82rem; cursor: pointer;
    }
    .btn-print:hover { opacity: 0.92; }

    /* Desglose de Calificación ICE y Firmas NILM en Portal Cliente */
    .grade-pill {
      display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.25rem 0.7rem;
      border-radius: 999px; font-weight: 800; font-size: 0.82rem;
    }
    .subscore-grid {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 0.65rem; margin-top: 1rem; padding-top: 1rem; border-top: 1px solid var(--border);
    }
    .subscore-item {
      background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px;
      padding: 0.65rem 0.8rem; display: flex; flex-direction: column; gap: 0.3rem;
    }
    .subscore-head { display: flex; justify-content: space-between; align-items: center; font-size: 0.76rem; font-weight: 700; color: var(--muted); }
    .subscore-head strong { color: var(--text); font-size: 0.84rem; }
    .subscore-bar { height: 6px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }
    .subscore-fill { height: 100%; border-radius: 999px; transition: width 0.35s ease; }
    .nilm-firmas { display: grid; gap: 0.5rem; margin-top: 0.85rem; padding-top: 0.85rem; border-top: 1px solid var(--border); }
    .firma-item {
      background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px;
      padding: 0.6rem 0.8rem; display: flex; flex-direction: column; gap: 0.2rem;
    }
    .firma-top { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; font-size: 0.82rem; font-weight: 700; }
    .firma-ev { font-size: 0.76rem; color: var(--muted); line-height: 1.4; }

    @media print {
      .topbar, .subnav, .feedback-bar, .btn-print, #homeSelect, label[for="homeSelect"], .cli-sim-box { display: none !important; }
      body { background: #fff; }
      .container { padding: 0; max-width: 100%; }
      .card { box-shadow: none; break-inside: avoid; border-color: #cbd5e1; }
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <div class="brand-badge">Grupo·epm</div>
      <div>
        <div class="brand-title">EPM Smart Energy · Índice de Comportamiento Energético (ICE)</div>
        <div class="brand-sub">Analítica AMI · Desagregación NILM · Estrategia Fenómeno de El Niño</div>
      </div>
    </div>
    <div class="topbar-actions">
      <a href="guia_datos_epm.html" target="_blank" rel="noopener noreferrer" class="guide-link" title="Abrir guía pedagógica de datos en una nueva pestaña">
        <svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
        Guía de Datos
        <svg width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
      </a>
      <div class="role-switch" role="tablist" aria-label="Selector de rol de usuario">
        <button class="role-btn active" data-role="epm">
          <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg>
          Analista EPM
        </button>
        <button class="role-btn" data-role="cliente">
          <svg width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>
          Portal Cliente (Mi Energía)
        </button>
      </div>
    </div>
  </header>

  <main class="container">
    <!-- ==================== ROL 1: ANALISTA EPM ==================== -->
    <section id="role-epm" class="view active">
      <div class="subnav" role="tablist">
        <button class="sub-btn active" data-sub="panorama">1. Panorama El Niño y Priorización</button>
        <button class="sub-btn" data-sub="red">2. Inteligencia de Red y Pronóstico</button>
        <button class="sub-btn" data-sub="comercial">3. Portafolio EPM y Nuevos Negocios</button>
      </div>

      <div id="sub-panorama" class="subpanel active">
        <div class="hero">
          <div>
            <span class="hero-tag">Piloto AMI · 22 Hogares Estrato 1–3 · Corte Sep 2026</span>
            <h2>Protección de embalses y salud financiera desde el medidor</h2>
            <p>El ICE unifica eficiencia de carga base, consumo en hora punta (18h–21h), energía reactiva y puntualidad de pago para focalizar acciones ante el Fenómeno de El Niño.</p>
          </div>
          <div class="hero-metrics" id="heroMetrics"></div>
        </div>

        <div class="card">
          <div class="section-eyebrow">Triaje por Excepción · Atención Prioritaria</div>
          <div class="card-title">
            <span>Bandeja de Alertas Accionables (clic para abrir ficha del hogar)</span>
            <span class="badge b-bad" id="triageCountBadge"></span>
          </div>
          <div class="triage-grid" id="triageGrid"></div>
        </div>

        <div class="card">
          <div class="section-eyebrow">Segmentación Interactiva</div>
          <div class="card-title">
            <span>Mapa de Priorización: ICE vs Consumo Diario (clic en un hogar para abrir su Portal)</span>
          </div>
          <div id="corpScatterChart" class="plotly-box" style="height:350px;"></div>
        </div>

        <div class="card">
          <div class="card-title">
            <span id="tbl-title">Tabla Ejecutiva de los 22 Hogares</span>
            <div style="display:flex; gap:0.5rem; flex-wrap:wrap;">
              <select id="filterArq" aria-label="Filtrar por arquetipo"><option value="ALL">Todos los arquetipos</option></select>
              <select id="filterCat" aria-label="Filtrar por categoría ICE">
                <option value="ALL">Todas las categorías</option>
                <option value="Eficiente">Eficiente (A · ≥80)</option>
                <option value="Moderado">Moderado (B · 65–79.9)</option>
                <option value="Por mejorar">Por mejorar (C · 50–64.9)</option>
                <option value="Crítico">Crítico (D · &lt;50)</option>
              </select>
            </div>
          </div>
          <div class="table-wrap" tabindex="0" role="region" aria-labelledby="tbl-title">
            <table id="corpTable">
              <thead>
                <tr>
                  <th scope="col">Hogar</th><th scope="col">ICE</th><th scope="col">Arquetipo</th>
                  <th scope="col">kWh/día</th><th scope="col">% Punta</th><th scope="col">Fragilidad Red</th>
                  <th scope="col">Riesgo Mora</th><th scope="col">Oferta EPM Top</th><th scope="col">Portal</th>
                </tr>
              </thead>
              <tbody></tbody>
            </table>
          </div>
        </div>
      </div>

      <div id="sub-red" class="subpanel">
        <div class="kpis" id="redKpis"></div>
        <div class="grid-2-eq">
          <div class="card">
            <div class="section-eyebrow">Serie Temporal 2025–2026</div>
            <div class="card-title">Estacionalidad Mensual del Consumo (kWh/día por hogar)</div>
            <div id="seasonChart" class="plotly-box" style="height:260px;"></div>
          </div>
          <div class="card">
            <div class="section-eyebrow">Rigor Técnico</div>
            <div class="card-title">Correlación de Variables con el ICE</div>
            <div id="corrChart" class="plotly-box" style="height:260px;"></div>
          </div>
        </div>
        <div class="card">
          <div class="section-eyebrow">Validación Temporal (Split Real)</div>
          <div class="card-title">
            <span>Pronóstico Diario Real vs. Predicho (Últimos 30 días)</span>
            <select id="fcastHomeSelect" aria-label="Seleccionar hogar para curva de pronóstico"></select>
          </div>
          <div id="forecastDetailChart" class="plotly-box" style="height:270px;"></div>
        </div>
        <div class="card">
          <div class="card-title" id="pred-title">Validación Predictiva por Hogar (Backtest últimos 30 días reales)</div>
          <div class="table-wrap" tabindex="0" role="region" aria-labelledby="pred-title">
            <table id="predTable">
              <thead>
                <tr><th scope="col">Hogar</th><th scope="col">Real 30d (kWh/d)</th><th scope="col">Predicho 30d</th><th scope="col">MAE</th><th scope="col">RMSE</th><th scope="col">WAPE %</th></tr>
              </thead>
              <tbody></tbody>
            </table>
          </div>
        </div>
      </div>

      <div id="sub-comercial" class="subpanel">
        <div class="grid-2">
          <div class="card">
            <div class="section-eyebrow">Escalamiento Regional</div>
            <div class="card-title">Simulador de Impacto ante el Fenómeno de El Niño</div>
            <div style="display:grid; gap:0.9rem; margin-bottom:1.1rem;">
              <div>
                <div style="display:flex; justify-content:space-between; font-size:0.85rem;"><span>Reducción Carga Base (nevera/standby)</span><strong id="lblBase">15%</strong></div>
                <input id="slBase" type="range" min="5" max="35" value="15" />
              </div>
              <div>
                <div style="display:flex; justify-content:space-between; font-size:0.85rem;"><span>Desplazamiento Hora Punta (18h–21h)</span><strong id="lblPunta">20%</strong></div>
                <input id="slPunta" type="range" min="5" max="40" value="20" />
              </div>
              <div>
                <div style="display:flex; justify-content:space-between; font-size:0.85rem;"><span>Hogares EPM estrato 1–3 escalados</span><strong id="lblEscala">100,000</strong></div>
                <input id="slEscala" type="range" min="10000" max="500000" step="10000" value="100000" />
              </div>
            </div>
            <div class="kpis" id="ninoSimKpis"></div>
          </div>
          <div class="card">
            <div class="section-eyebrow">Innovación Comercial</div>
            <div class="card-title">Propuestas de Nuevos Negocios EPM</div>
            <div id="bizCards"></div>
          </div>
        </div>
        <div class="card">
          <div class="card-title">Adopción Recomendada del Portafolio EPM (22 Hogares)</div>
          <div id="portDist" class="kpis"></div>
        </div>
        <div class="card">
          <div class="section-eyebrow">Propensity Scoring · Next Best Action</div>
          <div class="card-title">Matriz de Afinidad Comercial (22 Hogares × 6 Productos EPM, 0–100%)</div>
          <div id="propHeatmapChart" class="plotly-box" style="height:370px;"></div>
        </div>
      </div>
    </section>

    <!-- ==================== ROL 2: PORTAL CLIENTE (6 CAPAS OPOWER/SENSE) ==================== -->
    <section id="role-cliente" class="view">
      <div class="client-stack">

        <!-- CAPA 1: HEADER & CONTEXT ANCHOR -->
        <div class="context-bar">
          <div>
            <div class="section-eyebrow">Capa 1 · Tu Cuenta y Contexto</div>
            <h2 id="cliHeader" style="margin:0; font-size:1.25rem;">Hogar H12 · Conexión Bifásica 120V</h2>
            <div id="cliSubHeader" style="font-size:0.83rem; color:var(--muted);">Historial analizado: 18 meses · Estrato 1–3 con subsidio</div>
          </div>
          <div style="display:flex; align-items:center; gap:0.6rem; flex-wrap:wrap;">
            <label for="homeSelect" style="font-size:0.84rem; font-weight:600; color:var(--muted);">Cambiar hogar:</label>
            <select id="homeSelect"></select>
            <button type="button" class="btn-print" onclick="window.print()" style="display:inline-flex;align-items:center;gap:0.4rem;">
              <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>
              Imprimir / PDF Ficha
            </button>
          </div>
        </div>

        <!-- CAPA 2: HERO SUMMARY & NORMATIVE COMPARISON (OPOWER) -->
        <div class="card">
          <div class="section-eyebrow">Capa 2 · Calificación Energética ICE y Comparación con Vecinos Similares</div>
          <div class="card-title" style="margin-bottom:0.5rem;">
            <span>Tu calificación energética (0–100) y desempeño frente a hogares similares</span>
            <div style="display:flex; gap:0.45rem; align-items:center; flex-wrap:wrap;">
              <span id="cliRankBadge" class="badge b-info">Ranking #1 / 22</span>
              <span id="cliEvalBadge" class="badge b-ok">Calificación A · Eficiente</span>
            </div>
          </div>
          <div class="hero-client">
            <div class="gauge-wrap">
              <svg id="iceGauge" width="160" height="102" viewBox="0 0 160 102" aria-label="Medidor ICE"></svg>
              <div id="cliArqLabel" style="font-size:0.78rem; font-weight:700; color:var(--epm-blue); margin-top:0.2rem;"></div>
            </div>
            <div style="min-width:0;">
              <div id="cliPeerChart" class="plotly-box" style="height:165px;"></div>
              <div id="cliTakeaway" class="takeaway"></div>
            </div>
          </div>
          <div class="subscore-grid" id="cliSubscores"></div>
        </div>

        <!-- CAPA 3: ¿CUÁNDO CONSUMES? (CURVA HORARIA + HORA PUNTA) -->
        <div class="card">
          <div class="section-eyebrow">Capa 3 · ¿Cuándo consumes energía?</div>
          <div class="card-title">
            <span>Tu rutina diaria (0h–23h) y consumo en Hora Punta (18h–21h)</span>
            <span id="cliPeakBadge" class="badge b-warn"></span>
          </div>
          <div id="cliHourlyChart" class="plotly-box" style="height:250px;"></div>
        </div>

        <!-- CAPA 4: DIAGNÓSTICO PROFUNDO (NILM + EXPLICADOR DE FACTURA) -->
        <div class="grid-2-eq">
          <div class="card">
            <div class="section-eyebrow">Capa 4A · Desagregación NILM Híbrido (100% coherente + firmas físicas)</div>
            <div class="card-title">
              <span>¿En qué se va tu energía?</span>
              <span id="cliPfBadge" class="badge b-info">PF medio: 0.95</span>
            </div>
            <div id="cliNilmChart" class="plotly-box" style="height:245px;"></div>
            <div class="nilm-firmas" id="cliNilmFirmas"></div>
          </div>
          <div class="card">
            <div class="section-eyebrow">Capa 4B · Explicador de Factura (COP)</div>
            <div class="card-title">¿Por qué pagas lo que pagas?</div>
            <div id="cliBillChart" class="plotly-box" style="height:280px;"></div>
          </div>
        </div>

        <!-- CAPA 5: PLAN DE ACCIÓN Y OFERTA IDEAL EPM -->
        <div class="card">
          <div class="section-eyebrow">Capa 5 · Tu Plan de Ahorro y Oferta Ideal EPM</div>
          <div class="card-title">3 acciones personalizadas para ahorrar energía y cuidar los embalses en El Niño</div>
          <div class="grid-3" id="cliActions"></div>
          <div class="cli-sim-box">
            <div style="display:grid; gap:0.75rem;">
              <strong style="font-size:0.92rem; color:#14532d;">Simulador personal: ¿cuánto ahorrarías si ajustas tus hábitos?</strong>
              <div>
                <div style="display:flex; justify-content:space-between; font-size:0.82rem;"><span>Reducir consumo fantasma / revisar nevera</span><strong id="cliLblBase">15%</strong></div>
                <input id="cliSlBase" type="range" min="0" max="35" value="15" />
              </div>
              <div>
                <div style="display:flex; justify-content:space-between; font-size:0.82rem;"><span>Mover lavado/plancha fuera de 6 PM – 9 PM</span><strong id="cliLblPunta">20%</strong></div>
                <input id="cliSlPunta" type="range" min="0" max="40" value="20" />
              </div>
            </div>
            <div class="cli-sim-result" id="cliSimResult"></div>
          </div>
          <div class="offer-banner" id="cliOfferBanner"></div>
        </div>

        <!-- CAPA 6: FEEDBACK LOOP (OPOWER) + TRANSPARENCIA METODOLÓGICA -->
        <div class="feedback-bar">
          <div>
            <strong style="font-size:0.9rem;">¿Esta información refleja tu hogar?</strong>
            <div style="font-size:0.8rem; color:var(--muted);">Ayúdanos a afinar tu comparación indicando qué equipos usas en casa:</div>
          </div>
          <div style="display:flex; gap:0.5rem; flex-wrap:wrap;" id="feedbackChips">
            <button class="chip-btn" onclick="this.classList.toggle('selected')">Ducha eléctrica</button>
            <button class="chip-btn" onclick="this.classList.toggle('selected')">Lavadora frecuente</button>
            <button class="chip-btn" onclick="this.classList.toggle('selected')">Nevera &gt;10 años</button>
            <button class="chip-btn" onclick="this.classList.toggle('selected')">Paneles solares</button>
          </div>
        </div>

        <details class="method-box">
          <summary>¿Cómo calculamos tu puntaje ICE, la desagregación por uso y el explicador de factura?</summary>
          <div style="margin-top:0.65rem; font-size:0.84rem; color:var(--muted); display:grid; gap:0.4rem;">
            <div><strong>Puntaje ICE (0–100 · Escala Normativa UPME/CREG 015):</strong> Combina 25% eficiencia de carga base (vs. consumo de subsistencia Colombia 130 kWh/mes), 25% gestión en hora punta (18h–21h), 20% calidad eléctrica (Factor de Potencia real y exceso reactivo), 20% salud de pago y 10% estabilidad/autogeneración solar. Calificación: A (≥80 Eficiente), B (65–79.9 Moderado), C (50–64.9 Por mejorar), D (&lt;50 Crítico).</div>
            <div><strong>Desagregación NILM Híbrido (100% coherente + firmas físicas):</strong> Estima tu carga base a partir del percentil 10 de madrugada (01h–04h), asigna el exceso horario por franja (coherencia exacta del 100% con el medidor AMI) y detecta firmas eléctricas de ducha resistiva, motores/lavadora, electrónica nocturna y paneles solares usando Factor de Potencia, corriente pico y reactiva.</div>
            <div><strong>Explicador de Factura (COP reales):</strong> Los conceptos de <code>facturas.csv</code> fueron auditados y deduplicados 1× (verificados contra <code>payment_value</code>) para evitar inflación por registros repetidos.</div>
          </div>
        </details>

      </div>
    </section>
  </main>

  <script>
    const DATA = __DATA_JSON__;
    const MENSUAL = __MENSUAL_JSON__;
    const CORR = __CORR_JSON__;
    const FCAST = __FCAST_JSON__;
    const FCAST_DET = __FCAST_DET_JSON__;
    const BIZ = __BIZ_JSON__;
    const PORT = __PORT_JSON__;
    const fmtCOP = n => '$' + Math.round(n).toLocaleString('es-CO');
    const PLOT_CFG = { displayModeBar: false, responsive: true };
    function resizeVisiblePlots() {
      document.querySelectorAll('.plotly-box').forEach(el => {
        if (el.offsetParent !== null && el.data) Plotly.Plots.resize(el);
      });
    }

    // Role & Subnav Switchers
    document.querySelectorAll('.role-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.role-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById('role-' + btn.dataset.role).classList.add('active');
        setTimeout(resizeVisiblePlots, 60);
      });
    });

    document.querySelectorAll('.sub-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.sub-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.subpanel').forEach(p => p.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById('sub-' + btn.dataset.sub).classList.add('active');
        setTimeout(resizeVisiblePlots, 60);
      });
    });

    // Hero Metrics
    let sumKwh22 = 0, sumKw22 = 0;
    DATA.forEach(d => {
      sumKwh22 += (d.carga_base_kwh * (365 / d.dias_activos) * 0.15) + (d.cons_punta_kwh * (365 / d.dias_activos) * 0.20);
      sumKw22 += ((d.cons_punta_kwh / d.dias_activos) / 4) * 0.20;
    });
    const totReac = DATA.reduce((a, b) => a + b.cobro_reactiva_cop, 0);
    const conMora = DATA.filter(d => d.facturas_mora > 0).length;
    document.getElementById('heroMetrics').innerHTML = `
      <div class="hero-stat"><span>Ahorro Escala (100k hogares)</span><strong>${((sumKwh22/22)*100000/1e6).toFixed(2)} GWh/año</strong></div>
      <div class="hero-stat"><span>Potencia Punta Evitada</span><strong>${((sumKw22/22)*100000/1e3).toFixed(2)} MW</strong></div>
      <div class="hero-stat"><span>Multas Reactiva Piloto (1x)</span><strong>${fmtCOP(totReac)}</strong></div>
      <div class="hero-stat"><span>Hogares con Mora Activa</span><strong>${conMora} / 22</strong></div>
    `;

    // Bandeja de Excepciones Accionables (Triaje Analista)
    const excepciones = DATA.filter(d =>
      d.facturas_mora >= 2 || d.max_dias_mora >= 150 || d.delta_cons_30d_pct <= -40 || d.delta_reac_30d_pct >= 30 || d.ICE < 60
    ).sort((a, b) => a.ICE - b.ICE);
    document.getElementById('triageCountBadge').textContent = `${excepciones.length} alertas prioritarias`;
    document.getElementById('triageGrid').innerHTML = excepciones.slice(0, 8).map(d => {
      const dotCls = (d.ICE < 50 || d.facturas_mora >= 3) ? '' : (d.delta_cons_30d_pct <= -40 ? 'info' : 'warn');
      const sevLbl = (d.ICE < 50 || d.facturas_mora >= 3) ? 'Prioridad alta' : (d.delta_cons_30d_pct <= -40 ? 'Seguimiento' : 'Atención');
      return `<button type="button" class="triage-card" onclick="openClient('${d.id_service}')">
        <div class="triage-top">
          <span class="triage-id"><span class="status-dot ${dotCls}"></span>${d.id_service} · ICE ${d.ICE}</span>
          <span class="badge ${d.ICE < 50 ? 'b-bad' : 'b-warn'}">${d.producto_principal_cod}</span>
        </div>
        <div class="triage-msg">${d.alerta_proactiva}</div>
        <div class="triage-foot"><span>${sevLbl}</span><span>Abrir ficha →</span></div>
      </button>`;
    }).join('');

    // Corporate Scatter (Plotly)
    const arqs = [...new Set(DATA.map(d => d.arquetipo))];
    const arqColors = ['#007934', '#00558c', '#d97706', '#dc2626', '#7c3aed'];
    const scatterTraces = arqs.map((a, idx) => {
      const sub = DATA.filter(d => d.arquetipo === a);
      return {
        x: sub.map(d => d.cons_diario_prom),
        y: sub.map(d => d.ICE),
        text: sub.map(d => `<b>${d.id_service}</b> · ICE ${d.ICE}<br>Consumo: ${d.cons_diario_prom.toFixed(2)} kWh/d<br>Reactiva: ${fmtCOP(d.cobro_reactiva_cop)}`),
        customdata: sub.map(d => d.id_service),
        mode: 'markers',
        name: a,
        marker: {
          size: sub.map(d => Math.max(12, Math.min(30, 10 + d.cobro_reactiva_cop / 90000))),
          color: arqColors[idx % arqColors.length],
          opacity: 0.85,
          line: { color: '#fff', width: 1.5 }
        },
        hovertemplate: '%{text}<extra></extra>'
      };
    });
    Plotly.newPlot('corpScatterChart', scatterTraces, {
      autosize: true,
      margin: { t: 16, r: 16, b: 60, l: 52 },
      xaxis: { title: 'Consumo Diario Promedio (kWh/día)', gridcolor: '#e2e8f0', automargin: true },
      yaxis: { title: 'Puntaje ICE (0–100)', range: [15, 88], gridcolor: '#e2e8f0', automargin: true },
      legend: { orientation: 'h', y: -0.26, font: { size: 11 } },
      paper_bgcolor: 'transparent', plot_bgcolor: '#fafcff'
    }, PLOT_CFG);

    document.getElementById('corpScatterChart').on('plotly_click', ev => {
      if (ev.points && ev.points[0]) openClient(ev.points[0].customdata);
    });

    // Corporate Table
    const selArq = document.getElementById('filterArq');
    arqs.forEach(a => selArq.insertAdjacentHTML('beforeend', `<option value="${a}">${a}</option>`));
    function renderCorpTable() {
      const fA = selArq.value, fC = document.getElementById('filterCat').value;
      const rows = DATA.filter(d => (fA === 'ALL' || d.arquetipo === fA) && (fC === 'ALL' || d.categoria_ice === fC));
      document.querySelector('#corpTable tbody').innerHTML = rows.map(d => {
        const cls = d.ICE < 50 ? 'b-bad' : d.ICE < 65 ? 'b-warn' : 'b-ok';
        const rCls = d.riesgo_mora_pct >= 50 ? 'b-bad' : d.riesgo_mora_pct >= 20 ? 'b-warn' : 'b-ok';
        return `<tr>
          <td><strong>${d.id_service}</strong></td>
          <td><span class="badge ${cls}">${d.ICE} · ${d.calificacion_letra}</span></td>
          <td>${d.arquetipo}</td>
          <td>${d.cons_diario_prom.toFixed(2)}</td>
          <td>${d.pct_punta.toFixed(1)}%</td>
          <td>${d.fragilidad_red_score}/100</td>
          <td><span class="badge ${rCls}">${d.riesgo_mora_pct}%</span></td>
          <td><span class="badge b-info">${d.producto_principal_cod} (${d.propension_principal_pct}%)</span></td>
          <td><button class="btn-link" onclick="openClient('${d.id_service}')">Ver portal →</button></td>
        </tr>`;
      }).join('');
    }
    selArq.addEventListener('change', renderCorpTable);
    document.getElementById('filterCat').addEventListener('change', renderCorpTable);
    renderCorpTable();

    window.openClient = function(id) {
      document.getElementById('homeSelect').value = id;
      renderClient(id);
      document.querySelector('[data-role="cliente"]').click();
    };

    // Sub 2: Red & Forecast (Plotly)
    const avgFrag = DATA.reduce((a, b) => a + b.fragilidad_red_score, 0) / DATA.length;
    document.getElementById('redKpis').innerHTML = `
      <div class="kpi-card"><div class="kpi-lbl">Modelo Predictivo</div><div class="kpi-num" style="font-size:1.15rem; color:var(--epm-blue);">Ridge Temporal</div><div class="kpi-sub">Backtest últimos 30 días reales</div></div>
      <div class="kpi-card"><div class="kpi-lbl">WAPE Global (30d)</div><div class="kpi-num" style="color:var(--epm-green);">${FCAST.wape_global_pct}%</div><div class="kpi-sub">Error porcentual ponderado robusto</div></div>
      <div class="kpi-card"><div class="kpi-lbl">MAE / RMSE Prom.</div><div class="kpi-num">${FCAST.mae_promedio_kwh_dia} / ${FCAST.rmse_promedio_kwh_dia}</div><div class="kpi-sub">kWh/día (error diario promedio)</div></div>
      <div class="kpi-card"><div class="kpi-lbl">Fragilidad Red Prom.</div><div class="kpi-num" style="color:var(--warn);">${avgFrag.toFixed(1)} / 100</div><div class="kpi-sub">Desviación voltaje (Va&gt;0) + reactiva</div></div>
    `;

    Plotly.newPlot('seasonChart', [{
      x: MENSUAL.map(m => m.month),
      y: MENSUAL.map(m => m.cons_diario_prom_hogar),
      type: 'scatter', mode: 'lines+markers', fill: 'tozeroy',
      line: { color: '#007934', width: 2.5 },
      fillcolor: 'rgba(0, 121, 52, 0.10)',
      marker: { size: 6, color: '#00558c' }
    }], {
      autosize: true,
      margin: { t: 12, r: 16, b: 42, l: 48 },
      yaxis: { title: 'kWh / día', gridcolor: '#e2e8f0', automargin: true },
      xaxis: { nticks: 6, gridcolor: '#e2e8f0', automargin: true },
      paper_bgcolor: 'transparent', plot_bgcolor: '#fafcff'
    }, PLOT_CFG);

    const corrKeys = ['score_salud_pago', 'cons_diario_prom', 'pct_punta', 'ratio_reactiva_cons', 'max_dias_mora'];
    const corrLabels = ['Salud de pago', 'Consumo diario', '% Hora punta', 'Exceso reactiva', 'Días mora máx.'];
    const corrVals = corrKeys.map(k => CORR['ICE'][k]);
    Plotly.newPlot('corrChart', [{
      x: corrVals, y: corrLabels, type: 'bar', orientation: 'h',
      marker: { color: corrVals.map(v => v >= 0 ? '#007934' : '#dc2626') }
    }], {
      margin: { t: 10, r: 20, b: 36, l: 115 },
      xaxis: { range: [-1, 1], zeroline: true, gridcolor: '#e2e8f0' },
      paper_bgcolor: 'transparent', plot_bgcolor: '#fafcff'
    }, PLOT_CFG);

    // Selector y gráfico Real vs Predicho 30 días
    const selFcast = document.getElementById('fcastHomeSelect');
    selFcast.innerHTML = DATA.map(d => `<option value="${d.id_service}">${d.id_service} (WAPE ${d.wape_pct}% · MAE ${d.mae_kwh_dia})</option>`).join('');
    function renderForecastDetail(hid) {
      const ser = FCAST_DET[hid];
      if (!ser) return;
      Plotly.newPlot('forecastDetailChart', [
        { x: ser.dates, y: ser.real, name: 'Real (AMI)', type: 'scatter', mode: 'lines+markers', line: { color: '#00558c', width: 2.4 }, marker: { size: 5 } },
        { x: ser.dates, y: ser.pred, name: 'Predicho (Ridge)', type: 'scatter', mode: 'lines+markers', line: { color: '#007934', width: 2.2, dash: 'dash' }, marker: { size: 4 } }
      ], {
        autosize: true,
        margin: { t: 14, r: 16, b: 42, l: 48 },
        yaxis: { title: 'kWh / día', gridcolor: '#e2e8f0', automargin: true },
        xaxis: { nticks: 8, gridcolor: '#e2e8f0', automargin: true },
        legend: { orientation: 'h', y: 1.12 },
        paper_bgcolor: 'transparent', plot_bgcolor: '#fafcff'
      }, PLOT_CFG);
    }
    selFcast.addEventListener('change', () => renderForecastDetail(selFcast.value));
    renderForecastDetail(DATA[0].id_service);

    document.querySelector('#predTable tbody').innerHTML = DATA.map(d => `
      <tr><td><strong>${d.id_service}</strong></td><td>${d.real_30d_prom_kwh}</td><td>${d.pred_30d_prom_kwh}</td><td>${d.mae_kwh_dia}</td><td>${d.rmse_kwh_dia}</td><td><span class="badge ${d.wape_pct > 25 ? 'b-warn' : 'b-ok'}">${d.wape_pct}%</span></td></tr>
    `).join('');

    // Sub 3: Simulador El Niño & Negocios
    function updateSim() {
      const rB = Number(document.getElementById('slBase').value) / 100;
      const rP = Number(document.getElementById('slPunta').value) / 100;
      const esc = Number(document.getElementById('slEscala').value);
      document.getElementById('lblBase').textContent = Math.round(rB * 100) + '%';
      document.getElementById('lblPunta').textContent = Math.round(rP * 100) + '%';
      document.getElementById('lblEscala').textContent = esc.toLocaleString('es-CO');
      let sKwh = 0, sKw = 0;
      DATA.forEach(d => {
        sKwh += (d.carga_base_kwh * (365 / d.dias_activos) * rB) + (d.cons_punta_kwh * (365 / d.dias_activos) * rP);
        sKw += ((d.cons_punta_kwh / d.dias_activos) / 4) * rP;
      });
      document.getElementById('ninoSimKpis').innerHTML = `
        <div class="kpi-card"><div class="kpi-lbl">Piloto (22 hogares)</div><div class="kpi-num">${Math.round(sKwh).toLocaleString('es-CO')} kWh/año</div><div class="kpi-sub">${sKw.toFixed(2)} kW punta</div></div>
        <div class="kpi-card"><div class="kpi-lbl">Energía Preservada</div><div class="kpi-num" style="color:var(--epm-green);">${((sKwh/22)*esc/1e6).toFixed(2)} GWh/año</div><div class="kpi-sub">Ahorro en embalses</div></div>
        <div class="kpi-card"><div class="kpi-lbl">Potencia Punta Evitada</div><div class="kpi-num" style="color:var(--epm-blue);">${((sKw/22)*esc/1e3).toFixed(2)} MW</div><div class="kpi-sub">Alivio entre 18h–21h</div></div>
      `;
    }
    ['slBase', 'slPunta', 'slEscala'].forEach(id => document.getElementById(id).addEventListener('input', updateSim));
    updateSim();

    document.getElementById('bizCards').innerHTML = BIZ.map(b => `
      <div class="action-card" style="margin-bottom:0.75rem;">
        <strong style="color:var(--epm-green);">${b.nombre}</strong>
        <div style="font-size:0.78rem; color:var(--epm-blue); font-weight:600;">Target: ${b.dirigido_a}</div>
        <div style="font-size:0.84rem; color:var(--text);">${b.propuesta_valor}</div>
      </div>
    `).join('');

    const counts = {};
    DATA.forEach(d => { counts[d.producto_principal_cod] = (counts[d.producto_principal_cod] || 0) + 1; });
    document.getElementById('portDist').innerHTML = PORT.map(p => `
      <div class="kpi-card"><div class="kpi-lbl">${p.codigo}</div><div class="kpi-num" style="color:var(--epm-blue);">${counts[p.codigo] || 0} hogares</div><div class="kpi-sub">${p.producto}</div></div>
    `).join('');

    // Heatmap de Propensión (22 Hogares x 6 Productos)
    const prodCodes = PORT.map(p => p.codigo);
    const homesSorted = [...DATA].sort((a, b) => a.id_service.localeCompare(b.id_service));
    Plotly.newPlot('propHeatmapChart', [{
      z: prodCodes.map(code => homesSorted.map(h => h.propensiones[code] || 0)),
      x: homesSorted.map(h => h.id_service),
      y: prodCodes,
      type: 'heatmap',
      colorscale: [[0, '#f1f5f9'], [0.45, '#bae6fd'], [0.75, '#34d399'], [1, '#007934']],
      text: prodCodes.map(code => homesSorted.map(h => (h.propensiones[code] || 0) + '%')),
      texttemplate: '%{text}',
      textfont: { size: 10 },
      hovertemplate: 'Hogar %{x}<br>Producto %{y}<br>Afinidad: %{z}%<extra></extra>'
    }], {
      autosize: true,
      margin: { t: 12, r: 16, b: 40, l: 135 },
      xaxis: { automargin: true },
      yaxis: { automargin: true },
      paper_bgcolor: 'transparent', plot_bgcolor: 'transparent'
    }, PLOT_CFG);

    // ==================== PORTAL CLIENTE (6 CAPAS OPOWER/SENSE) ====================
    const selHome = document.getElementById('homeSelect');
    selHome.innerHTML = DATA.map(d => `<option value="${d.id_service}">${d.id_service} — ICE ${d.ICE} (${d.arquetipo})</option>`).join('');
    selHome.addEventListener('change', () => renderClient(selHome.value));

    function drawGauge(score) {
      const col = score < 50 ? '#dc2626' : score < 65 ? '#d97706' : '#007934';
      const r = 60, cx = 80, cy = 84, circ = Math.PI * r, dash = (score / 100) * circ;
      document.getElementById('iceGauge').innerHTML = `
        <path d="M 20 84 A 60 60 0 0 1 140 84" fill="none" stroke="#e2e8f0" stroke-width="14" stroke-linecap="round"/>
        <path d="M 20 84 A 60 60 0 0 1 140 84" fill="none" stroke="${col}" stroke-width="14" stroke-linecap="round"
              stroke-dasharray="${dash} ${circ}" style="transition: stroke-dasharray 0.5s ease;"/>
        <text x="${cx}" y="${cy - 10}" text-anchor="middle" font-size="28" font-weight="800" fill="${col}">${score}</text>
        <text x="${cx}" y="${cy + 10}" text-anchor="middle" font-size="11" fill="#64748b">Puntaje ICE / 100</text>
      `;
    }

    function renderClient(id) {
      const d = DATA.find(x => x.id_service === id) || DATA[0];
      const peersSameConn = DATA.filter(x => x.tipo_conexion === d.tipo_conexion);
      const avgPeer = peersSameConn.reduce((a, b) => a + b.cons_diario_prom, 0) / peersSameConn.length;

      // Capa 1
      document.getElementById('cliHeader').textContent = `Hogar ${d.id_service} · Conexión ${d.tipo_conexion}`;
      document.getElementById('cliSubHeader').textContent = `${d.dias_activos} días analizados · Tarifa media ${fmtCOP(765)}/kWh · ${d.alerta_proactiva}`;

      // Capa 2
      drawGauge(d.ICE);
      document.getElementById('cliArqLabel').textContent = d.arquetipo;
      document.getElementById('cliRankBadge').textContent = `Ranking #${d.ranking_ice} de ${DATA.length}`;
      const ev = document.getElementById('cliEvalBadge');
      ev.textContent = `Calificación ${d.calificacion_letra} · ${d.categoria_ice}`;
      ev.className = 'badge ' + (d.ICE < 50 ? 'b-bad' : d.ICE < 65 ? 'b-warn' : 'b-ok');

      const subItems = [
        { lbl: 'Eficiencia base (25%)', val: d.score_eficiencia_base },
        { lbl: 'Gestión punta (25%)', val: d.score_gestion_punta },
        { lbl: 'Calidad eléctrica (20%)', val: d.score_calidad_electrica },
        { lbl: 'Salud de pago (20%)', val: d.score_salud_pago },
        { lbl: 'Estabilidad / Solar (10%)', val: d.score_estabilidad_solar }
      ];
      document.getElementById('cliSubscores').innerHTML = subItems.map(s => {
        const col = s.val < 50 ? '#dc2626' : s.val < 65 ? '#d97706' : '#007934';
        return `<div class="subscore-item">
          <div class="subscore-head"><span>${s.lbl}</span><strong>${s.val}/100</strong></div>
          <div class="subscore-bar"><div class="subscore-fill" style="width:${s.val}%; background:${col};"></div></div>
        </div>`;
      }).join('');

      Plotly.newPlot('cliPeerChart', [{
        x: [d.meta_zona_eficiencia_kwh_dia, Number(avgPeer.toFixed(2)), Number(d.cons_diario_prom.toFixed(2))],
        y: ['Top 20% similar', 'Promedio similar', 'Tu hogar (' + d.id_service + ')'],
        type: 'bar', orientation: 'h',
        marker: { color: ['#007934', '#94a3b8', d.cons_diario_prom > avgPeer ? '#d97706' : '#00558c'] },
        text: [d.meta_zona_eficiencia_kwh_dia + ' kWh/d', avgPeer.toFixed(2) + ' kWh/d', d.cons_diario_prom.toFixed(2) + ' kWh/d'],
        textposition: 'auto'
      }], {
        autosize: true,
        margin: { t: 8, r: 20, b: 30, l: 120 },
        xaxis: { title: 'kWh / día', gridcolor: '#e2e8f0', automargin: true },
        yaxis: { automargin: true },
        paper_bgcolor: 'transparent', plot_bgcolor: 'transparent'
      }, PLOT_CFG);

      const tk = document.getElementById('cliTakeaway');
      if (d.ahorro_zona_eficiencia_kwh_anio > 0) {
        tk.className = 'takeaway warn';
        tk.innerHTML = `Consumes <strong>${(d.cons_diario_prom - d.meta_zona_eficiencia_kwh_dia).toFixed(2)} kWh/día más</strong> que el Top 20% de hogares similares. Alcanzar la Zona de Eficiencia te ahorraría <strong>${d.ahorro_zona_eficiencia_kwh_anio} kWh/año (${fmtCOP(d.ahorro_zona_eficiencia_kwh_anio * 765)}/año)</strong>.`;
      } else {
        tk.className = 'takeaway';
        tk.innerHTML = `<strong>¡Excelente!</strong> Estás dentro del <strong>Top 20% más eficiente</strong> entre hogares con conexión ${d.tipo_conexion}.`;
      }

      // Capa 3: Curva 24h
      document.getElementById('cliPeakBadge').textContent = `${d.pct_punta.toFixed(1)}% en Hora Punta (18h–21h)`;
      Plotly.newPlot('cliHourlyChart', [{
        x: Array.from({length: 24}, (_, i) => String(i).padStart(2, '0') + ':00'),
        y: d.curva_24h,
        type: 'scatter', mode: 'lines+markers', fill: 'tozeroy',
        line: { color: '#00558c', width: 2.8 },
        fillcolor: 'rgba(0, 85, 140, 0.10)',
        marker: { size: 5, color: '#007934' }
      }], {
        autosize: true,
        margin: { t: 16, r: 16, b: 40, l: 48 },
        xaxis: {
          tickmode: 'array',
          tickvals: ['00:00','03:00','06:00','09:00','12:00','15:00','18:00','21:00','23:00'],
          gridcolor: '#e2e8f0', automargin: true
        },
        yaxis: { title: 'kWh / hora', gridcolor: '#e2e8f0', automargin: true },
        shapes: [{
          type: 'rect', xref: 'x', yref: 'paper',
          x0: '18:00', x1: '21:00', y0: 0, y1: 1,
          fillcolor: 'rgba(217, 119, 6, 0.14)', line: { width: 0 }
        }],
        annotations: [{
          x: '19:30', y: 1, yref: 'paper', text: 'Hora Punta', showarrow: false,
          font: { size: 11, color: '#b45309' }, yanchor: 'top'
        }],
        paper_bgcolor: 'transparent', plot_bgcolor: '#fafcff'
      }, PLOT_CFG);

      // Capa 4A: NILM Donut (sin etiquetas externas que se amontonen)
      const nilmRaw = [
        ['Nevera y Standby', d.carga_base_pct, '#64748b'],
        ['Mañana (Ducha/Cocción)', d.ducha_coccion_manana_pct, '#00558c'],
        ['Día (Lavado/Hogar)', d.actividad_diurna_lavado_pct, '#6cc24a'],
        ['Noche (Ilum./TV)', d.iluminacion_tv_noche_pct, '#d97706'],
        ['Madrugada', +(100 - d.carga_base_pct - d.ducha_coccion_manana_pct - d.actividad_diurna_lavado_pct - d.iluminacion_tv_noche_pct).toFixed(2), '#94a3b8']
      ].filter(item => item[1] >= 0.5);

      Plotly.newPlot('cliNilmChart', [{
        values: nilmRaw.map(i => i[1]),
        labels: nilmRaw.map(i => i[0]),
        type: 'pie', hole: 0.52,
        marker: { colors: nilmRaw.map(i => i[2]) },
        textinfo: 'percent', textposition: 'inside',
        insidetextorientation: 'horizontal'
      }], {
        autosize: true,
        margin: { t: 10, r: 10, b: 55, l: 10 },
        showlegend: true,
        legend: { orientation: 'h', y: -0.15, font: { size: 11 } },
        paper_bgcolor: 'transparent'
      }, PLOT_CFG);

      const pfBadge = document.getElementById('cliPfBadge');
      pfBadge.textContent = `Factor de Potencia: ${d.pf_promedio.toFixed(2)}`;
      pfBadge.className = 'badge ' + (d.pf_promedio >= 0.90 ? 'b-ok' : d.pf_promedio >= 0.82 ? 'b-warn' : 'b-bad');
      document.getElementById('cliNilmFirmas').innerHTML = (d.firmas_nilm || []).map(f => {
        const bCls = f.confianza === 'Confirmada' || f.confianza === 'Alta' ? 'b-ok' : 'b-info';
        return `<div class="firma-item">
          <div class="firma-top"><span>${f.equipo}</span><span class="badge ${bCls}">Confianza ${f.confianza}</span></div>
          <div class="firma-ev">${f.evidencia}</div>
        </div>`;
      }).join('');

      // Capa 4B: Bill Breakdown (100% deduplicado 1x)
      const fmtCompact = v => (v < 0 ? '-$' : '$') + (Math.abs(v) >= 1e6 ? (Math.abs(v)/1e6).toFixed(2)+'M' : Math.round(Math.abs(v)/1e3)+'k');
      const billVals = [d.energia_activa_cop, d.subsidios_cop, d.alumbrado_cop, d.cobro_reactiva_cop, d.intereses_mora_cop];
      Plotly.newPlot('cliBillChart', [{
        x: ['Energía Activa', 'Subsidio', 'Alumbrado', 'Reactiva Exc.', 'Mora'],
        y: billVals,
        type: 'bar',
        marker: { color: ['#00558c', '#007934', '#64748b', '#dc2626', '#d97706'] },
        text: billVals.map(fmtCompact),
        textposition: 'outside',
        cliponaxis: false
      }], {
        autosize: true,
        margin: { t: 24, r: 14, b: 42, l: 56 },
        yaxis: { title: 'COP reales (deduplicados)', gridcolor: '#e2e8f0', automargin: true },
        xaxis: { automargin: true },
        paper_bgcolor: 'transparent', plot_bgcolor: '#fafcff'
      }, PLOT_CFG);

      // Capa 5: 3 Acciones + Oferta Ideal
      const ahorrBaseCop = Math.round(d.carga_base_kwh * (365 / d.dias_activos) * 0.15 * 765);
      const ahorrPuntaKwh = Math.round(d.cons_punta_kwh * (365 / d.dias_activos) * 0.20);
      document.getElementById('cliActions').innerHTML = `
        <div class="action-card">
          <div class="action-icon"><svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/></svg></div>
          <strong>1. Optimiza tu Carga Base</strong>
          <div style="font-size:0.83rem; color:var(--muted);">Tu nevera y equipos en espera representan el <strong>${d.carga_base_pct}%</strong> de tu consumo.</div>
          <div style="font-size:0.84rem; color:var(--epm-green); font-weight:700;">Ahorro estimado: ${fmtCOP(ahorrBaseCop)}/año</div>
        </div>
        <div class="action-card">
          <div class="action-icon"><svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg></div>
          <strong>2. Mueve cargas de 18h–21h</strong>
          <div style="font-size:0.83rem; color:var(--muted);">Evita lavar o planchar en hora punta para aliviar los embalses en El Niño.</div>
          <div style="font-size:0.84rem; color:var(--epm-green); font-weight:700;">Ahorro estimado: ${ahorrPuntaKwh} kWh/año</div>
        </div>
        <div class="action-card">
          <div class="action-icon"><svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg></div>
          <strong>3. Controla Reactiva y Mora</strong>
          <div style="font-size:0.83rem; color:var(--muted);">${d.cobro_reactiva_cop > 100000 ? `Llevas ${fmtCOP(d.cobro_reactiva_cop)} en cobros por energía reactiva.` : 'Tu calidad eléctrica está bajo control.'}</div>
          <div style="font-size:0.84rem; color:var(--epm-blue); font-weight:700;">Salud de pago: ${d.score_salud_pago}/100</div>
        </div>
      `;

      // Simulador personal del cliente
      function updateClientSim() {
        const pBase = Number(document.getElementById('cliSlBase').value) / 100;
        const pPunta = Number(document.getElementById('cliSlPunta').value) / 100;
        document.getElementById('cliLblBase').textContent = Math.round(pBase * 100) + '%';
        document.getElementById('cliLblPunta').textContent = Math.round(pPunta * 100) + '%';
        const kwhAnio = (d.carga_base_kwh * (365 / d.dias_activos) * pBase) + (d.cons_punta_kwh * (365 / d.dias_activos) * pPunta);
        const copAnio = kwhAnio * 765;
        const copMes = copAnio / 12;
        document.getElementById('cliSimResult').innerHTML = `
          <div style="font-size:0.75rem; text-transform:uppercase; font-weight:700; color:var(--muted);">Ahorro mensual estimado</div>
          <strong style="font-size:1.45rem; color:var(--epm-green);">${fmtCOP(copMes)} / mes</strong>
          <div style="font-size:0.82rem; color:var(--epm-blue); font-weight:600;">${fmtCOP(copAnio)} al año · ${Math.round(kwhAnio)} kWh protegidos en El Niño</div>
        `;
      }
      document.getElementById('cliSlBase').oninput = updateClientSim;
      document.getElementById('cliSlPunta').oninput = updateClientSim;
      updateClientSim();

      document.getElementById('cliOfferBanner').innerHTML = `
        <div>
          <div style="font-size:0.76rem; text-transform:uppercase; font-weight:700; opacity:0.85;">Oferta Ideal EPM para ti (${d.propension_principal_pct}% afinidad)</div>
          <div style="font-size:1.2rem; font-weight:800; margin:0.15rem 0;">${d.producto_principal}</div>
          <div style="font-size:0.86rem; opacity:0.92;">${d.justificacion_comercial}</div>
        </div>
        <div style="text-align:right; background:rgba(255,255,255,0.16); padding:0.7rem 1rem; border-radius:12px;">
          <div style="font-size:0.74rem; opacity:0.85;">Ahorro El Niño</div>
          <strong style="font-size:1.25rem;">${d.ahorro_total_kwh_anio} kWh/año</strong>
          <div style="font-size:0.8rem;">${fmtCOP(d.ahorro_cop_anio)}/año</div>
        </div>
      `;
    }

    renderClient(DATA[0].id_service);

    if (location.protocol.startsWith('http')) {
      let lastVer = null;
      setInterval(async () => {
        try {
          const res = await fetch('/__version', { cache: 'no-store' });
          const data = await res.json();
          if (lastVer && lastVer !== data.version) location.reload();
          lastVer = data.version;
        } catch (_) {}
      }, 1000);
    }
  </script>
</body>
</html>
"""
    html = (
        template.replace("__DATA_JSON__", json.dumps(records, ensure_ascii=False))
        .replace("__MENSUAL_JSON__", json.dumps(mensual.to_dict(orient="records"), ensure_ascii=False))
        .replace("__CORR_JSON__", json.dumps(corr.to_dict(), ensure_ascii=False))
        .replace("__FCAST_JSON__", json.dumps(forecast_res, ensure_ascii=False))
        .replace("__FCAST_DET_JSON__", json.dumps(fcast_det, ensure_ascii=False))
        .replace("__BIZ_JSON__", json.dumps(nuevos_negocios, ensure_ascii=False))
        .replace("__PORT_JSON__", json.dumps(portafolio[["codigo", "producto"]].to_dict(orient="records"), ensure_ascii=False))
    )
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"Dashboard UX Opower/Plotly generado en {HTML_OUT}")


if __name__ == "__main__":
    main()
