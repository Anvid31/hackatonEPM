import { defineConfig } from 'vite'
import { viteSingleFile } from 'vite-plugin-singlefile'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

// Los datos de EPM se leen de salidas/ (ignorada por git) solo al compilar.
// Nunca se copian a este proyecto: quedan dentro del HTML final, que también vive en salidas/.
const SALIDAS = resolve(import.meta.dirname, '../salidas')

function csv(file) {
  const text = readFileSync(resolve(SALIDAS, file), 'utf8').trim()
  const rows = []
  let row = [], field = '', quoted = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { field += '"'; i++ }
      else if (c === '"') quoted = false
      else field += c
    } else if (c === '"') quoted = true
    else if (c === ',') { row.push(field); field = '' }
    else if (c === '\n') { row.push(field); rows.push(row); row = []; field = '' }
    else if (c !== '\r') field += c
  }
  row.push(field); rows.push(row)
  const [head, ...body] = rows
  return body.map(r => Object.fromEntries(head.map((h, i) => {
    const v = r[i]
    return [h, v !== '' && !isNaN(v) ? Number(v) : v]
  })))
}

function datos() {
  const id = 'virtual:datos'
  return {
    name: 'datos-epm',
    resolveId: s => (s === id ? '\0' + id : null),
    load(s) {
      if (s !== '\0' + id) return null
      const d = {
        hogares: csv('dashboard/ice_hogares.csv'),
        productos: csv('dashboard/fichas_productos.csv'),
        red: csv('dashboard/red_fragilidad.csv'),
        curva: csv('dashboard/curva_horaria.csv'),
        nino: JSON.parse(readFileSync(resolve(SALIDAS, 'aporte_nino.json'), 'utf8')),
      }
      return `export default ${JSON.stringify(d)}`
    },
  }
}

export default defineConfig({
  plugins: [datos(), viteSingleFile()],
  build: {
    outDir: resolve(SALIDAS, 'presentacion'),
    emptyOutDir: true,
    assetsInlineLimit: 100_000_000,
  },
})
