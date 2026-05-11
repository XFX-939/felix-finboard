"use client";

import { Sparkline } from "@/components/Sparkline";
import {
  changeClass,
  formatNumber,
  formatPercent,
  formatSigned,
  formatTurnover,
} from "@/lib/formatters";
import type { MarketQuote } from "@/lib/types";
import { cn } from "@/lib/utils";

export function WatchlistCard({
  item,
  stealthMode,
  onDelete,
}: {
  item: MarketQuote;
  stealthMode: boolean;
  onDelete: (symbol: string) => void;
}) {
  return (
    <article className="border border-borderline bg-panel p-4 md:hidden" style={{ borderRadius: 8 }}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="font-medium text-slate-900 dark:text-slate-50">
            {stealthMode ? item.symbol : item.name}
          </h3>
          <p className="metric mt-1 text-xs text-muted">{item.symbol}</p>
        </div>
        <button
          type="button"
          className="control h-8 px-3 text-xs text-muted"
          onClick={() => onDelete(item.symbol)}
        >
          删除
        </button>
      </div>
      <div className="mt-4 grid grid-cols-3 gap-3">
        <div>
          <div className="text-xs text-muted">最新价</div>
          <div className="metric mt-1">{formatNumber(item.latest_price, 2)}</div>
        </div>
        <div>
          <div className="text-xs text-muted">涨跌额</div>
          <div className={cn("metric mt-1", changeClass(item.change_percent))}>
            {formatSigned(item.change_amount)}
          </div>
        </div>
        <div>
          <div className="text-xs text-muted">涨跌幅</div>
          <div className={cn("metric mt-1", changeClass(item.change_percent))}>
            {formatPercent(item.change_percent)}
          </div>
        </div>
      </div>
      <div className="mt-4 flex items-center justify-between text-xs text-muted">
        <span className="metric">成交额 {formatTurnover(item.turnover)}</span>
        <span className="metric">{item.updated_at || "--"}</span>
      </div>
      <div className="mt-3 h-12">
        <Sparkline data={item.intraday} compact={stealthMode} />
      </div>
    </article>
  );
}
