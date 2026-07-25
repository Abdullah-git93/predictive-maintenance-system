import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

interface Point {
  x: string | number;
  y: number;
}

interface TrendChartProps {
  data: Point[];
  color?: string;
  height?: number;
  showAxes?: boolean;
  showGrid?: boolean;
  domain?: [number | string, number | string];
  unit?: string;
}

export default function TrendChart({
  data,
  color = "#4FA3FF",
  height = 48,
  showAxes = false,
  showGrid = false,
  domain,
  unit,
}: TrendChartProps) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 4, right: showAxes ? 12 : 2, bottom: 0, left: showAxes ? 4 : 2 }}>
        {showGrid && <CartesianGrid stroke="#232B38" strokeDasharray="3 3" vertical={false} />}
        {showAxes && (
          <XAxis
            dataKey="x"
            tick={{ fill: "#8A97A8", fontSize: 10, fontFamily: "'JetBrains Mono', monospace" }}
            axisLine={{ stroke: "#232B38" }}
            tickLine={false}
            minTickGap={40}
          />
        )}
        {showAxes && (
          <YAxis
            domain={domain ?? ["auto", "auto"]}
            tick={{ fill: "#8A97A8", fontSize: 10, fontFamily: "'JetBrains Mono', monospace" }}
            axisLine={false}
            tickLine={false}
            width={40}
          />
        )}
        {showAxes && (
          <Tooltip
            contentStyle={{
              background: "#161C27",
              border: "1px solid #232B38",
              borderRadius: 8,
              fontSize: 12,
              fontFamily: "'JetBrains Mono', monospace",
            }}
            labelStyle={{ color: "#8A97A8" }}
            formatter={(value: number) => [`${value}${unit ? ` ${unit}` : ""}`, ""]}
          />
        )}
        <Line type="monotone" dataKey="y" stroke={color} strokeWidth={2} dot={false} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}
