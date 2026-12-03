# EPM Smart Energy ICE — Explicación sencilla

Resumen para entender la solución a grandes rasgos y explicarla en el pitch sin términos técnicos.

## La idea en una frase

**El medidor inteligente ya registra cuánta energía gasta cada casa, hora por hora. Nosotros convertimos esos datos en una "nota" para cada casa y en consejos concretos para ahorrar.**

Es como un **examen médico de la energía del hogar**: el medidor toma los datos, nuestro sistema los interpreta y da un diagnóstico con su receta.

## Con qué datos trabajamos

EPM entregó datos reales de **22 hogares**: el consumo de cada hora durante 18 meses, las facturas y si pagaron a tiempo o con atraso.

## Qué hace el sistema, en 5 pasos

### 1. Descubre en qué se gasta la energía, sin poner aparatos nuevos

Cada electrodoméstico deja una "huella" distinta en el medidor:

- La nevera gasta poquito, pero todo el día, incluso de madrugada.
- La ducha eléctrica da un pico fuerte y corto en la mañana.
- La lavadora y otros motores dejan una señal eléctrica distinta a la de un bombillo.
- Los paneles solares hacen que la casa le devuelva energía a la red.

Leyendo esas huellas sabemos **cuándo** y **en qué** gasta cada casa. Esta técnica se llama *NILM* (desagregación de cargas no intrusiva), pero no hace falta decir el nombre en el pitch.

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

- **"¿Cómo saben qué aparato es si no hay sensores?"** → "Cada aparato deja una huella distinta en el medidor: la nevera es constante, la ducha es un pico en la mañana."
- **"¿Sirve para más hogares?"** → "Sí. La nota se mide con reglas fijas de UPME y la CREG, no comparando entre los 22, así que funciona igual con un millón de hogares."
- **"¿Qué tan bueno es el pronóstico?"** → "Se equivoca en promedio un 13,7 %, probado con 30 días reales."

## Quién explica qué en el pitch

- **Juan David (Voz 1, bloques 1, 3 y 5):** la idea general, la app del hogar y El Niño (pasos 3 y 5).
- **Sebastián (Voz 2, bloques 2, 4 y 6):** cómo funciona por dentro y el panel de EPM (pasos 1, 2 y 4) y el cierre.

Ver también: [`GUION_PITCH_3MIN.md`](GUION_PITCH_3MIN.md), [`GUION_PITCH_COMPLEMENTO.md`](GUION_PITCH_COMPLEMENTO.md), [`PLAN_VIDEO_PITCH.md`](PLAN_VIDEO_PITCH.md).
