"use client";

import { AddStockInput } from "@/components/AddStockInput";
import { WatchlistCard } from "@/components/WatchlistCard";
import { WatchlistTable } from "@/components/WatchlistTable";
import type { MarketQuote, SortKey } from "@/lib/types";
import { cn } from "@/lib/utils";

const sortOptions: Array<{ key: SortKey; label: string }> = [
  { key: "change_percent", label: "涨跌幅" },
  { key: "name", label: "名称" },
  { key: "turnover", label: "成交额" },
];

function sortItems(items: MarketQuote[], sortKey: SortKey): MarketQuote[] {
  return [...items].sort((a, b) => {
    if (sortKey === "name") return a.name.localeCompare(b.name, "zh-CN");
    const left = typeof a[sortKey] === "number" ? a[sortKey] : Number.NEGATIVE_INFINITY;
    const right = typeof b[sortKey] === "number" ? b[sortKey] : Number.NEGATIVE_INFINITY;
    return right - left;
  });
}

export function WatchlistPanel({
  items,
  sortKey,
  loading,
  adding,
  stealthMode,
  onSortChange,
  onAdd,
  onDelete,
}: {
  items: MarketQuote[];
  sortKey: SortKey;
  loading: boolean;
  adding: boolean;
  stealthMode: boolean;
  onSortChange: (sortKey: SortKey) => void;
  onAdd: (query: string) => Promise<void>;
  onDelete: (symbol: string) => void;
}) {
  const sorted = sortItems(items, sortKey);

  return (
    <section className="panel p-4">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <h2 className="text-base font-semibold text-slate-900 dark:text-slate-50">
            {stealthMode ? "监控项" : "自选股"}
          </h2>
          <p className="mt-1 text-xs text-muted">
            默认按涨跌幅从高到低排序，刷新页面后仍保留。
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-muted">排序</span>
          {sortOptions.map((option) => (
            <button
              key={option.key}
              type="button"
              onClick={() => onSortChange(option.key)}
              className={cn(
                "control h-8 px-3 text-xs",
                sortKey === option.key && "border-primary bg-primary/10 text-primary",
              )}
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-4">
        <AddStockInput onAdd={onAdd} disabled={adding} />
      </div>

      <div className="mt-4">
        {loading && !items.length ? (
          <div className="border border-dashed border-borderline p-6 text-center text-sm text-muted">
            正在读取自选股缓存...
          </div>
        ) : !items.length ? (
          <div className="border border-dashed border-borderline p-6 text-center text-sm text-muted">
            暂无自选股。添加股票代码或名称后会保存在本地 SQLite。
          </div>
        ) : (
          <>
            <WatchlistTable items={sorted} stealthMode={stealthMode} onDelete={onDelete} />
            <div className="grid gap-3 md:hidden">
              {sorted.map((item) => (
                <WatchlistCard
                  key={item.symbol}
                  item={item}
                  stealthMode={stealthMode}
                  onDelete={onDelete}
                />
              ))}
            </div>
          </>
        )}
      </div>
    </section>
  );
}
