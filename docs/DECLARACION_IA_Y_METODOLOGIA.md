# Declaración de Uso de IA, Fuentes y Metodología

**Reto:** Hackatón Innóvate Grupo EPM 2026 — Índice de Comportamiento Energético (ICE)  
**Solución:** EPM Smart Energy (ICE)

---

## 1. Declaración de Uso de Inteligencia Artificial (T&C)

En cumplimiento de las reglas de transparencia de la Hackatón Innóvate Grupo EPM 2026, declaramos que se utilizó asistencia de herramientas de IA generativa como copiloto técnico en las siguientes actividades:

- **Ingeniería de software y arquitectura:** refactorización del código hacia arquitectura en capas (`src/epm_ice/`), implementación de persistencia SQLAlchemy (SQLite escalable a PostgreSQL/TimescaleDB), endpoints REST en FastAPI y componentes React/TypeScript.
- **Auditoría de calidad de datos:** verificación programática que permitió detectar y corregir la triplicación (`3×`) de registros en `facturas.csv -> concepts` (validada contra `payment_value`) y el filtrado de lecturas con voltaje `va == 0` para no sesgar los indicadores de red.
- **Pruebas automatizadas y documentación:** generación de suite `pytest` con datos sintéticos y documentación técnica.

**Verificación humana y rigor técnico:** Todas las reglas de negocio, ponderaciones normativas (UPME / CREG 015), fórmulas del ICE, conservación exacta del NILM (error `< 1e-12 kWh`), métricas de backtest temporal (`WAPE 13.7%`) y proyecciones de El Niño (`18.28 GWh/año`, `5.41 MW`) fueron ejecutadas, auditadas y verificadas directamente sobre los datos reales suministrados por EPM.

---

## 2. Fuentes de Datos y Cumplimiento de Privacidad

- **Datos utilizados:** Exclusivamente los conjuntos de datos oficiales entregados en la plataforma de la hackatón (`consumos.csv`, `facturas.csv`, `dias_mora.csv`, `fecha_pago.csv`, `cuentas.csv` y `portafolio.csv`). No se consumieron APIs externas de EPM.
- **Referencias normativas públicas:** Umbrales de consumo de subsistencia UPME y factor de potencia regulatorio CREG 015 para calibrar escalas normativas absolutas (escalables a millones de clientes sin recalibrar percentiles relativos).
- **Protección de datos confidenciales:** Ningún archivo crudo de `datos/`, `datos-reto.zip` ni la base de datos local (`*.db`) se sube a GitHub (excluidos explícitamente en `.gitignore`). El repositorio contiene únicamente código fuente, pruebas con datos sintéticos, metodología y resultados agregados.
