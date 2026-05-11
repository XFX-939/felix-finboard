"use client";

import { Sparkline } from "@/components/Sparkline";
import { changeClass, formatNumber, formatPercent, formatSigned } from "@/lib/formatters";
import type { MarketQuote } from "@/lib/types";
import { cn } from "@/lib/utils";

function SkeletonCard() {
  return (
    <div className="panel h-44 animate-pulse p-4">
      <div className="h-4 w-24 bg-slate-200 dark:bg-slate-700" />
      <div className="mt-6 h-8 w-36 bg-slate-200 dark:bg-slate-700" />
      <div className="mt-6 h-12 bg-slate-100 dark:bg-slate-800" />
    </div>
  );
}

export function IndexCards({
  indices,
  loading,
  stealthMode,
}: {
  indices: MarketQuote[];
  loading: boolean;
  stealthMode: boolean;
}) {
  if (loading && !indices.length) {
    return (
      <section className="grid gap-3 md:grid-cols-3">
        <SkeletonCard />
        <SkeletonCard />
        <SkeletonCard />
      </section>
    );
  }

  if (!indices.length) {
    return (
      <section className="panel p-6 text-sm text-muted">
        暂无指数缓存。请确认后端已启动并可访问 AKShare 数据源。
      </section>
    );
  }

  return (
    <section className="grid gap-3 md:grid-cols-3">
      {indices.map((item) => (
        <article key={item.symbol} className="panel p-4">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-sm font-medium text-slate-900 dark:text-slate-50">
                {stealthMode ? `指标 ${item.symbol}` : item.name}
              </h2>
              <p className="metric mt-1 text-xs text-muted">
                {item.market || "--"} · {item.symbol}
              </p>
            </div>
            <span className="metric text-[11px] text-muted">{item.updated_at || "--"}</span>
          </div>
          <div className="mt-4 flex items-end justify-between gap-3">
            <div>
              <div className="metric text-2xl font-semibold text-slate-950 dark:text-slate-50">
                {formatNumber(item.latest_price, 2)}
              </div>
              <div className={cn("metric mt-1 text-sm", changeClass(item.change_percent))}>
                {formatSigned(item.change_amount)} · {formatPercent(item.change_percent)}
              </div>
            </div>
          </div>
          <div className="mt-4 h-14">
            <Sparkline data={item.intraday} compact={stealthMode} />
          </div>
        </article>
      ))}
    </section>
  );
}
