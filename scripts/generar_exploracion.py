"""
Genera un visualizador HTML interactivo (exploracion_datos.html) a partir de los CSV
en datos/ para entender cada variable, hogar y patrón de consumo/facturación.
"""
import ast
import json
from pathlib import Path
import pandas as pd

DATA_DIR = Path("datos")
OUT_FILE = Path("exploracion_datos.html")


def cargar_datos():
    consumos = pd.read_csv(DATA_DIR / "consumos.csv")
    facturas = pd.read_csv(DATA_DIR / "facturas.csv")
    dias_mora = pd.read_csv(DATA_DIR / "dias_mora.csv")
    fecha_pago = pd.read_csv(DATA_DIR / "fecha_pago.csv")
    cuentas = pd.read_csv(DATA_DIR / "cuentas.csv")
    return consumos, facturas, dias_mora, fecha_pago, cuentas


def construir_resumen_hogares(consumos, facturas, dias_mora, fecha_pago, cuentas):
    consumos["dt"] = pd.to_datetime(consumos["date"])
    consumos["hour"] = consumos["dt"].dt.hour
    consumos["date_only"] = consumos["dt"].dt.date

    # Parseo de conceptos de facturas
    concept_rows = []
    for _, r in facturas.iterrows():
        for c in ast.literal_eval(r["concepts"]):
            concept_rows.append({
                "id_service": r["id_service"],
                "concept": c.get("concept"),
                "qty": c.get("quantity", 0),
                "unit": c.get("unit_value", 0),
                "total": c.get("total", 0),
            })
    cdf = pd.DataFrame(concept_rows)

    mora_full = dias_mora.merge(fecha_pago, on="id_bill", how="left")

    hogares = []
    for h in sorted(cuentas["id_service"].unique()):
        ch = consumos[consumos["id_service"] == h]
        fh = facturas[facturas["id_service"] == h]
        cdh = cdf[cdf["id_service"] == h]
        mh = mora_full[mora_full["id_service"] == h]
        cta = cuentas[cuentas["id_service"] == h].iloc[0]

        n_days = max(ch["date_only"].nunique(), 1)
        hourly_curve = ch.groupby("hour")["cons"].mean().reindex(range(24), fill_value=0).round(4).tolist()
        peak_hour = int(pd.Series(hourly_curve).idxmax())

        punta_mean = float(ch[ch["hour"].isin([18, 19, 20, 21])]["cons"].mean())
        valle_mean = float(ch[ch["hour"].isin([0, 1, 2, 3, 4, 5])]["cons"].mean())

        vb_mean = float(ch["vb"].mean())
        va_mean = float(ch["va"].mean())
        conexion = "Monofásica ~220V (solo Va)" if vb_mean < 10 else "Bifásica ~120V (Va + Vb)"

        ea = cdh[cdh["concept"] == "Energía activa"]
        tarifa_prom = float(ea["unit"].mean()) if len(ea) else 0.0
        subsidio_tot = float(cdh[cdh["concept"] == "Subsidios"]["total"].sum())
        reac_cobro = float(cdh[cdh["concept"] == "Energía reactiva en exceso"]["total"].sum())
        mora_int = float(cdh[cdh["concept"] == "Intereses mora"]["total"].sum())

        hogares.append({
            "id_service": h,
            "id_account": cta["id_account"],
            "horas": int(len(ch)),
            "dias": int(n_days),
            "fecha_min": str(ch["dt"].min())[:10],
            "fecha_max": str(ch["dt"].max())[:10],
            "cons_total_kwh": round(float(ch["cons"].sum()), 1),
            "cons_diario_kwh": round(float(ch["cons"].sum() / n_days), 2),
            "injec_total_kwh": round(float(ch["injec"].sum()), 1),
            "reac_ex_total": round(float(ch["reactive_ex"].sum()), 1),
            "va_mean": round(va_mean, 1),
            "vb_mean": round(vb_mean, 1),
            "conexion": conexion,
            "hora_pico": peak_hour,
            "punta_kwh_h": round(punta_mean, 3),
            "valle_kwh_h": round(valle_mean, 3),
            "curva_24h": hourly_curve,
            "facturas_tot": int(len(fh)),
            "facturas_pagadas": int((fh["state"] == "Pagada").sum()),
            "facturas_pend": int((fh["state"] == "Pendiente").sum()),
            "facturas_canc": int((fh["state"] == "Cancelada").sum()),
            "factura_prom_cop": round(float(fh["payment_value"].mean()), 0) if len(fh) else 0,
            "tarifa_prom_cop": round(tarifa_prom, 1),
            "subsidio_tot_cop": round(subsidio_tot, 0),
            "reactiva_cobro_cop": round(reac_cobro, 0),
            "intereses_mora_cop": round(mora_int, 0),
            "mora_facturas": int(len(mh)),
            "mora_max_dias": int(mh["days"].max()) if len(mh) else 0,
        })

    return hogares


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Exploración de Datos · Hackatón Innóvate EPM 2026</title>
  <style>
    :root {
      --bg: #0f172a;
      --surface: #1e293b;
      --surface-2: #273549;
      --border: #334155;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --accent: #22c55e;
      --accent-2: #38bdf8;
      --warn: #f59e0b;
      --danger: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    header {
      padding: 1.5rem 2rem;
      background: linear-gradient(135deg, #064e3b, #0f172a 70%);
      border-bottom: 1px solid var(--border);
    }
    header h1 { margin: 0 0 0.25rem; font-size: 1.5rem; }
    header p { margin: 0; color: var(--muted); font-size: 0.95rem; }
    main { max-width: 1380px; margin: 0 auto; padding: 1.5rem; display: grid; gap: 1.5rem; }
    .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 1rem; }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1rem 1.25rem;
    }
    .kpi-label { font-size: 0.8rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
    .kpi-val { font-size: 1.6rem; font-weight: 700; margin-top: 0.25rem; color: var(--accent); }
    .kpi-sub { font-size: 0.8rem; color: var(--muted); }
    .grid-2 { display: grid; grid-template-columns: 1.25fr 1fr; gap: 1.5rem; align-items: start; }
    @media (max-width: 980px) { .grid-2 { grid-template-columns: 1fr; } }
    h2 { margin: 0 0 0.75rem; font-size: 1.15rem; color: var(--accent-2); }
    .table-wrap { overflow: auto; max-block-size: 540px; border-radius: 8px; border: 1px solid var(--border); container-type: inline-size; }
    table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.85rem; }
    th, td { padding: 0.55rem 0.7rem; text-align: right; border-bottom: 1px solid var(--border); white-space: nowrap; }
    th:first-child, td:first-child, th:nth-child(2), td:nth-child(2) { text-align: left; }
    thead th { position: sticky; inset-block-start: 0; z-index: 1; background: var(--surface-2); color: var(--muted); font-weight: 600; }
    tbody tr { cursor: pointer; transition: background 0.15s; }
    tbody tr:hover { background: rgba(56, 189, 248, 0.1); }
    tbody tr.active { background: rgba(34, 197, 94, 0.16); outline: 1px solid var(--accent); }
    .badge { display: inline-block; padding: 0.15rem 0.5rem; border-radius: 999px; font-size: 0.75rem; font-weight: 600; }
    .b-ok { background: rgba(34, 197, 94, 0.18); color: #4ade80; }
    .b-warn { background: rgba(245, 158, 11, 0.2); color: #fbbf24; }
    .b-bad { background: rgba(239, 68, 68, 0.2); color: #f87171; }
    .b-solar { background: rgba(56, 189, 248, 0.2); color: #38bdf8; }
    .detail-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.75rem; margin-bottom: 1rem; }
    .stat { background: var(--surface-2); padding: 0.65rem 0.85rem; border-radius: 8px; }
    .stat span { display: block; font-size: 0.75rem; color: var(--muted); }
    .stat strong { font-size: 1.05rem; }
    canvas { width: 100%; height: 220px; background: #0b1220; border-radius: 8px; border: 1px solid var(--border); }
    .glossary { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 1rem; }
    .g-item { background: var(--surface-2); border-radius: 8px; padding: 0.85rem 1rem; border-left: 3px solid var(--accent-2); }
    .g-item h3 { margin: 0 0 0.3rem; font-size: 0.95rem; color: #fff; }
    .g-item p { margin: 0; font-size: 0.84rem; color: var(--muted); }
  </style>
</head>
<body>
  <header>
    <h1>Exploración Interactiva · Hackatón Innóvate Grupo EPM 2026</h1>
    <p>Vista rápida de los 22 hogares (datos reales AMI anonimizados). Haz clic en cualquier hogar de la tabla para ver su curva horaria y detalle.</p>
  </header>
  <main>
    <section class="kpis" id="kpis"></section>

    <section class="grid-2">
      <div class="card">
        <h2 id="homes-table-title">1. Comparativa de los 22 hogares (clic para inspeccionar)</h2>
        <div class="table-wrap" tabindex="0" role="region" aria-labelledby="homes-table-title">
          <table id="homesTable">
            <thead>
              <tr>
                <th scope="col">Hogar</th>
                <th scope="col">Conexión</th>
                <th scope="col">kWh/día</th>
                <th scope="col">Pico (h)</th>
                <th scope="col">Reactiva ex. (kVArh)</th>
                <th scope="col">Cobro Reactiva</th>
                <th scope="col">Mora (días)</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h2 id="detailTitle">2. Detalle del hogar</h2>
        <div class="detail-grid" id="detailStats"></div>
        <div style="font-size:0.82rem; color:var(--muted); margin-bottom:0.4rem;">
          Perfil promedio por hora del día (0h – 23h) en kWh
        </div>
        <canvas id="curveCanvas" width="520" height="220"></canvas>
      </div>
    </section>

    <section class="card">
      <h2>3. Guía rápida: ¿Qué significa cada dato?</h2>
      <div class="glossary">
        <div class="g-item">
          <h3>cons (kWh) &amp; Hora pico</h3>
          <p>Energía activa consumida cada hora. Permite ver la rutina del hogar: madrugada (carga base como nevera/standby) vs noche (18h–21h, hora punta de Colombia).</p>
        </div>
        <div class="g-item">
          <h3>injec (kWh) · Autogeneración</h3>
          <p>Energía que el hogar con paneles solares devuelve a la red. En este dataset, <strong>solo H15</strong> tiene paneles solares (917.6 kWh inyectados).</p>
        </div>
        <div class="g-item">
          <h3>reactive_ex (kVArh) · Energía reactiva</h3>
          <p>Energía "desperdiciada" o no útil que circula por motores/inversores. Cuando supera el límite permitido, EPM la cobra en la factura (¡hay hogares pagando más de \$1M–\$2.3M COP por esto!).</p>
        </div>
        <div class="g-item">
          <h3>va, vb, vc &amp; ia, ib, ic</h3>
          <p>Voltaje (V) y corriente (A) por fase. 19 hogares son bifásicos (~120V en Va y Vb) y 3 hogares (H15, H18, H20) son monofásicos a ~220V (solo Va).</p>
        </div>
        <div class="g-item">
          <h3>Subsidios vs Contribución</h3>
          <p>En Colombia, estratos 1–3 reciben subsidio (valor negativo = descuento). Estratos 5–6 pagan contribución. <strong>Los 22 hogares tienen subsidios</strong> (estratos 1–3).</p>
        </div>
        <div class="g-item">
          <h3>dias_mora.csv &amp; fecha_pago.csv</h3>
          <p><code>dias_mora</code> muestra 32 facturas vencidas sin pagar al corte (14 sep 2026). <code>fecha_pago.csv</code> es solo la tabla puente factura→hogar; la fecha real de pago está en <code>facturas.csv</code>.</p>
        </div>
      </div>
    </section>
  </main>

  <script>
    const HOGARES = __HOGARES_JSON__;
    const fmtCOP = n => '$' + Math.round(n).toLocaleString('es-CO');

    const totalKwh = HOGARES.reduce((a, b) => a + b.cons_total_kwh, 0);
    const totalReacCop = HOGARES.reduce((a, b) => a + b.reactiva_cobro_cop, 0);
    const conMora = HOGARES.filter(h => h.mora_facturas > 0).length;

    document.getElementById('kpis').innerHTML = `
      <div class="card"><div class="kpi-label">Hogares</div><div class="kpi-val">${HOGARES.length}</div><div class="kpi-sub">Todos estrato 1–3 (con subsidio)</div></div>
      <div class="card"><div class="kpi-label">Consumo Total</div><div class="kpi-val">${Math.round(totalKwh).toLocaleString('es-CO')} kWh</div><div class="kpi-sub">En ~12 a 18 meses</div></div>
      <div class="card"><div class="kpi-label">Cobros Reactiva Exceso</div><div class="kpi-val" style="color:var(--warn)">${fmtCOP(totalReacCop)}</div><div class="kpi-sub">Oportunidad directa de ahorro</div></div>
      <div class="card"><div class="kpi-label">Hogares con Mora</div><div class="kpi-val" style="color:var(--danger)">${conMora} / 22</div><div class="kpi-sub">H15 concentra 14 facturas</div></div>
    `;

    const tbody = document.querySelector('#homesTable tbody');
    function renderTable(selectedId) {
      tbody.innerHTML = HOGARES.map(h => {
        const solarBadge = h.injec_total_kwh > 0 ? ' <span class="badge b-solar">Solar</span>' : '';
        const moraBadge = h.mora_max_dias > 0
          ? `<span class="badge b-bad">${h.mora_max_dias} d</span>`
          : `<span class="badge b-ok">Al día</span>`;
        return `<tr data-id="${h.id_service}" class="${h.id_service === selectedId ? 'active' : ''}">
          <td><strong>${h.id_service}</strong>${solarBadge}</td>
          <td>${h.conexion.includes('220V') ? '220V (1F)' : '120V (2F)'}</td>
          <td>${h.cons_diario_kwh.toFixed(2)}</td>
          <td>${String(h.hora_pico).padStart(2,'0')}:00</td>
          <td>${h.reac_ex_total.toLocaleString('es-CO')}</td>
          <td>${fmtCOP(h.reactiva_cobro_cop)}</td>
          <td>${moraBadge}</td>
        </tr>`;
      }).join('');
    }

    function drawCurve(curve, peakHour) {
      const canvas = document.getElementById('curveCanvas');
      const ctx = canvas.getContext('2d');
      const w = canvas.width, h = canvas.height;
      ctx.clearRect(0, 0, w, h);

      const padL = 42, padR = 16, padT = 18, padB = 28;
      const plotW = w - padL - padR, plotH = h - padT - padB;
      const maxV = Math.max(...curve, 0.05) * 1.15;

      // Grid lines
      ctx.strokeStyle = '#1e293b';
      ctx.fillStyle = '#94a3b8';
      ctx.font = '11px system-ui';
      for (let i = 0; i <= 4; i++) {
        const y = padT + (plotH * i) / 4;
        ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(w - padR, y); ctx.stroke();
        const val = (maxV * (1 - i / 4)).toFixed(2);
        ctx.fillText(val, 4, y + 4);
      }

      // Peak window highlight (18h - 21h)
      const x18 = padL + (18 / 23) * plotW;
      const x21 = padL + (21 / 23) * plotW;
      ctx.fillStyle = 'rgba(245, 158, 11, 0.12)';
      ctx.fillRect(x18, padT, x21 - x18, plotH);

      // Line
      ctx.strokeStyle = '#22c55e';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      curve.forEach((v, hr) => {
        const x = padL + (hr / 23) * plotW;
        const y = padT + plotH - (v / maxV) * plotH;
        if (hr === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.stroke();

      // Points & X labels
      curve.forEach((v, hr) => {
        const x = padL + (hr / 23) * plotW;
        const y = padT + plotH - (v / maxV) * plotH;
        ctx.fillStyle = hr === peakHour ? '#f59e0b' : '#38bdf8';
        ctx.beginPath(); ctx.arc(x, y, hr === peakHour ? 4.5 : 2.5, 0, Math.PI * 2); ctx.fill();
        if (hr % 3 === 0) {
          ctx.fillStyle = '#94a3b8';
          ctx.fillText(hr + 'h', x - 8, h - 8);
        }
      });
    }

    function selectHome(id) {
      const h = HOGARES.find(x => x.id_service === id) || HOGARES[0];
      renderTable(h.id_service);
      document.getElementById('detailTitle').textContent = `2. Detalle de ${h.id_service} (Cuenta ${h.id_account})`;
      document.getElementById('detailStats').innerHTML = `
        <div class="stat"><span>Historial</span><strong>${h.fecha_min} → ${h.fecha_max} (${h.dias} días)</strong></div>
        <div class="stat"><span>Consumo diario / total</span><strong>${h.cons_diario_kwh} kWh/día (${h.cons_total_kwh} kWh)</strong></div>
        <div class="stat"><span>Punta (18–21h) vs Valle (0–5h)</span><strong>${h.punta_kwh_h} vs ${h.valle_kwh_h} kWh/h</strong></div>
        <div class="stat"><span>Facturas (Pag / Pend / Canc)</span><strong>${h.facturas_tot} (${h.facturas_pagadas} / ${h.facturas_pend} / ${h.facturas_canc})</strong></div>
        <div class="stat"><span>Factura promedio / Tarifa</span><strong>${fmtCOP(h.factura_prom_cop)} (${fmtCOP(h.tarifa_prom_cop)}/kWh)</strong></div>
        <div class="stat"><span>Subsidios / Intereses mora</span><strong>${fmtCOP(h.subsidio_tot_cop)} / ${fmtCOP(h.intereses_mora_cop)}</strong></div>
      `;
      drawCurve(h.curva_24h, h.hora_pico);
    }

    tbody.addEventListener('click', e => {
      const tr = e.target.closest('tr');
      if (tr) selectHome(tr.dataset.id);
    });

    selectHome(HOGARES[0].id_service);
  </script>
</body>
</html>
"""


def main():
    consumos, facturas, dias_mora, fecha_pago, cuentas = cargar_datos()
    hogares = construir_resumen_hogares(consumos, facturas, dias_mora, fecha_pago, cuentas)
    html = HTML_TEMPLATE.replace("__HOGARES_JSON__", json.dumps(hogares, ensure_ascii=False))
    OUT_FILE.write_text(html, encoding="utf-8")
    print(f"Generado {OUT_FILE} con {len(hogares)} hogares.")


if __name__ == "__main__":
    main()
