import { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  ArrowLeft,
  ArrowUpRight,
  Briefcase,
  LayoutDashboard,
  Printer,
  Users,
} from 'lucide-react';
import { fetchAnalyticsOverview } from '../../api/client';
import type {
  AnalyticsOverviewResponse,
  AuthenticatedUser,
  HouseholdRecord,
} from '../../types/epm';
import { AppShell, type NavItemConfig } from '../AppShell';
import { IceGauge } from '../IceGauge';
import { PlotlyChart } from '../PlotlyChart';
import { CommercialTab } from './CommercialTab';
import { NetworkTab } from './NetworkTab';

type AnalystSection = 'comando' | 'hogares' | 'red' | 'comercial';

interface AnalystWorkspaceProps {
  user: AuthenticatedUser;
  onLogout: () => void;
}

const ANALYST_NAV: NavItemConfig[] = [
  { id: 'comando', label: 'Centro de Mando', icon: <LayoutDashboard size={17} /> },
  { id: 'hogares', label: 'Directorio de Hogares', icon: <Users size={17} /> },
  { id: 'red', label: 'Red y Pronóstico', icon: <Activity size={17} /> },
  { id: 'comercial', label: 'El Niño y Portafolio', icon: <Briefcase size={17} /> },
];

function getIceBadgeClass(cat: string): string {
  if (cat === 'Eficiente') return 'b-ok';
  if (cat === 'Moderado') return 'b-info';
  if (cat === 'Por mejorar') return 'b-warn';
  return 'b-bad';
}

export function AnalystWorkspace({ user, onLogout }: AnalystWorkspaceProps) {
  const [section, setSection] = useState<AnalystSection>('comando');
  const [data, setData] = useState<AnalyticsOverviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [filterArq, setFilterArq] = useState('ALL');
  const [filterCat, setFilterCat] = useState('ALL');
  const [inspectId, setInspectId] = useState<string | null>(null);

  useEffect(() => {
    fetchAnalyticsOverview()
      .then(setData)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : 'Error cargando analítica EPM');
      });
  }, []);

  const households = data?.households ?? [];

  const archetypes = useMemo(
    () => Array.from(new Set(households.map((h) => h.arquetipo))).sort(),
    [households]
  );

  const avgIce = useMemo(
    () => (households.length ? households.reduce((acc, h) => acc + h.ICE, 0) / households.length : 0),
    [households]
  );

  const triageList = useMemo(
    () =>
      households
        .filter((h) => h.alerta_proactiva !== 'Sin anomalías críticas recientes' || h.ICE < 60)
        .sort((a, b) => a.ICE - b.ICE),
    [households]
  );

  const filteredHouseholds = useMemo(() => {
    const q = search.trim().toLowerCase();
    return households.filter(
      (h) =>
        (filterArq === 'ALL' || h.arquetipo === filterArq) &&
        (filterCat === 'ALL' || h.categoria_ice === filterCat) &&
        (!q ||
          h.id_service.toLowerCase().includes(q) ||
          h.arquetipo.toLowerCase().includes(q) ||
          h.producto_principal.toLowerCase().includes(q))
    );
  }, [households, filterArq, filterCat, search]);

  const scatterData = useMemo(() => {
    const groups = new Map<string, HouseholdRecord[]>();
    households.forEach((h) => {
      const list = groups.get(h.arquetipo) ?? [];
      list.push(h);
      groups.set(h.arquetipo, list);
    });
    const palette = ['#007934', '#00558c', '#d97706', '#dc2626', '#7c3aed'];
    return Array.from(groups.entries()).map(([arq, list], idx) => ({
      type: 'scatter',
      mode: 'markers+text',
      name: arq,
      x: list.map((h) => h.cons_diario_prom),
      y: list.map((h) => h.ICE),
      text: list.map((h) => h.id_service),
      customdata: list.map((h) => h.id_service),
      textposition: 'top center',
      marker: {
        size: list.map((h) => Math.max(10, Math.min(22, h.pct_punta * 0.65))),
        color: palette[idx % palette.length],
        opacity: 0.88,
        line: { width: 1.5, color: '#ffffff' },
      },
      hovertemplate:
        '<b>%{text}</b><br>ICE: %{y:.1f}<br>Consumo: %{x:.2f} kWh/día<extra>' + arq + '</extra>',
    }));
  }, [households]);

  const inspectedHousehold = useMemo(
    () => (inspectId ? households.find((h) => h.id_service === inspectId) ?? null : null),
    [households, inspectId]
  );

  const openHouseholdDetail = (idService: string) => {
    setInspectId(idService);
    setSection('hogares');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  if (error) {
    return (
      <div className="status-box">
        <h2 style={{ color: '#dc2626', marginTop: 0 }}>Error en Centro Analítico</h2>
        <p style={{ color: '#475569' }}>{error}</p>
        <button type="button" className="btn-secondary" onClick={onLogout}>
          Volver al login
        </button>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="status-box">
        <h2 style={{ color: '#007934', marginTop: 0 }}>Cargando Centro de Operaciones EPM...</h2>
        <p style={{ color: '#64748b' }}>Consultando base de datos vía FastAPI</p>
      </div>
    );
  }

  return (
    <AppShell
      user={user}
      sectionLabel="Analítica Corporativa"
      navItems={ANALYST_NAV}
      activeNav={section}
      onSelectNav={(id) => {
        setSection(id as AnalystSection);
        if (id !== 'hogares') setInspectId(null);
      }}
      onLogout={onLogout}
    >
      {/* ==================== 1. CENTRO DE MANDO ==================== */}
      {section === 'comando' && (
        <div>
          <div className="page-header">
            <div>
              <h2>Centro de Mando ICE</h2>
              <p>
                Priorización ejecutiva del piloto AMI ({households.length} hogares) ante el Fenómeno
                de El Niño.
              </p>
            </div>
          </div>

          <div className="kpis">
            <div className="kpi">
              <div className="lbl">ICE Promedio Piloto</div>
              <div className="val">{avgIce.toFixed(1)} / 100</div>
              <div className="sub">Escala normativa UPME / CREG 015</div>
            </div>
            <div className="kpi">
              <div className="lbl">Ahorro Escala (100k hogares)</div>
              <div className="val">{data.el_nino_summary.gwh_anio_escala} GWh/año</div>
              <div className="sub">Protección de embalses</div>
            </div>
            <div className="kpi">
              <div className="lbl">Potencia Evitada en Punta</div>
              <div className="val">{data.el_nino_summary.mw_punta_escala} MW</div>
              <div className="sub">Franja crítica 18h–21h</div>
            </div>
            <div className="kpi">
              <div className="lbl">Hogares en Triaje Prioritario</div>
              <div className="val">
                {triageList.length} / {households.length}
              </div>
              <div className="sub">Requieren intervención o seguimiento</div>
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <div className="section-eyebrow">Segmentación Operativa</div>
              <div className="card-title">
                <span>Mapa de Priorización: ICE vs. Consumo Diario</span>
              </div>
              <PlotlyChart
                data={scatterData}
                layout={{
                  xaxis: { title: 'Consumo diario promedio (kWh/día)', gridcolor: '#e2e8f0' },
                  yaxis: { title: 'ICE (0–100)', range: [25, 102], gridcolor: '#e2e8f0' },
                  legend: { orientation: 'h', y: -0.24 },
                  margin: { t: 12, r: 18, b: 70, l: 50 },
                }}
                height={365}
                onPointClick={(pt) => {
                  if (typeof pt.customdata === 'string') openHouseholdDetail(pt.customdata);
                }}
              />
            </div>

            <div className="card">
              <div className="section-eyebrow">Triaje por Excepción</div>
              <div className="card-title">
                <span>Alertas Prioritarias</span>
                <span className="badge b-bad">{triageList.length} activas</span>
              </div>
              <div className="triage-list">
                {triageList.map((h) => (
                  <button
                    key={h.id_service}
                    type="button"
                    className="triage-item"
                    onClick={() => openHouseholdDetail(h.id_service)}
                  >
                    <div className="triage-item-head">
                      <span className="triage-item-id">
                        <span
                          className={`status-dot ${h.ICE < 50 ? 'dot-danger' : 'dot-warn'}`}
                          aria-hidden="true"
                        />
                        <strong>{h.id_service}</strong>
                        <span className="triage-ice-num">ICE {h.ICE.toFixed(1)}</span>
                      </span>
                      <span className={`badge ${getIceBadgeClass(h.categoria_ice)}`}>
                        Nota {h.calificacion_letra}
                      </span>
                    </div>
                    <div className="triage-item-arq">{h.arquetipo}</div>
                    <div className="triage-item-msg">{h.alerta_proactiva}</div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ==================== 2. DIRECTORIO DE HOGARES + FICHA DETALLADA ==================== */}
      {section === 'hogares' && !inspectedHousehold && (
        <div>
          <div className="page-header">
            <div>
              <h2>Directorio de Hogares ({filteredHouseholds.length})</h2>
              <p>Explora, filtra y abre la ficha técnica individual de cada medidor AMI.</p>
            </div>
          </div>

          <div className="card">
            <div className="card-title">
              <input
                type="search"
                className="search-input"
                placeholder="Buscar hogar, arquetipo o producto..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                style={{ minWidth: 240 }}
              />
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                <select
                  aria-label="Filtrar por arquetipo"
                  value={filterArq}
                  onChange={(e) => setFilterArq(e.target.value)}
                >
                  <option value="ALL">Todos los arquetipos</option>
                  {archetypes.map((a) => (
                    <option key={a} value={a}>
                      {a}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Filtrar por categoría ICE"
                  value={filterCat}
                  onChange={(e) => setFilterCat(e.target.value)}
                >
                  <option value="ALL">Todas las categorías</option>
                  <option value="Eficiente">Eficiente (A · ≥80)</option>
                  <option value="Moderado">Moderado (B · 65–79.9)</option>
                  <option value="Por mejorar">Por mejorar (C · 50–64.9)</option>
                  <option value="Crítico">Crítico (D · &lt;50)</option>
                </select>
              </div>
            </div>

            <div className="table-scroll-box">
              <table>
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Hogar</th>
                    <th>ICE</th>
                    <th>Arquetipo</th>
                    <th>kWh/día</th>
                    <th>% Punta</th>
                    <th>Riesgo Mora</th>
                    <th>Oferta EPM Top</th>
                    <th>Detalle</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredHouseholds.map((h) => (
                    <tr key={h.id_service}>
                      <td>{h.ranking_ice}</td>
                      <td>
                        <strong>{h.id_service}</strong>
                      </td>
                      <td>
                        <span className={`badge ${getIceBadgeClass(h.categoria_ice)}`}>
                          {h.ICE.toFixed(1)} ({h.calificacion_letra})
                        </span>
                      </td>
                      <td>{h.arquetipo}</td>
                      <td>{h.cons_diario_prom.toFixed(2)}</td>
                      <td>{h.pct_punta.toFixed(1)}%</td>
                      <td>{h.riesgo_mora_pct.toFixed(0)}%</td>
                      <td>
                        {h.producto_principal} ({h.propension_principal_pct}%)
                      </td>
                      <td>
                        <button
                          type="button"
                          className="btn-link"
                          onClick={() => setInspectId(h.id_service)}
                        >
                          Ver ficha <ArrowUpRight size={13} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {section === 'hogares' && inspectedHousehold && (
        <div>
          <div className="page-header">
            <div>
              <button
                type="button"
                className="btn-secondary no-print"
                style={{ marginBottom: '0.6rem' }}
                onClick={() => setInspectId(null)}
              >
                <ArrowLeft size={14} /> Volver al directorio
              </button>
              <h2>
                Ficha Técnica · Hogar {inspectedHousehold.id_service}
              </h2>
              <p>
                {inspectedHousehold.tipo_conexion} · Arquetipo: <strong>{inspectedHousehold.arquetipo}</strong> ·
                Ranking #{inspectedHousehold.ranking_ice} / {households.length}
              </p>
            </div>
            <button type="button" className="btn-secondary no-print" onClick={() => window.print()}>
              <Printer size={15} /> Imprimir / PDF Ficha
            </button>
          </div>

          <div className="alert-strip">
            <strong>Alerta proactiva:</strong> {inspectedHousehold.alerta_proactiva}
          </div>

          <div className="card">
            <div className="card-title">
              <div>
                <span>Calificación ICE y Desglose por Dimensión</span>
                <div className="card-subtitle">Escala normativa UPME / CREG 015 (0–100)</div>
              </div>
              <span className={`badge ${getIceBadgeClass(inspectedHousehold.categoria_ice)}`}>
                {inspectedHousehold.categoria_ice}
              </span>
            </div>
            <div className="ice-overview-grid">
              <IceGauge
                score={inspectedHousehold.ICE}
                grade={inspectedHousehold.calificacion_letra}
                label={inspectedHousehold.arquetipo}
              />
              <div className="subscore-rows">
                {[
                  { label: 'Eficiencia base', weight: '25%', val: inspectedHousehold.score_eficiencia_base },
                  { label: 'Gestión hora punta', weight: '25%', val: inspectedHousehold.score_gestion_punta },
                  { label: 'Calidad eléctrica', weight: '20%', val: inspectedHousehold.score_calidad_electrica },
                  { label: 'Salud de pago', weight: '20%', val: inspectedHousehold.score_salud_pago },
                  { label: 'Estabilidad y solar', weight: '10%', val: inspectedHousehold.score_estabilidad_solar },
                ].map((s) => (
                  <div key={s.label} className="subscore-row">
                    <div className="subscore-row-label">
                      {s.label}
                      <span className="subscore-row-weight">({s.weight})</span>
                    </div>
                    <div className="subscore-track">
                      <div className="subscore-fill" style={{ width: `${Math.min(100, s.val)}%` }} />
                    </div>
                    <div className="subscore-val">{s.val.toFixed(1)}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-title">
              <span>Perfil horario promedio (0h–23h)</span>
              <span className="badge b-warn">{inspectedHousehold.pct_punta.toFixed(1)}% en punta</span>
            </div>
            <PlotlyChart
              data={[
                {
                  type: 'bar',
                  x: Array.from({ length: 24 }, (_, i) => `${i}h`),
                  y: inspectedHousehold.curva_24h,
                  marker: {
                    color: Array.from({ length: 24 }, (_, i) =>
                      i >= 18 && i <= 21 ? '#d97706' : '#007934'
                    ),
                  },
                },
              ]}
              layout={{
                yaxis: { title: 'kWh / hora', gridcolor: '#e5e7eb' },
                margin: { t: 8, r: 16, b: 36, l: 48 },
              }}
              height={220}
            />
          </div>

          <div className="grid-2-eq">
            <div className="card">
              <div className="section-eyebrow">Firmas Físicas NILM (PF: {inspectedHousehold.pf_promedio.toFixed(3)})</div>
              <div className="card-title">Equipos detectados</div>
              <div className="nilm-firmas">
                {inspectedHousehold.firmas_nilm.map((f, idx) => (
                  <div key={idx} className="firma-item">
                    <strong>{f.equipo}</strong>{' '}
                    <span className="badge b-info">{f.confianza}</span>
                    <div style={{ color: '#475569', marginTop: 3 }}>{f.evidencia}</div>
                  </div>
                ))}
              </div>
            </div>

            <div className="card">
              <div className="section-eyebrow">Comercial y Financiero</div>
              <div className="card-title">Diagnóstico y Oferta Top</div>
              <p style={{ fontSize: '0.86rem', marginTop: 0 }}>
                <strong>Oferta principal:</strong> {inspectedHousehold.producto_principal} (
                {inspectedHousehold.propension_principal_pct}%) · <strong>Secundaria:</strong>{' '}
                {inspectedHousehold.producto_secundario} ({inspectedHousehold.propension_secundario_pct}%)
              </p>
              <p style={{ fontSize: '0.85rem', color: '#475569' }}>
                {inspectedHousehold.justificacion_comercial}
              </p>
              <div className="takeaway">
                <strong>Nuevo negocio sugerido:</strong> {inspectedHousehold.nuevo_negocio_sugerido} ·
                Ahorro potencial El Niño: <strong>{inspectedHousehold.ahorro_total_kwh_anio.toFixed(0)} kWh/año</strong> (
                ${Math.round(inspectedHousehold.ahorro_cop_anio).toLocaleString('es-CO')} COP/año).
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ==================== 3. RED Y PRONÓSTICO ==================== */}
      {section === 'red' && (
        <div>
          <div className="page-header">
            <div>
              <h2>Inteligencia de Red y Pronóstico</h2>
              <p>Validación temporal del modelo Ridge (backtest 30 días), estacionalidad y correlaciones ICE.</p>
            </div>
          </div>
          <NetworkTab
            households={data.households}
            seasonality={data.seasonality}
            correlations={data.correlations_with_ice}
            forecastSummary={data.forecast_summary}
            forecastDetails={data.forecast_details}
          />
        </div>
      )}

      {/* ==================== 4. EL NIÑO Y PORTAFOLIO ==================== */}
      {section === 'comercial' && (
        <div>
          <div className="page-header">
            <div>
              <h2>Simulador El Niño y Portafolio Comercial</h2>
              <p>Proyección de impacto regional, matriz de afinidad por producto y propuestas de nuevos negocios.</p>
            </div>
          </div>
          <CommercialTab
            households={data.households}
            initialElNino={data.el_nino_summary}
            portfolio={data.portfolio}
            newBusinesses={data.new_businesses}
          />
        </div>
      )}
    </AppShell>
  );
}
