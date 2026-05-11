"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { IndexCards } from "@/components/IndexCards";
import { IndexChart } from "@/components/IndexChart";
import { Layout } from "@/components/Layout";
import { WatchlistPanel } from "@/components/WatchlistPanel";
import {
  addWatchlist,
  deleteWatchlist,
  getIndices,
  getWatchlist,
  refreshMarketData,
} from "@/lib/api";
import { maxTimestamp } from "@/lib/formatters";
import type { DataStatus, IndicesResponse, SortKey, WatchlistResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

const DARK_KEY = "felix-finboard:dark-mode";
const STEALTH_KEY = "felix-finboard:stealth-mode";

function combineStatus(
  indices?: IndicesResponse | null,
  watchlist?: WatchlistResponse | null,
  error?: string | null,
): DataStatus {
  if (error && !indices && !watchlist) return "exception";
  if (indices?.data_status === "exception" || watchlist?.data_status === "exception") return "exception";
  if (indices?.data_status === "realtime" || watchlist?.data_status === "realtime") return "realtime";
  return "cache";
}

export function FinBoardDashboard() {
  const [indices, setIndices] = useState<IndicesResponse | null>(null);
  const [watchlist, setWatchlist] = useState<WatchlistResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [darkMode, setDarkMode] = useState(false);
  const [stealthMode, setStealthMode] = useState(false);
  const [sortKey, setSortKey] = useState<SortKey>("change_percent");

  useEffect(() => {
    const savedDark = localStorage.getItem(DARK_KEY);
    const savedStealth = localStorage.getItem(STEALTH_KEY);
    setDarkMode(
      savedDark === null
        ? window.matchMedia("(prefers-color-scheme: dark)").matches
        : savedDark === "true",
    );
    setStealthMode(savedStealth === "true");
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
    document.documentElement.classList.toggle("stealth", stealthMode);
    localStorage.setItem(DARK_KEY, String(darkMode));
    localStorage.setItem(STEALTH_KEY, String(stealthMode));
  }, [darkMode, stealthMode]);

  const loadData = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    setError(null);
    const [indicesResult, watchlistResult] = await Promise.allSettled([getIndices(), getWatchlist()]);

    if (indicesResult.status === "fulfilled") {
      setIndices(indicesResult.value);
    }
    if (watchlistResult.status === "fulfilled") {
      setWatchlist(watchlistResult.value);
    }

    const errors = [
      indicesResult.status === "rejected" ? indicesResult.reason : null,
      watchlistResult.status === "rejected" ? watchlistResult.reason : null,
    ].filter(Boolean);

    if (errors.length) {
      const message = errors
        .map((item) => (item instanceof Error ? item.message : "请求失败"))
        .join("；");
      setError(message);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const dataStatus = combineStatus(indices, watchlist, error);
  const updatedAt = maxTimestamp([indices?.updated_at, watchlist?.updated_at]);
  const statusMessage = notice || error || indices?.message || watchlist?.message;

  useEffect(() => {
    const intervalMs = dataStatus === "realtime" ? 30_000 : dataStatus === "cache" ? 300_000 : 120_000;
    const timer = window.setInterval(() => void loadData(true), intervalMs);
    return () => window.clearInterval(timer);
  }, [dataStatus, loadData]);

  async function handleRefresh() {
    setRefreshing(true);
    setNotice(null);
    setError(null);
    try {
      const result = await refreshMarketData();
      setNotice(result.message || (result.status === "ok" ? "刷新任务已开始" : "刷新失败"));
      await loadData(true);
      window.setTimeout(() => void loadData(true), 4000);
    } catch (refreshError) {
      setError(refreshError instanceof Error ? refreshError.message : "刷新失败");
    } finally {
      setRefreshing(false);
    }
  }

  async function handleAdd(query: string) {
    setAdding(true);
    setNotice(null);
    try {
      await addWatchlist(query);
      setNotice("添加成功");
      const nextWatchlist = await getWatchlist();
      setWatchlist(nextWatchlist);
    } catch (addError) {
      setError(addError instanceof Error ? addError.message : "添加失败");
    } finally {
      setAdding(false);
    }
  }

  async function handleDelete(symbol: string) {
    setNotice(null);
    try {
      await deleteWatchlist(symbol);
      const nextWatchlist = await getWatchlist();
      setWatchlist(nextWatchlist);
      setNotice("已删除");
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : "删除失败");
    }
  }

  const indicesItems = indices?.indices ?? [];
  const watchlistItems = watchlist?.watchlist ?? [];
  const bannerType = error ? "error" : dataStatus === "cache" ? "cache" : "normal";

  const banner = useMemo(() => {
    if (!statusMessage) return null;
    return (
      <div
        className={cn(
          "border px-4 py-3 text-sm",
          bannerType === "error" && "border-rise/30 bg-rise/10 text-rise",
          bannerType === "cache" && "border-primary/30 bg-primary/10 text-primary",
          bannerType === "normal" && "border-borderline bg-panel text-muted",
        )}
        style={{ borderRadius: 8 }}
      >
        {statusMessage}
      </div>
    );
  }, [bannerType, statusMessage]);

  return (
    <Layout
      updatedAt={updatedAt}
      dataStatus={dataStatus}
      darkMode={darkMode}
      stealthMode={stealthMode}
      refreshing={refreshing}
      onToggleDarkMode={() => setDarkMode((value) => !value)}
      onToggleStealthMode={() => setStealthMode((value) => !value)}
      onRefresh={handleRefresh}
    >
      {banner}
      <IndexCards indices={indicesItems} loading={loading} stealthMode={stealthMode} />
      <IndexChart indices={indicesItems} stealthMode={stealthMode} />
      <WatchlistPanel
        items={watchlistItems}
        sortKey={sortKey}
        loading={loading}
        adding={adding}
        stealthMode={stealthMode}
        onSortChange={setSortKey}
        onAdd={handleAdd}
        onDelete={handleDelete}
      />
    </Layout>
  );
}
