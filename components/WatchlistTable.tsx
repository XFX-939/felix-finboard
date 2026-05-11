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

export function WatchlistTable({
  items,
  stealthMode,
  onDelete,
}: {
  items: MarketQuote[];
  stealthMode: boolean;
  onDelete: (symbol: string) => void;
}) {
  return (
    <div className="hidden overflow-hidden border border-borderline md:block" style={{ borderRadius: 8 }}>
      <table className="w-full border-collapse text-sm">
        <thead className="bg-slate-50 text-xs text-muted dark:bg-slate-900/40">
          <tr>
            <th className="px-3 py-3 text-left font-medium">名称</th>
            <th className="px-3 py-3 text-left font-medium">代码</th>
            <th className="px-3 py-3 text-right font-medium">最新价</th>
            <th className="px-3 py-3 text-right font-medium">涨跌额</th>
            <th className="px-3 py-3 text-right font-medium">涨跌幅</th>
            <th className="px-3 py-3 text-right font-medium">成交额</th>
            <th className="px-3 py-3 text-left font-medium">走势</th>
            <th className="px-3 py-3 text-left font-medium">更新时间</th>
            <th className="px-3 py-3 text-right font-medium">操作</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.symbol} className="border-t border-borderline">
              <td className="px-3 py-3 font-medium text-slate-900 dark:text-slate-50">
                {stealthMode ? "--" : item.name}
              </td>
              <td className="metric px-3 py-3 text-muted">{item.symbol}</td>
              <td className="metric px-3 py-3 text-right">{formatNumber(item.latest_price, 2)}</td>
              <td className={cn("metric px-3 py-3 text-right", changeClass(item.change_percent))}>
                {formatSigned(item.change_amount)}
              </td>
              <td className={cn("metric px-3 py-3 text-right", changeClass(item.change_percent))}>
                {formatPercent(item.change_percent)}
              </td>
              <td className="metric px-3 py-3 text-right">{formatTurnover(item.turnover)}</td>
              <td className="h-12 w-36 px-3 py-2">
                <Sparkline data={item.intraday} compact={stealthMode} />
              </td>
              <td className="metric px-3 py-3 text-xs text-muted">{item.updated_at || "--"}</td>
              <td className="px-3 py-3 text-right">
                <button
                  type="button"
                  onClick={() => onDelete(item.symbol)}
                  className="control h-8 px-3 text-xs text-muted hover:text-rise"
                >
                  删除
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
