import { animate, stagger } from 'motion'
import fuente from '@fontsource-variable/nunito/files/nunito-latin-wght-normal.woff2?url'
import datos from 'virtual:datos'
import { crearBarrio, COLOR_CAT } from './barrio.js'

new FontFace('Nunito', `url(${fuente})`, { weight: '200 1000' }).load().then(f => document.fonts.add(f))

const { hogares, productos, red, curva, nino } = datos
const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches
const $ = s => document.querySelector(s)
const num = (v, d = 0) => v.toLocaleString('es-CO', { minimumFractionDigits: d, maximumFractionDigits: d })
const pct = v => `${num(v * 100)} %`
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))

const CAT = { D: 'Crítico', C: 'Mejorable', B: 'Bueno', A: 'Ejemplar' }
const SUB = [
  ['I_eficiencia', 'Eficiencia', 'Gasta menos que hogares parecidos', '#60a5fa'],
  ['I_punta', 'Hora punta', 'Gasta poco de 6 a 9 p. m.', '#a78bfa'],
  ['I_pago', 'Pago', 'Paga a tiempo', '#34d399'],
  ['I_sostenibilidad', 'Sostenibilidad', 'Paneles solares y poca energía reactiva', '#fbbf24'],
  ['I_estabilidad', 'Estabilidad', 'Su consumo es parejo mes a mes', '#f472b6'],
]
const APARATOS = [
  ['nilm_base_kwh_mes', 'Nevera y aparatos en espera', '#60a5fa'],
  ['nilm_ducha_kwh_mes', 'Ducha eléctrica', '#f87171'],
  ['nilm_motores_kwh_mes', 'Motores (lavadora, bomba)', '#a78bfa'],
  ['nilm_ilum_tv_kwh_mes', 'Luces y TV', '#fbbf24'],
  ['nilm_otros_kwh_mes', 'Otros', '#64748b'],
]

// Curva promedio por hora de cada tipo de hogar (S0 / S1), normalizada a 0–1
const curvaDe = {}
for (const r of curva) (curvaDe[r.segmento] ??= [])[r.hora] = r.kwh
const maxCurva = Math.max(...curva.filter(r => r.segmento !== 'Todos los hogares').map(r => r.kwh))
const todos = curvaDe['Todos los hogares']
const consumoHora = (h, hora) => (curvaDe[h.segmento_perfil]?.[hora] ?? todos[hora]) / maxCurva

const barrio = crearBarrio($('#escena'), hogares, red, quieto)
const porId = Object.fromEntries(hogares.map(h => [h.id_hogar, h]))
const ranking = [...hogares].sort((a, b) => b.ICE - a.ICE)
const cuenta = c => hogares.filter(h => h.segmento_energetico[0] === c).length
const redDe = Object.fromEntries(red.map(r => [r.id_hogar, r]))
const prioridad = [...red].sort((a, b) => a.prioridad - b.prioridad).slice(0, 3)
const circ = n => red.filter(r => r.circuito === n)
const prom = (l, k) => l.reduce((s, r) => s + r[k], 0) / l.length
const clientes = Math.round(nino.hogares_muestra * nino.factor_expansion)

let hogarActual = ranking[0].id_hogar
let limpiar = null

// Cuenta de 0 al valor final
function contar(el, valor, d = 0, sufijo = '') {
  if (quieto) return (el.textContent = num(valor, d) + sufijo)
  animate(0, valor, { duration: 1.6, ease: [0.22, 1, 0.36, 1], onUpdate: v => (el.textContent = num(v, d) + sufijo) })
}
function llenar(sel, ancho, raiz = document) {
  raiz.querySelectorAll(sel).forEach((el, i) => {
    const w = typeof ancho === 'function' ? ancho(el) : ancho
    if (quieto) return (el.style.width = w)
    animate(el, { width: ['0%', w] }, { duration: .9, delay: .2 + i * .07, ease: [0.22, 1, 0.36, 1] })
  })
}

const ESCENAS = [
  {
    modo: 'portada',
    html: () => `
      <p class="kicker">Hackatón Innóvate EPM 2026</p>
      <h1>¿Cómo usan la energía los hogares y cómo pueden ayudar si llega El Niño?</h1>
      <p>Con El Niño llueve menos, los embalses bajan y la energía se encarece. Si los hogares consumen menos,
      sobre todo de <strong>6 a 9 p. m.</strong>, el sistema se alivia y se guarda agua.</p>
      <p>Usamos solo lo que <strong>ya mide el contador</strong>: sin entrar a ninguna casa.</p>
      <div class="cifras">
        <div class="cifra"><b data-n="${hogares.length}">0</b><span>hogares medidos hora a hora</span></div>
        <div class="cifra"><b data-n="${num(clientes / 1e6, 1)}">0</b><span>millones de clientes a los que lo llevamos</span></div>
      </div>
      <p class="nota">Cada casa del barrio es uno de los hogares reales. Pase el mouse sobre ellas.</p>`,
    al: p => {
      const [a, b] = p.querySelectorAll('[data-n]')
      contar(a, hogares.length)
      contar(b, clientes / 1e6, 1)
    },
  },
  {
    modo: 'dia',
    html: () => `
      <p class="kicker">1 · Un día en el barrio</p>
      <h2>Todos encienden a la vez de 6 a 9 p. m.</h2>
      <p>Las ventanas brillan según cuánto consume cada tipo de hogar a esa hora. Esta es la <strong>hora punta</strong>:
      la red y los embalses trabajan al máximo.</p>
      <div class="reloj"><b id="hora">00:00</b><span id="estado"></span></div>
      <label for="deslizador" class="nota">Mueva la hora</label>
      <input id="deslizador" type="range" min="0" max="23.9" step="0.1" value="0">
      <p class="nota">Consumo total del barrio</p>
      <div class="demanda"><div id="demanda"></div></div>
      <button id="pausa" class="boton" style="margin-top:16px">Pausar</button>`,
    al: p => {
      const maxT = Math.max(...todos)
      let h = 0, corriendo = !quieto, ultimo = performance.now(), raf
      const pintar = () => {
        const hi = Math.floor(h) % 24
        barrio.hora(hi, consumoHora)
        p.querySelector('#hora').textContent = `${String(hi).padStart(2, '0')}:${String(Math.floor((h % 1) * 60)).padStart(2, '0')}`
        const punta = hi >= 18 && hi < 21
        const est = p.querySelector('#estado')
        est.textContent = punta ? 'Hora punta' : hi >= 6 && hi < 18 ? 'Día' : 'Noche'
        est.className = punta ? 'punta-on' : ''
        p.querySelector('#demanda').style.width = `${(todos[hi] / maxT) * 100}%`
        p.querySelector('#deslizador').value = h
      }
      const bucle = t => {
        if (corriendo) h = (h + (Math.max(0, t - ultimo) / 1000) * 1.6) % 24 // un día en 15 s
        ultimo = t
        pintar()
        raf = requestAnimationFrame(bucle)
      }
      raf = requestAnimationFrame(bucle)
      const pausa = p.querySelector('#pausa')
      const fijar = v => { corriendo = v; pausa.textContent = v ? 'Pausar' : 'Reproducir' }
      fijar(corriendo)
      pausa.onclick = () => fijar(!corriendo)
      p.querySelector('#deslizador').oninput = e => { fijar(false); h = Number(e.target.value) }
      return () => cancelAnimationFrame(raf)
    },
  },
  {
    modo: 'ice',
    html: () => `
      <p class="kicker">2 · La nota del hogar</p>
      <h2>El ICE: una nota de 0 a 100 por hogar</h2>
      <p>Cada columna es la nota de un hogar. Junta cinco cosas que medimos:</p>
      <div class="apilada">${SUB.map(([k, n, , c]) => `<div data-w="${nino.pesos_ice[k] * 100}" style="background:${c}" title="${n}">${num(nino.pesos_ice[k] * 100)} %</div>`).join('')}</div>
      <ul class="leyenda">${SUB.map(([, n, a, c]) => `<li title="${a}"><i style="background:${c}"></i>${n}</li>`).join('')}</ul>
      <h3>Cómo quedaron los ${hogares.length} hogares</h3>
      <div class="cifras">
        ${['D', 'C', 'B', 'A'].map(c => `<div class="cifra"><b style="color:${COLOR_CAT[c]}">${cuenta(c)}</b><span>${c} · ${CAT[c]}${c === 'D' ? ' (menos de 40)' : c === 'A' ? ' (70 o más)' : ''}</span></div>`).join('')}
      </div>
      <p class="nota">Notas de ${num(ranking.at(-1).ICE, 0)} a ${num(ranking[0].ICE, 0)}. Ningún hogar llega a Ejemplar: hay espacio para mejorar en todos.</p>`,
    al: p => llenar('.apilada div', el => `${el.dataset.w}%`, p),
  },
  {
    modo: 'hogar',
    ancho: true,
    html: () => `
      <p class="kicker">3 · Conozca un hogar</p>
      <h2>Qué vemos en cada casa y qué le ofrecemos</h2>
      <p class="nota">Elija un hogar (ordenados de mejor a peor nota) o haga clic en una casa del barrio.</p>
      <div class="chips" role="group" aria-label="Hogares">${ranking.map(h => `<button class="chip" data-id="${esc(h.id_hogar)}" aria-pressed="false">${esc(h.id_hogar)}</button>`).join('')}</div>
      <div id="ficha"></div>`,
    al: p => {
      const mostrar = id => {
        hogarActual = id
        barrio.modo('hogar', { id })
        p.querySelectorAll('.chip').forEach(b => b.setAttribute('aria-pressed', b.dataset.id === id))
        p.querySelector('#ficha').innerHTML = ficha(porId[id])
        const f = p.querySelector('#ficha')
        contar(f.querySelector('#nota'), porId[id].ICE, 1)
        const arco = f.querySelector('#arco')
        const L = 2 * Math.PI * 42
        const fin = L * (1 - porId[id].ICE / 100)
        if (quieto) arco.style.strokeDashoffset = fin
        else animate(arco, { strokeDashoffset: [L, fin] }, { duration: 1.2, ease: [0.22, 1, 0.36, 1] })
        llenar('.relleno', el => `${el.dataset.w}%`, f)
        llenar('.apilada div', el => `${el.dataset.w}%`, f)
        if (!quieto) animate(f.querySelectorAll('.productos li'), { opacity: [0, 1], x: [-12, 0] }, { delay: stagger(.1, { startDelay: .5 }) })
      }
      p.querySelectorAll('.chip').forEach(b => (b.onclick = () => mostrar(b.dataset.id)))
      barrio.alClic = mostrar
      mostrar(hogarActual)
      return () => (barrio.alClic = irAHogar)
    },
  },
  {
    modo: 'red',
    html: () => {
      const A = circ('Circuito A'), B = circ('Circuito B')
      return `
      <p class="kicker">4 · El medidor como sensor de la red</p>
      <h2>Los vecinos del mismo circuito ven bajar el voltaje a la vez</h2>
      <p>Con eso inferimos de qué circuito cuelga cada casa, sin planos. Los cables muestran los dos circuitos.</p>
      <div class="cifras">
        <div class="cifra"><b style="color:var(--azul)">${A.length}</b><span>hogares en el Circuito A</span><small>el voltaje cae ${num(prom(A, 'hundimiento_punta_pp'), 1)} puntos en hora punta</small></div>
        <div class="cifra"><b style="color:var(--violeta)">${B.length}</b><span>hogares en el Circuito B</span><small>cae ${num(prom(B, 'hundimiento_punta_pp'), 1)} puntos</small></div>
      </div>
      <h3>Dónde actuar primero</h3>
      <p>Los anillos rojos marcan <strong>${esc(prioridad.map(r => r.id_hogar).join(', '))}</strong>: red frágil y mucho consumo en punta.
      Si ellos bajan la punta, se alivia el embalse <strong>y</strong> el transformador.</p>
      <p class="nota">Los circuitos son inferidos: hay que validarlos con el catastro de red de EPM.</p>`
    },
  },
  {
    modo: 'nino',
    ancho: true,
    html: () => `
      <p class="kicker">5 · Si llega El Niño</p>
      <h2>Lo que aportan los hogares si siguen las recomendaciones</h2>
      <p>Llevamos los ${hogares.length} hogares a ≈ ${num(clientes / 1e6, 1)} millones de clientes.</p>
      <div class="cifras">
        <div class="cifra"><b data-n="${nino.GWh_ahorrados_anio_esperado}" data-d="1">0</b><span>GWh ahorrados al año</span><small>rango probable ${num(nino.GWh_ahorrados_anio_ic95[0])}–${num(nino.GWh_ahorrados_anio_ic95[1])}</small></div>
        <div class="cifra"><b data-n="${nino.MW_evitados_punta_esperado}" data-d="1">0</b><span>MW menos de 6 a 9 p. m.</span><small>rango ${num(nino.MW_evitados_punta_ic95[0])}–${num(nino.MW_evitados_punta_ic95[1])}</small></div>
        <div class="cifra"><b data-n="${nino.ahorro_clientes_COP_anio_esperado_mil_millones}" data-d="1" data-pre="$">0</b><span>mil millones de pesos al año para los clientes</span></div>
        <div class="cifra"><b data-n="${nino.dias_generacion_guatape_equivalentes}" data-d="0">0</b><span>días de generación de Guatapé</span></div>
      </div>
      <div class="embalse" aria-label="Agua que se queda en el embalse"><div class="agua"></div><span>${num(nino.agua_embalse_millones_m3_anio, 1)} millones de m³ de agua en el embalse</span></div>
      <p>Riesgo de no pagar a tiempo: <strong>${num(nino['clientes_en_riesgo_hoy_%'])} %</strong> hoy,
      <strong style="color:var(--ambar)">${num(nino['clientes_en_riesgo_con_alza_%'])} %</strong> si la tarifa sube ${pct(nino.alza_tarifa_escenario)}.
      Por eso a esos hogares no les ofrecemos productos que pidan inversión.</p>`,
    al: p => {
      p.querySelectorAll('[data-n]').forEach(el => {
        const pre = el.dataset.pre ?? ''
        if (quieto) return (el.textContent = pre + num(+el.dataset.n, +el.dataset.d))
        animate(0, +el.dataset.n, { duration: 1.8, ease: [0.22, 1, 0.36, 1], onUpdate: v => (el.textContent = pre + num(v, +el.dataset.d)) })
      })
      const agua = p.querySelector('.agua')
      if (quieto) agua.style.height = '72%'
      else animate(agua, { height: ['0%', '72%'] }, { duration: 2.4, ease: [0.22, 1, 0.36, 1] })
    },
  },
  {
    modo: 'limites',
    html: () => `
      <p class="kicker">6 · Lo que no podemos afirmar</p>
      <h2>Mostramos rangos, no solo una cifra</h2>
      <ul class="limites">
        <li>Son <strong>${hogares.length} hogares de estrato 3</strong> llevados a ${num(clientes / 1e6, 1)} millones de clientes.</li>
        <li>Los porcentajes de ahorro y de adopción de cada producto son <strong>supuestos</strong> que hay que calibrar con EPM.</li>
        <li>Los circuitos son <strong>inferidos</strong>: hay que validarlos con el catastro de red.</li>
        <li>Con estos datos no se ve claro si la gente baja el consumo cuando sube la tarifa.</li>
        <li>Una parte del consumo queda como "Otros": el medidor no permite separarla por aparato.</li>
      </ul>
      <h3>Lo que sí entrega</h3>
      <p>Una nota por hogar, la razón de cada recomendación y dónde bajar la punta alivia al mismo tiempo el embalse y la red.
      Todo con el medidor que ya está instalado.</p>`,
  },
]

function ficha(h) {
  const cat = h.segmento_energetico[0]
  const prods = productos.filter(p => p.id_hogar === h.id_hogar).sort((a, b) => a.rank - b.rank)
  const totalNilm = APARATOS.reduce((s, [k]) => s + (h[k] || 0), 0) || 1
  const r = redDe[h.id_hogar]
  return `
    <div class="medidor">
      <svg width="104" height="104" viewBox="0 0 104 104" aria-hidden="true">
        <circle cx="52" cy="52" r="42" fill="none" stroke="rgba(255,255,255,.1)" stroke-width="10"/>
        <circle id="arco" cx="52" cy="52" r="42" fill="none" stroke="${COLOR_CAT[cat]}" stroke-width="10" stroke-linecap="round"
          stroke-dasharray="${2 * Math.PI * 42}" stroke-dashoffset="${2 * Math.PI * 42}" transform="rotate(-90 52 52)"/>
        <text x="52" y="60" text-anchor="middle" fill="#e8eef6" font-size="24" font-weight="900" font-family="Nunito" id="nota">0</text>
      </svg>
      <div>
        <b style="color:${COLOR_CAT[cat]}">${esc(h.id_hogar)} · ${cat} ${CAT[cat]}</b>
        <p class="nota">${esc(h.segmento_perfil)} · ${num(h.kwh_mes_est)} kWh al mes${r ? ` · ${esc(r.circuito)}` : ''}</p>
      </div>
    </div>
    <ul class="barras">${SUB.map(([k, n, a, c]) => `
      <li><span>${n}</span><div class="riel"><div class="relleno" data-w="${h[k]}" style="background:${c}"></div></div><span class="valor">${num(h[k])}</span>
      <span class="ayuda">${a}</span></li>`).join('')}
    </ul>
    <h3>¿En qué se va la energía? (estimado desde el medidor)</h3>
    <div class="apilada">${APARATOS.map(([k, n, c]) => `<div data-w="${((h[k] || 0) / totalNilm) * 100}" style="background:${c}" title="${n}"></div>`).join('')}</div>
    <ul class="leyenda">${APARATOS.map(([k, n, c]) => `<li><i style="background:${c}"></i>${n}: ${num(((h[k] || 0) / totalNilm) * 100)} %</li>`).join('')}</ul>
    <h3>Le recomendamos</h3>
    <ol class="productos">${prods.map(p => `<li><strong>${esc(p.producto)}</strong><span>Por qué: ${esc(p.senal)}</span></li>`).join('')}</ol>
    <p class="nota" style="margin-top:12px">Ahorro esperado: <strong>$${num(h.ahorro_esperado_cop_mes)} al mes</strong>.
    Probabilidad de atraso en el pago: <strong>${pct(h.p_mora)}</strong>${h.p_mora_nino > h.p_mora ? `, ${pct(h.p_mora_nino)} si sube la tarifa` : ''}.</p>`
}

// --- Navegación ---
let actual = -1
const puntos = $('.puntos')
puntos.innerHTML = ESCENAS.map((_, i) => `<button aria-label="Ir a la escena ${i + 1}"></button>`).join('')
puntos.querySelectorAll('button').forEach((b, i) => (b.onclick = () => ir(i)))

function ir(i) {
  i = Math.max(0, Math.min(ESCENAS.length - 1, i))
  if (i === actual) return
  limpiar?.(); limpiar = null
  actual = i
  const e = ESCENAS[i]
  const panel = $('#panel')
  panel.classList.toggle('ancho', !!e.ancho)
  panel.innerHTML = e.html()
  panel.scrollTop = 0
  encuadrar()
  barrio.modo(e.modo, { id: hogarActual })
  limpiar = e.al?.(panel) ?? null
  if (!quieto) animate(panel.children, { opacity: [0, 1], y: [14, 0] }, { delay: stagger(.05), duration: .45, ease: [0.22, 1, 0.36, 1] })
  puntos.querySelectorAll('button').forEach((b, j) => (j === i ? b.setAttribute('aria-current', 'step') : b.removeAttribute('aria-current')))
  $('#contador').textContent = `${i + 1} / ${ESCENAS.length}`
  $('#atras').disabled = i === 0
  $('#adelante').disabled = i === ESCENAS.length - 1
  history.replaceState(null, '', `#${i + 1}`)
}

const irAHogar = id => { hogarActual = id; ir(ESCENAS.findIndex(e => e.modo === 'hogar')) }
barrio.alClic = irAHogar

const etiqueta = $('#etiqueta')
barrio.alPasar = (h, x, y) => {
  etiqueta.hidden = !h
  if (!h) return
  etiqueta.textContent = `${h.id_hogar} · ICE ${num(h.ICE, 1)} · ${CAT[h.segmento_energetico[0]]}`
  etiqueta.style.left = `${x}px`; etiqueta.style.top = `${y}px`
}

// Escritorio: el panel tapa la izquierda. Celular: tapa la parte de abajo.
function encuadrar() {
  const r = $('#panel').getBoundingClientRect()
  if (innerWidth < 760) barrio.encuadrar(0, innerHeight - r.top)
  else barrio.encuadrar(r.right, 0)
}
addEventListener('resize', encuadrar)

$('#atras').onclick = () => ir(actual - 1)
$('#adelante').onclick = () => ir(actual + 1)
addEventListener('keydown', e => {
  if (e.target.matches('input')) return
  if (['ArrowRight', 'PageDown'].includes(e.key)) { e.preventDefault(); ir(actual + 1) }
  if (['ArrowLeft', 'PageUp'].includes(e.key)) { e.preventDefault(); ir(actual - 1) }
})

ir((parseInt(location.hash.slice(1)) || 1) - 1)
