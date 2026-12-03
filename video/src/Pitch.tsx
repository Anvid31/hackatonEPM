// Video del pitch (docs/PLAN_VIDEO_PITCH.md). Todo lo editable está en DATOS.
import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Easing,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { loadFont } from "@remotion/google-fonts/Nunito";

const { fontFamily } = loadFont("normal", { weights: ["600", "800", "900"], subsets: ["latin", "latin-ext"] });

export const FPS = 30;
const s = (seg: number) => Math.round(seg * FPS);
const C = { fondo: "#0b1220", texto: "#f1f5f9", suave: "#cbd5e1", verde: "#34d399", ambar: "#fbbf24" };

type Rotulo = { desde: number; hasta: number; texto: string; abajo?: boolean }; // abajo: sobre los subtítulos, si arriba tapa contenido
type Bloque = {
  id: string;
  voz: string; // archivo en public/voz (ya limpio y cortado)
  dur: number; // segundos de la voz
  clip?: string; // archivo en public/clips; sin clip = escena propia (gancho, equipo)
  clipDesde?: number; // segundo del clip donde empieza el bloque
  plan?: number; // segundos que el clip tenía en el plan: el clip y sus rótulos se aceleran para caber en la voz
  extra?: number; // segundos tras la voz (cierre: placa final)
  rotulos: Rotulo[]; // tiempos en segundos del plan
  subs: number[]; // segundo de la voz donde empieza cada frase (de la transcripción con faster-whisper)
  guion: string[]; // frases de subtítulo
};

const PAUSA = 0.5; // segundos de aire después de cada voz

// Voces: grabaciones de WhatsApp (2026-12-03), limpiadas y cortadas a public/voz/ con ffmpeg.
const DATOS: Bloque[] = [
  {
    id: "gancho", voz: "gancho.m4a", dur: 3.95, rotulos: [],
    subs: [0, 2.06],
    guion: ["Tu medidor sabe a qué hora planchas.", "Pero tú no sabes cuánto te cuesta."],
  },
  {
    id: "equipo", voz: "equipo.m4a", dur: 4.60, rotulos: [],
    subs: [0],
    guion: ["Somos Sebastián y Juan David, y creamos EPM Smart Energy ICE:"],
  },
  {
    id: "apertura", voz: "apertura.m4a", dur: 5.80, clip: "a1_barrio.webm", clipDesde: 2, rotulos: [],
    subs: [0],
    guion: ["convierte el consumo horario y la factura en decisiones claras para cada familia y para EPM."],
  },
  {
    id: "ice", voz: "ice.m4a", dur: 26.30, clip: "a2_ice.webm", clipDesde: 3.5, plan: 35,
    rotulos: [
      { desde: 0.5, hasta: 7, texto: "22 hogares reales · sin sensores extra" },
      { desde: 17, hasta: 23, texto: "Hora punta 6–9 p. m." },
      { desde: 23.5, hasta: 34, texto: "ICE · calificación de 0 a 100" },
    ],
    subs: [0, 4.56, 6.32, 8.94, 12.9, 17.04, 22.82],
    guion: [
      "Con los datos reales de 22 hogares sabemos cuándo y en qué se gasta la energía,",
      "sin instalar sensores:",
      "la nevera que nunca se apaga, la ducha eléctrica de la mañana,",
      "la lavadora, la luz de la noche y hasta los paneles solares.",
      "Con eso calculamos el ICE, una calificación de 0 a 100 por hogar,",
      "que mide cinco cosas: consumo base, uso en hora punta de 6 a 9 de la noche,",
      "calidad eléctrica, puntualidad de pago y estabilidad.",
    ],
  },
  {
    id: "cliente", voz: "cliente.m4a", dur: 21.50, clip: "p_cliente.webm", clipDesde: 2, plan: 35,
    rotulos: [
      { desde: 0.3, hasta: 5, texto: "Cada hogar, su propia cuenta" },
      { desde: 27, hasta: 34.5, texto: "Ahorro al año", abajo: true },
    ],
    subs: [0, 5.38, 9.58, 14.24, 18.76],
    guion: [
      "Cada hogar entra con su propia cuenta y ve solo su información.",
      "De un vistazo entiende su calificación, cómo está frente a vecinos parecidos,",
      "en qué horas y aparatos se le va la energía y por qué paga lo que paga.",
      "Con el simulador ve cuánto ahorraría al año cambiando pequeños hábitos,",
      "y qué oferta de EPM le sirve más.",
    ],
  },
  {
    id: "analista", voz: "analista.m4a", dur: 16.90, clip: "p_analista.webm", clipDesde: 4.5, plan: 25,
    rotulos: [
      { desde: 0.5, hasta: 8, texto: "Alertas prioritarias", abajo: true },
      { desde: 15, hasta: 24.5, texto: "Error < 14 % · últimos 30 días" },
    ],
    subs: [0, 3.5, 9.66, 14.2],
    guion: [
      "Del lado de EPM, el analista tiene alertas prioritarias:",
      "mora, picos inusuales o energía reactiva, y la ficha de cada cliente en un clic.",
      "Además, un pronóstico diario de consumo, con menos del 14% de error en los últimos 30 días,",
      "para anticipar los picos en la red.",
    ],
  },
  {
    id: "nino", voz: "nino.m4a", dur: 31.95, clip: "a5_nino.webm", clipDesde: 3, plan: 35,
    rotulos: [{ desde: 0.5, hasta: 9.5, texto: "−15 % consumo base · −20 % en hora punta" }],
    subs: [0, 1.99, 6.81, 11.53, 15.21, 23.25, 26.81],
    guion: [
      "¿Y frente a El Niño?",
      "Si cada hogar baja 15% su consumo base y saca 20% de la hora punta,",
      "solo estos 22 hogares ahorran unos 4.000 kilovatios hora al año.",
      "Llevado a 100.000 hogares de estratos 1 a 3,",
      "son más de 18 gigavatios hora al año y 5,4 megavatios menos en hora punta.",
      "Y proponemos tres negocios nuevos: Bono Reactiva Cero,",
      "Prepago Inteligente con Alerta El Niño y Comunidad Solar Barrial.",
    ],
  },
  {
    id: "cierre", voz: "cierre.m4a", dur: 10.95, clip: "a6_cierre.webm", clipDesde: 2, extra: 2.5, rotulos: [],
    subs: [0, 4.89, 7.29],
    guion: [
      "EPM Smart Energy ICE ya funciona sobre los 22 hogares reales del piloto",
      "y puede crecer por fases con EPM:",
      "familias que ahorran y embalses que se cuidan. ¡Muchas gracias!",
    ],
  },
];

// Tiempos derivados: cada bloque dura su voz + pausa; k = factor de escala del plan al video.
let reloj = 0;
export const BLOQUES = DATOS.map((b) => {
  const largo = b.dur + PAUSA + (b.extra ?? 0);
  const inicio = reloj;
  reloj += largo;
  return { ...b, inicio, fin: inicio + largo, k: b.plan ? largo / b.plan : 1 };
});
type BloqueT = (typeof BLOQUES)[number];

export const TOTAL = s(reloj);
const FUNDIDO = 10; // frames

const aparecer = (f: number, dur: number, entra = 10, sale = 10) =>
  Math.min(
    interpolate(f, [0, entra], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
    interpolate(f, [dur - sale, dur], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
  );

const Rotulo: React.FC<{ texto: string; dur: number; abajo?: boolean }> = ({ texto, dur, abajo }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sp = spring({ frame: f, fps, config: { damping: 16 } });
  return (
    <AbsoluteFill style={{ alignItems: "flex-end", justifyContent: abajo ? "flex-end" : "flex-start", padding: abajo ? "0 80px 170px" : "70px 80px" }}>
      <div
        style={{
          opacity: aparecer(f, dur),
          transform: `translateY(${(1 - sp) * 24}px)`,
          background: "rgba(11,18,32,0.88)",
          border: `2px solid ${C.verde}`,
          borderRadius: 16,
          padding: "16px 28px",
          color: C.texto,
          fontFamily,
          fontWeight: 900,
          fontSize: 40,
        }}
      >
        {texto}
      </div>
    </AbsoluteFill>
  );
};

// Gancho: la frase de entrada en grande sobre fondo oscuro; la segunda línea entra cuando se dice.
const Gancho: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const linea = (desde: number) => interpolate(f, [desde, desde + 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const estilo = (o: number): React.CSSProperties => ({ opacity: o, transform: `translateY(${(1 - o) * 20}px)` });
  return (
    <AbsoluteFill
      style={{ background: C.fondo, alignItems: "center", justifyContent: "center", textAlign: "center", fontFamily, fontWeight: 900, opacity: aparecer(f, dur + FUNDIDO, 1, FUNDIDO) }}
    >
      <div style={{ ...estilo(linea(4)), fontSize: 92, color: C.texto }}>Tu medidor sabe a qué hora planchas.</div>
      <div style={{ ...estilo(linea(s(2.06))), fontSize: 92, color: C.verde, marginTop: 24 }}>Pero tú no sabes cuánto te cuesta.</div>
    </AbsoluteFill>
  );
};

// Equipo: foto de los dos (vertical) a la derecha con acercamiento lento; título y nombres a la izquierda.
const Equipo: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const zoom = interpolate(f, [0, dur], [1, 1.08]);
  const sp = (retraso: number) => spring({ frame: f - retraso, fps, config: { damping: 18 } });
  const nombre = (texto: string, x: number, retraso: number) => (
    <div
      style={{
        position: "absolute", left: x, top: 660, transform: `translateX(-50%) translateY(${(1 - sp(retraso)) * 20}px)`, opacity: sp(retraso),
        background: "rgba(11,18,32,0.88)", border: `2px solid ${C.verde}`, borderRadius: 12, padding: "8px 18px",
        color: C.texto, fontFamily, fontWeight: 800, fontSize: 28, whiteSpace: "nowrap",
      }}
    >
      {texto}
    </div>
  );
  return (
    <AbsoluteFill style={{ background: C.fondo, opacity: aparecer(f, dur + FUNDIDO, FUNDIDO, FUNDIDO) }}>
      <div style={{ position: "absolute", right: 0, top: 0, width: 810, height: 1080, overflow: "hidden" }}>
        <Img
          src={staticFile("equipo.jpg")}
          style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${zoom})`, transformOrigin: "50% 35%" }}
        />
        {nombre("Juan David Mendoza", 235, 20)}
        {nombre("Sebastián Gallego", 560, 30)}
      </div>
      <div style={{ position: "absolute", left: 110, top: 300, width: 900, fontFamily, color: C.texto, opacity: sp(0) }}>
        <div style={{ fontSize: 96, fontWeight: 900, lineHeight: 1.05 }}>
          EPM Smart Energy <span style={{ color: C.verde }}>ICE</span>
        </div>
        <div style={{ fontSize: 36, fontWeight: 800, color: C.suave, marginTop: 28 }}>Índice de Comportamiento Energético por hogar</div>
        <div style={{ fontSize: 30, fontWeight: 600, color: C.verde, marginTop: 40 }}>Hackatón Innóvate Grupo EPM 2026</div>
      </div>
    </AbsoluteFill>
  );
};

// Subtítulos: cada frase entra en su segundo de la voz y queda hasta la siguiente.
const Subtitulos: React.FC<{ frases: string[]; inicios: number[]; dur: number }> = ({ frases, inicios, dur }) => {
  const f = useCurrentFrame();
  const i = inicios.filter((x) => f >= s(x)).length - 1;
  const actual = i >= 0 && f < dur ? { t: frases[i] } : null;
  if (!actual) return null;
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 48 }}>
      <div
        style={{
          maxWidth: 1500,
          background: "rgba(0,0,0,0.72)",
          color: "#fff",
          fontFamily,
          fontWeight: 800,
          fontSize: 40,
          lineHeight: 1.25,
          padding: "10px 26px",
          borderRadius: 12,
          textAlign: "center",
        }}
      >
        {actual.t}
      </div>
    </AbsoluteFill>
  );
};

// Cifras de El Niño como contador (plan: A6, 2:00–2:14).
const Contador: React.FC<{ valor: number; dec: number; unidad: string; dur: number }> = ({ valor, dec, unidad, dur }) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [0, 30], [0, 1], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const n = (valor * p).toLocaleString("es-CO", { minimumFractionDigits: dec, maximumFractionDigits: dec });
  return (
    <AbsoluteFill style={{ left: 640, width: "auto", alignItems: "center", justifyContent: "center", opacity: aparecer(f, dur) }}>
      <div style={{ fontFamily, fontWeight: 900, fontSize: 150, color: C.verde, textShadow: "0 8px 40px rgba(0,0,0,.8)" }}>
        {n}
        <span style={{ fontSize: 70, color: C.texto, marginLeft: 20 }}>{unidad}</span>
      </div>
    </AbsoluteFill>
  );
};

const Negocios: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nombres = ["Bono Reactiva Cero", "Prepago Inteligente + Alerta El Niño", "Comunidad Solar Barrial"];
  return (
    <AbsoluteFill style={{ left: 640, width: "auto", justifyContent: "center", alignItems: "center", gap: 28, opacity: aparecer(f, dur, 1, 10) }}>
      {nombres.map((n, i) => {
        const sp = spring({ frame: f - i * s(2.4), fps, config: { damping: 15 } });
        return (
          <div
            key={n}
            style={{
              opacity: sp,
              transform: `translateX(${(1 - sp) * 80}px)`,
              width: 900,
              background: "rgba(11,18,32,0.9)",
              border: `2px solid ${C.verde}`,
              borderRadius: 18,
              padding: "26px 36px",
              fontFamily,
              fontWeight: 900,
              fontSize: 40,
              color: C.texto,
            }}
          >
            <span style={{ color: C.verde, marginRight: 18 }}>{i + 1}</span>
            {n}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

const PlacaFinal: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill
      style={{
        background: C.fondo,
        opacity: interpolate(f, [0, 12], [0, 1], { extrapolateRight: "clamp" }),
        alignItems: "center",
        justifyContent: "center",
        fontFamily,
        color: C.texto,
        textAlign: "center",
      }}
    >
      <div style={{ fontSize: 110, fontWeight: 900 }}>
        EPM Smart Energy <span style={{ color: C.verde }}>ICE</span>
      </div>
      <div style={{ fontSize: 40, fontWeight: 800, color: C.suave, marginTop: 24 }}>
        Índice de Comportamiento Energético por hogar
      </div>
      <div style={{ fontSize: 34, fontWeight: 600, color: C.suave, marginTop: 60 }}>
        Juan David Mendoza · Sebastián Gallego
      </div>
      <div style={{ fontSize: 28, fontWeight: 600, color: C.verde, marginTop: 14 }}>Hackatón Innóvate Grupo EPM 2026</div>
    </AbsoluteFill>
  );
};

const Clip: React.FC<{ b: BloqueT }> = ({ b }) => {
  const f = useCurrentFrame();
  const dur = s(b.fin - b.inicio);
  return (
    <AbsoluteFill style={{ opacity: aparecer(f, dur + FUNDIDO, FUNDIDO, FUNDIDO) }}>
      <OffthreadVideo src={staticFile(`clips/${b.clip}`)} startFrom={s(b.clipDesde ?? 0)} playbackRate={1 / b.k} muted />
    </AbsoluteFill>
  );
};

export const Pitch: React.FC = () => {
  const nino = BLOQUES.find((b) => b.id === "nino")!;
  const cierre = BLOQUES.find((b) => b.id === "cierre")!;
  const escena = (b: BloqueT, dur: number) =>
    b.id === "gancho" ? <Gancho dur={dur} /> : b.id === "equipo" ? <Equipo dur={dur} /> : <Clip b={b} />;
  return (
    <AbsoluteFill style={{ background: C.fondo }}>
      {BLOQUES.map((b) => (
        <Sequence key={b.id} from={s(b.inicio)} durationInFrames={s(b.fin - b.inicio) + FUNDIDO} name={b.id}>
          {escena(b, s(b.fin - b.inicio))}
        </Sequence>
      ))}

      {BLOQUES.flatMap((b) =>
        b.rotulos.map((r) => (
          <Sequence key={b.id + r.texto} from={s(b.inicio + r.desde * b.k)} durationInFrames={s((r.hasta - r.desde) * b.k)} name={r.texto}>
            <Rotulo texto={r.texto} dur={s((r.hasta - r.desde) * b.k)} abajo={r.abajo} />
          </Sequence>
        )),
      )}

      {/* El Niño: contadores y negocios en el segundo de la voz donde se nombran */}
      {[
        { desde: 9.3, hasta: 16.4, valor: 4021, dec: 0, unidad: "kWh/año" },
        { desde: 16.4, hasta: 20, valor: 18.28, dec: 2, unidad: "GWh/año" },
        { desde: 20, hasta: 23.6, valor: 5.41, dec: 2, unidad: "MW" },
      ].map((c) => (
        <Sequence key={c.unidad} from={s(nino.inicio + c.desde)} durationInFrames={s(c.hasta - c.desde)}>
          <Contador valor={c.valor} dec={c.dec} unidad={c.unidad} dur={s(c.hasta - c.desde)} />
        </Sequence>
      ))}
      <Sequence from={s(nino.inicio + 25.2)} durationInFrames={s(nino.fin - nino.inicio - 25.2)}>
        <Negocios dur={s(nino.fin - nino.inicio - 25.2)} />
      </Sequence>

      <Sequence from={s(cierre.fin - 3)} durationInFrames={s(3)}>
        <PlacaFinal dur={s(3)} />
      </Sequence>

      {BLOQUES.filter((b) => b.id !== "gancho").map((b) => (
        <Sequence key={"sub" + b.id} from={s(b.inicio)} durationInFrames={s(b.dur)}>
          <Subtitulos frases={b.guion} inicios={b.subs} dur={s(b.dur)} />
        </Sequence>
      ))}

      {BLOQUES.map((b) => (
        <Sequence key={"voz" + b.id} from={s(b.inicio)}>
          <Audio src={staticFile(`voz/${b.voz}`)} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
