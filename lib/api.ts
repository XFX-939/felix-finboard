import type {
  AddWatchlistResponse,
  IndicesResponse,
  RefreshResponse,
  WatchlistResponse,
} from "@/lib/types";

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });
  const payload = (await response.json().catch(() => null)) as unknown;
  if (!response.ok) {
    const message = readErrorMessage(payload);
    throw new Error(message || "请求失败");
  }
  return payload as T;
}

function readErrorMessage(payload: unknown): string {
  if (typeof payload !== "object" || payload === null) return "请求失败";
  const record = payload as { detail?: unknown; message?: unknown };
  if (typeof record.detail === "string") return record.detail;
  if (typeof record.message === "string") return record.message;
  return "请求失败";
}

export function getIndices(): Promise<IndicesResponse> {
  return fetchJson<IndicesResponse>("/api/indices");
}

export function getWatchlist(): Promise<WatchlistResponse> {
  return fetchJson<WatchlistResponse>("/api/watchlist");
}

export function addWatchlist(query: string): Promise<AddWatchlistResponse> {
  return fetchJson<AddWatchlistResponse>("/api/watchlist", {
    method: "POST",
    body: JSON.stringify({ query }),
  });
}

export function deleteWatchlist(symbol: string): Promise<{ status: "ok"; deleted: boolean }> {
  return fetchJson<{ status: "ok"; deleted: boolean }>(`/api/watchlist/${symbol}`, {
    method: "DELETE",
  });
}

export function refreshMarketData(): Promise<RefreshResponse> {
  return fetchJson<RefreshResponse>("/api/refresh", { method: "POST" });
}
