"""
Genera `guia_datos_epm.html`: Guía Interactiva y Pedagógica de los Datos del Reto
Hackatón Innóvate Grupo EPM 2026 (Índice de Comportamiento Energético - ICE).

Diseñada desde cero para que cualquier integrante del equipo entienda:
  1. Panorama del reto y cómo se conectan los 5 CSV + portafolio.csv.
  2. Qué significa cada archivo y cada columna (en español sencillo, con analogías y rangos reales).
  3. Glosario buscable de términos eléctricos, regulatorios de Colombia, de negocio EPM y de ciencia de datos.
  4. Hallazgos críticos y "trampas" reales detectadas en los datos (como la triplicación 3x de `concepts`).
  5. Inspector "Rayos X de un hogar" para ver cómo se cruzan las tablas en cualquiera de los 22 hogares.
  6. Checklist de entregables y rúbrica oficial del jurado.
"""
import ast
import json
from pathlib import Path
import pandas as pd

DATA_DIR = Path("datos")
OUT_HTML = Path("guia_datos_epm.html")


def deduplicar_conceptos(raw_str: str) -> list[dict]:
    """Deduplica la lista de conceptos de una factura (en facturas.csv vienen repetidos 3x)."""
    items = ast.literal_eval(raw_str)
    vistos = set()
    unicos = []
    for c in items:
        clave = (
            c.get("concept"),
            c.get("quantity"),
            c.get("unit_value"),
            c.get("total"),
            c.get("asic_code"),
        )
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(c)
    return unicos


def construir_datos_reales() -> dict:
    consumos = pd.read_csv(DATA_DIR / "consumos.csv")
    facturas = pd.read_csv(DATA_DIR / "facturas.csv")
    dias_mora = pd.read_csv(DATA_DIR / "dias_mora.csv")
    fecha_pago = pd.read_csv(DATA_DIR / "fecha_pago.csv")
    cuentas = pd.read_csv(DATA_DIR / "cuentas.csv")
    portafolio = pd.read_csv("portafolio.csv")

    consumos["dt"] = pd.to_datetime(consumos["date"])
    consumos["hour"] = consumos["dt"].dt.hour
    consumos["date_only"] = consumos["dt"].dt.date

    mora_hogar = dias_mora.merge(fecha_pago, on="id_bill", how="left")

    # Desglose limpio (deduplicado) de conceptos de facturas
    concept_rows = []
    for _, r in facturas.iterrows():
        for c in deduplicar_conceptos(r["concepts"]):
            concept_rows.append({
                "id_service": r["id_service"],
                "date": r["date"],
                "concept": c.get("concept", ""),
                "quantity": float(c.get("quantity", 0) or 0),
                "unit_value": float(c.get("unit_value", 0) or 0),
                "total": float(c.get("total", 0) or 0),
            })
    cdf = pd.DataFrame(concept_rows)

    hogares = []
    for h in sorted(cuentas["id_service"].unique()):
        ch = consumos[consumos["id_service"] == h]
        fh = facturas[facturas["id_service"] == h].sort_values("date")
        cdh = cdf[cdf["id_service"] == h]
        mh = mora_hogar[mora_hogar["id_service"] == h]
        cta = cuentas[cuentas["id_service"] == h].iloc[0]

        n_dias = max(ch["date_only"].nunique(), 1)
        cons_tot = float(ch["cons"].sum())
        cons_dia = cons_tot / n_dias
        injec_tot = float(ch["injec"].sum())
        reac_ex_tot = float(ch["reactive_ex"].sum())
        va_mean = float(ch["va"].mean())
        vb_mean = float(ch["vb"].mean())
        conexion = "Monofásica ~220V (solo fase A)" if vb_mean < 10 else "Bifásica ~120V (fases A y B)"

        punta_kwh = float(ch[ch["hour"].isin([18, 19, 20, 21])]["cons"].sum())
        pct_punta = (punta_kwh / cons_tot * 100) if cons_tot > 0 else 0.0

        # Carga base (percentil 10 en madrugada 01-04h)
        madrugada = ch[ch["hour"].isin([1, 2, 3, 4])]
        base_ref = float(madrugada["cons"].quantile(0.10)) if len(madrugada) else 0.0
        carga_base_kwh = float(ch["cons"].clip(upper=base_ref).sum())
        carga_base_pct = (carga_base_kwh / cons_tot * 100) if cons_tot > 0 else 0.0

        # Ejemplo de 1 lectura real (hora pico) y 1 factura real (última)
        hora_pico_row = ch.loc[ch["cons"].idxmax()]
        ult_fact = fh.iloc[-1] if len(fh) else None
        ult_conceptos = deduplicar_conceptos(ult_fact["concepts"]) if ult_fact is not None else []

        ea_tot = float(cdh[cdh["concept"] == "Energía activa"]["total"].sum())
        sub_tot = float(cdh[cdh["concept"] == "Subsidios"]["total"].sum())
        reac_cop = float(cdh[cdh["concept"] == "Energía reactiva en exceso"]["total"].sum())
        alumb_cop = float(cdh[cdh["concept"] == "Alumbrado público"]["total"].sum())
        mora_cop = float(cdh[cdh["concept"] == "Intereses mora"]["total"].sum())

        curva_24h = (
            ch.groupby("hour")["cons"]
            .mean()
            .reindex(range(24), fill_value=0)
            .round(3)
            .tolist()
        )

        hogares.append({
            "id_service": h,
            "id_account": cta["id_account"],
            "fecha_inicio": str(ch["dt"].min())[:10],
            "fecha_fin": str(ch["dt"].max())[:10],
            "horas": int(len(ch)),
            "dias": int(n_dias),
            "cons_total_kwh": round(cons_tot, 1),
            "cons_diario_kwh": round(cons_dia, 2),
            "injec_total_kwh": round(injec_tot, 1),
            "reac_ex_total": round(reac_ex_tot, 1),
            "pct_punta": round(pct_punta, 1),
            "carga_base_pct": round(carga_base_pct, 1),
            "va_mean": round(va_mean, 1),
            "vb_mean": round(vb_mean, 1),
            "conexion": conexion,
            "horas_va_cero": int((ch["va"] == 0).sum()),
            "facturas_total": int(len(fh)),
            "facturas_pagadas": int((fh["state"] == "Pagada").sum()),
            "facturas_pendientes": int((fh["state"] == "Pendiente").sum()),
            "facturas_canceladas": int((fh["state"] == "Cancelada").sum()),
            "factura_prom_cop": round(float(fh["payment_value"].mean()), 0) if len(fh) else 0,
            "ea_cop_limpio": round(ea_tot, 0),
            "subsidios_cop_limpio": round(sub_tot, 0),
            "reactiva_cop_limpio": round(reac_cop, 0),
            "alumbrado_cop_limpio": round(alumb_cop, 0),
            "mora_cop_limpio": round(mora_cop, 0),
            "mora_facturas": int(len(mh)),
            "mora_max_dias": int(mh["days"].max()) if len(mh) else 0,
            "curva_24h": curva_24h,
            "ejemplo_lectura": {
                "date": str(hora_pico_row["date"]),
                "cons": round(float(hora_pico_row["cons"]), 3),
                "injec": round(float(hora_pico_row["injec"]), 3),
                "reactive_in": round(float(hora_pico_row["reactive_in"]), 3),
                "reactive_cap": round(float(hora_pico_row["reactive_cap"]), 3),
                "reactive_ex": round(float(hora_pico_row["reactive_ex"]), 3),
                "ia": round(float(hora_pico_row["ia"]), 2),
                "ib": round(float(hora_pico_row["ib"]), 2),
                "va": round(float(hora_pico_row["va"]), 1),
                "vb": round(float(hora_pico_row["vb"]), 1),
            },
            "ultima_factura": {
                "date": str(ult_fact["date"]) if ult_fact is not None else "",
                "date_expiration": str(ult_fact["date_expiration"]) if ult_fact is not None else "",
                "date_payment": str(ult_fact["date_payment"]) if ult_fact is not None and pd.notna(ult_fact["date_payment"]) else "Sin pago registrado",
                "state": str(ult_fact["state"]) if ult_fact is not None else "",
                "payment_value": round(float(ult_fact["payment_value"]), 0) if ult_fact is not None else 0,
                "conceptos": [
                    {
                        "concept": c.get("concept", ""),
                        "quantity": round(float(c.get("quantity", 0) or 0), 2),
                        "unit_value": round(float(c.get("unit_value", 0) or 0), 1),
                        "total": round(float(c.get("total", 0) or 0), 0),
                    }
                    for c in ult_conceptos
                ],
            },
        })

    # Resumen de conceptos únicos deduplicados
    conceptos_resumen = (
        cdf.groupby("concept")
        .agg(veces=("total", "count"), suma_cop=("total", "sum"))
        .reset_index()
        .sort_values("veces", ascending=False)
    )
    conceptos_list = [
        {"concept": r["concept"], "veces": int(r["veces"]), "suma_cop": round(float(r["suma_cop"]), 0)}
        for _, r in conceptos_resumen.iterrows()
    ]

    return {
        "hogares": hogares,
        "portafolio": portafolio.to_dict(orient="records"),
        "conceptos_resumen": conceptos_list,
        "totales": {
            "n_hogares": int(cuentas["id_service"].nunique()),
            "n_lecturas": int(len(consumos)),
            "n_facturas": int(len(facturas)),
            "n_mora": int(len(dias_mora)),
            "n_puente": int(len(fecha_pago)),
            "horas_va_cero": int((consumos["va"] == 0).sum()),
            "cons_total_kwh": round(float(consumos["cons"].sum()), 1),
            "injec_total_kwh": round(float(consumos["injec"].sum()), 1),
        },
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="color-scheme" content="light dark" />
  <script>
    try {
      document.querySelector('meta[name="color-scheme"]').content =
        localStorage.getItem("color-scheme") ?? "light dark";
    } catch (_) {}
  </script>
  <title>Guía Pedagógica de Datos · Hackatón Innóvate Grupo EPM 2026</title>
  <style>
    :root {
      color-scheme: light dark;
      --bg: light-dark(#f4f7f6, #0b1220);
      --surface: light-dark(#ffffff, #111a2e);
      --surface-2: light-dark(#f1f5f9, #19253d);
      --border: light-dark(#dbe4e0, #25344f);
      --text: light-dark(#10211a, #eef4f2);
      --muted: light-dark(#4e635b, #9eb2aa);
      --epm-green: light-dark(#007934, #34d399);
      --epm-green-soft: light-dark(#e6f5ec, rgba(52, 211, 153, 0.14));
      --epm-blue: light-dark(#00558c, #38bdf8);
      --epm-blue-soft: light-dark(#e6f2fa, rgba(56, 189, 248, 0.14));
      --warn: light-dark(#b45309, #fbbf24);
      --warn-soft: light-dark(#fef3c7, rgba(251, 191, 36, 0.14));
      --danger: light-dark(#b91c1c, #f87171);
      --danger-soft: light-dark(#fee2e2, rgba(248, 113, 113, 0.14));
      --purple: light-dark(#6d28d9, #c084fc);
      --purple-soft: light-dark(#f3e8ff, rgba(192, 132, 252, 0.15));
      --shadow: light-dark(0 2px 12px rgba(16, 33, 26, 0.06), 0 4px 18px rgba(0, 0, 0, 0.35));
      --radius: 14px;
    }
    :root:has(> head > meta[name="color-scheme"][content="dark"]) {
      color-scheme: dark;
    }
    :root:has(> head > meta[name="color-scheme"][content="light"]) {
      color-scheme: light;
    }

    *, *::before, *::after { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.62;
    }

    /* Layout con navegación lateral */
    .shell {
      display: grid;
      grid-template-columns: 270px minmax(0, 1fr);
      min-height: 100dvh;
    }
    @media (max-width: 980px) {
      .shell { grid-template-columns: minmax(0, 1fr); }
    }

    .sidebar {
      position: sticky;
      top: 0;
      height: 100dvh;
      overflow-y: auto;
      background: var(--surface);
      border-inline-end: 1px solid var(--border);
      padding: 1.25rem 1rem;
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }
    @media (max-width: 980px) {
      .sidebar {
        position: static;
        height: auto;
        border-inline-end: none;
        border-block-end: 1px solid var(--border);
      }
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 0.7rem;
      padding-bottom: 0.75rem;
      border-bottom: 1px solid var(--border);
    }
    .brand-mark {
      background: linear-gradient(135deg, #007934, #00558c);
      color: #fff;
      font-weight: 800;
      padding: 0.45rem 0.65rem;
      border-radius: 10px;
      font-size: 0.9rem;
      letter-spacing: 0.02em;
    }
    .brand-text strong { display: block; font-size: 0.96rem; line-height: 1.25; }
    .brand-text span { font-size: 0.76rem; color: var(--muted); }

    .toc { display: flex; flex-direction: column; gap: 0.25rem; }
    .toc a {
      display: flex;
      align-items: center;
      gap: 0.55rem;
      text-decoration: none;
      color: var(--muted);
      font-size: 0.88rem;
      font-weight: 600;
      padding: 0.5rem 0.7rem;
      border-radius: 9px;
      transition: background 0.15s, color 0.15s;
    }
    .toc a:hover, .toc a.active {
      background: var(--epm-green-soft);
      color: var(--epm-green);
    }
    .toc-num {
      display: inline-grid;
      place-items: center;
      inline-size: 1.45rem;
      block-size: 1.45rem;
      border-radius: 6px;
      background: var(--surface-2);
      font-size: 0.75rem;
      font-weight: 800;
      flex-shrink: 0;
    }
    .toc a.active .toc-num {
      background: var(--epm-green);
      color: #fff;
    }

    .sidebar-footer {
      margin-top: auto;
      padding-top: 0.75rem;
      border-top: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 0.6rem;
    }
    .theme-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.5rem;
      width: 100%;
      padding: 0.5rem 0.8rem;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      color: var(--text);
      font-weight: 600;
      font-size: 0.84rem;
      cursor: pointer;
    }
    .theme-btn:hover { border-color: var(--epm-green); }

    /* Contenido principal */
    main {
      padding: 1.75rem clamp(1rem, 3vw, 2.5rem) 4rem;
      max-width: 1120px;
      width: 100%;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 2.5rem;
    }

    .hero {
      background: linear-gradient(125deg, #005c27 0%, #006b5e 52%, #004775 100%);
      color: #fff;
      border-radius: 18px;
      padding: clamp(1.4rem, 3vw, 2.2rem);
      box-shadow: var(--shadow);
    }
    .hero-eyebrow {
      display: inline-block;
      background: rgba(255, 255, 255, 0.16);
      padding: 0.22rem 0.75rem;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 700;
      letter-spacing: 0.03em;
      margin-bottom: 0.65rem;
    }
    .hero h1 {
      margin: 0 0 0.5rem;
      font-size: clamp(1.45rem, 2.6vw, 2rem);
      line-height: 1.2;
    }
    .hero p { margin: 0 0 1.2rem; color: rgba(255, 255, 255, 0.92); max-width: 72ch; }
    .hero-stats {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 0.75rem;
    }
    .hero-stat {
      background: rgba(255, 255, 255, 0.13);
      border: 1px solid rgba(255, 255, 255, 0.22);
      border-radius: 12px;
      padding: 0.75rem 0.95rem;
    }
    .hero-stat strong { display: block; font-size: 1.35rem; font-weight: 800; }
    .hero-stat span { font-size: 0.78rem; color: rgba(255, 255, 255, 0.85); }

    section.module {
      scroll-margin-top: 1.25rem;
      display: flex;
      flex-direction: column;
      gap: 1.1rem;
    }
    .module-head {
      display: flex;
      flex-direction: column;
      gap: 0.25rem;
    }
    .eyebrow {
      font-size: 0.75rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--epm-green);
    }
    .module-head h2 {
      margin: 0;
      font-size: clamp(1.25rem, 2vw, 1.55rem);
      line-height: 1.25;
    }
    .module-head p { margin: 0; color: var(--muted); max-width: 75ch; }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 1.25rem 1.35rem;
      box-shadow: var(--shadow);
    }
    .grid-2 {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 1rem;
    }
    .grid-3 {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 1rem;
    }
    @media (max-width: 820px) {
      .grid-2, .grid-3 { grid-template-columns: minmax(0, 1fr); }
    }

    /* Callouts */
    .callout {
      border-radius: 12px;
      padding: 0.95rem 1.1rem;
      border: 1px solid var(--epm-green);
      background: var(--epm-green-soft);
      font-size: 0.93rem;
    }
    .callout.info { border-color: var(--epm-blue); background: var(--epm-blue-soft); }
    .callout.warn { border-color: var(--warn); background: var(--warn-soft); }
    .callout.danger { border-color: var(--danger); background: var(--danger-soft); }
    .callout strong { display: block; margin-bottom: 0.2rem; }

    /* Badges */
    .badge {
      display: inline-block;
      padding: 0.16rem 0.55rem;
      border-radius: 999px;
      font-size: 0.74rem;
      font-weight: 700;
      white-space: nowrap;
    }
    .b-green { background: var(--epm-green-soft); color: var(--epm-green); }
    .b-blue { background: var(--epm-blue-soft); color: var(--epm-blue); }
    .b-warn { background: var(--warn-soft); color: var(--warn); }
    .b-danger { background: var(--danger-soft); color: var(--danger); }
    .b-purple { background: var(--purple-soft); color: var(--purple); }

    code {
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.86em;
      background: var(--surface-2);
      padding: 0.12rem 0.38rem;
      border-radius: 5px;
      border: 1px solid var(--border);
    }

    /* Diagrama ER visual */
    .er-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 0.85rem;
    }
    .er-box {
      background: var(--surface-2);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 0.9rem 1rem;
      display: flex;
      flex-direction: column;
      gap: 0.35rem;
    }
    .er-box.hub {
      border: 2px solid var(--epm-green);
      background: var(--epm-green-soft);
    }
    .er-title { font-weight: 800; font-size: 0.94rem; display: flex; justify-content: space-between; align-items: center; gap: 0.4rem; }
    .er-meta { font-size: 0.8rem; color: var(--muted); }
    .er-key { font-size: 0.8rem; margin-top: 0.2rem; }

    /* Tabs accesibles (modern-web-guidance: tabs + search-hidden-content) */
    .tablist {
      display: flex;
      gap: 0.25rem;
      overflow-x: auto;
      border-bottom: 2px solid var(--border);
      padding-bottom: 0;
      scroll-snap-type: inline proximity;
    }
    .tablist button[role="tab"] {
      position: relative;
      flex: none;
      scroll-snap-align: start;
      border: none;
      background: transparent;
      color: var(--muted);
      padding: 0.7rem 1rem;
      font-weight: 700;
      font-size: 0.88rem;
      cursor: pointer;
      white-space: nowrap;
    }
    .tablist button[role="tab"]:hover { color: var(--text); }
    .tablist button[role="tab"][aria-selected="true"] {
      color: var(--epm-green);
    }
    .tablist button[role="tab"][aria-selected="true"]::after {
      content: "";
      position: absolute;
      inset: auto 0 -2px;
      border-block-end: 3px solid var(--epm-green);
    }
    /* Padding/borde en el wrapper interno, NO en el tabpanel con hidden=until-found */
    .tabpanels { display: grid; }
    .tabpanels > [role="tabpanel"] { grid-area: 1 / 1; }
    .panel-inner {
      padding-top: 1.1rem;
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }

    /* Responsive Table (modern-web-guidance: responsive-table) */
    .table-wrapper {
      overflow: auto;
      max-inline-size: 100%;
      max-block-size: min(560px, 75vh);
      container-type: inline-size;
      border: 1px solid var(--border);
      border-radius: 12px;
      background: var(--surface);
    }
    table {
      width: 100%;
      border-collapse: separate;
      border-spacing: 0;
      font-size: 0.87rem;
    }
    caption {
      text-align: left;
      padding: 0.75rem 1rem;
      font-weight: 700;
      color: var(--muted);
      font-size: 0.82rem;
      background: var(--surface-2);
      border-bottom: 1px solid var(--border);
    }
    th, td {
      padding: 0.65rem 0.85rem;
      text-align: left;
      border-bottom: 1px solid var(--border);
      vertical-align: top;
    }
    thead {
      position: sticky;
      inset-block-start: 0;
      z-index: 2;
      background: var(--surface-2);
    }
    thead th {
      font-size: 0.76rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      font-weight: 800;
    }
    tbody th {
      position: sticky;
      inset-inline-start: 0;
      z-index: 1;
      background: var(--surface);
      font-weight: 700;
      white-space: nowrap;
    }
    @container (width < 640px) {
      table, thead, tbody, tr, th, td { display: block; }
      thead { display: none; }
      tr {
        margin-block-end: 0.9rem;
        border-bottom: 2px solid var(--border);
        padding-bottom: 0.4rem;
      }
      tbody th {
        position: sticky;
        inset-block-start: 0;
        z-index: 2;
        background: var(--surface-2);
      }
      td::before {
        content: attr(data-label) ": ";
        font-weight: 700;
        color: var(--muted);
      }
    }

    /* Accordion accesible (modern-web-guidance: accordion) */
    .accordion { display: flex; flex-direction: column; gap: 0.6rem; }
    details {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
    }
    details summary {
      list-style: none;
      display: flex;
      align-items: center;
      gap: 0.6rem;
      padding: 0.85rem 1rem;
      font-weight: 700;
      cursor: pointer;
      user-select: none;
    }
    details summary::-webkit-details-marker { display: none; }
    details summary::before {
      content: "▾";
      display: inline-grid;
      place-items: center;
      inline-size: 1.2rem;
      block-size: 1.2rem;
      flex-shrink: 0;
      color: var(--epm-green);
      rotate: -90deg;
    }
    details[open] > summary::before { rotate: 0deg; }
    details::details-content {
      interpolate-size: allow-keywords;
      overflow: clip;
      contain: layout;
    }
    details:not([open])::details-content { block-size: 0; }
    @media (prefers-reduced-motion: no-preference) {
      details summary::before { transition: rotate 0.2s ease; }
      details::details-content {
        transition: block-size 0.25s ease, content-visibility 0.25s ease;
        transition-behavior: allow-discrete;
      }
    }
    .details-body {
      padding: 0 1.1rem 1rem 2.8rem;
      color: var(--text);
      font-size: 0.92rem;
    }

    /* Glosario buscable */
    .glossary-controls {
      display: flex;
      flex-wrap: wrap;
      gap: 0.65rem;
      align-items: center;
    }
    .search-input {
      flex: 1 1 260px;
      padding: 0.65rem 0.95rem;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 0.93rem;
    }
    .filter-chips { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .chip {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      padding: 0.42rem 0.8rem;
      border-radius: 999px;
      font-size: 0.82rem;
      font-weight: 700;
      cursor: pointer;
    }
    .chip[aria-pressed="true"] {
      background: var(--epm-green);
      color: #fff;
      border-color: var(--epm-green);
    }
    .glossary-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
      gap: 0.85rem;
    }
    .term-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1rem 1.1rem;
      display: flex;
      flex-direction: column;
      gap: 0.45rem;
      box-shadow: var(--shadow);
    }
    .term-card[hidden] { display: none; }
    .term-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.5rem; }
    .term-title { font-weight: 800; font-size: 0.98rem; }
    .term-analogy {
      background: var(--surface-2);
      border-radius: 8px;
      padding: 0.5rem 0.7rem;
      font-size: 0.84rem;
      color: var(--muted);
    }

    /* Inspector Rayos X de Hogar */
    .xray-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 0.8rem;
      align-items: center;
      justify-content: space-between;
      background: var(--surface-2);
      padding: 0.85rem 1rem;
      border-radius: 12px;
      border: 1px solid var(--border);
    }
    select {
      padding: 0.5rem 0.85rem;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-weight: 700;
      font-size: 0.9rem;
    }
    .mini-bars {
      display: grid;
      grid-template-columns: repeat(24, 1fr);
      gap: 3px;
      align-items: end;
      height: 110px;
      padding: 0.5rem 0.25rem 0;
    }
    .mini-bar {
      background: var(--epm-blue);
      border-radius: 4px 4px 0 0;
      min-height: 3px;
      position: relative;
    }
    .mini-bar.punta { background: var(--warn); }
    .mini-bar-labels {
      display: flex;
      justify-content: space-between;
      font-size: 0.72rem;
      color: var(--muted);
      margin-top: 0.3rem;
    }

    /* Checklist */
    .check-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 0.55rem; }
    .check-list li {
      display: flex;
      gap: 0.65rem;
      align-items: flex-start;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.75rem 0.95rem;
      font-size: 0.9rem;
    }
    .check-list input[type="checkbox"] {
      margin-top: 0.25rem;
      accent-color: var(--epm-green);
      inline-size: 1.05rem;
      block-size: 1.05rem;
      flex-shrink: 0;
    }
  </style>
</head>
<body>
  <div class="shell">
    <!-- Navegación lateral -->
    <aside class="sidebar" aria-label="Índice de la guía">
      <div class="brand">
        <div class="brand-mark">EPM</div>
        <div class="brand-text">
          <strong>Guía de Datos ICE</strong>
          <span>Hackatón Innóvate 2026</span>
        </div>
      </div>

      <nav class="toc">
        <a href="#sec-panorama" class="active"><span class="toc-num">1</span> El Reto en 2 Minutos</a>
        <a href="#sec-archivos"><span class="toc-num">2</span> Diccionario por Archivo</a>
        <a href="#sec-glosario"><span class="toc-num">3</span> Glosario (Sin Jerga)</a>
        <a href="#sec-trampas"><span class="toc-num">4</span> 6 Hallazgos y "Trampas"</a>
        <a href="#sec-rayosx"><span class="toc-num">5</span> Rayos X de un Hogar</a>
        <a href="#sec-rubrica"><span class="toc-num">6</span> Entregables y Rúbrica</a>
      </nav>

      <div class="sidebar-footer">
        <a href="dashboard_ice_epm.html" target="_blank" rel="noopener noreferrer" class="theme-btn" style="text-decoration:none;">
          <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg>
          Abrir Dashboard ICE
        </a>
        <button type="button" class="theme-btn" id="themeToggle" aria-label="Cambiar tema claro u oscuro">
          <svg width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/></svg>
          <span id="themeText">Cambiar tema</span>
        </button>
        <div style="font-size:0.76rem;color:var(--muted);">
          Generada 100% desde los CSV locales en <code>datos/</code>. No sube nada a internet.
        </div>
      </div>
    </aside>

    <!-- Contenido principal -->
    <main>
      <header class="hero">
        <span class="hero-eyebrow">Guía Maestra de Aprendizaje · De Cero a Experto</span>
        <h1>¿Cómo funcionan los datos de la Hackatón EPM?</h1>
        <p>
          Esta guía traduce todos los archivos, columnas, términos eléctricos y reglas de negocio del reto
          <strong>Índice de Comportamiento Energético (ICE)</strong> a un lenguaje claro, con analogías cotidianas
          y números reales de los 22 hogares.
        </p>
        <div class="hero-stats" id="heroStats"></div>
      </header>

      <!-- MÓDULO 1: PANORAMA -->
      <section class="module" id="sec-panorama">
        <div class="module-head">
          <span class="eyebrow">Módulo 1 · Panorama General</span>
          <h2>¿Qué nos pide EPM y cómo encajan los 6 archivos?</h2>
          <p>
            Imagina que EPM instaló <strong>medidores inteligentes (AMI)</strong> en 22 casas reales (anonimizadas como
            <code>H01</code> a <code>H22</code>). Cada hora, cada medidor envía una foto de cuánta energía consumió la casa.
            Además, tenemos sus facturas mensuales y si están al día o en mora.
          </p>
        </div>

        <div class="callout">
          <strong>La misión en una sola frase:</strong>
          Construir una nota de 0 a 100 llamada <strong>ICE (Índice de Comportamiento Energético)</strong> para cada hogar,
          entender <em>en qué</em> y <em>cuándo</em> consumen energía, recomendarles el producto ideal de EPM (y nuevos negocios)
          y calcular cuánta energía pueden ahorrar para proteger los embalses de Colombia durante el <strong>Fenómeno de El Niño</strong>.
        </div>

        <div class="card">
          <h3 style="margin-top:0;">Mapa de relaciones: ¿Cómo se unen las tablas?</h3>
          <p style="color:var(--muted);margin-top:0;font-size:0.9rem;">
            Piensa en <code>id_service</code> (el código del hogar: <code>H01</code>…<code>H22</code>) como la <strong>cédula de la casa</strong>.
            Casi todas las tablas se conectan usando esa cédula, excepto <code>dias_mora.csv</code> que necesita un puente.
          </p>
          <div class="er-grid">
            <div class="er-box hub">
              <div class="er-title">El Hogar (Eje Central) <span class="badge b-green">22 casas</span></div>
              <div class="er-meta">Identificado por <code>id_service</code> (H01 a H22).</div>
              <div class="er-key">Une: consumos, facturas, cuentas y fecha_pago.</div>
            </div>
            <div class="er-box">
              <div class="er-title">consumos.csv <span class="badge b-blue">249.450 filas</span></div>
              <div class="er-meta">1 fila = <strong>1 hora de un hogar</strong>.</div>
              <div class="er-key">Llave: <code>id_service</code> + <code>date</code></div>
            </div>
            <div class="er-box">
              <div class="er-title">facturas.csv <span class="badge b-blue">345 filas</span></div>
              <div class="er-meta">1 fila = <strong>1 factura mensual</strong> (con desglose).</div>
              <div class="er-key">Llaves: <code>id_service</code> y <code>id_account</code></div>
            </div>
            <div class="er-box">
              <div class="er-title">cuentas.csv <span class="badge b-blue">22 filas</span></div>
              <div class="er-meta">1 fila = <strong>1 cuenta titular</strong> (todas Persona Natural).</div>
              <div class="er-key">Llaves: <code>id_service</code> ↔ <code>id_account</code></div>
            </div>
            <div class="er-box">
              <div class="er-title">fecha_pago.csv <span class="badge b-warn">324 filas (Puente)</span></div>
              <div class="er-meta">OJO: <strong>NO trae fechas</strong>. Solo dice qué factura pertenece a qué hogar.</div>
              <div class="er-key">Llaves: <code>id_bill</code> ↔ <code>id_service</code></div>
            </div>
            <div class="er-box">
              <div class="er-title">dias_mora.csv <span class="badge b-danger">32 filas</span></div>
              <div class="er-meta">Facturas vencidas sin pagar al corte (14 sep 2026).</div>
              <div class="er-key">Se une vía <code>id_bill</code> → <code>fecha_pago.csv</code></div>
            </div>
          </div>
        </div>
      </section>

      <!-- MÓDULO 2: DICCIONARIO POR ARCHIVO -->
      <section class="module" id="sec-archivos">
        <div class="module-head">
          <span class="eyebrow">Módulo 2 · Diccionario Columna por Columna</span>
          <h2>¿Qué trae cada archivo y para qué sirve en tu código?</h2>
          <p>
            Explora cada pestaña. Todas las pestañas usan <code>hidden="until-found"</code>, así que si presionas
            <kbd>Ctrl+F</kbd> en tu navegador para buscar cualquier columna (por ejemplo <code>reactive_cap</code> o <code>asic_code</code>),
            el navegador abrirá la pestaña automáticamente.
          </p>
        </div>

        <div class="card">
          <div class="tablist" role="tablist" aria-label="Archivos del reto EPM">
            <button type="button" role="tab" id="tab-consumos" aria-selected="true">consumos.csv</button>
            <button type="button" role="tab" id="tab-facturas" aria-selected="false">facturas.csv</button>
            <button type="button" role="tab" id="tab-conceptos" aria-selected="false">concepts (dentro de facturas)</button>
            <button type="button" role="tab" id="tab-mora" aria-selected="false">dias_mora + fecha_pago + cuentas</button>
            <button type="button" role="tab" id="tab-portafolio" aria-selected="false">portafolio.csv</button>
          </div>

          <div class="tabpanels" id="fileTabPanels">
            <!-- Panel 1: consumos.csv -->
            <div role="tabpanel" aria-labelledby="tab-consumos" tabindex="0">
              <div class="panel-inner">
                <p style="margin:0;color:var(--muted);">
                  Es el archivo más grande y valioso: <strong>249.450 mediciones horarias</strong> entre abril de 2025 y septiembre de 2026.
                  Cada fila te cuenta qué pasó en la red eléctrica de esa casa durante una hora exacta.
                </p>
                <div tabindex="0" role="region" aria-labelledby="cap-consumos" class="table-wrapper">
                  <table>
                    <caption id="cap-consumos">Columnas de consumos.csv (14 columnas, 0 nulos)</caption>
                    <thead>
                      <tr>
                        <th>Columna</th>
                        <th>En español sencillo</th>
                        <th>Unidad y rango real</th>
                        <th>¿Para qué sirve en el ICE / Modelo?</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <th><code>id_service</code></th>
                        <td data-label="En español sencillo">Código del hogar (<code>H01</code> a <code>H22</code>).</td>
                        <td data-label="Unidad y rango real">22 valores únicos</td>
                        <td data-label="¿Para qué sirve?">Agrupar datos por casa y cruzar con los demás archivos.</td>
                      </tr>
                      <tr>
                        <th><code>date</code></th>
                        <td data-label="En español sencillo">Fecha y hora exacta de la lectura (minuto siempre <code>:00</code>).</td>
                        <td data-label="Unidad y rango real">2025-04-04 a 2026-09-28</td>
                        <td data-label="¿Para qué sirve?">Extraer hora del día (hora punta vs valle), fin de semana, estacionalidad y forecasting.</td>
                      </tr>
                      <tr>
                        <th><code>cons</code></th>
                        <td data-label="En español sencillo"><strong>Energía activa consumida</strong>: la electricidad real que usaron los electrodomésticos de la casa en esa hora.</td>
                        <td data-label="Unidad y rango real">kWh (0.00 a 2.81; prom 0.21)</td>
                        <td data-label="¿Para qué sirve?">Variable estrella: consumo diario, curva 24h, hora punta (18-21h), NILM y ahorro El Niño.</td>
                      </tr>
                      <tr>
                        <th><code>injec</code></th>
                        <td data-label="En español sencillo"><strong>Energía inyectada a la red</strong>: electricidad que la casa generó (con paneles solares) y le devolvió a EPM.</td>
                        <td data-label="Unidad y rango real">kWh (0.00 a 0.75; solo <code>H15</code> &gt; 0)</td>
                        <td data-label="¿Para qué sirve?">Identifica hogares <em>prosumidores</em> (solo H15 tiene paneles solares instalados).</td>
                      </tr>
                      <tr>
                        <th><code>reactive_in</code></th>
                        <td data-label="En español sencillo"><strong>Energía reactiva inductiva</strong>: energía que "rebota" en motores (neveras, lavadoras, bombas) sin convertirse en trabajo útil.</td>
                        <td data-label="Unidad y rango real">kVArh (0.00 a 0.85)</td>
                        <td data-label="¿Para qué sirve?">Indica presencia de motores viejos o mal mantenidos; base para medir calidad eléctrica.</td>
                      </tr>
                      <tr>
                        <th><code>reactive_in_ex</code></th>
                        <td data-label="En español sencillo"><strong>Exceso de reactiva inductiva</strong>: la parte que supera el límite legal colombiano (50% de <code>cons</code>) y que EPM cobra como multa.</td>
                        <td data-label="Unidad y rango real">kVArh (0.00 a 0.445)</td>
                        <td data-label="¿Para qué sirve?">Explica multas en factura y oportunidad de mantenimiento (<em>EPM a tu puerta</em>).</td>
                      </tr>
                      <tr>
                        <th><code>reactive_cap</code></th>
                        <td data-label="En español sencillo"><strong>Energía reactiva capacitiva</strong>: energía que rebota por electrónica moderna (cargadores, LEDs, inversores solares). En Colombia se multa desde 0.</td>
                        <td data-label="Unidad y rango real">kVArh (0.00 a 0.37)</td>
                        <td data-label="¿Para qué sirve?">Clave en H15 (inversor solar) y hogares con alta electrónica encendida en standby.</td>
                      </tr>
                      <tr>
                        <th><code>reactive_ex</code></th>
                        <td data-label="En español sencillo"><strong>Exceso total de reactiva</strong>. Exactamente igual a <code>reactive_in_ex + reactive_cap</code>.</td>
                        <td data-label="Unidad y rango real">kVArh (0.00 a 0.445)</td>
                        <td data-label="¿Para qué sirve?">Alimenta el sub-índice de <em>Calidad Eléctrica</em> y el nuevo negocio <em>Reactiva Cero</em>.</td>
                      </tr>
                      <tr>
                        <th><code>ia</code>, <code>ib</code>, <code>ic</code></th>
                        <td data-label="En español sencillo"><strong>Corriente eléctrica</strong> en las fases A, B y C. Piensa en el "caudal de agua" que pasa por cada cable.</td>
                        <td data-label="Unidad y rango real">Amperios (A). <code>ic</code> siempre es 0</td>
                        <td data-label="¿Para qué sirve?">Permite detectar desbalance entre fases o picos instantáneos de corriente (arranque de motores).</td>
                      </tr>
                      <tr>
                        <th><code>va</code>, <code>vb</code>, <code>vc</code></th>
                        <td data-label="En español sencillo"><strong>Voltaje</strong> en cada fase. Piensa en la "presión del agua" que entrega la red de EPM.</td>
                        <td data-label="Unidad y rango real">Voltios (V). <code>vc</code> siempre es 0</td>
                        <td data-label="¿Para qué sirve?">Revela si la casa es bifásica ~120V (<code>va</code> y <code>vb</code>) o monofásica ~220V (solo <code>va</code>: H15, H18, H20), y detecta caídas de voltaje o cortes (<code>va == 0</code>).</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            <!-- Panel 2: facturas.csv -->
            <div role="tabpanel" aria-labelledby="tab-facturas" hidden="until-found">
              <div class="panel-inner">
                <p style="margin:0;color:var(--muted);">
                  Contiene <strong>345 facturas mensuales</strong> emitidas a los 22 hogares. Te dice cuánto les cobraron, si pagaron a tiempo,
                  si usaron PSE y el detalle interno de cada cobro.
                </p>
                <div tabindex="0" role="region" aria-labelledby="cap-facturas" class="table-wrapper">
                  <table>
                    <caption id="cap-facturas">Columnas de facturas.csv (9 columnas)</caption>
                    <thead>
                      <tr>
                        <th>Columna</th>
                        <th>En español sencillo</th>
                        <th>Valores reales</th>
                        <th>¿Para qué sirve?</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <th><code>id_service</code></th>
                        <td data-label="En español sencillo">Código del hogar (<code>H01</code>…<code>H22</code>).</td>
                        <td data-label="Valores reales">22 hogares</td>
                        <td data-label="¿Para qué sirve?">Cruzar facturación con el consumo horario.</td>
                      </tr>
                      <tr>
                        <th><code>id_account</code></th>
                        <td data-label="En español sencillo">Código de la cuenta bancaria/contrato (<code>C01</code>…<code>C22</code>).</td>
                        <td data-label="Valores reales">1 cuenta por hogar</td>
                        <td data-label="¿Para qué sirve?">Se une con <code>cuentas.csv</code>.</td>
                      </tr>
                      <tr>
                        <th><code>date</code></th>
                        <td data-label="En español sencillo">Fecha en que EPM emitió la factura.</td>
                        <td data-label="Valores reales">AAAA-MM-DD</td>
                        <td data-label="¿Para qué sirve?">Ordenar el historial mensual del cliente.</td>
                      </tr>
                      <tr>
                        <th><code>date_expiration</code></th>
                        <td data-label="En español sencillo">Fecha límite de pago oportuno (vencimiento).</td>
                        <td data-label="Valores reales">AAAA-MM-DD</td>
                        <td data-label="¿Para qué sirve?">Compararla contra <code>date_payment</code> para saber si pagó tarde.</td>
                      </tr>
                      <tr>
                        <th><code>date_payment</code></th>
                        <td data-label="En español sencillo">Fecha real en que el hogar pagó. Vacía si aún no paga.</td>
                        <td data-label="Valores reales">68 vacías (pendientes/canceladas)</td>
                        <td data-label="¿Para qué sirve?">Calcular días de retraso histórico (salud de pago).</td>
                      </tr>
                      <tr>
                        <th><code>state</code></th>
                        <td data-label="En español sencillo">Estado actual de la factura.</td>
                        <td data-label="Valores reales">Pagada (268), Pendiente (50), Cancelada (27)</td>
                        <td data-label="¿Para qué sirve?">Medir porcentaje de cumplimiento de pago.</td>
                      </tr>
                      <tr>
                        <th><code>payment_value</code></th>
                        <td data-label="En español sencillo">Total neto a pagar en pesos colombianos (COP).</td>
                        <td data-label="Valores reales">Pesos colombianos (COP)</td>
                        <td data-label="¿Para qué sirve?">Valor real de la factura (ideal para validar que deduplicaste bien <code>concepts</code>).</td>
                      </tr>
                      <tr>
                        <th><code>concepts</code></th>
                        <td data-label="En español sencillo">Lista en formato Python con cada renglón de la factura (energía, subsidio, alumbrado, reactiva...).</td>
                        <td data-label="Valores reales"><strong>¡OJO! Viene triplicada 3x</strong></td>
                        <td data-label="¿Para qué sirve?">Construir el <em>Explicador de Factura</em> y saber cuánto paga en multas de reactiva o subsidios.</td>
                      </tr>
                      <tr>
                        <th><code>platform_payments</code></th>
                        <td data-label="En español sencillo">Pagos hechos por canal digital (PSE). Vacía si pagó en efectivo/punto físico.</td>
                        <td data-label="Valores reales">222 con PSE, 123 vacías</td>
                        <td data-label="¿Para qué sirve?">Medir digitalización del cliente (útil para ofrecer apps, alertas o prepago digital).</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            <!-- Panel 3: concepts -->
            <div role="tabpanel" aria-labelledby="tab-conceptos" hidden="until-found">
              <div class="panel-inner">
                <div class="callout danger">
                  <strong>¡Alerta de calidad de datos!</strong>
                  En las 345 facturas de <code>facturas.csv</code>, cada concepto dentro de la lista <code>concepts</code> aparece repetido
                  <strong>exactamente 3 veces</strong>. Los totales que ves abajo ya están <strong>limpios y deduplicados</strong>.
                </div>
                <div tabindex="0" role="region" aria-labelledby="cap-conceptos" class="table-wrapper">
                  <table>
                    <caption id="cap-conceptos">Conceptos reales encontrados dentro de facturas.csv (ya deduplicados)</caption>
                    <thead>
                      <tr>
                        <th>Concepto en la factura</th>
                        <th>¿Qué significa en Colombia / EPM?</th>
                        <th>Apariciones reales</th>
                        <th>Suma total (COP)</th>
                      </tr>
                    </thead>
                    <tbody id="conceptosBody"></tbody>
                  </table>
                </div>
              </div>
            </div>

            <!-- Panel 4: dias_mora, fecha_pago, cuentas -->
            <div role="tabpanel" aria-labelledby="tab-mora" hidden="until-found">
              <div class="panel-inner">
                <div class="grid-3">
                  <div class="er-box">
                    <div class="er-title">dias_mora.csv</div>
                    <p style="font-size:0.86rem;margin:0.2rem 0;">
                      Trae <strong>32 facturas vencidas sin pagar</strong> al 14 de septiembre de 2026.
                    </p>
                    <ul style="margin:0.2rem 0;padding-left:1.1rem;font-size:0.84rem;">
                      <li><code>id_bill</code>: código de factura (ej. <code>F0007</code>).</li>
                      <li><code>due_date</code>: fecha en que venció.</li>
                      <li><code>days</code>: días de mora acumulados (hasta 453 días en H15).</li>
                    </ul>
                  </div>
                  <div class="er-box">
                    <div class="er-title">fecha_pago.csv</div>
                    <p style="font-size:0.86rem;margin:0.2rem 0;">
                      Tabla puente con <strong>324 filas</strong>. Aunque se llama "fecha_pago", <strong>no tiene fechas</strong>.
                    </p>
                    <ul style="margin:0.2rem 0;padding-left:1.1rem;font-size:0.84rem;">
                      <li><code>id_bill</code>: código de factura.</li>
                      <li><code>id_service</code>: código del hogar.</li>
                      <li>Sirve para unir <code>dias_mora.csv</code> con cada casa.</li>
                    </ul>
                  </div>
                  <div class="er-box">
                    <div class="er-title">cuentas.csv</div>
                    <p style="font-size:0.86rem;margin:0.2rem 0;">
                      Catálogo maestro de las <strong>22 cuentas</strong>.
                    </p>
                    <ul style="margin:0.2rem 0;padding-left:1.1rem;font-size:0.84rem;">
                      <li><code>id_account</code>: código de cuenta (<code>C01</code>…<code>C22</code>).</li>
                      <li><code>account_category</code>: todas son <code>Natural</code> (hogares).</li>
                      <li><code>id_service</code>: hogar asociado.</li>
                    </ul>
                  </div>
                </div>
              </div>
            </div>

            <!-- Panel 5: portafolio.csv -->
            <div role="tabpanel" aria-labelledby="tab-portafolio" hidden="until-found">
              <div class="panel-inner">
                <p style="margin:0;color:var(--muted);">
                  Estos son los <strong>6 productos oficiales de EPM</strong> que tu recomendador debe asignar según el perfil de cada hogar
                  (y además el jurado valora que propongas <em>nuevos negocios</em> propios).
                </p>
                <div class="grid-2" id="portafolioGrid"></div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- MÓDULO 3: GLOSARIO -->
      <section class="module" id="sec-glosario">
        <div class="module-head">
          <span class="eyebrow">Módulo 3 · Glosario Interactivo</span>
          <h2>Todas las palabras difíciles explicadas con analogías</h2>
          <p>
            Usa el buscador o filtra por categoría. Cada concepto tiene su explicación directa, una analogía cotidiana
            y cómo se conecta con los datos del reto.
          </p>
        </div>

        <div class="glossary-controls">
          <input type="search" id="glossarySearch" class="search-input" placeholder="Buscar término... (ej. reactiva, NILM, kWh, VPP, mora, El Niño, Ridge)" aria-label="Buscar término en el glosario" />
          <div class="filter-chips" role="group" aria-label="Filtrar glosario por categoría">
            <button type="button" class="chip" data-cat="todos" aria-pressed="true">Todos</button>
            <button type="button" class="chip" data-cat="electricidad" aria-pressed="false">Electricidad</button>
            <button type="button" class="chip" data-cat="facturacion" aria-pressed="false">Facturación CO</button>
            <button type="button" class="chip" data-cat="analitica" aria-pressed="false">Analítica / IA</button>
            <button type="button" class="chip" data-cat="negocio" aria-pressed="false">Negocio EPM</button>
          </div>
        </div>

        <div class="glossary-grid" id="glossaryGrid"></div>
      </section>

      <!-- MÓDULO 4: HALLAZGOS Y TRAMPAS -->
      <section class="module" id="sec-trampas">
        <div class="module-head">
          <span class="eyebrow">Módulo 4 · Rigor Técnico (Lo que separa un proyecto ganador)</span>
          <h2>6 hallazgos críticos y "trampas" reales en los datos</h2>
          <p>
            Estos 6 descubrimientos fueron verificados directamente sobre los CSV reales. Tenerlos en cuenta en tu código
            evita errores graves y suma muchos puntos en el criterio de <strong>Rigor Técnico</strong> del jurado.
          </p>
        </div>

        <section class="accordion" aria-label="Hallazgos críticos en los datos">
          <details open>
            <summary><span class="badge b-danger">Crítico</span> 1. La columna <code>concepts</code> en <code>facturas.csv</code> está triplicada (3x)</summary>
            <div class="details-body">
              <p>
                En las <strong>345 de 345 facturas</strong>, cada ítem dentro de <code>concepts</code> aparece repetido exactamente 3 veces.
                Si sumas <code>total</code> sin deduplicar primero, inflas por 3x el valor de la energía activa, los subsidios y las multas de energía reactiva.
              </p>
              <p>
                <strong>Cómo comprobarlo:</strong> En la factura 1 de <code>H01</code>, <code>payment_value</code> es <code>$25.018 COP</code>.
                La suma de los conceptos únicos da exactamente <code>$25.018 COP</code>; sin deduplicar da <code>$75.055 COP</code>.
              </p>
              <p>
                <strong>Qué hacer en código:</strong> Antes de expandir <code>concepts</code> en <code>src/etl.py</code> y en el notebook, deduplicar cada lista por factura (o dividir por 3 solo tras verificar exactitud).
              </p>
            </div>
          </details>

          <details>
            <summary><span class="badge b-blue">Fórmula exacta</span> 2. <code>reactive_ex</code> es exactamente <code>reactive_in_ex + reactive_cap</code></summary>
            <div class="details-body">
              <p>
                Verificado en las 249.450 filas (diferencia máxima <code>1.66 × 10⁻¹⁶</code>). En Colombia (Resolución CREG 015 de 2018),
                la reactiva <em>inductiva</em> tiene una tolerancia gratuita hasta el 50% del consumo activo (solo se cobra el exceso <code>reactive_in_ex</code>),
                pero la reactiva <em>capacitiva</em> (<code>reactive_cap</code>) se cobra desde el primer kVArh. Por eso <code>reactive_ex</code> las suma.
              </p>
              <p>
                <strong>Por qué importa:</strong> No incluyas <code>reactive_ex</code>, <code>reactive_in_ex</code> y <code>reactive_cap</code> juntas como variables independientes en un modelo lineal porque son colineales.
              </p>
            </div>
          </details>

          <details>
            <summary><span class="badge b-warn">Cuidado al comparar</span> 3. No todos los hogares arrancan en la misma fecha (12 vs 18 meses)</summary>
            <div class="details-body">
              <p>
                Aunque la completitud horaria es del <strong>100%</strong> desde que se instaló cada medidor, 15 hogares tienen ~17-18 meses de datos
                (desde abril/mayo 2025, ~12.200 a 13.014 horas), mientras que <strong>7 hogares</strong> (<code>H01, H02, H03, H04, H06, H19, H22</code>)
                arrancan en septiembre/octubre 2025 (~8.168 a 9.217 horas).
              </p>
              <p>
                <strong>Qué hacer en código:</strong> Nunca compares <em>totales acumulados</em> entre hogares. Usa siempre promedios diarios (<code>kWh/día</code>), proporciones (<code>% en hora punta</code>) o valores anualizados (<code>× 365 / dias_activos</code>).
              </p>
            </div>
          </details>

          <details>
            <summary><span class="badge b-warn">Telemetría</span> 4. Hay 3.782 lecturas con voltaje <code>va == 0</code></summary>
            <div class="details-body">
              <p>
                De esas 3.782 horas con voltaje en cero, <strong>2.475</strong> también tienen consumo 0 (posibles cortes de luz o ausencias de red),
                y <strong>1.307</strong> reportan consumo mayor a 0 con voltaje 0 (fallo temporal del sensor de voltaje del medidor).
              </p>
              <p>
                <strong>Qué hacer en código:</strong> Al calcular el promedio de voltaje o la desviación frente a 120V/220V, filtra primero <code>va &gt; 0</code> para que las horas en cero no distorsionen la media de voltaje del hogar.
              </p>
            </div>
          </details>

          <details>
            <summary><span class="badge b-green">Caso único</span> 5. Solo <code>H15</code> tiene paneles solares (y además tiene un problema grave)</summary>
            <div class="details-body">
              <p>
                <code>H15</code> es el único hogar con <code>injec &gt; 0</code> (inyecta 917.6 kWh a la red). Pero al cruzar con las demás tablas descubrimos una historia fascinante:
                es el hogar con <strong>peor exceso de energía reactiva</strong> (posible desajuste en el inversor solar) y acumula <strong>14 facturas en mora</strong> (hasta 453 días).
              </p>
              <p>
                <strong>Por qué encanta al jurado:</strong> Demuestra que cruzar telemetría AMI + facturación + mora revela casos de negocio reales (visita técnica + revisión de inversor + acuerdo de pago).
              </p>
            </div>
          </details>

          <details>
            <summary><span class="badge b-purple">Acometida</span> 6. Dos tipos de conexión eléctrica: Bifásica 120V (19 casas) vs Monofásica 220V (3 casas)</summary>
            <div class="details-body">
              <p>
                19 hogares tienen voltaje ~120V en <code>va</code> y <code>vb</code> (bifásicos), mientras que 3 hogares
                (<code>H15, H18, H20</code>) tienen ~220V en <code>va</code> y <code>0V</code> en <code>vb</code> (monofásicos a 220V).
                Ningún hogar es trifásico (<code>vc</code> e <code>ic</code> son 0 en todo el dataset).
              </p>
              <p>
                <strong>Qué hacer en código:</strong> Al calcular desviación de voltaje o comparar hogares entre sí, compara cada hogar contra su voltaje nominal (120V o 220V) y su mismo tipo de acometida.
              </p>
            </div>
          </details>
        </section>
      </section>

      <!-- MÓDULO 5: RAYOS X DE UN HOGAR -->
      <section class="module" id="sec-rayosx">
        <div class="module-head">
          <span class="eyebrow">Módulo 5 · Laboratorio Interactivo</span>
          <h2>Rayos X de un hogar real: mira cómo se cruzan los datos</h2>
          <p>
            Elige cualquiera de los 22 hogares para ver en vivo su perfil eléctrico, una lectura real de <code>consumos.csv</code>,
            su curva de consumo de 24 horas (con la hora punta 18h-21h resaltada en naranja) y el desglose limpio de su última factura.
          </p>
        </div>

        <div class="card">
          <div class="xray-bar">
            <label for="hogarSelect"><strong>Selecciona un hogar para inspeccionar:</strong></label>
            <select id="hogarSelect"></select>
            <div id="hogarBadges" style="display:flex;gap:0.4rem;flex-wrap:wrap;"></div>
          </div>

          <div id="xrayContent" style="margin-top:1.1rem;display:flex;flex-direction:column;gap:1rem;"></div>
        </div>
      </section>

      <!-- MÓDULO 6: ENTREGABLES Y RÚBRICA -->
      <section class="module" id="sec-rubrica">
        <div class="module-head">
          <span class="eyebrow">Módulo 6 · Hoja de Ruta de la Hackatón</span>
          <h2>Checklist oficial de entregables y reglas clave</h2>
          <p>
            Extraído directamente de la sesión de inicio de la Hackatón Innóvate Grupo EPM 2026. Puedes marcar tus avances aquí mismo.
          </p>
        </div>

        <div class="grid-2">
          <div class="card">
            <h3 style="margin-top:0;">Entregables obligatorios (Jueves 10:00 AM hora CO)</h3>
            <ul class="check-list">
              <li><input type="checkbox" id="chk1"><label for="chk1"><strong>Pitch de 3 minutos en YouTube (PÚBLICO):</strong> Si queda en privado o no listado se descalifica automáticamente.</label></li>
              <li><input type="checkbox" id="chk2"><label for="chk2"><strong>Repositorio en GitHub (SIN los CSV crudos):</strong> Por T&amp;C, nunca subir <code>datos/</code> ni archivos con datos crudos de EPM; sí subir código, notebook y resultados agregados.</label></li>
              <li><input type="checkbox" id="chk3"><label for="chk3"><strong>Tabla del ICE (22 hogares):</strong> Ranking, sub-índices, arquetipo, producto recomendado y aporte El Niño.</label></li>
              <li><input type="checkbox" id="chk4"><label for="chk4"><strong>Ficha individual por cliente (22 fichas):</strong> Una vista clara para cada uno de los 22 hogares.</label></li>
              <li><input type="checkbox" id="chk5"><label for="chk5"><strong>Notebook completo reproducible:</strong> ETL, ingeniería de variables, modelo, scoring y validación.</label></li>
              <li><input type="checkbox" id="chk6"><label for="chk6"><strong>Estrategia ante el Fenómeno de El Niño + Nuevos Negocios:</strong> Cuánta energía (kWh / GWh / MW punta) se ahorra para cuidar los embalses.</label></li>
              <li><input type="checkbox" id="chk7"><label for="chk7"><strong>Documentos opcionales + Declaración de uso de IA:</strong> Justificar uso de IA y cualquier fuente pública externa.</label></li>
            </ul>
          </div>

          <div class="card">
            <h3 style="margin-top:0;">¿Cómo evalúa el jurado? (Rúbrica)</h3>
            <div style="display:flex;flex-direction:column;gap:0.65rem;font-size:0.9rem;">
              <div class="callout info"><strong>1. Creatividad e innovación</strong>Proponer nuevos negocios y un enfoque memorable (no solo tablas planas).</div>
              <div class="callout"><strong>2. Impacto ante el Fenómeno de El Niño</strong>Traducir kWh de 22 casas a MW en hora punta y GWh/año escalables a EPM.</div>
              <div class="callout warn"><strong>3. Rigor técnico</strong>Limpieza real (como deduplicar <code>concepts</code> 3x), validación temporal, coherencia NILM y fórmulas defendibles.</div>
              <div class="callout info"><strong>4. Correlaciones, visualizaciones y aplicabilidad</strong>Gráficos que cuenten una historia clara tanto para el analista EPM como para el hogar.</div>
            </div>
          </div>
        </div>
      </section>
    </main>
  </div>

  <script>
    const DATA = __DATA_JSON__;

    const CONCEPT_EXPLANATIONS = {
      "Energía activa": "La electricidad real que consumió la casa en el mes. quantity = kWh y unit_value = tarifa en COP/kWh.",
      "Subsidios": "Descuento estatal para estratos 1, 2 y 3 (viene en negativo porque resta dinero a la factura).",
      "Contribución": "Sobrecargo solidario que pagan los estratos 5 y 6 (o ajustes de contribución).",
      "Alumbrado público": "Impuesto municipal para mantener las luminarias de las calles.",
      "Impuesto seguridad": "Tasa municipal de seguridad ciudadana.",
      "Intereses mora": "Recargo financiero por pagar la factura después de la fecha de vencimiento.",
      "Energía reactiva en exceso": "Multa regulatoria (CREG 015) por superar el límite de energía reactiva.",
      "Excedentes autogeneración Exc1": "Crédito a favor del hogar solar (H15) por energía vendida a EPM que compensa su propio consumo.",
      "Excedentes autogeneración Exc2": "Crédito adicional cuando la casa solar inyecta más energía de la que consumió.",
      "Comercialización excedentes autogeneración": "Cargo administrativo de EPM por gestionar la compra de excedentes solares.",
      "Saldo a favor": "Dinero a favor del cliente que se descuenta del total a pagar."
    };

    const GLOSSARY = [
      { term: "AMI (Advanced Metering Infrastructure)", cat: "electricidad", def: "Medidores inteligentes bidireccionales que envían lecturas automáticas cada hora a EPM sin necesidad de un lector físico.", analogy: "Como pasar de pesar un paquete una vez al mes a tener un reloj inteligente que mide tu ritmo cardíaco cada hora." },
      { term: "kWh vs kW (Energía vs Potencia)", cat: "electricidad", def: "kW (kilovatio) es la potencia instantánea (qué tan rápido consumes); kWh (kilovatio-hora) es la energía acumulada en el tiempo. En consumos.csv cada fila es 1 hora, así que kWh en esa hora equivale a la potencia media en kW.", analogy: "kW es la velocidad del carro (km/h); kWh es la distancia total recorrida (km)." },
      { term: "Energía Activa vs Energía Reactiva", cat: "electricidad", def: "La energía activa (kWh) produce luz, calor o movimiento útil. La reactiva (kVArh) solo crea campos magnéticos/eléctricos en motores y electrónica; ocupa espacio en los cables de EPM sin hacer trabajo útil.", analogy: "Piensa en un vaso de cerveza: el líquido es la energía activa (lo que realmente tomas) y la espuma es la energía reactiva (ocupa espacio en el vaso y si hay demasiada, te cobran multa)." },
      { term: "Reactiva Inductiva vs Capacitiva", cat: "electricidad", def: "Inductiva viene de motores y bobinas (neveras, lavadoras); tiene margen libre hasta el 50% de la activa. Capacitiva viene de electrónica, LEDs e inversores solares; en Colombia se multa desde 0.", analogy: "Dos tipos de 'espuma' en la red: una por motores grandes (inductiva) y otra por aparatos electrónicos o paneles (capacitiva)." },
      { term: "Voltaje (V) y Corriente (A)", cat: "electricidad", def: "Voltaje (va, vb) es la fuerza con que empuja la electricidad (120V o 220V). Corriente (ia, ib) es la cantidad de electricidad fluyendo por los cables.", analogy: "Voltaje es la presión del agua en la tubería; corriente es el caudal que sale al abrir la llave." },
      { term: "Monofásica 220V vs Bifásica 120V", cat: "electricidad", def: "Dos formas de conectar una casa a la red. 19 casas tienen 2 fases de ~120V (va y vb); 3 casas (H15, H18, H20) tienen 1 fase de ~220V (solo va).", analogy: "Es como tener dos mangueras medianas trabajando juntas vs una sola manguera de mayor presión." },
      { term: "Hora Punta (18h-21h) vs Hora Valle (00h-05h)", cat: "electricidad", def: "Entre 6 PM y 9 PM todo Colombia prende luces, TV y cocina al tiempo: la red se estresa y la energía es más cara y escasa. En la madrugada (valle) sobra capacidad.", analogy: "Hora punta es la hora pico del tráfico a las 6 PM; hora valle es la autopista vacía a las 3 AM." },
      { term: "Prosumidor / Autogeneración (Exc1 y Exc2)", cat: "negocio", def: "Cliente que produce y consume su propia energía (ej. paneles solares). Si le sobra, la inyecta a la red (injec) y EPM le reconoce excedentes (Exc1/Exc2) en la factura.", analogy: "Alguien con huerta en casa que come sus tomates y le vende los que sobran al supermercado del barrio." },
      { term: "NILM (Monitoreo No Intrusivo de Cargas)", cat: "analitica", def: "Técnica para adivinar qué electrodomésticos están consumiendo energía mirando solo la lectura total del medidor, sin poner sensores en cada enchufe.", analogy: "Como escuchar el sonido desde afuera de una casa y deducir cuándo prendieron la ducha, la lavadora o la nevera." },
      { term: "Carga Base (Standby / Nevera)", cat: "analitica", def: "Consumo mínimo constante que nunca baja a cero, incluso a las 3 AM cuando todos duermen. Suele ser la nevera, el módem y aparatos en espera.", analogy: "El goteo constante de una llave que nunca se cierra del todo." },
      { term: "Subsidio vs Contribución (Estratos CO)", cat: "facturacion", def: "En Colombia los estratos 1, 2 y 3 reciben un descuento (Subsidio, valor negativo) financiado por un sobrecargo (Contribución) que pagan estratos 5, 6 e industria.", analogy: "Un fondo solidario dentro de la misma factura de servicios públicos." },
      { term: "ASIC code", cat: "facturacion", def: "Código técnico del Administrador del Sistema de Intercambios Comerciales que identifica la frontera/punto de medición en el mercado eléctrico colombiano.", analogy: "El número de matrícula inmobiliaria del medidor ante el mercado nacional de energía." },
      { term: "PSE (Pagos Seguros en Línea)", cat: "facturacion", def: "Canal digital bancario en Colombia para pagar facturas por internet. Aparece en platform_payments.", analogy: "Pagar desde el celular en vez de hacer fila con efectivo en un punto físico." },
      { term: "Mora y Días de Mora", cat: "facturacion", def: "Facturas cuya fecha límite (date_expiration) ya pasó y siguen sin pagarse. En dias_mora.csv los días se cuentan hasta el 14 de septiembre de 2026.", analogy: "Los días de atraso de una cuota vencida de tarjeta de crédito." },
      { term: "Fenómeno de El Niño (Contexto EPM)", cat: "negocio", def: "En Colombia ~70% de la electricidad viene de hidroeléctricas (agua en embalses). Cuando llega El Niño llueve menos, bajan los embalses y cada kWh ahorrado en hora punta evita prender plantas térmicas caras y contaminantes.", analogy: "Si el tanque de agua del edificio se está secando, ahorrar un 10% en cada apartamento evita que el edificio se quede sin agua." },
      { term: "ICE (Índice de Comportamiento Energético)", cat: "analitica", def: "Puntaje de 0 a 100 diseñado por el equipo que resume en una sola nota qué tan eficiente, estable, limpio eléctricamente y cumplido en pagos es un hogar.", analogy: "Como un 'score crediticio' o nota de salud, pero para el uso de la electricidad en el hogar." },
      { term: "VPP (Planta Solar Virtual / Solar Comunitaria)", cat: "negocio", def: "Modelo donde cientos de hogares coordinan pequeños ahorros en hora punta o se suscriben a un parque solar compartido sin instalar paneles en su techo.", analogy: "En vez de comprar tu propia planta eléctrica, te unes a una cooperativa solar con tus vecinos." },
      { term: "K-Means (Clustering / Arquetipos)", cat: "analitica", def: "Algoritmo de aprendizaje no supervisado que agrupa hogares parecidos según su consumo, hora punta, reactiva y pagos.", analogy: "Ordenar frutas en canastas según su tamaño y color sin que nadie te haya dado etiquetas previas." },
      { term: "Ridge Regression + MAE / RMSE / MAPE", cat: "analitica", def: "Modelo predictivo que pronostica el consumo diario futuro usando días pasados (lags). MAE es el error promedio en kWh/día; MAPE es el error en porcentaje.", analogy: "Predecir cuánto vas a gastar hoy mirando lo que gastaste ayer y el mismo día de la semana pasada." },
      { term: "Propensity Scoring (Afinidad 0-100%)", cat: "analitica", def: "Puntaje que estima qué tan probable es que un hogar necesite y adopte cada producto del portafolio EPM.", analogy: "Como el porcentaje de coincidencia de Netflix, pero para recomendar paneles solares, prepago o mantenimiento." },
      { term: "Opower / Bidgely / Sense", cat: "negocio", def: "Las 3 plataformas líderes mundiales en analítica energética residencial: Opower (comparación con vecinos), Bidgely (explicador de factura y propensión) y Sense (desagregación de electrodomésticos).", analogy: "Los referentes mundiales de UX en los que se inspiran las mejores empresas de energía." }
    ];

    // 1. Hero stats
    const t = DATA.totales;
    document.getElementById("heroStats").innerHTML = [
      { v: t.n_hogares, l: "Hogares reales (H01…H22)" },
      { v: t.n_lecturas.toLocaleString("es-CO"), l: "Lecturas horarias AMI" },
      { v: t.n_facturas, l: "Facturas mensuales" },
      { v: t.n_mora, l: "Facturas en mora al corte" },
      { v: "6", l: "Productos en portafolio EPM" }
    ].map(s => `<div class="hero-stat"><strong>${s.v}</strong><span>${s.l}</span></div>`).join("");

    // 2. Conceptos tabla
    document.getElementById("conceptosBody").innerHTML = DATA.conceptos_resumen.map(c => {
      const desc = CONCEPT_EXPLANATIONS[c.concept] || "Corrección o ajuste contable de un cobro de una factura anterior.";
      return `<tr>
        <th>${c.concept}</th>
        <td data-label="Significado">${desc}</td>
        <td data-label="Apariciones">${c.veces}</td>
        <td data-label="Suma total (COP)">$${Math.round(c.suma_cop).toLocaleString("es-CO")}</td>
      </tr>`;
    }).join("");

    // 3. Portafolio cards
    document.getElementById("portafolioGrid").innerHTML = DATA.portafolio.map(p => `
      <div class="er-box">
        <div class="er-title">${p.producto} <span class="badge b-green">${p.codigo}</span></div>
        <div style="font-size:0.88rem;">${p.que_es}</div>
      </div>
    `).join("");

    // 4. Tabs accesibles con soporte beforematch (hidden="until-found")
    const tabs = [...document.querySelectorAll('[role="tab"]')];
    const panels = [...document.querySelectorAll('#fileTabPanels > [role="tabpanel"]')];

    function activateTab(idx, focusTab = false) {
      tabs.forEach((tab, i) => {
        const active = i === idx;
        tab.setAttribute("aria-selected", active ? "true" : "false");
        tab.tabIndex = active ? 0 : -1;
        if (active) {
          panels[i].hidden = false;
          panels[i].tabIndex = 0;
        } else {
          panels[i].hidden = "until-found";
          panels[i].removeAttribute("tabindex");
        }
      });
      if (focusTab) tabs[idx].focus();
      tabs[idx].scrollIntoView({ block: "nearest", inline: "nearest" });
    }

    tabs.forEach((tab, idx) => {
      tab.addEventListener("click", () => activateTab(idx));
      tab.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight") { e.preventDefault(); activateTab((idx + 1) % tabs.length, true); }
        if (e.key === "ArrowLeft") { e.preventDefault(); activateTab((idx - 1 + tabs.length) % tabs.length, true); }
        if (e.key === "Home") { e.preventDefault(); activateTab(0, true); }
        if (e.key === "End") { e.preventDefault(); activateTab(tabs.length - 1, true); }
      });
    });

    document.getElementById("fileTabPanels").addEventListener("beforematch", (e) => {
      const panel = e.target.closest('[role="tabpanel"]');
      const idx = panels.indexOf(panel);
      if (idx >= 0) activateTab(idx);
    });

    // 5. Glosario buscable
    const catLabels = {
      electricidad: ["Electricidad", "b-blue"],
      facturacion: ["Facturación CO", "b-warn"],
      analitica: ["Analítica / IA", "b-purple"],
      negocio: ["Negocio EPM", "b-green"]
    };
    const glossaryGrid = document.getElementById("glossaryGrid");
    glossaryGrid.innerHTML = GLOSSARY.map((g, i) => {
      const [lbl, cls] = catLabels[g.cat];
      return `<article class="term-card" data-cat="${g.cat}" data-text="${(g.term + " " + g.def + " " + g.analogy).toLowerCase()}">
        <div class="term-head">
          <span class="term-title">${g.term}</span>
          <span class="badge ${cls}">${lbl}</span>
        </div>
        <p style="margin:0;font-size:0.89rem;">${g.def}</p>
        <div class="term-analogy"><strong>Analogía:</strong> ${g.analogy}</div>
      </article>`;
    }).join("");

    let activeCat = "todos";
    const searchInput = document.getElementById("glossarySearch");
    const chips = [...document.querySelectorAll(".chip")];

    function filterGlossary() {
      const q = searchInput.value.trim().toLowerCase();
      document.querySelectorAll(".term-card").forEach(card => {
        const matchCat = activeCat === "todos" || card.dataset.cat === activeCat;
        const matchText = !q || card.dataset.text.includes(q);
        card.hidden = !(matchCat && matchText);
      });
    }
    searchInput.addEventListener("input", filterGlossary);
    chips.forEach(ch => ch.addEventListener("click", () => {
      activeCat = ch.dataset.cat;
      chips.forEach(c => c.setAttribute("aria-pressed", c === ch ? "true" : "false"));
      filterGlossary();
    }));

    // 6. Rayos X de un hogar
    const sel = document.getElementById("hogarSelect");
    DATA.hogares.forEach(h => {
      const opt = document.createElement("option");
      opt.value = h.id_service;
      opt.textContent = `${h.id_service} (${h.id_account}) · ${h.cons_diario_kwh} kWh/día${h.injec_total_kwh > 0 ? " · Solar" : ""}${h.mora_facturas > 0 ? ` · ${h.mora_facturas} mora` : ""}`;
      sel.appendChild(opt);
    });

    function renderXray(hid) {
      const h = DATA.hogares.find(x => x.id_service === hid) || DATA.hogares[0];
      const badges = [
        `<span class="badge b-blue">${h.conexion}</span>`,
        `<span class="badge b-green">${h.dias} días (${h.fecha_inicio} → ${h.fecha_fin})</span>`,
        h.injec_total_kwh > 0 ? `<span class="badge b-warn">Prosumidor: ${h.injec_total_kwh} kWh inyectados</span>` : "",
        h.mora_facturas > 0 ? `<span class="badge b-danger">${h.mora_facturas} fact. en mora (máx ${h.mora_max_dias}d)</span>` : `<span class="badge b-green">Sin mora al corte</span>`
      ].filter(Boolean).join("");
      document.getElementById("hogarBadges").innerHTML = badges;

      const maxH = Math.max(...h.curva_24h, 0.01);
      const bars = h.curva_24h.map((v, hr) => {
        const pct = Math.max(4, Math.round((v / maxH) * 100));
        const isPunta = hr >= 18 && hr <= 21;
        return `<div class="mini-bar ${isPunta ? "punta" : ""}" style="height:${pct}%" title="Hora ${String(hr).padStart(2,"0")}:00 → ${v} kWh promedio"></div>`;
      }).join("");

      const ex = h.ejemplo_lectura;
      const uf = h.ultima_factura;
      const conceptRows = uf.conceptos.map(c => `
        <tr>
          <th>${c.concept}</th>
          <td data-label="Cantidad">${c.quantity}</td>
          <td data-label="Valor unitario">$${Math.round(c.unit_value).toLocaleString("es-CO")}</td>
          <td data-label="Total">$${Math.round(c.total).toLocaleString("es-CO")}</td>
        </tr>
      `).join("");

      document.getElementById("xrayContent").innerHTML = `
        <div class="grid-3">
          <div class="er-box">
            <div class="er-title">Consumo Diario</div>
            <strong style="font-size:1.35rem;color:var(--epm-green);">${h.cons_diario_kwh} kWh/día</strong>
            <div class="er-meta">Carga base: ${h.carga_base_pct}% · En hora punta: ${h.pct_punta}%</div>
          </div>
          <div class="er-box">
            <div class="er-title">Factura Promedio</div>
            <strong style="font-size:1.35rem;color:var(--epm-blue);">$${Math.round(h.factura_prom_cop).toLocaleString("es-CO")} COP</strong>
            <div class="er-meta">${h.facturas_pagadas} pagadas · ${h.facturas_pendientes} pendientes · ${h.facturas_canceladas} canceladas</div>
          </div>
          <div class="er-box">
            <div class="er-title">Multas Reactiva (Limpio)</div>
            <strong style="font-size:1.35rem;color:${h.reactiva_cop_limpio > 150000 ? "var(--danger)" : "var(--text)"};">$${Math.round(h.reactiva_cop_limpio).toLocaleString("es-CO")} COP</strong>
            <div class="er-meta">Exceso acumulado: ${h.reac_ex_total} kVArh · Horas Va=0: ${h.horas_va_cero}</div>
          </div>
        </div>

        <div class="grid-2">
          <div class="er-box">
            <div class="er-title">Curva promedio 24 horas <span class="badge b-warn">Naranja = Punta 18h-21h</span></div>
            <div class="mini-bars">${bars}</div>
            <div class="mini-bar-labels"><span>00h</span><span>06h</span><span>12h</span><span>18h</span><span>23h</span></div>
            <div class="er-meta" style="margin-top:0.35rem;">Pasa el cursor sobre cada barra para ver el consumo promedio en esa hora.</div>
          </div>

          <div class="er-box">
            <div class="er-title">Fila real de pico en <code>consumos.csv</code></div>
            <div style="font-size:0.84rem;display:grid;grid-template-columns:1fr 1fr;gap:0.3rem 0.8rem;margin-top:0.3rem;">
              <div><strong>Fecha:</strong> ${ex.date}</div>
              <div><strong>cons:</strong> ${ex.cons} kWh</div>
              <div><strong>injec:</strong> ${ex.injec} kWh</div>
              <div><strong>reactive_ex:</strong> ${ex.reactive_ex} kVArh</div>
              <div><strong>Voltaje Va / Vb:</strong> ${ex.va}V / ${ex.vb}V</div>
              <div><strong>Corriente Ia / Ib:</strong> ${ex.ia}A / ${ex.ib}A</div>
            </div>
            <div class="er-meta" style="margin-top:0.4rem;">Esta única fila representa la hora de máximo consumo registrada en este hogar.</div>
          </div>
        </div>

        <div>
          <h4 style="margin:0 0 0.45rem;">Última factura registrada (${uf.date} · Estado: ${uf.state} · Total: $${Math.round(uf.payment_value).toLocaleString("es-CO")} COP)</h4>
          <p style="margin:0 0 0.6rem;font-size:0.84rem;color:var(--muted);">
            Vencimiento: <strong>${uf.date_expiration}</strong> · Fecha pago: <strong>${uf.date_payment}</strong> (conceptos ya deduplicados 1x)
          </p>
          <div tabindex="0" role="region" aria-label="Conceptos de última factura" class="table-wrapper">
            <table>
              <thead><tr><th>Concepto</th><th>Cantidad</th><th>Valor unitario</th><th>Total (COP)</th></tr></thead>
              <tbody>${conceptRows}</tbody>
            </table>
          </div>
        </div>
      `;
    }

    sel.addEventListener("change", () => renderXray(sel.value));
    renderXray("H15"); // Arranca en H15 por ser el caso más ilustrativo (prosumidor + reactiva + mora)
    sel.value = "H15";

    // 7. Toggle tema claro/oscuro siguiendo modern-web-guidance (dark-mode-toggle)
    const metaScheme = document.querySelector('meta[name="color-scheme"]');
    const themeBtn = document.getElementById("themeToggle");
    function getEffectiveScheme() {
      const stored = metaScheme.content;
      if (stored === "light" || stored === "dark") return stored;
      return matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }
    function updateThemeLabel() {
      const eff = getEffectiveScheme();
      document.getElementById("themeText").textContent = eff === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro";
    }
    themeBtn.addEventListener("click", () => {
      const sys = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
      const target = getEffectiveScheme() === "dark" ? "light" : "dark";
      if (target === sys) {
        try { localStorage.removeItem("color-scheme"); } catch (_) {}
        metaScheme.content = "light dark";
      } else {
        try { localStorage.setItem("color-scheme", target); } catch (_) {}
        metaScheme.content = target;
      }
      updateThemeLabel();
    });
    updateThemeLabel();

    // 8. Resaltar sección activa en sidebar al hacer scroll
    const tocLinks = [...document.querySelectorAll(".toc a")];
    const sections = tocLinks.map(a => document.querySelector(a.getAttribute("href")));
    const io = new IntersectionObserver(entries => {
      entries.forEach(en => {
        if (en.isIntersecting) {
          tocLinks.forEach(l => l.classList.toggle("active", l.getAttribute("href") === "#" + en.target.id));
        }
      });
    }, { rootMargin: "-20% 0px -65% 0px" });
    sections.forEach(s => s && io.observe(s));
  </script>
</body>
</html>
"""


def main():
    data = construir_datos_reales()
    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(data, ensure_ascii=False))
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Generado correctamente: {OUT_HTML.resolve()} ({OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
