interface RadarItem {
  key: string;
  label: string;
  value: number;
}

interface RadarChartProps {
  items: RadarItem[];
  size?: number;
  accent?: "emerald" | "amber" | "sky";
}

const ACCENT_MAP = {
  emerald: { stroke: "#10b981", fill: "rgba(16, 185, 129, 0.22)", dot: "#34d399" },
  amber: { stroke: "#f59e0b", fill: "rgba(245, 158, 11, 0.22)", dot: "#fbbf24" },
  sky: { stroke: "#38bdf8", fill: "rgba(56, 189, 248, 0.22)", dot: "#7dd3fc" },
};

export function RadarChart({ items, size = 250, accent = "emerald" }: RadarChartProps) {
  if (items.length < 3) return null;

  const cx = size / 2;
  const cy = size / 2;
  const radius = size * 0.34;
  const count = items.length;
  const colors = ACCENT_MAP[accent];

  const pointAt = (index: number, ratio: number) => {
    const angle = (Math.PI * 2 * index) / count - Math.PI / 2;
    return {
      x: cx + Math.cos(angle) * radius * ratio,
      y: cy + Math.sin(angle) * radius * ratio,
    };
  };

  const rings = [0.25, 0.5, 0.75, 1];
  const dataPoints = items.map((item, i) => pointAt(i, Math.max(0, Math.min(100, item.value)) / 100));
  const polygonPoints = dataPoints.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="mx-auto select-none overflow-visible">
      {/* Grid rings */}
      {rings.map((r) => {
        const ringPts = items
          .map((_, i) => {
            const p = pointAt(i, r);
            return `${p.x.toFixed(1)},${p.y.toFixed(1)}`;
          })
          .join(" ");
        return (
          <polygon
            key={r}
            points={ringPts}
            fill="none"
            stroke="rgba(148, 163, 184, 0.16)"
            strokeWidth={r === 1 ? 1.2 : 1}
          />
        );
      })}

      {/* Axis lines */}
      {items.map((item, i) => {
        const end = pointAt(i, 1);
        return (
          <line
            key={item.key}
            x1={cx}
            y1={cy}
            x2={end.x}
            y2={end.y}
            stroke="rgba(148, 163, 184, 0.14)"
            strokeWidth={1}
          />
        );
      })}

      {/* Data area */}
      <polygon
        points={polygonPoints}
        fill={colors.fill}
        stroke={colors.stroke}
        strokeWidth={2}
        strokeLinejoin="round"
      />

      {/* Data vertices */}
      {dataPoints.map((p, i) => (
        <circle key={items[i].key} cx={p.x} cy={p.y} r={3.5} fill={colors.dot} stroke="#0B0F17" strokeWidth={1.5} />
      ))}

      {/* Labels */}
      {items.map((item, i) => {
        const pos = pointAt(i, 1.24);
        const anchor = pos.x < cx - 8 ? "end" : pos.x > cx + 8 ? "start" : "middle";
        return (
          <g key={item.key}>
            <text
              x={pos.x}
              y={pos.y - 4}
              textAnchor={anchor}
              className="fill-slate-300 text-[11px] font-medium"
            >
              {item.label}
            </text>
            <text
              x={pos.x}
              y={pos.y + 10}
              textAnchor={anchor}
              className="fill-emerald-400 text-[11px] font-bold tabular-nums"
            >
              {item.value}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
