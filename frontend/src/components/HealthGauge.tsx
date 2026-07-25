const START_ANGLE = -135;
const END_ANGLE = 135;
const TICKS = [0, 25, 50, 75, 100];

function pointForAngle(cx: number, cy: number, r: number, angleDeg: number) {
  const rad = ((angleDeg - 90) * Math.PI) / 180;
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
}

function arcPath(cx: number, cy: number, r: number, startAngle: number, endAngle: number) {
  const start = pointForAngle(cx, cy, r, startAngle);
  const end = pointForAngle(cx, cy, r, endAngle);
  const largeArc = Math.abs(endAngle - startAngle) > 180 ? 1 : 0;
  return `M ${start.x} ${start.y} A ${r} ${r} 0 ${largeArc} 1 ${end.x} ${end.y}`;
}

export default function HealthGauge({
  value,
  color,
  size = 200,
  label = "PLANT HEALTH INDEX",
}: {
  value: number;
  color: string;
  size?: number;
  label?: string;
}) {
  const cx = size / 2;
  const cy = size / 2;
  const r = size * 0.38;
  const clamped = Math.max(0, Math.min(100, value));
  const valueAngle = START_ANGLE + (clamped / 100) * (END_ANGLE - START_ANGLE);
  const strokeWidth = size * 0.065;

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${label}: ${Math.round(value)}`}>
      <path
        d={arcPath(cx, cy, r, START_ANGLE, END_ANGLE)}
        stroke="#1B222D"
        strokeWidth={strokeWidth}
        fill="none"
        strokeLinecap="round"
      />
      <path
        d={arcPath(cx, cy, r, START_ANGLE, valueAngle)}
        stroke={color}
        strokeWidth={strokeWidth}
        fill="none"
        strokeLinecap="round"
        style={{ filter: `drop-shadow(0 0 5px ${color}90)`, transition: "d 0.6s ease" }}
      />
      {TICKS.map((t) => {
        const angle = START_ANGLE + (t / 100) * (END_ANGLE - START_ANGLE);
        const inner = pointForAngle(cx, cy, r - size * 0.095, angle);
        const outer = pointForAngle(cx, cy, r + size * 0.03, angle);
        return (
          <line
            key={t}
            x1={inner.x}
            y1={inner.y}
            x2={outer.x}
            y2={outer.y}
            stroke="#4A5568"
            strokeWidth={1.5}
          />
        );
      })}
      <text
        x={cx}
        y={cy - size * 0.01}
        textAnchor="middle"
        fontSize={size * 0.2}
        fontFamily="'JetBrains Mono', monospace"
        fontWeight={600}
        fill="#E6EDF5"
      >
        {Math.round(value)}
      </text>
      <text
        x={cx}
        y={cy + size * 0.145}
        textAnchor="middle"
        fontSize={size * 0.052}
        fontFamily="'Inter', sans-serif"
        fill="#8A97A8"
        letterSpacing="1.5"
      >
        {label}
      </text>
    </svg>
  );
}
