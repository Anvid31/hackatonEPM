import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js'
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js'
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js'
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js'
import { animate } from 'motion'

// Barrio 3D: una casa por hogar, agrupadas por el circuito que inferimos del voltaje.
// Cada modo fija "objetivos" (color, brillo, altura); el bucle de render se acerca a ellos suavemente.

export const COLOR_CAT = { D: '#f87171', C: '#fb923c', B: '#34d399', A: '#10b981' }
const C = c => new THREE.Color(c)
// Cielo: [arriba, horizonte] de noche y de día. Las montañas del valle y sus luces cambian con él.
const CIELO = { noche: [C('#050a17'), C('#2b2752')], dia: [C('#1d4f8c'), C('#7fb0dc')] }
const MONTE = { noche: [C('#0b1326'), C('#141d36')], dia: [C('#2c4a6e'), C('#3d6189')] }
const CALIDO = C('#fde68a'), APAGADO = C('#1f2937')
const CIRCUITO = { 'Circuito A': C('#60a5fa'), 'Circuito B': C('#a78bfa') }
// Fachadas de barrio antioqueño, apagadas para la noche
const FACHADAS = ['#c8a27c', '#8fb3c9', '#d8c39a', '#a3b899', '#c98f86', '#b3a2cf', '#e0b56e', '#9fc2b4'].map(C)

// Números pseudoaleatorios repetibles: el barrio sale igual en cada carga
let semilla = 7
const azar = () => ((semilla = (semilla * 16807) % 2147483647) - 1) / 2147483646

// Textura de halo (luna, faroles)
function halo() {
  const c = document.createElement('canvas'); c.width = c.height = 128
  const g = c.getContext('2d'), r = g.createRadialGradient(64, 64, 0, 64, 64, 64)
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.25, 'rgba(255,255,255,.55)'); r.addColorStop(1, 'rgba(255,255,255,0)')
  g.fillStyle = r; g.fillRect(0, 0, 128, 128)
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace
  return t
}

// Tres modelos de casa: [ancho, alto, fondo, pisos]
const MODELOS = [[1.8, 1.4, 1.8, 1], [1.6, 2.3, 1.7, 2], [2.1, 1.3, 1.7, 1]]
function geometrias([w, h, d, pisos]) {
  const cuerpo = new THREE.BoxGeometry(w, h, d); cuerpo.translate(0, h / 2, 0)
  // Techo a dos aguas con el frontón hacia la calle
  const forma = new THREE.Shape([new THREE.Vector2(-w / 2 - .18, 0), new THREE.Vector2(w / 2 + .18, 0), new THREE.Vector2(0, .85)])
  const techo = new THREE.ExtrudeGeometry(forma, { depth: d + .3, bevelEnabled: false })
  techo.translate(0, h, -(d + .3) / 2)
  // Ventanas al frente y a los lados, en una sola malla para cambiar su color de una vez
  const v = []
  const plano = (x, y, z, ry = 0) => { const p = new THREE.PlaneGeometry(.42, .42); p.rotateY(ry); p.translate(x, y, z); v.push(p) }
  const pisosY = pisos === 2 ? [.75, 1.75] : [.8]
  pisosY.forEach((y, i) => {
    if (pisos === 2 && i === 0) plano(w * .25, y, d / 2 + .01)
    else { plano(-w * .3, y, d / 2 + .01); plano(w * .3, y, d / 2 + .01) }
    plano(w / 2 + .01, y, 0, Math.PI / 2); plano(-w / 2 - .01, y, 0, -Math.PI / 2)
  })
  const puerta = new THREE.PlaneGeometry(.4, .72); puerta.translate(pisos === 2 ? -w * .22 : 0, .36, d / 2 + .012)
  return { cuerpo, techo, ventana: mergeGeometries(v), puerta, alto: h + .85 }
}

export function crearBarrio(canvas, hogares, red, quieto) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true })
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
  const escena = new THREE.Scene()
  escena.fog = new THREE.Fog(CIELO.noche[1].clone(), 60, 150)
  const camara = new THREE.PerspectiveCamera(42, 1, 0.1, 400)
  const mira = new THREE.Vector3(0, 0, 0)
  camara.position.set(26, 22, 30)

  const cielo = new THREE.HemisphereLight('#bcd4ff', '#1a1430', 0.6)
  const luna = new THREE.DirectionalLight('#d7e2ff', 1.3)
  luna.position.set(-12, 20, -10)
  escena.add(cielo, luna)

  // --- Fondo: cielo en degradé, luna, estrellas y las laderas del valle con sus luces ---
  const uCielo = { arriba: { value: CIELO.noche[0].clone() }, horizonte: { value: CIELO.noche[1].clone() } }
  escena.add(new THREE.Mesh(new THREE.SphereGeometry(180, 32, 16), new THREE.ShaderMaterial({
    uniforms: uCielo, side: THREE.BackSide, depthWrite: false,
    vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'uniform vec3 arriba, horizonte; varying vec3 vP; void main(){ gl_FragColor = vec4(mix(horizonte, arriba, pow(clamp(vP.y, 0., 1.), .55)), 1.);\n#include <colorspace_fragment>\n}',
  })))

  const texHalo = halo()
  const matLuna = new THREE.SpriteMaterial({ map: texHalo, color: '#fff4d6', fog: false, depthWrite: false })
  const sLuna = new THREE.Sprite(matLuna); sLuna.position.set(-70, 62, -120); sLuna.scale.setScalar(26)
  const disco = new THREE.Sprite(new THREE.SpriteMaterial({ color: '#fffbea', fog: false, map: texHalo, alphaTest: .55 }))
  disco.position.copy(sLuna.position); disco.scale.setScalar(9)
  escena.add(sLuna, disco)

  const estrellas = new THREE.BufferGeometry()
  const pos = []
  for (let i = 0; i < 900; i++) {
    const a = azar() * Math.PI * 2, e = .12 + azar() * 1.3
    pos.push(Math.cos(a) * Math.cos(e) * 170, Math.sin(e) * 170, Math.sin(a) * Math.cos(e) * 170)
  }
  estrellas.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3))
  const matEstrellas = new THREE.PointsMaterial({ color: '#ffffff', size: 1.6, sizeAttenuation: false, transparent: true, fog: false })
  escena.add(new THREE.Points(estrellas, matEstrellas))

  // Dos cordilleras: la lejana más alta y oscura, la cercana con las luces de las casas en la ladera
  const matMontes = []
  const luces = [], colLuces = []
  ;[[150, 30, 9, 0], [118, 18, 5, 1]].forEach(([R, alto, fase, capa]) => {
    const n = 220, alturaEn = a => alto * (.45 + .3 * Math.sin(2 * a + fase) + .15 * Math.sin(5 * a + fase * 2) + .1 * Math.sin(13 * a))
    const p = [], idx = []
    for (let i = 0; i <= n; i++) {
      const a = i / n * Math.PI * 2, h = alturaEn(a)
      p.push(Math.cos(a) * R, -2, Math.sin(a) * R, Math.cos(a) * (R - 8), h, Math.sin(a) * (R - 8))
      if (i < n) idx.push(2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 1, 2 * i + 3, 2 * i + 2)
    }
    const g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(idx)
    const m = new THREE.MeshBasicMaterial({ color: MONTE.noche[capa].clone(), fog: false, side: THREE.DoubleSide })
    matMontes.push(m)
    escena.add(new THREE.Mesh(g, m))
    if (capa === 1) for (let k = 0; k < 1400; k++) {
      const a = azar() * Math.PI * 2, u = Math.pow(azar(), 1.6) * .85, r = R - 8 * u - .6
      luces.push(Math.cos(a) * r, -2 + (alturaEn(a) + 2) * u, Math.sin(a) * r)
      const c = azar() < .8 ? C('#ffc979') : C('#d6e6ff'); c.multiplyScalar(.75 + azar() * .25)
      colLuces.push(c.r, c.g, c.b)
    }
  })
  const geoLuces = new THREE.BufferGeometry()
  geoLuces.setAttribute('position', new THREE.Float32BufferAttribute(luces, 3))
  geoLuces.setAttribute('color', new THREE.Float32BufferAttribute(colLuces, 3))
  const matLuces = new THREE.PointsMaterial({ size: 2.5, sizeAttenuation: false, vertexColors: true, transparent: true, fog: false })
  escena.add(new THREE.Points(geoLuces, matLuces))

  // --- Suelo, calles, andenes, faroles y árboles ---
  const suelo = new THREE.Mesh(new THREE.PlaneGeometry(260, 260), new THREE.MeshStandardMaterial({ color: '#122421', roughness: 1 }))
  suelo.rotation.x = -Math.PI / 2
  escena.add(suelo)

  const circuitoDe = Object.fromEntries(red.map(r => [r.id_hogar, r]))
  const filas = { 'Circuito A': [], 'Circuito B': [] }
  for (const h of hogares) (filas[circuitoDe[h.id_hogar]?.circuito] ?? filas['Circuito B']).push(h)
  const largo = Math.max(...Object.values(filas).map(l => l.length)) * 3.2 + 14

  const matAsfalto = new THREE.MeshStandardMaterial({ color: '#1b2233', roughness: .9 })
  const matAnden = new THREE.MeshStandardMaterial({ color: '#3a4255', roughness: 1 })
  const matRaya = new THREE.MeshBasicMaterial({ color: '#c9a64a' })
  const matLote = new THREE.MeshStandardMaterial({ color: '#1d3a2e', roughness: 1 })
  const matPoste = new THREE.MeshStandardMaterial({ color: '#4b5563' })
  const matBombillo = new THREE.MeshBasicMaterial({ color: '#ffe7b0' })
  const matCharco = new THREE.MeshBasicMaterial({ map: texHalo, color: '#ffb766', transparent: true, opacity: .22, blending: THREE.AdditiveBlending, depthWrite: false })
  const geoPoste = new THREE.CylinderGeometry(.06, .08, 2.8, 8); geoPoste.translate(0, 1.4, 0)
  const geoBombillo = new THREE.SphereGeometry(.16, 12, 8)
  const geoCharco = new THREE.PlaneGeometry(3.6, 3.6); geoCharco.rotateX(-Math.PI / 2)
  const geoRaya = new THREE.PlaneGeometry(1.1, .1); geoRaya.rotateX(-Math.PI / 2)

  for (const zc of [-3.3, 8.7]) {
    const calle = new THREE.Mesh(new THREE.BoxGeometry(largo, .04, 2.6), matAsfalto)
    calle.position.set(0, .02, zc)
    const anden = new THREE.Mesh(new THREE.BoxGeometry(largo, .1, .7), matAnden)
    anden.position.set(0, .05, zc - 1.65)
    escena.add(calle, anden)
    for (let x = -largo / 2 + 1; x < largo / 2; x += 2.2) {
      const r = new THREE.Mesh(geoRaya, matRaya); r.position.set(x, .05, zc); escena.add(r)
    }
    for (let x = -largo / 2 + 4; x < largo / 2 - 2; x += 6.4) {
      const poste = new THREE.Mesh(geoPoste, matPoste); poste.position.set(x, 0, zc - 1.55)
      const b = new THREE.Mesh(geoBombillo, matBombillo); b.position.set(x, 2.85, zc - 1.55)
      const ch = new THREE.Mesh(geoCharco, matCharco); ch.position.set(x, .06, zc - .9)
      escena.add(poste, b, ch)
    }
  }

  const geoTronco = new THREE.CylinderGeometry(.1, .14, .9, 6); geoTronco.translate(0, .45, 0)
  const geoCopa = new THREE.IcosahedronGeometry(.75, 0)
  const matTronco = new THREE.MeshStandardMaterial({ color: '#4a3424' })
  const matCopas = ['#1f5a3f', '#2a6b45', '#1b4d3a'].map(c => new THREE.MeshStandardMaterial({ color: c, flatShading: true }))
  function arbol(x, z) {
    const s = .8 + azar() * .6
    const t = new THREE.Mesh(geoTronco, matTronco), c = new THREE.Mesh(geoCopa, matCopas[Math.floor(azar() * 3)])
    t.position.set(x, 0, z); t.scale.setScalar(s)
    c.position.set(x, 1.25 * s, z); c.scale.set(s, s * 1.2, s); c.rotation.y = azar() * 3
    escena.add(t, c)
  }
  for (let x = -largo / 2; x < largo / 2; x += 2.4 + azar() * 2) arbol(x, -10.5 - azar() * 3)
  for (let i = 0; i < 26; i++) {
    const lado = azar() < .5 ? -1 : 1
    arbol(lado * (largo / 2 + 1 + azar() * 10), -14 + azar() * 28)
  }

  // --- Casas ---
  const geos = MODELOS.map(geometrias)
  const geoChimenea = new THREE.BoxGeometry(.25, .6, .25)
  const geoLote = new THREE.BoxGeometry(2.9, .08, 2.9)
  const matTechos = ['#8a3b2a', '#7a4a3a', '#5b4a63'].map(c => new THREE.MeshStandardMaterial({ color: c, roughness: .85 }))
  const matPuerta = new THREE.MeshStandardMaterial({ color: '#5b3a29' })
  const geoColumna = new THREE.CylinderGeometry(.45, .45, 1, 24); geoColumna.translate(0, .5, 0)
  const geoAnillo = new THREE.RingGeometry(1.6, 1.9, 40); geoAnillo.rotateX(-Math.PI / 2)
  const casas = new Map()
  const cables = new THREE.Group()
  const matCable = new THREE.LineBasicMaterial({ transparent: true, opacity: 0 })

  Object.entries(filas).forEach(([circ, lista], fila) => {
    const z = fila === 0 ? -7 : 5
    // Poste con transformador del circuito
    const xt = -((lista.length - 1) * 3.2) / 2 - 4
    const poste = new THREE.Mesh(new THREE.CylinderGeometry(.12, .15, 4.2, 8), matPoste)
    poste.position.set(xt, 2.1, z)
    const trafo = new THREE.Mesh(new THREE.CylinderGeometry(.42, .42, 1, 16), new THREE.MeshStandardMaterial({ color: '#334155', emissive: CIRCUITO[circ], emissiveIntensity: .5 }))
    trafo.position.set(xt + .45, 3.2, z)
    escena.add(poste, trafo)

    lista.forEach((h, i) => {
      const n = fila * 31 + i
      const geo = geos[n % 3], base = FACHADAS[(n * 5) % FACHADAS.length].clone()
      const g = new THREE.Group()
      g.position.set(-((lista.length - 1) * 3.2) / 2 + i * 3.2, 0, z)
      const lote = new THREE.Mesh(geoLote, matLote); lote.position.y = .04
      const cuerpo = new THREE.Mesh(geo.cuerpo, new THREE.MeshStandardMaterial({ color: base.clone(), roughness: .9 }))
      const techo = new THREE.Mesh(geo.techo, matTechos[n % 3])
      const ventana = new THREE.Mesh(geo.ventana, new THREE.MeshBasicMaterial({ color: CALIDO.clone() }))
      const puerta = new THREE.Mesh(geo.puerta, matPuerta)
      for (const m of [cuerpo, techo, ventana, puerta]) m.position.y = .08
      g.add(lote, cuerpo, techo, ventana, puerta)
      if (n % 4 === 1) {
        const ch = new THREE.Mesh(geoChimenea, matTechos[2]); ch.position.set(.4, geo.alto - .2, -.3); g.add(ch)
      }
      const columna = new THREE.Mesh(geoColumna, new THREE.MeshStandardMaterial({ color: '#34d399', emissive: '#34d399', emissiveIntensity: .8, transparent: true, opacity: .95, fog: false }))
      columna.position.y = geo.alto + .35
      columna.scale.y = .001
      const anillo = new THREE.Mesh(geoAnillo, new THREE.MeshBasicMaterial({ color: '#f87171', transparent: true, opacity: 0, side: THREE.DoubleSide }))
      anillo.position.y = .12
      g.add(columna, anillo)
      escena.add(g)
      for (const m of [cuerpo, techo, ventana, puerta, columna]) m.userData.id = h.id_hogar

      const linea = new THREE.Line(new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(xt, 3.9, z), new THREE.Vector3(g.position.x, geo.alto - .3, z + .2)]), matCable.clone())
      linea.material.color = CIRCUITO[circ]
      cables.add(linea)

      casas.set(h.id_hogar, {
        h, g, cuerpo, techo, ventana, puerta, columna, anillo, linea, base,
        obj: { cuerpo: base.clone(), ventana: CALIDO.clone(), columna: new THREE.Color('#34d399'), alto: .001, anillo: 0, cable: 0, escala: 1 },
      })
    })
  })
  escena.add(cables)

  // --- Posproceso: brillo suave en ventanas, faroles, luces del valle y columnas ---
  const composer = new EffectComposer(renderer)
  composer.addPass(new RenderPass(escena, camara))
  const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), .6, .55, .72)
  composer.addPass(bloom)
  composer.addPass(new OutputPass())

  // --- Estado global ---
  const obj = { dia: 0, luz: .9, orbita: true }
  let dia = 0
  let viaje = []

  function mover(p, m, dur = 1.6) {
    viaje.forEach(a => a.stop())
    if (quieto) { camara.position.set(...p); mira.set(...m); return }
    const o = { ease: [0.22, 1, 0.36, 1], duration: dur }
    viaje = [animate(camara.position, { x: p[0], y: p[1], z: p[2] }, o), animate(mira, { x: m[0], y: m[1], z: m[2] }, o)]
  }

  const api = {
    casas,
    modo(m, opc = {}) {
      obj.orbita = m === 'portada' || m === 'limites'
      obj.dia = 0; obj.luz = .9
      for (const c of casas.values()) {
        const cat = c.h.segmento_energetico[0]
        Object.assign(c.obj, { alto: .001, anillo: 0, cable: 0, escala: 1 })
        c.obj.cuerpo.copy(c.base)
        c.obj.ventana.copy(CALIDO)
        c.obj.columna.set(COLOR_CAT[cat])
        if (m === 'ice') { c.obj.alto = c.h.ICE / 8; c.obj.cuerpo.multiplyScalar(.55) }
        if (m === 'hogar') {
          const yo = c.h.id_hogar === opc.id
          c.obj.alto = yo ? c.h.ICE / 8 : .001
          if (!yo) c.obj.cuerpo.multiplyScalar(.3)
          c.obj.ventana.copy(yo ? CALIDO : APAGADO)
          c.obj.escala = yo ? 1.15 : 1
        }
        if (m === 'red') {
          const r = circuitoDe[c.h.id_hogar]
          c.obj.cuerpo.copy(CIRCUITO[r?.circuito] ?? APAGADO).multiplyScalar(.55)
          c.obj.cable = .8
          c.obj.anillo = r && r.prioridad <= 3 ? 1 : 0
        }
        if (m === 'nino') {
          c.obj.ventana.set('#34d399')
          c.obj.cuerpo.lerp(C('#1f3b36'), .7)
        }
      }
      const vistas = {
        portada: [[26, 22, 30], [0, 0, 0]],
        dia: [[0, 16, 30], [0, 0, -1]],
        ice: [[0, 21, 36], [0, 3, -1]],
        red: [[0, 48, 32], [0, 0, -1]],
        nino: [[8, 20, 30], [0, 1, -1]],
        limites: [[26, 22, 30], [0, 0, 0]],
      }
      if (m === 'hogar') return api.enfocar(opc.id)
      mover(...(vistas[m] ?? vistas.portada))
    },
    enfocar(id) {
      const c = casas.get(id)
      if (!c) return
      const p = c.g.position
      mover([p.x + 11, 13, p.z + 20], [p.x, 5, p.z], 1.3)
    },
    // Hora del día: brillo de ventanas según el consumo de su tipo de hogar a esa hora
    hora(h, consumo) {
      const luz = Math.max(0, Math.sin(((h - 6) / 12) * Math.PI))
      obj.dia = luz
      obj.luz = .35 + luz * .9
      for (const c of casas.values()) {
        const k = consumo(c.h, h)
        c.obj.ventana.copy(APAGADO).lerp(CALIDO, k)
        if (h >= 18 && h < 21) c.obj.ventana.lerp(new THREE.Color('#fbbf24'), .5)
      }
    },
    alClic: () => {},
    alPasar: () => {},
  }

  // --- Interacción: pasar el mouse muestra el hogar, clic lo abre ---
  const ray = new THREE.Raycaster(), puntero = new THREE.Vector2()
  const mallas = [...casas.values()].flatMap(c => [c.cuerpo, c.techo, c.ventana, c.puerta, c.columna])
  function tocado(e) {
    puntero.set((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1)
    ray.setFromCamera(puntero, camara)
    return ray.intersectObjects(mallas)[0]?.object.userData.id ?? null
  }
  canvas.addEventListener('pointermove', e => {
    const id = tocado(e)
    canvas.style.cursor = id ? 'pointer' : 'default'
    api.alPasar(id && casas.get(id).h, e.clientX, e.clientY)
  })
  canvas.addEventListener('click', e => { const id = tocado(e); if (id) api.alClic(id) })

  // El panel de texto tapa parte de la pantalla: corremos el centro de la imagen al área libre
  let tapado = { x: 0, y: 0 }
  function ajustar() {
    const W = innerWidth, H = innerHeight
    renderer.setSize(W, H, false)
    composer.setPixelRatio(renderer.getPixelRatio())
    composer.setSize(W, H)
    camara.aspect = W / H
    camara.fov = W < 760 ? 58 : 42
    camara.setViewOffset(W, H, -tapado.x / 2, tapado.y / 2, W, H)
    camara.updateProjectionMatrix()
  }
  api.encuadrar = (x, y) => { tapado = { x, y }; ajustar() }
  addEventListener('resize', ajustar)
  ajustar()

  const reloj = new THREE.Timer()
  renderer.setAnimationLoop(() => {
    reloj.update(); const dt = Math.min(reloj.getDelta(), .05), t = reloj.getElapsed()
    const k = quieto ? 1 : 1 - Math.pow(.002, dt) // acercamiento suave independiente de los FPS
    dia += (obj.dia - dia) * k
    uCielo.arriba.value.copy(CIELO.noche[0]).lerp(CIELO.dia[0], dia)
    uCielo.horizonte.value.copy(CIELO.noche[1]).lerp(CIELO.dia[1], dia)
    escena.fog.color.copy(uCielo.horizonte.value)
    matMontes.forEach((m, i) => m.color.copy(MONTE.noche[i]).lerp(MONTE.dia[i], dia))
    matEstrellas.opacity = matLuces.opacity = 1 - dia
    matLuna.opacity = 1 - dia * .7
    cielo.intensity += (obj.luz - cielo.intensity) * k
    for (const c of casas.values()) {
      c.cuerpo.material.color.lerp(c.obj.cuerpo, k)
      c.ventana.material.color.lerp(c.obj.ventana, k)
      c.columna.material.color.lerp(c.obj.columna, k)
      c.columna.material.emissive.copy(c.columna.material.color)
      c.columna.scale.y += (c.obj.alto - c.columna.scale.y) * k
      c.columna.visible = c.columna.scale.y > .01
      const s = c.obj.escala
      c.g.scale.x += (s - c.g.scale.x) * k; c.g.scale.y = c.g.scale.z = c.g.scale.x
      c.linea.material.opacity += (c.obj.cable - c.linea.material.opacity) * k
      const pulso = quieto ? 1 : 1 + Math.sin(t * 3) * .12
      c.anillo.scale.setScalar(pulso)
      c.anillo.material.opacity += (c.obj.anillo * (quieto ? .9 : .6 + Math.sin(t * 3) * .3) - c.anillo.material.opacity) * k
    }
    if (obj.orbita && !quieto) {
      // Órbita lenta: se acerca al punto de la órbita en vez de saltar a él
      const a = t * .05, ko = k * .3
      camara.position.x += (Math.cos(a) * 38 - camara.position.x) * ko
      camara.position.z += (Math.sin(a) * 38 - camara.position.z) * ko
    }
    camara.lookAt(mira)
    composer.render()
  })

  return api
}
