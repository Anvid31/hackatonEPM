# Hackatón Innóvate Grupo EPM 2026 · Índice de Comportamiento Energético (ICE)

Equipo: David Mendoza · Gallego

## Puesta en marcha
```bash
git clone <url-del-repo> && cd hackaton-epm-ice
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
nbstripout --install          # quita las salidas del notebook en cada commit (así no se suben datos)
jupyter lab                   # o abrir ICE_EPM_base.ipynb en VS Code
```

## Revisar los datos (local)
```bash
python perfil_datos.py data/     # genera perfil_datos.md: solo estructura, sin filas ni identificadores
```
Revisen `perfil_datos.md` antes de compartirlo con cualquier persona o servicio.

## Datos (reglas de los T&C, §13)
- Cada integrante descarga los datos del canal oficial a `data/` (carpeta ignorada por git).
- **Los datos de EPM no se suben a ningún servicio externo**: ni a este repositorio, ni a IA en la nube, Colab, Drive o dashboards web.
- `salidas/` (tablas, gráficos, `dashboard_ICE.html`) también está ignorada: contiene resultados por hogar.
- En el notebook: `USAR_SINTETICOS = False` y ajustar `RUTAS` y `MAPEO_COLUMNAS` (sección 0).

## Presentación interactiva (3D)
Un barrio 3D con los 22 hogares, contado en 7 escenas para público no técnico (three.js + Motion).
```bash
# Primero correr el notebook completo: genera salidas/dashboard/*.csv y salidas/aporte_nino.json
cd presentacion && npm install && npm run build
# Abrir salidas/presentacion/index.html con doble clic: un solo archivo, funciona sin internet
```
Teclas: ← → para cambiar de escena. Clic en una casa abre la ficha de ese hogar.
Los datos se leen al compilar y solo quedan dentro del HTML en `salidas/` (ignorada por git).

## Trabajo en vivo
- VS Code + extensión **Live Share**: el anfitrión inicia la sesión y comparte el link. `.vsls.json` excluye `data/` y `salidas/` de la sesión.
- Notas y decisiones: bitácora compartida del equipo (link en el chat del equipo).
- Commits pequeños; `git pull` antes de empezar cada bloque.

## Declaración de uso de IA
La plantilla del notebook se preparó con ayuda de Claude (Anthropic) usando solo datos sintéticos. Ver la sección "Declaración de uso de IA" dentro del notebook.

## Pipeline modular y Dashboard Interactivo (`src/` y `scripts/`)
Con los CSV oficiales descargados localmente en `datos/` (y `portafolio.csv` en la raíz, todos ignorados por git):
```bash
python -m scripts.ejecutar_pipeline   # Ejecuta ETL (con deduplicación 3x), NILM híbrido, ICE, El Niño, Ridge Forecast y Recomendador
python scripts/generar_dashboard.py   # Genera dashboard_ice_epm.html (Analista EPM + Portal Cliente)
python scripts/generar_guia_datos.py  # Genera guia_datos_epm.html (guía pedagógica local)
python scripts/generar_notebook.py    # Regenera notebooks/analisis_ice_epm.ipynb
```
