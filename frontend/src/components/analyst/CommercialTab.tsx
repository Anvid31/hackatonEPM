import { useEffect, useMemo, useState } from 'react';
import { simulateElNino } from '../../api/client';
import type {
  ElNinoSimulationResponse,
  HouseholdRecord,
  NewBusinessProposal,
  PortfolioProduct,
} from '../../types/epm';
import { PlotlyChart } from '../PlotlyChart';

interface CommercialTabProps {
  households: HouseholdRecord[];
  initialElNino: ElNinoSimulationResponse;
  portfolio: PortfolioProduct[];
  newBusinesses: NewBusinessProposal[];
}

export function CommercialTab({
  households,
  initialElNino,
  portfolio,
  newBusinesses,
}: CommercialTabProps) {
  const [redBase, setRedBase] = useState(15);
  const [redPunta, setRedPunta] = useState(20);
  const [escala, setEscala] = useState(100_000);
  const [simResult, setSimResult] = useState<ElNinoSimulationResponse>(initialElNino);

  useEffect(() => {
    let cancelled = false;
    const timer = setTimeout(() => {
      simulateElNino({
        red_base_pct: redBase,
        red_punta_pct: redPunta,
        hogares_escala_epm: escala,
      })
        .then((res) => {
          if (!cancelled) setSimResult(res);
        })
        .catch(() => {
          // Mantener último resultado válido si hay fallo transitorio
        });
    }, 120);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [redBase, redPunta, escala]);

  const portfolioCounts = useMemo(() => {
    const counts = new Map<string, number>();
    households.forEach((h) => {
      counts.set(h.producto_principal, (counts.get(h.producto_principal) ?? 0) + 1);
    });
    return Array.from(counts.entries()).sort((a, b) => b[1] - a[1]);
  }, [households]);

  const heatmap = useMemo(() => {
    const codes = portfolio.length
      ? portfolio.map((p) => p.codigo)
      : ['EFICIENCIA', 'SOLAR', 'SOLAR_COMUNITARIA', 'SOLAR_BATERIAS', 'EPM_A_TU_PUERTA', 'PREPAGO'];
    const shortNames: Record<string, string> = {
      EFICIENCIA: 'Eficiencia energética<br>(diagnóstico profundo)',
      SOLAR: 'Energía Solar',
      SOLAR_COMUNITARIA: 'Solar Comunitaria',
      SOLAR_BATERIAS: 'Solar + Baterías',
      EPM_A_TU_PUERTA: 'EPM a tu Puerta',
      PREPAGO: 'Energía Prepago',
    };
    const labels = codes.map((c) => {
      if (shortNames[c]) return shortNames[c];
      const found = portfolio.find((p) => p.codigo === c)?.producto ?? c;
      return found.length > 26 ? found.replace(/\s*\(/, '<br>(') : found;
    });
    const fullLabels = codes.map(
      (c) => portfolio.find((p) => p.codigo === c)?.producto ?? c
    );
    const xIds = households.map((h) => h.id_service);
    const z = codes.map((code) => households.map((h) => h.propensiones[code] ?? 0));
    const customdata = codes.map((_, idx) => households.map(() => fullLabels[idx]));
    return { xIds, labels, z, customdata };
  }, [households, portfolio]);

  return (
    <div>
      <div className="grid-2">
        <div className="card">
          <div className="section-eyebrow">Escalamiento Regional · Simulador vía API + DB</div>
          <div className="card-title">Simulador de Impacto ante el Fenómeno de El Niño</div>
          <div style={{ display: 'grid', gap: '0.9rem', marginBottom: '1.1rem' }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
                <span>Reducción Carga Base (nevera/standby)</span>
                <strong>{redBase}%</strong>
              </div>
              <input
                type="range"
                min={5}
                max={35}
                value={redBase}
                onChange={(e) => setRedBase(Number(e.target.value))}
              />
            </div>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
                <span>Desplazamiento Hora Punta (18h–21h)</span>
                <strong>{redPunta}%</strong>
              </div>
              <input
                type="range"
                min={5}
                max={40}
                value={redPunta}
                onChange={(e) => setRedPunta(Number(e.target.value))}
              />
            </div>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
                <span>Hogares EPM estrato 1–3 escalados</span>
                <strong>{escala.toLocaleString('es-CO')}</strong>
              </div>
              <input
                type="range"
                min={10000}
                max={500000}
                step={10000}
                value={escala}
                onChange={(e) => setEscala(Number(e.target.value))}
              />
            </div>
          </div>

          <div className="kpis" style={{ marginBottom: 0 }}>
            <div className="kpi">
              <div className="lbl">Ahorro Piloto ({simResult.hogares_piloto} hogares)</div>
              <div className="val">{simResult.ahorro_piloto_kwh_anio.toLocaleString('es-CO')} kWh/año</div>
              <div className="sub">~{simResult.ahorro_promedio_pct}% promedio/hogar</div>
            </div>
            <div className="kpi">
              <div className="lbl">Energía Preservada Escala</div>
              <div className="val">{simResult.gwh_anio_escala} GWh/año</div>
              <div className="sub">Protección de embalses</div>
            </div>
            <div className="kpi">
              <div className="lbl">Potencia Evitada en Punta</div>
              <div className="val">{simResult.mw_punta_escala} MW</div>
              <div className="sub">Franja crítica 18h–21h</div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="section-eyebrow">Innovación Comercial</div>
          <div className="card-title">Propuestas de Nuevos Negocios EPM</div>
          {newBusinesses.map((biz) => (
            <div key={biz.codigo} className="biz-card">
              <div style={{ fontWeight: 700, color: '#007934', marginBottom: 4 }}>{biz.nombre}</div>
              <div style={{ fontSize: '0.8rem', color: '#475569', marginBottom: 4 }}>
                <strong>Segmento:</strong> {biz.dirigido_a}
              </div>
              <div style={{ fontSize: '0.82rem' }}>{biz.propuesta_valor}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <div className="card-title">Adopción Recomendada del Portafolio EPM ({households.length} Hogares)</div>
        <div className="kpis" style={{ marginBottom: 0 }}>
          {portfolioCounts.map(([prod, count]) => (
            <div key={prod} className="kpi">
              <div className="lbl">{prod}</div>
              <div className="val">{count} hogares</div>
              <div className="sub">{((count / Math.max(households.length, 1)) * 100).toFixed(0)}% del piloto</div>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <div className="card-title">
          <div>
            <span>Matriz de Afinidad Comercial ({households.length} Hogares × 6 Productos EPM)</span>
            <div className="card-subtitle">Propensity Scoring · Next Best Action (0–100%)</div>
          </div>
        </div>
        <PlotlyChart
          data={[
            {
              type: 'heatmap',
              x: heatmap.xIds,
              y: heatmap.labels,
              z: heatmap.z,
              customdata: heatmap.customdata,
              colorscale: [
                [0, '#f8fafc'],
                [0.5, '#6cc24a'],
                [1, '#00558c'],
              ],
              hovertemplate: 'Hogar %{x}<br>%{customdata}<br>Afinidad: %{z}%<extra></extra>',
            },
          ]}
          layout={{
            yaxis: { automargin: true, tickfont: { size: 12 } },
            xaxis: { automargin: true },
            margin: { t: 12, r: 20, b: 44, l: 175 },
          }}
          height={400}
        />
      </div>
    </div>
  );
}
