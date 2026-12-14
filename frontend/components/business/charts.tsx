"use client";

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { SeriesPoint } from "./types";

const COLORS = [
  "var(--chart-1)",
  "var(--chart-2)",
  "var(--chart-3)",
  "var(--chart-4)",
  "var(--chart-5)",
];

function toNum(v: string): number {
  const n = Number(v);
  return Number.isFinite(n) ? n : 0;
}

function groupBySeries(points: SeriesPoint[], seriesName: string) {
  return points
    .filter((p) => p.series === seriesName)
    .map((p) => ({ name: p.label || p.t, value: toNum(p.value), raw: p.value }));
}

function multiSeriesRows(points: SeriesPoint[], seriesNames: string[]) {
  const keys = new Map<string, Record<string, string | number>>();
  for (const p of points) {
    if (!p.series || !seriesNames.includes(p.series)) continue;
    const row = keys.get(p.t) ?? { name: p.t };
    row[p.series] = toNum(p.value);
    keys.set(p.t, row);
  }
  return Array.from(keys.values());
}

const tipStyle = {
  background: "var(--card)",
  border: "1px solid var(--border)",
  borderRadius: 8,
  fontSize: 12,
};

export function TrendLineChart({
  points,
  seriesNames,
  height = 220,
}: {
  points: SeriesPoint[];
  seriesNames: string[];
  height?: number;
}) {
  const data = multiSeriesRows(points, seriesNames);
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
          <XAxis dataKey="name" tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" />
          <YAxis tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" width={48} />
          <Tooltip contentStyle={tipStyle} />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          {seriesNames.map((s, i) => (
            <Line
              key={s}
              type="monotone"
              dataKey={s}
              stroke={COLORS[i % COLORS.length]}
              strokeWidth={2}
              dot={false}
              animationDuration={600}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function TrendAreaChart({
  points,
  seriesName,
  height = 200,
  color = COLORS[0],
}: {
  points: SeriesPoint[];
  seriesName: string;
  height?: number;
  color?: string;
}) {
  const data = groupBySeries(points, seriesName);
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer>
        <AreaChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id={`grad-${seriesName.replace(/\W/g, "")}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={color} stopOpacity={0.35} />
              <stop offset="100%" stopColor={color} stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
          <XAxis dataKey="name" tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" />
          <YAxis tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" width={56} />
          <Tooltip contentStyle={tipStyle} />
          <Area
            type="monotone"
            dataKey="value"
            stroke={color}
            fill={`url(#grad-${seriesName.replace(/\W/g, "")})`}
            strokeWidth={2}
            animationDuration={700}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SimpleBarChart({
  points,
  seriesName,
  height = 220,
  horizontal = false,
}: {
  points: SeriesPoint[];
  seriesName: string;
  height?: number;
  horizontal?: boolean;
}) {
  const data = groupBySeries(points, seriesName);
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer>
        <BarChart
          data={data}
          layout={horizontal ? "vertical" : "horizontal"}
          margin={{ top: 8, right: 8, left: horizontal ? 24 : 0, bottom: 0 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={!horizontal} horizontal={horizontal || undefined} />
          {horizontal ? (
            <>
              <XAxis type="number" tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" />
              <YAxis
                type="category"
                dataKey="name"
                tick={{ fontSize: 11 }}
                stroke="var(--muted-foreground)"
                width={110}
              />
            </>
          ) : (
            <>
              <XAxis dataKey="name" tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" />
              <YAxis tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" width={56} />
            </>
          )}
          <Tooltip contentStyle={tipStyle} />
          <Bar dataKey="value" radius={[4, 4, 0, 0]} animationDuration={650}>
            {data.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function GroupedBarChart({
  points,
  seriesNames,
  height = 240,
}: {
  points: SeriesPoint[];
  seriesNames: string[];
  height?: number;
}) {
  const data = multiSeriesRows(points, seriesNames);
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
          <XAxis dataKey="name" tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" />
          <YAxis tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" width={56} />
          <Tooltip contentStyle={tipStyle} />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          {seriesNames.map((s, i) => (
            <Bar
              key={s}
              dataKey={s}
              fill={COLORS[i % COLORS.length]}
              radius={[3, 3, 0, 0]}
              animationDuration={650}
            />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

/** Waterfall-ish bars from signed step contributions. */
export function WaterfallChart({
  points,
  seriesName = "waterfall",
  height = 240,
}: {
  points: SeriesPoint[];
  seriesName?: string;
  height?: number;
}) {
  const steps = points.filter((p) => p.series === seriesName);
  let running = 0;
  const data = steps.map((p, idx) => {
    const v = toNum(p.value);
    const isEndpoint = idx === 0 || idx === steps.length - 1;
    const base = isEndpoint ? 0 : Math.min(running, running + v);
    const display = isEndpoint ? v : Math.abs(v);
    if (!isEndpoint) running += v;
    else running = v;
    return {
      name: p.label || p.t,
      base,
      value: display,
      raw: v,
      positive: v >= 0,
      endpoint: isEndpoint,
    };
  });

  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
          <XAxis dataKey="name" tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" />
          <YAxis tick={{ fontSize: 11 }} stroke="var(--muted-foreground)" width={56} />
          <Tooltip
            contentStyle={tipStyle}
            formatter={(value, _name, item) => {
              const raw = (item?.payload as { raw?: number } | undefined)?.raw;
              return [raw ?? value, "AED"];
            }}
          />
          <Bar dataKey="base" stackId="w" fill="transparent" legendType="none" />
          <Bar dataKey="value" stackId="w" radius={[3, 3, 0, 0]} animationDuration={700}>
            {data.map((d, i) => (
              <Cell
                key={i}
                fill={
                  d.endpoint
                    ? COLORS[0]
                    : d.positive
                      ? "var(--status-good)"
                      : "var(--status-bad)"
                }
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
