import { defineConfig } from 'vite'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

// Lee directamente los resultados agregados de ../outputs/ para garantizar cifras 100% unificadas con la App.
const OUTPUTS = resolve(import.meta.dirname, '../outputs')

function parseCsv(file) {
  const text = readFileSync(resolve(OUTPUTS, file), 'utf8').trim()
  const rows = []
  let row = []
  let field = ''
  let quoted = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') {
        field += '"'
        i++
      } else if (c === '"') {
        quoted = false
      } else {
        field += c
      }
    } else if (c === '"') {
      quoted = true
    } else if (c === ',') {
      row.push(field)
      field = ''
    } else if (c === '\n') {
      row.push(field)
      rows.push(row)
      row = []
      field = ''
    } else if (c !== '\r') {
      field += c
    }
  }
  row.push(field)
  rows.push(row)
  const [head, ...body] = rows
  return body.map((r) =>
    Object.fromEntries(
      head.map((h, i) => {
        const v = r[i] ?? ''
        return [h, v !== '' && !Number.isNaN(Number(v)) ? Number(v) : v]
      })
    )
  )
}

function datosPlugin() {
  const id = 'virtual:datos'
  return {
    name: 'epm-outputs-datos',
    resolveId: (s) => (s === id ? '\0' + id : null),
    load(s) {
      if (s !== '\0' + id) return null

      const tabla = parseCsv('tabla_ice_22_hogares.csv')
      const curvasRaw = parseCsv('curvas_horarias_22_hogares.csv')
      const nino = JSON.parse(readFileSync(resolve(OUTPUTS, 'resumen_el_nino.json'), 'utf8'))
      const forecast = JSON.parse(readFileSync(resolve(OUTPUTS, 'resumen_forecast.json'), 'utf8'))
      const nuevosNegocios = JSON.parse(readFileSync(resolve(OUTPUTS, 'nuevos_negocios.json'), 'utf8'))

      const curvaPorHogar = Object.fromEntries(
        curvasRaw.map((r) => [
          r.id_service,
          Array.from({ length: 24 }, (_, h) => Number(r[String(h)] ?? 0)),
        ])
      )

      const hogares = tabla.map((r) => ({
        id_hogar: r.id_service,
        ICE: Number(r.ICE),
        segmento_energetico: `${r.calificacion_letra} · ${r.categoria_ice}`,
        arquetipo: r.arquetipo,
        tipo_conexion: r.tipo_conexion,
        cons_diario_prom: Number(r.cons_diario_prom),
        pct_punta: Number(r.pct_punta),
        ahorro_total_kwh_anio: Number(r.ahorro_total_kwh_anio),
        producto_principal: r.producto_principal,
        curva_24h: curvaPorHogar[r.id_service] ?? Array(24).fill(0),
      }))

      // Agrupar en 2 circuitos visuales según tipo de conexión para el barrio 3D
      const sortedFrag = [...tabla].sort(
        (a, b) => Number(b.fragilidad_red_score) - Number(a.fragilidad_red_score)
      )
      const prioMap = Object.fromEntries(sortedFrag.map((r, idx) => [r.id_service, idx + 1]))
      const red = tabla.map((r) => ({
        id_hogar: r.id_service,
        circuito: r.tipo_conexion === 'Monofásica 220V' ? 'Circuito A' : 'Circuito B',
        prioridad: prioMap[r.id_service] ?? 99,
      }))

      const payload = { hogares, red, nino, forecast, nuevosNegocios }
      return `export default ${JSON.stringify(payload)}`
    },
  }
}

export default defineConfig({
  plugins: [datosPlugin()],
  server: {
    host: '127.0.0.1',
    port: 4174,
  },
})
