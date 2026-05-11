"use client";

import { useMemo, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatNumber } from "@/lib/formatters";
import type { IntradayPoint, MarketQuote } from "@/lib/types";
import { cn } from "@/lib/utils";

interface ChartPoint {
  time: string;
  price: number;
}

interface SimpleTooltipProps {
  active?: boolean;
  payload?: Array<{ value?: number | string }>;
  label?: string | number;
}

function ChartTooltip({ active, payload, label }: SimpleTooltipProps) {
  if (!active || !payload?.length) return null;
  const value = Number(payload[0].value);
  return (
    <div className="border border-borderline bg-panel px-3 py-2 text-xs shadow-quiet">
      <div className="metric text-muted">{label}</div>
      <div className="metric mt-1 text-slate-900 dark:text-slate-50">
        {formatNumber(value, 2)}
      </div>
    </div>
  );
}

function toChartData(points: IntradayPoint[]): ChartPoint[] {
  return points
    .filter((point): point is IntradayPoint & { price: number } => typeof point.price === "number")
    .map((point) => ({ time: point.time, price: point.price }));
}

export function IndexChart({
  indices,
  stealthMode,
}: {
  indices: MarketQuote[];
  stealthMode: boolean;
}) {
  const [selectedSymbol, setSelectedSymbol] = useState<string>("000001");
  const selected = indices.find((item) => item.symbol === selectedSymbol) ?? indices[0];
  const chartData = useMemo(() => toChartData(selected?.intraday ?? []), [selected]);

  return (
    <section className="panel p-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-50">
            {stealthMode ? "分时走势" : "三大指数分时走势"}
          </h2>
          <p className="mt-1 text-xs text-muted">
            {selected ? `${selected.symbol} · ${selected.updated_at || "--"}` : "暂无数据"}
          </p>
        </div>
        <div className="grid grid-cols-3 gap-2 sm:flex">
          {indices.map((item) => (
            <button
              key={item.symbol}
              type="button"
              onClick={() => setSelectedSymbol(item.symbol)}
              className={cn(
                "control h-9 px-3 text-xs",
                selected?.symbol === item.symbol && "border-primary bg-primary/10 text-primary",
              )}
            >
              {stealthMode ? item.symbol : item.name}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-4 h-72 w-full">
        {!chartData.length ? (
          <div className="flex h-full items-center justify-center border border-dashed border-borderline text-sm text-muted">
            暂无走势图数据
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 12, right: 12, bottom: 4, left: 0 }}>
              <CartesianGrid stroke="rgb(var(--borderline))" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="time" tick={{ fill: "rgb(var(--muted))", fontSize: 11 }} minTickGap={32} />
              <YAxis
                domain={["dataMin", "dataMax"]}
                tick={{ fill: "rgb(var(--muted))", fontSize: 11 }}
                width={64}
                tickFormatter={(value: number) => formatNumber(value, 0)}
              />
              <Tooltip content={<ChartTooltip />} />
              <Line
                type="monotone"
                dataKey="price"
                stroke="rgb(var(--primary))"
                strokeWidth={1.8}
                dot={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </section>
  );
}
