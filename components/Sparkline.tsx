"use client";

import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import type { IntradayPoint } from "@/lib/types";
import { formatNumber } from "@/lib/formatters";

interface ChartPoint {
  time: string;
  price: number;
}

interface SimpleTooltipProps {
  active?: boolean;
  payload?: Array<{ value?: number | string }>;
  label?: string | number;
}

function MiniTooltip({ active, payload, label }: SimpleTooltipProps) {
  if (!active || !payload?.length) return null;
  const value = Number(payload[0].value);
  return (
    <div className="border border-borderline bg-panel px-2 py-1 text-xs text-slate-700 shadow-quiet dark:text-slate-100">
      <span className="metric">{label}</span>
      <span className="metric ml-2">{formatNumber(value, 2)}</span>
    </div>
  );
}

export function Sparkline({
  data,
  compact = false,
}: {
  data: IntradayPoint[];
  compact?: boolean;
}) {
  const chartData: ChartPoint[] = data
    .filter((point): point is IntradayPoint & { price: number } => typeof point.price === "number")
    .map((point) => ({ time: point.time, price: point.price }));

  if (!chartData.length) {
    return (
      <div className="flex h-full min-h-10 items-center justify-center text-[11px] text-muted">
        暂无走势图数据
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={compact ? 42 : 58}>
      <LineChart data={chartData} margin={{ top: 4, right: 2, bottom: 2, left: 2 }}>
        <Tooltip content={<MiniTooltip />} cursor={false} />
        <Line
          type="monotone"
          dataKey="price"
          stroke="rgb(var(--primary))"
          strokeWidth={1.6}
          dot={false}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}
