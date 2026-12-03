# EPM Smart Energy ICE — Explicación sencilla

Resumen para entender la solución a grandes rasgos y explicarla en el pitch sin términos técnicos.

## La idea en una frase

**El medidor inteligente ya registra cuánta energía gasta cada casa, hora por hora. Nosotros convertimos esos datos en una "nota" para cada casa y en consejos concretos para ahorrar.**

Es como un **examen médico de la energía del hogar**: el medidor toma los datos, nuestro sistema los interpreta y da un diagnóstico con su receta.

## Con qué datos trabajamos

EPM entregó datos reales de **22 hogares**: el consumo de cada hora durante 18 meses, las facturas y si pagaron a tiempo o con atraso.

## Qué hace el sistema, en 5 pasos

### 1. Descubre en qué se gasta la energía, sin poner aparatos nuevos

El medidor da una lectura por hora. Con eso **no se puede ver cada aparato**, pero sí se puede **estimar** qué tipo de uso es probable, mirando cómo y cuándo gasta la casa:

- Lo que la casa gasta de madrugada, cuando todos duermen, suele ser la nevera y lo que queda en standby.
- Un pico fuerte en la mañana, de tipo resistivo, probablemente es la ducha eléctrica.
- De día, una señal de motor (energía reactiva) sugiere lavadora u otros motores.
- Si la casa le devuelve energía a la red, tiene paneles solares. Esto sí está confirmado, porque el medidor lo mide.

Así estimamos **cuándo** y **en qué tipo de uso** gasta cada casa, con un nivel de confianza para cada resultado. Esta técnica se llama *NILM* (desagregación de cargas no intrusiva), pero no hace falta decir el nombre en el pitch.

### 2. Le pone una nota de 0 a 100 a cada casa: el ICE

ICE significa Índice de Comportamiento Energético. Es como el promedio de un boletín de notas, con 5 materias:

| Qué mide | Peso en la nota | En palabras simples |
| :--- | :--- | :--- |
| Consumo base | 25 % | ¿Gasta mucho aunque no esté haciendo nada? |
| Hora punta (6 a 9 p. m.) | 25 % | ¿Gasta justo cuando toda la ciudad está gastando? |
| Calidad eléctrica | 20 % | ¿Sus aparatos desperdician energía? (eso es la "energía reactiva") |
| Pago | 20 % | ¿Paga a tiempo? |
| Estabilidad y solar | 10 % | ¿Su consumo es parejo? ¿Genera su propia energía? |

### 3. Le muestra a cada familia su diagnóstico en una app

Cada familia entra con su propia cuenta y ve:

- su nota;
- cómo le va frente a vecinos parecidos;
- en qué horas y aparatos se le va la plata;
- cuánto ahorraría cambiando hábitos.

Además, la app le recomienda el producto de EPM que más le sirve.

### 4. Le da a EPM un panel de control

- **Alertas:** quién está atrasado en el pago, quién tiene un consumo raro y quién desperdicia energía.
- **Pronóstico:** cuánta energía se va a gastar cada día. Se probó contra los últimos 30 días reales y se equivocó en promedio un 13,7 %.

### 5. Calcula cuánto ayuda frente a El Niño

El Niño trae sequía, los embalses bajan y la energía escasea. Si cada casa baja un 15 % su consumo base y saca un 20 % de su consumo de la hora punta:

- Los 22 hogares ahorran **4.021 kWh al año**.
- Llevado a 100.000 hogares de estratos 1 a 3, son **18,28 GWh al año**, y la red necesita **5,41 MW menos** en hora punta.

Además, proponemos **3 negocios nuevos para EPM**:

- **Bono Reactiva Cero:** arreglar el desperdicio de energía y pagarlo con lo que se ahorra.
- **Prepago Inteligente con Alerta El Niño:** para hogares con atraso en el pago, con premios por ahorrar en hora punta.
- **Comunidad Solar Barrial:** energía solar compartida por el barrio.

## Lo que hay que recordar

> **"El medidor da datos. Nosotros los convertimos en una nota de 0 a 100 por hogar, en consejos para ahorrar y en alertas para EPM. Y si muchas casas lo aplican, se nota frente a El Niño."**

## Si el jurado pregunta

- **"¿Cómo saben qué aparato es si no hay sensores?"** → "No identificamos aparatos: con una lectura por hora eso no es posible. Lo que hacemos es estimar. Separamos el consumo base de madrugada, repartimos el resto por franjas horarias y usamos señales que el medidor sí registra, como la energía reactiva, el factor de potencia y la inyección solar, para inferir qué tipo de carga es probable. Por eso cada resultado lleva un nivel de confianza. Solo el solar está confirmado, porque se mide. Validarlo con submedición es nuestro siguiente paso."
- **"¿Qué tan preciso es eso?"** → "No lo hemos medido todavía, porque no hay datos de cada aparato para comparar. El siguiente paso es un piloto con submedidores en algunos hogares."
- **"¿Sirve para más hogares?"** → "Sí. La nota se mide con reglas fijas de UPME y la CREG, no comparando entre los 22, así que funciona igual con un millón de hogares."
- **"¿Qué tan bueno es el pronóstico?"** → "Se equivoca en promedio un 13,7 %, probado con 30 días reales."

## Ficha técnica (si el jurado pide detalle)

### Modelos y técnicas

| Pieza | Técnica |
|---|---|
| Desagregación de usos | **NILM heurístico de baja frecuencia**: reparte el consumo por franjas horarias y aplica reglas físicas con umbrales fijos. No usa aprendizaje automático. |
| ICE | **Índice compuesto ponderado** de 5 subíndices en escala 0–100: eficiencia base 25 %, gestión de punta 25 %, calidad eléctrica 20 %, salud de pago 20 %, estabilidad/solar 10 %. Clasifica en A, B, C o D. |
| Segmentación | **K-means con k = 4** sobre 4 variables estandarizadas. Los arquetipos se nombran con reglas sobre las medianas. |
| Pronóstico | **Regresión Ridge temporal por hogar.** Usa el consumo de ayer, el de hace 7 días, la media de los últimos 7 días, si es fin de semana y la estacionalidad del mes. |
| Validación | **Backtest** con los últimos 30 días reales: WAPE global 13,7 %, error medio 0,65 kWh/día. El MAPE promedio es 28,8 %: sube porque en días de consumo bajo cualquier error pesa mucho en porcentaje. |
| El Niño | **Simulación de escenarios** con cálculo determinístico: 18,28 GWh/año y 5,41 MW en hora punta a escala EPM. |
| Recomendador | **Puntaje de propensión por reglas**: una fórmula de 0 a 100 % por producto. No es un modelo entrenado. |

### Cómo se estiman los usos (NILM)

1. **Carga base:** el consumo más bajo de la madrugada (percentil 10 de 1 a 4 a.m.) de cada hogar.
2. **Reparto del resto por franja:** 5–9 a.m. ducha o cocina; 10–17 h lavado y actividad de día; 18–23 h luces y TV; 0–4 a.m. otros. La suma de las partes da exactamente el total medido.
3. **Pistas físicas con umbrales:**
   - Ducha: en la mañana, 0,70 kWh o más con factor de potencia de 0,94 o más (carga resistiva).
   - Lavadora o motor: de día, 0,45 kWh o más con energía reactiva inductiva de 0,12 kVArh o más.
   - LED o electrónica: de noche aparece energía reactiva capacitiva.
   - Solar: hay inyección a la red. Es el único caso confirmado.

Los umbrales se fijaron por criterio técnico. Todavía no se han comparado con mediciones reales de cada aparato.

### Fases del proceso, en orden

1. **Carga:** se leen los 5 archivos del reto (consumos, facturas, días de mora, fecha de pago, cuentas) y el portafolio de EPM.
2. **Preparación y depuración:** se convierten las fechas y se calculan hora, día de la semana, mes, fin de semana, franja horaria y tipo de conexión. Se quitan los conceptos de factura repetidos, que venían triplicados, y se cruza la mora con los pagos. La limpieza es mínima y va dentro de este paso: no hay un tratamiento aparte de valores atípicos.
3. **Métricas de pago** por hogar: facturas pagadas, pagos tardíos y uso de PSE.
4. **Estimación de usos (NILM).**
5. **Cálculo del ICE**, segmentación y detección de cambios en los últimos 30 días.
6. **Simulación de El Niño.**
7. **Recomendación** de productos del portafolio.
8. **Pronóstico** y su validación con los últimos 30 días.
9. **Estacionalidad y correlaciones.**
10. **Guardado** en la base de datos y exportación de los resultados que lee la app.

## Quién explica qué en el pitch

- **Juan David (Voz 1, bloques 1, 3 y 5):** la idea general, la app del hogar y El Niño (pasos 3 y 5).
- **Sebastián (Voz 2, bloques 2, 4 y 6):** cómo funciona por dentro y el panel de EPM (pasos 1, 2 y 4) y el cierre.

Ver también: [`GUION_PITCH_3MIN.md`](GUION_PITCH_3MIN.md), [`GUION_PITCH_COMPLEMENTO.md`](GUION_PITCH_COMPLEMENTO.md), [`PLAN_VIDEO_PITCH.md`](PLAN_VIDEO_PITCH.md).
