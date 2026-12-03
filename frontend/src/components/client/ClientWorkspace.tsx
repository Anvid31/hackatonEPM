import { useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Home,
  PiggyBank,
  Printer,
  Receipt,
} from 'lucide-react';
import { fetchClientDashboard } from '../../api/client';
import type { AuthenticatedUser, ClientDashboardResponse } from '../../types/epm';
import { AppShell, type NavItemConfig } from '../AppShell';
import { IceGauge } from '../IceGauge';
import { PlotlyChart } from '../PlotlyChart';

type ClientSection = 'resumen' | 'consumo' | 'factura' | 'ahorro';

interface ClientWorkspaceProps {
  user: AuthenticatedUser;
  onLogout: () => void;
}

const CLIENT_NAV: NavItemConfig[] = [
  { id: 'resumen', label: 'Resumen', icon: <Home size={17} /> },
  { id: 'consumo', label: 'Mi Consumo', icon: <Activity size={17} /> },
  { id: 'factura', label: 'Mi Factura', icon: <Receipt size={17} /> },
  { id: 'ahorro', label: 'Plan de Ahorro', icon: <PiggyBank size={17} /> },
];

export function ClientWorkspace({ user, onLogout }: ClientWorkspaceProps) {
  const [section, setSection] = useState<ClientSection>('resumen');
  const [data, setData] = useState<ClientDashboardResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [simBase, setSimBase] = useState(15);
  const [simPunta, setSimPunta] = useState(20);

  useEffect(() => {
    fetchClientDashboard()
      .then(setData)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : 'Error cargando tu información');
      });
  }, []);

  if (error) {
    return (
      <div className="status-box">
        <h2 style={{ color: '#dc2626', marginTop: 0 }}>Error al cargar tu portal</h2>
        <p style={{ color: '#475569' }}>{error}</p>
        <button type="button" className="btn-secondary" onClick={onLogout}>
          Volver al inicio de sesión
        </button>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="status-box">
        <h2 style={{ color: '#007934', marginTop: 0 }}>Cargando tu cuenta {user.display_name}...</h2>
        <p style={{ color: '#64748b' }}>Obteniendo tu perfil energético desde el servidor</p>
      </div>
    );
  }

  const h = data.household;
  const hasAlert = h.alerta_proactiva !== 'Sin anomalías críticas recientes';

  const factorAnio = 365 / Math.max(h.dias_activos, 1);
  const ahorroSimKwh =
    h.carga_base_kwh * factorAnio * (simBase / 100) +
    h.cons_punta_kwh * factorAnio * (simPunta / 100);
  const ahorroSimCop = ahorroSimKwh * 765;

  const subscores = [
    { label: 'Eficiencia base', weight: '25%', val: h.score_eficiencia_base },
    { label: 'Gestión hora punta', weight: '25%', val: h.score_gestion_punta },
    { label: 'Calidad eléctrica', weight: '20%', val: h.score_calidad_electrica },
    { label: 'Salud de pago', weight: '20%', val: h.score_salud_pago },
    { label: 'Estabilidad y solar', weight: '10%', val: h.score_estabilidad_solar },
  ];

  const actions = [
    {
      title: '1. Controla tu carga base continua',
      body: `Tu carga base es el ${h.carga_base_pct.toFixed(1)}% de tu consumo. Revisar sellos de nevera y desconectar equipos en espera reduce tu factura mes a mes.`,
    },
    {
      title: '2. Evita lavar o planchar de 6 PM a 9 PM',
      body: `Hoy concentras ${h.pct_punta.toFixed(1)}% en hora punta. Desplazar esas tareas al día ayuda a proteger los embalses durante El Niño.`,
    },
    {
      title: '3. Activa tu oferta recomendada EPM',
      body: `${h.producto_principal} (${h.propension_principal_pct}% de afinidad). ${h.justificacion_comercial}`,
    },
  ];

  return (
    <AppShell
      user={user}
      sectionLabel="Mi Energía EPM"
      navItems={CLIENT_NAV}
      activeNav={section}
      onSelectNav={(id) => setSection(id as ClientSection)}
      onLogout={onLogout}
    >
      {/* ==================== 1. RESUMEN (AT-A-GLANCE) ==================== */}
      {section === 'resumen' && (
        <div>
          <div className="page-header">
            <div>
              <h2>Hola, {user.display_name}</h2>
              <p>
                Conexión {h.tipo_conexion} · {h.dias_activos} días analizados · Arquetipo:{' '}
                <strong>{h.arquetipo}</strong>
              </p>
            </div>
            <button type="button" className="btn-secondary no-print" onClick={() => window.print()}>
              <Printer size={15} /> Imprimir / PDF
            </button>
          </div>

          <div className={`alert-strip ${hasAlert ? '' : 'ok'}`}>
            {hasAlert ? <AlertTriangle size={18} /> : <CheckCircle2 size={18} />}
            <div>
              <strong>{hasAlert ? 'Aviso importante de tu servicio:' : 'Tu servicio está en buen estado:'}</strong>{' '}
              {h.alerta_proactiva}
            </div>
          </div>

          <div className="kpis">
            <div className="kpi">
              <div className="lbl">Consumo Diario Promedio</div>
              <div className="val">{h.cons_diario_prom.toFixed(2)} kWh/d</div>
              <div className="sub">Vecinos similares: {data.peer_avg_kwh_dia.toFixed(2)} kWh/d</div>
            </div>
            <div className="kpi">
              <div className="lbl">Consumo en Hora Punta (6–9 PM)</div>
              <div className="val">{h.pct_punta.toFixed(1)}%</div>
              <div className="sub">Franja crítica del sistema eléctrico</div>
            </div>
            <div className="kpi">
              <div className="lbl">Factura Promedio</div>
              <div className="val">${Math.round(h.valor_factura_prom).toLocaleString('es-CO')}</div>
              <div className="sub">COP · {(h.pct_pagadas * 100).toFixed(0)}% facturas pagadas</div>
            </div>
            <div className="kpi">
              <div className="lbl">Ahorro Potencial El Niño</div>
              <div className="val">{h.ahorro_total_kwh_anio.toFixed(0)} kWh/año</div>
              <div className="sub">≈ ${Math.round(h.ahorro_cop_anio).toLocaleString('es-CO')} COP/año</div>
            </div>
          </div>

          <div className="card">
            <div className="card-title">
              <div>
                <span>Calificación Energética ICE</span>
                <div className="card-subtitle">
                  Desempeño por dimensión y posición frente a hogares con conexión {h.tipo_conexion}
                </div>
              </div>
              <div style={{ display: 'flex', gap: '0.45rem' }}>
                <span className="badge b-info">
                  Ranking #{h.ranking_ice} / {data.total_households}
                </span>
                <span className="badge b-ok">
                  {h.categoria_ice}
                </span>
              </div>
            </div>

            <div className="ice-overview-grid">
              <IceGauge score={h.ICE} grade={h.calificacion_letra} label={h.arquetipo} />
              <div className="subscore-rows">
                {subscores.map((s) => (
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

            <div className="takeaway">
              Tu consumo promedio es <strong>{h.cons_diario_prom.toFixed(2)} kWh/día</strong> (vecinos
              similares: {data.peer_avg_kwh_dia.toFixed(2)} kWh/día). Alcanzar el Top 20% eficiente (
              <strong>{h.meta_zona_eficiencia_kwh_dia.toFixed(2)} kWh/día</strong>) ahorraría{' '}
              <strong>{h.ahorro_zona_eficiencia_kwh_anio.toFixed(0)} kWh/año</strong>.
            </div>
          </div>
        </div>
      )}

      {/* ==================== 2. MI CONSUMO (CUÁNDO Y EN QUÉ) ==================== */}
      {section === 'consumo' && (
        <div>
          <div className="page-header">
            <div>
              <h2>Mi Consumo</h2>
              <p>Entiende en qué horas consumes más energía y qué equipos explican tu consumo (NILM).</p>
            </div>
          </div>

          <div className="card">
            <div className="section-eyebrow">¿Cuándo consumes?</div>
            <div className="card-title">
              <span>Rutina horaria promedio (0h–23h)</span>
              <span className="badge b-warn">{h.pct_punta.toFixed(1)}% en Hora Punta (18h–21h)</span>
            </div>
            <PlotlyChart
              data={[
                {
                  type: 'bar',
                  x: Array.from({ length: 24 }, (_, i) => `${i}h`),
                  y: h.curva_24h,
                  marker: {
                    color: Array.from({ length: 24 }, (_, i) =>
                      i >= 18 && i <= 21 ? '#d97706' : '#007934'
                    ),
                  },
                },
              ]}
              layout={{
                xaxis: { title: 'Hora del día' },
                yaxis: { title: 'kWh promedio / hora', gridcolor: '#e2e8f0' },
              }}
              height={265}
            />
          </div>

          <div className="grid-2-eq">
            <div className="card">
              <div className="section-eyebrow">¿En qué se va tu energía? · NILM 100% Coherente</div>
              <div className="card-title">
                <span>Distribución por uso</span>
                <span className="badge b-info">Factor de Potencia: {h.pf_promedio.toFixed(3)}</span>
              </div>
              <PlotlyChart
                data={[
                  {
                    type: 'pie',
                    hole: 0.48,
                    labels: [
                      'Carga base (nevera/standby)',
                      'Ducha / cocción mañana',
                      'Actividad diurna / lavado',
                      'Iluminación / TV noche',
                      'Otras madrugada',
                    ],
                    values: [
                      h.carga_base_pct,
                      h.ducha_coccion_manana_pct,
                      h.actividad_diurna_lavado_pct,
                      h.iluminacion_tv_noche_pct,
                      h.otras_madrugada_pct,
                    ],
                    marker: { colors: ['#00558c', '#d97706', '#007934', '#6cc24a', '#94a3b8'] },
                  },
                ]}
                layout={{
                  margin: { t: 10, r: 10, b: 10, l: 10 },
                  legend: { orientation: 'h', y: -0.18 },
                }}
                height={275}
              />
            </div>

            <div className="card">
              <div className="section-eyebrow">Señales Físicas Detectadas en tu Medidor</div>
              <div className="card-title">Electrodomésticos identificados</div>
              <div className="nilm-firmas">
                {h.firmas_nilm.map((f, idx) => (
                  <div key={idx} className="firma-item">
                    <strong>{f.equipo}</strong>{' '}
                    <span className="badge b-info" style={{ marginLeft: 4 }}>
                      {f.confianza}
                    </span>
                    <div style={{ color: '#475569', marginTop: 4 }}>{f.evidencia}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ==================== 3. MI FACTURA Y SUB-ÍNDICES ==================== */}
      {section === 'factura' && (
        <div>
          <div className="page-header">
            <div>
              <h2>Mi Factura y Salud de Pago</h2>
              <p>Desglose transparente de los cobros acumulados y cómo se calcula tu calificación ICE.</p>
            </div>
          </div>

          <div className="kpis">
            <div className="kpi">
              <div className="lbl">Facturas Analizadas</div>
              <div className="val">{h.total_facturas}</div>
              <div className="sub">{h.facturas_pagadas} pagadas · {h.facturas_pendientes} pendientes</div>
            </div>
            <div className="kpi">
              <div className="lbl">Adopción Digital (PSE)</div>
              <div className="val">{(h.pct_pse * 100).toFixed(0)}%</div>
              <div className="sub">{h.pagos_pse} pagos por canal digital</div>
            </div>
            <div className="kpi">
              <div className="lbl">Cobro Energía Reactiva</div>
              <div className="val">${Math.round(h.cobro_reactiva_cop).toLocaleString('es-CO')}</div>
              <div className="sub">COP acumulados por exceso reactivo</div>
            </div>
            <div className="kpi">
              <div className="lbl">Máximo Días en Mora</div>
              <div className="val">{h.max_dias_mora} días</div>
              <div className="sub">{h.facturas_mora} factura(s) con historial de mora</div>
            </div>
          </div>

          <div className="card">
            <div className="section-eyebrow">Explicador de Factura (COP acumulados)</div>
            <div className="card-title">¿Por qué pagas lo que pagas?</div>
            <PlotlyChart
              data={[
                {
                  type: 'bar',
                  x: ['Energía Activa', 'Subsidios', 'Reactiva Exceso', 'Alumbrado', 'Mora'],
                  y: [
                    h.energia_activa_cop,
                    h.subsidios_cop,
                    h.cobro_reactiva_cop,
                    h.alumbrado_cop,
                    h.intereses_mora_cop,
                  ],
                  marker: { color: ['#00558c', '#16a34a', '#dc2626', '#64748b', '#d97706'] },
                },
              ]}
              layout={{
                yaxis: { title: 'COP acumulados', gridcolor: '#e2e8f0' },
              }}
              height={265}
            />
          </div>

          <div className="card">
            <div className="card-title">
              <div>
                <span>Comparación frente a vecinos similares</span>
                <div className="card-subtitle">Consumo diario promedio en kWh/día ({h.tipo_conexion})</div>
              </div>
            </div>
            <PlotlyChart
              data={[
                {
                  type: 'bar',
                  orientation: 'h',
                  y: ['Top 20% eficiente', 'Promedio similares', `Tu hogar (${h.id_service})`],
                  x: [h.meta_zona_eficiencia_kwh_dia, data.peer_avg_kwh_dia, h.cons_diario_prom],
                  marker: { color: ['#007934', '#94a3b8', '#0369a1'] },
                  text: [
                    `${h.meta_zona_eficiencia_kwh_dia.toFixed(2)} kWh/d`,
                    `${data.peer_avg_kwh_dia.toFixed(2)} kWh/d`,
                    `${h.cons_diario_prom.toFixed(2)} kWh/d`,
                  ],
                  textposition: 'auto',
                },
              ]}
              layout={{
                xaxis: { title: 'kWh / día', gridcolor: '#e5e7eb' },
                yaxis: { automargin: true },
                margin: { t: 8, r: 24, b: 40, l: 145 },
              }}
              height={180}
            />
          </div>
        </div>
      )}

      {/* ==================== 4. PLAN DE AHORRO Y OFERTA ==================== */}
      {section === 'ahorro' && (
        <div>
          <div className="page-header">
            <div>
              <h2>Plan de Ahorro y Oferta EPM</h2>
              <p>Acciones personalizadas para reducir tu factura y cuidar los embalses en El Niño.</p>
            </div>
          </div>

          <div className="grid-3" style={{ marginBottom: '1.25rem' }}>
            {actions.map((a) => (
              <div key={a.title} className="action-card">
                <div style={{ fontWeight: 700, color: '#007934', marginBottom: 6 }}>{a.title}</div>
                <div style={{ fontSize: '0.84rem', color: '#334155' }}>{a.body}</div>
              </div>
            ))}
          </div>

          <div className="card">
            <div className="section-eyebrow">Simulador Personal</div>
            <div className="card-title">¿Cuánto ahorrarías si ajustas tus hábitos?</div>
            <div className="cli-sim-box">
              <div style={{ display: 'grid', gap: '0.85rem' }}>
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.84rem' }}>
                    <span>Reducir carga base / standby</span>
                    <strong>{simBase}%</strong>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={35}
                    value={simBase}
                    onChange={(e) => setSimBase(Number(e.target.value))}
                  />
                </div>
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.84rem' }}>
                    <span>Desplazar lavado/plancha fuera de 6 PM – 9 PM</span>
                    <strong>{simPunta}%</strong>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={40}
                    value={simPunta}
                    onChange={(e) => setSimPunta(Number(e.target.value))}
                  />
                </div>
              </div>
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: '0.82rem', color: '#166534', fontWeight: 600 }}>
                  Ahorro anual estimado
                </div>
                <div style={{ fontSize: '1.8rem', fontWeight: 800, color: '#14532d' }}>
                  {ahorroSimKwh.toFixed(0)} kWh / año
                </div>
                <div style={{ fontSize: '0.96rem', fontWeight: 700, color: '#007934' }}>
                  ≈ ${Math.round(ahorroSimCop).toLocaleString('es-CO')} COP / año
                </div>
              </div>
            </div>
          </div>

          <div className="offer-banner">
            <div>
              <div style={{ fontSize: '0.75rem', opacity: 0.9, fontWeight: 700 }}>
                OFERTA IDEAL PARA TI · PROGRAMA: {h.nuevo_negocio_sugerido}
              </div>
              <div style={{ fontSize: '1.18rem', fontWeight: 800, margin: '0.2rem 0' }}>
                {h.producto_principal} ({h.propension_principal_pct}% afinidad) + {h.producto_secundario}
              </div>
              <div style={{ fontSize: '0.84rem', opacity: 0.92 }}>{h.justificacion_comercial}</div>
            </div>
            <span className="badge" style={{ background: 'rgba(255,255,255,0.2)', color: '#fff' }}>
              Ahorro base: {h.ahorro_total_kwh_anio.toFixed(0)} kWh/año
            </span>
          </div>
        </div>
      )}
    </AppShell>
  );
}
