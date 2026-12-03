import { useMemo, useState } from 'react';
import type {
  ForecastDetailPoint,
  ForecastSummary,
  HouseholdRecord,
  MonthlySeasonalityItem,
} from '../../types/epm';
import { PlotlyChart } from '../PlotlyChart';

interface NetworkTabProps {
  households: HouseholdRecord[];
  seasonality: MonthlySeasonalityItem[];
  correlations: Record<string, number>;
  forecastSummary: ForecastSummary;
  forecastDetails: Record<string, ForecastDetailPoint[]>;
}

const CORR_LABELS: Record<string, string> = {
  cons_diario_prom: 'Consumo diario (kWh/d)',
  carga_base_pct: '% Carga Base',
  pct_punta: '% Hora Punta',
  ratio_reactiva_cons: 'Ratio Reactiva',
  max_dias_mora: 'Máx. días mora',
  score_salud_pago: 'Score Salud Pago',
};

export function NetworkTab({
  households,
  seasonality,
  correlations,
  forecastSummary,
  forecastDetails,
}: NetworkTabProps) {
  const availableForecastIds = useMemo(
    () => Object.keys(forecastDetails).sort(),
    [forecastDetails]
  );
  const [selectedId, setSelectedId] = useState<string>(availableForecastIds[0] ?? '');

  const activeId = selectedId && forecastDetails[selectedId] ? selectedId : availableForecastIds[0] ?? '';
  const activeSeries = forecastDetails[activeId] ?? [];

  const corrItems = useMemo(
    () =>
      Object.entries(correlations)
        .filter(([k]) => k !== 'ICE')
        .sort((a, b) => a[1] - b[1]),
    [correlations]
  );

  return (
    <div>
      <div className="kpis">
        <div className="kpi">
          <div className="lbl">WAPE Global (Backtest 30d)</div>
          <div className="val">{forecastSummary.wape_global_pct}%</div>
          <div className="sub">Robusto ante caídas a cero</div>
        </div>
        <div className="kpi">
          <div className="lbl">MAE Promedio</div>
          <div className="val">{forecastSummary.mae_promedio_kwh_dia} kWh/d</div>
          <div className="sub">Error absoluto medio por hogar</div>
        </div>
        <div className="kpi">
          <div className="lbl">RMSE Promedio</div>
          <div className="val">{forecastSummary.rmse_promedio_kwh_dia} kWh/d</div>
          <div className="sub">Penalización de picos diarios</div>
        </div>
        <div className="kpi">
          <div className="lbl">Ventana de Validación</div>
          <div className="val">{forecastSummary.ventana_test_dias} días</div>
          <div className="sub">Split temporal real (Ridge)</div>
        </div>
      </div>

      <div className="grid-2-eq">
        <div className="card">
          <div className="section-eyebrow">Serie Temporal 2025–2026</div>
          <div className="card-title">Estacionalidad Mensual (kWh/día por hogar)</div>
          <PlotlyChart
            data={[
              {
                type: 'scatter',
                mode: 'lines+markers',
                x: seasonality.map((s) => s.month),
                y: seasonality.map((s) => s.cons_diario_prom_hogar),
                line: { color: '#007934', width: 2.5 },
                marker: { size: 7, color: '#00558c' },
                fill: 'tozeroy',
                fillcolor: 'rgba(0, 121, 52, 0.08)',
              },
            ]}
            layout={{
              xaxis: { title: 'Mes' },
              yaxis: { title: 'kWh/día promedio', gridcolor: '#e2e8f0' },
            }}
            height={265}
          />
        </div>

        <div className="card">
          <div className="section-eyebrow">Rigor Técnico · Pearson r</div>
          <div className="card-title">Correlación de Variables con el ICE</div>
          <PlotlyChart
            data={[
              {
                type: 'bar',
                orientation: 'h',
                y: corrItems.map(([k]) => CORR_LABELS[k] ?? k),
                x: corrItems.map(([, v]) => v),
                marker: {
                  color: corrItems.map(([, v]) => (v >= 0 ? '#007934' : '#dc2626')),
                },
              },
            ]}
            layout={{
              xaxis: { title: 'Correlación con ICE', range: [-1, 1], gridcolor: '#e2e8f0' },
              margin: { t: 16, r: 20, b: 42, l: 155 },
            }}
            height={265}
          />
        </div>
      </div>

      <div className="card">
        <div className="section-eyebrow">Validación Temporal (Split Real)</div>
        <div className="card-title">
          <span>Pronóstico Diario Real vs. Predicho (Últimos 30 días)</span>
          <select
            aria-label="Seleccionar hogar para curva de pronóstico"
            value={activeId}
            onChange={(e) => setSelectedId(e.target.value)}
          >
            {availableForecastIds.map((id) => (
              <option key={id} value={id}>
                Hogar {id}
              </option>
            ))}
          </select>
        </div>
        <PlotlyChart
          data={[
            {
              type: 'scatter',
              mode: 'lines+markers',
              name: 'Consumo Real (kWh)',
              x: activeSeries.map((p) => p.date),
              y: activeSeries.map((p) => p.real_kwh),
              line: { color: '#00558c', width: 2.2 },
            },
            {
              type: 'scatter',
              mode: 'lines',
              name: 'Predicho Ridge (kWh)',
              x: activeSeries.map((p) => p.date),
              y: activeSeries.map((p) => p.pred_kwh),
              line: { color: '#007934', width: 2.2, dash: 'dash' },
            },
          ]}
          layout={{
            xaxis: { title: 'Fecha' },
            yaxis: { title: 'kWh/día', gridcolor: '#e2e8f0' },
            legend: { orientation: 'h', y: 1.15 },
          }}
          height={275}
        />
      </div>

      <div className="card">
        <div className="card-title">Validación Predictiva por Hogar (Backtest 30 días)</div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Hogar</th>
                <th>Real 30d (kWh/d)</th>
                <th>Predicho 30d</th>
                <th>MAE</th>
                <th>RMSE</th>
                <th>WAPE %</th>
              </tr>
            </thead>
            <tbody>
              {households.map((h) => (
                <tr key={h.id_service}>
                  <td>
                    <strong>{h.id_service}</strong>
                  </td>
                  <td>{h.real_30d_prom_kwh?.toFixed(2) ?? '—'}</td>
                  <td>{h.pred_30d_prom_kwh?.toFixed(2) ?? '—'}</td>
                  <td>{h.mae_kwh_dia?.toFixed(3) ?? '—'}</td>
                  <td>{h.rmse_kwh_dia?.toFixed(3) ?? '—'}</td>
                  <td>{h.wape_pct != null ? `${h.wape_pct.toFixed(1)}%` : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
