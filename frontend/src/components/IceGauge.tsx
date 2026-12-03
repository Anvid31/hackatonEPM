interface IceGaugeProps {
  score: number;
  grade: string;
  label?: string;
}

/**
 * Medidor circular limpio y nítido (sin distorsión) para la calificación ICE (0–100).
 */
export function IceGauge({ score, grade, label }: IceGaugeProps) {
  const clamped = Math.max(0, Math.min(100, score));
  const size = 148;
  const strokeWidth = 11;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference * (1 - clamped / 100);

  const color =
    clamped >= 80
      ? '#007934'
      : clamped >= 65
        ? '#0284c7'
        : clamped >= 50
          ? '#d97706'
          : '#dc2626';

  return (
    <div className="ice-ring-wrap" aria-label={`Calificación ICE ${clamped.toFixed(1)} de 100`}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#e5e7eb"
          strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
        <text
          x="50%"
          y="47%"
          textAnchor="middle"
          dominantBaseline="central"
          fontSize="29"
          fontWeight="700"
          fill="#0f172a"
          style={{ fontVariantNumeric: 'tabular-nums' }}
        >
          {clamped.toFixed(1)}
        </text>
        <text
          x="50%"
          y="65%"
          textAnchor="middle"
          dominantBaseline="central"
          fontSize="11.5"
          fontWeight="600"
          fill="#64748b"
        >
          de 100 · Nota {grade}
        </text>
      </svg>
      {label && <div className="ice-ring-label">{label}</div>}
    </div>
  );
}
