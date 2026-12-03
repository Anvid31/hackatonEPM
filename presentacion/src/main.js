import '@fontsource-variable/nunito'
import datos from 'virtual:datos'
import { crearBarrio } from './barrio.js'

const { hogares, red, nino, forecast } = datos
const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches

const $ = (s) => document.querySelector(s)
const panel = $('#panel')
const visualStage = $('#visualStage')
const visualBadge = $('#visualBadge')
const visualTitle = $('#visualTitle')
const visualSub = $('#visualSub')
const visualGrid = $('#visualGrid')
const etiqueta = $('#etiqueta')

const barrio = crearBarrio($('#escena'), hogares, red, quieto)

const cuenta = (letra) => hogares.filter((h) => h.segmento_energetico.startsWith(letra)).length
const maxHora = Math.max(...hogares.flatMap((h) => h.curva_24h), 0.1)
const consumoHora = (h, hora) => (h.curva_24h?.[hora] ?? 0) / maxHora

const SUB = [
  ['Eficiencia base', 25, '#60a5fa'],
  ['Hora punta (6–9 p. m.)', 25, '#fbbf24'],
  ['Calidad eléctrica', 20, '#a78bfa'],
  ['Salud de pago', 20, '#34d399'],
  ['Estabilidad y solar', 10, '#38bdf8'],
]

const ESCENAS = [
  {
    id: 'apertura',
    titulo: 'Apertura',
    modo: 'portada',
    visual: false,
    html: () => `
      <span class="tiempo-pill">Bloque 1 · 0:00 – 0:18 · Voz 1</span>
      <h1>EPM Smart Energy ICE</h1>
      <p>Convertimos el consumo horario de los medidores inteligentes y la facturación real en decisiones claras para cada familia y para EPM.</p>
      <div class="cifras">
        <div class="cifra"><b>${hogares.length}</b><span>hogares reales analizados hora a hora</span></div>
        <div class="cifra"><b>0 – 100</b><span>calificación ICE por hogar</span></div>
      </div>
      <p>Cada casa del barrio 3D representa uno de los hogares reales del piloto. Pasa el mouse sobre ellas para inspeccionarlas.</p>
    `,
  },
  {
    id: 'ice',
    titulo: 'Usos del hogar e ICE',
    modo: 'ice',
    visual: false,
    html: () => `
      <span class="tiempo-pill">Bloque 2 · 0:18 – 0:55 · Voz 2</span>
      <h2>Qué usos detectamos y cómo nace el ICE</h2>
      <p>Sin sensores adicionales, estimamos <strong>cuándo</strong> y <strong>en qué tipo de uso</strong> se consume energía en cada casa:</p>
      <div class="lista-usos">
        <span class="uso-chip">Nevera / carga base</span>
        <span class="uso-chip">Ducha matutina</span>
        <span class="uso-chip">Lavadora / motores</span>
        <span class="uso-chip">Iluminación y TV</span>
        <span class="uso-chip">Paneles solares</span>
      </div>
      <h3>5 dimensiones del ICE (0 a 100)</h3>
      <div class="apilada">
        ${SUB.map(([n, w, c]) => `<div style="width:${w}%;background:${c}" title="${n}">${w}%</div>`).join('')}
      </div>
      <ul class="leyenda">
        ${SUB.map(([n, , c]) => `<li><i style="background:${c}"></i>${n}</li>`).join('')}
      </ul>
      <div class="cifras">
        <div class="cifra"><b>${cuenta('A') + cuenta('B')}</b><span>hogares en nota A o B</span></div>
        <div class="cifra"><b>${cuenta('C') + cuenta('D')}</b><span>con oportunidad de mejora (C / D)</span></div>
      </div>
      <div class="reloj-mini">
        <b id="horaTxt">19:00 · Punta</b>
        <input id="horaSlider" type="range" min="0" max="23" value="19" aria-label="Simular hora del día" />
      </div>
    `,
    entrar() {
      const sl = $('#horaSlider')
      const txt = $('#horaTxt')
      const aplicar = (h) => {
        txt.textContent = `${String(h).padStart(2, '0')}:00${h >= 18 && h <= 21 ? ' · Punta' : ''}`
        barrio.hora(h, consumoHora)
      }
      sl.addEventListener('input', () => aplicar(Number(sl.value)))
    },
  },
  {
    id: 'cliente-1',
    titulo: 'Portal Cliente: ICE y Consumo',
    modo: 'portada',
    visual: true,
    badge: 'Bloque 3 · 0:55 – 1:18 · Voz 1',
    heading: 'Portal del Cliente: calificación ICE y rutina de consumo',
    sub: 'Cada hogar ingresa con su propia cuenta privada para entender su desempeño y en qué horas consume más.',
    shots: [
      {
        src: '/capturas/cliente_ice.png',
        title: 'Calificación ICE (0–100) y 5 dimensiones',
        desc: 'Desempeño claro del hogar y comparación frente a vecinos con la misma conexión.',
      },
      {
        src: '/capturas/cliente_consumo.png',
        title: 'Rutina horaria (0h–23h) y Hora Punta',
        desc: 'Resalta la franja crítica de 6 a 9 p. m. para motivar el cambio de hábitos.',
      },
    ],
  },
  {
    id: 'cliente-2',
    titulo: 'Portal Cliente: Factura y Ahorro',
    modo: 'portada',
    visual: true,
    badge: 'Bloque 4 · 1:18 – 1:38 · Voz 1',
    heading: 'Portal del Cliente: factura en pesos y plan de ahorro',
    sub: 'Explica por qué paga lo que paga y le muestra cuánto dinero ahorraría cambiando pequeños hábitos.',
    shots: [
      {
        src: '/capturas/cliente_factura.png',
        title: 'Explicador de Factura (COP)',
        desc: 'Desglose transparente de energía activa, subsidios, reactiva, alumbrado y mora.',
      },
      {
        src: '/capturas/cliente_ahorro.png',
        title: 'Simulador personal y Oferta Ideal EPM',
        desc: '3 acciones concretas, ahorro estimado al año y el producto ideal de EPM.',
      },
    ],
  },
  {
    id: 'analista',
    titulo: 'Vista Analista EPM',
    modo: 'portada',
    visual: true,
    badge: 'Bloque 5 · 1:38 – 2:08 · Voz 2',
    heading: 'Centro de Control EPM: alertas prioritarias y pronóstico',
    sub: `Focaliza intervenciones en hogares críticos y anticipa la demanda diaria (error promedio de ${forecast.wape_global_pct}% en 30 días reales).`,
    shots: [
      {
        src: '/capturas/analista_comando.png',
        title: 'Mapa de Priorización y Alertas Prioritarias',
        desc: 'Identifica en segundos hogares en mora, picos de consumo o cobros de reactiva.',
      },
      {
        src: '/capturas/analista_pronostico.png',
        title: 'Pronóstico diario de consumo (30 días reales)',
        desc: 'Comparación real vs. predicho por hogar para anticipar picos antes de que ocurran.',
      },
    ],
  },
  {
    id: 'nino',
    titulo: 'El Niño y Nuevos Negocios',
    modo: 'nino',
    visual: false,
    html: () => `
      <span class="tiempo-pill">Bloque 6 · 2:08 – 2:40 · Voz 1</span>
      <h2>Impacto ante El Niño y nuevos negocios</h2>
      <p>Reducir <strong>15%</strong> la carga base y desplazar <strong>20%</strong> fuera de la hora punta genera un ahorro medible:</p>
      <div class="cifras">
        <div class="cifra"><b>${nino.ahorro_piloto_kwh_anio.toLocaleString('es-CO')}</b><span>kWh/año en los ${nino.hogares_piloto} hogares piloto</span></div>
        <div class="cifra"><b>${nino.gwh_anio_escala.toLocaleString('es-CO')} GWh</b><span>preservados/año a 100.000 hogares</span></div>
        <div class="cifra"><b>${nino.mw_punta_escala.toLocaleString('es-CO')} MW</b><span>evitados en hora punta (6–9 p. m.)</span></div>
        <div class="cifra"><b>~${nino.ahorro_promedio_pct.toLocaleString('es-CO')}%</b><span>ahorro promedio por hogar</span></div>
      </div>
      <h3>3 nuevos negocios propuestos</h3>
      <div class="negocios">
        <div class="negocio">
          <strong>Bono Reactiva Cero</strong>
          <span>Corrección de reactiva financiada con el ahorro en multas.</span>
        </div>
        <div class="negocio">
          <strong>Prepago Inteligente + Alerta El Niño</strong>
          <span>Transición asistida para mora + bonos por ahorro en punta.</span>
        </div>
        <div class="negocio">
          <strong>Comunidad Solar Barrial</strong>
          <span>Suscripción solar comunitaria y retos fuera de 6–9 p. m.</span>
        </div>
      </div>
    `,
  },
  {
    id: 'cierre',
    titulo: 'Cierre',
    modo: 'portada',
    visual: false,
    html: () => `
      <span class="tiempo-pill">Bloque 7 · 2:40 – 2:55 · Voz 2</span>
      <h2>EPM Smart Energy ICE</h2>
      <p>Un prototipo validado sobre los 22 hogares reales del piloto, pensado para crecer por fases junto a EPM cuidando la privacidad de cada cliente.</p>
      <div class="negocios">
        <div class="negocio">
          <strong>Para las familias</strong>
          <span>Entienden su factura, ajustan sus hábitos y ahorran dinero cada mes.</span>
        </div>
        <div class="negocio">
          <strong>Para EPM y Colombia</strong>
          <span>Menor presión en hora punta, ofertas mejor focalizadas y apoyo al cuidado de los embalses.</span>
        </div>
      </div>
      <p style="margin-top:14px; font-weight:800; color:#fff; font-size:18px;">¡Muchas gracias!</p>
    `,
  },
]

const navPuntos = $('.puntos')
ESCENAS.forEach((e, i) => {
  const b = document.createElement('button')
  b.title = e.titulo
  b.setAttribute('aria-label', `${i + 1}. ${e.titulo}`)
  b.addEventListener('click', () => ir(i))
  navPuntos.append(b)
})

let actual = 0

function ir(i) {
  actual = Math.max(0, Math.min(ESCENAS.length - 1, i))
  const e = ESCENAS[actual]

  if (e.visual) {
    panel.hidden = true
    visualStage.hidden = false
    visualBadge.textContent = e.badge
    visualTitle.textContent = e.heading
    visualSub.textContent = e.sub
    visualGrid.innerHTML = e.shots
      .map(
        (s) => `
      <figure class="shot-card">
        <div class="shot-img-wrap">
          <img src="${s.src}" alt="${s.title}" />
        </div>
        <figcaption class="shot-caption">
          <strong>${s.title}</strong>
          <span>${s.desc}</span>
        </figcaption>
      </figure>`
      )
      .join('')
  } else {
    visualStage.hidden = true
    panel.hidden = false
    panel.innerHTML = e.html()
    e.entrar?.()
  }

  barrio.modo(e.modo)
  barrio.encuadrar(e.visual ? 0 : 520, 0)

  $('#atras').disabled = actual === 0
  $('#adelante').disabled = actual === ESCENAS.length - 1
  $('#contador').textContent = `${actual + 1} / ${ESCENAS.length} · ${e.titulo}`
  navPuntos.querySelectorAll('button').forEach((b, k) => {
    b.toggleAttribute('aria-current', k === actual)
    if (k === actual) b.setAttribute('aria-current', 'step')
  })
}

barrio.alPasar = (h, x, y) => {
  if (!h || ESCENAS[actual]?.visual) {
    etiqueta.hidden = true
    return
  }
  etiqueta.hidden = false
  etiqueta.style.left = `${x}px`
  etiqueta.style.top = `${y}px`
  etiqueta.innerHTML = `<b>${h.id_hogar}</b><span>ICE ${h.ICE.toFixed(1)} · ${h.arquetipo}</span>`
}

$('#atras').addEventListener('click', () => ir(actual - 1))
$('#adelante').addEventListener('click', () => ir(actual + 1))

addEventListener('keydown', (ev) => {
  if (ev.key === 'ArrowRight' || ev.key === 'PageDown') ir(actual + 1)
  if (ev.key === 'ArrowLeft' || ev.key === 'PageUp') ir(actual - 1)
})

ir(0)
