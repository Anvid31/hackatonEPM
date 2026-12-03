# Complemento del Pitch — Lo que no cabe en 3 minutos

Material recortado de [`GUION_PITCH_3MIN.md`](GUION_PITCH_3MIN.md). Sirve para la ronda de preguntas del jurado, el documento de entrega y el README. No se lee en el pitch.

---

## 1. Por qué se recortó el guion original

- El guion original tenía **~424 palabras habladas** (no ~385). A un ritmo claro de 140–150 palabras/min son **2:50–3:00 min solo de voz**.
- A eso se suman 5 cambios de voz, 4 cambios entre la Presentación 3D y la App y un login en vivo: el pitch pasaba de **3:00**.
- El guion nuevo tiene **~330 palabras** (~2:25 de voz) y deja ~20 s de margen.
- Las cifras se redondean al hablar ("unos 4.000", "más de 18", "5,4"). Las cifras exactas están abajo para quien pregunte.

---

## 2. Cifras exactas (para responder al jurado)

| Dato | Valor exacto | Cómo se dice en el pitch |
| :--- | :--- | :--- |
| Ahorro en los 22 hogares (−15% consumo base, 20% fuera de hora punta) | **4.021 kWh/año** | "unos 4.000 kilovatios hora al año" |
| Escalado a 100.000 hogares estrato 1–3 | **18,28 GWh/año** | "más de 18 gigavatios hora al año" |
| Potencia evitada en hora punta (escalado) | **5,41 MW** | "5,4 megavatios" |
| Error del pronóstico diario (backtest temporal, últimos 30 días reales) | **WAPE 13,7%** | "menos del 14% de error" |
| Coherencia de la desagregación por usos (NILM) | error **< 1e-12 kWh** | No se menciona |

> **Verificado (2026-12-02):** las cuatro cifras salen del proceso de cálculo con los datos reales (`outputs/resumen_el_nino.json` y `outputs/resumen_forecast.json`). Los valores están respaldados en [`DECLARACION_IA_Y_METODOLOGIA.md`](DECLARACION_IA_Y_METODOLOGIA.md).

---

## 3. Detalle técnico recortado

### Desagregación por usos (NILM)
- Se estima **cuándo** y **en qué tipo de uso** se consume sin sensores extra, solo con las lecturas horarias del medidor. Es una estimación con nivel de confianza, no una medición por aparato.
- Usos estimados: carga continua (nevera), duchas eléctricas en la mañana, lavadoras en el día, iluminación nocturna y generación solar.
- La suma de los usos coincide con el consumo medido (error < 1e-12 kWh).

### Índice ICE (0–100)
- Cinco componentes: consumo base, concentración en hora punta (6–9 p. m.), calidad eléctrica (energía reactiva / factor de potencia), puntualidad de pago y estabilidad.
- Escalas calibradas con referencias normativas públicas: **consumo de subsistencia UPME** y **factor de potencia CREG 015**. Al usar umbrales absolutos y no percentiles, el ICE escala a millones de clientes sin recalibrar.

### Portal del cliente
- Acceso con cuenta propia por hogar; cada hogar ve solo su información (control de acceso por hogar).
- Secciones: Resumen (ICE y comparación con vecinos similares), Mi Consumo (horas y aparatos), Mi Factura (desglose en pesos), Plan de Ahorro (simulador anual y oferta recomendada).
- Recomendación automática del producto ideal del **portafolio actual de EPM** para cada hogar.

### Vista del analista EPM
- Centro de Mando: mapa ICE vs consumo y alertas prioritarias (mora, picos inusuales, energía reactiva).
- Ficha individual de cada cliente en un clic.
- Red y Pronóstico: curva real vs predicha, validada sobre los últimos 30 días reales.

### Nuevos negocios propuestos
- **Bono Reactiva Cero**
- **Prepago Inteligente con Alerta El Niño**
- **Comunidad Solar Barrial**

### Arquitectura
- Backend FastAPI, base de datos PostgreSQL (SQLite en local), frontend React/TypeScript.
- Despliegue con Docker en 3 contenedores.
- Pruebas automáticas con `pytest` sobre datos sintéticos.

### Calidad de datos
- Se detectó y corrigió la triplicación (3×) de registros en `facturas.csv` (concepts), validada contra `payment_value`.
- Se filtraron lecturas con voltaje `va == 0` para no sesgar los indicadores de red.

### Privacidad
- Solo se usaron los datos oficiales de la hackatón. No se consumieron APIs externas de EPM.
- Ningún dato crudo ni base de datos local se sube al repositorio.

---

## 4. Preguntas probables del jurado (respuestas cortas)

- **¿Cómo saben qué aparato consume si no hay sensores?**
  No identificamos aparatos: con una lectura por hora eso no es posible. Estimamos el tipo de uso probable con el consumo base de madrugada, el reparto por franjas horarias y señales que el medidor sí registra (energía reactiva, factor de potencia, inyección solar). Cada resultado lleva un nivel de confianza; solo el solar está confirmado, porque se mide. Validarlo con submedición es el siguiente paso.

- **¿El ICE funciona con más hogares o solo con estos 22?**
  Usa umbrales normativos fijos (UPME y CREG 015), no comparaciones relativas. Se aplica igual a millones de clientes.

- **¿Qué tan confiable es el pronóstico?**
  WAPE de 13,7% en un backtest temporal sobre los últimos 30 días reales.

- **¿De dónde salen los 18,28 GWh?**
  Del simulador: −15% de consumo base y 20% de consumo movido fuera de la hora punta, escalado de los 22 hogares a 100.000 hogares estrato 1–3.

- **¿Y la privacidad de los clientes?**
  Cada hogar solo ve sus datos. Los datos crudos no salen del entorno de la hackatón ni se publican.

- **¿Usaron IA?**
  Sí, como copiloto técnico. Las reglas de negocio, fórmulas y cifras se verificaron a mano sobre los datos reales. Ver [`DECLARACION_IA_Y_METODOLOGIA.md`](DECLARACION_IA_Y_METODOLOGIA.md).

---

## 5. Notas de ensayo

- Abrir antes del pitch: Presentación 3D, pestaña de la App como hogar y pestaña de la App como analista.
- Cronometrar 2 ensayos completos. Si pasa de 2:50, recortar primero la lista de aparatos del bloque 2.
- Decir las cifras despacio: son lo que el jurado recuerda.
