export type DataStatus = "realtime" | "cache" | "exception";

export interface IntradayPoint {
  time: string;
  timestamp?: string;
  price: number | null;
  volume?: number | null;
}

export interface MarketQuote {
  symbol: string;
  name: string;
  market?: string | null;
  latest_price: number | null;
  change_amount: number | null;
  change_percent: number | null;
  volume?: number | null;
  turnover?: number | null;
  updated_at?: string | null;
  data_status?: DataStatus | string;
  intraday: IntradayPoint[];
}

export interface IndicesResponse {
  status: "ok" | "error";
  source: string;
  updated_at?: string | null;
  data_status: DataStatus;
  message?: string | null;
  indices: MarketQuote[];
}

export interface WatchlistResponse {
  status: "ok" | "error";
  source: string;
  updated_at?: string | null;
  data_status: DataStatus;
  message?: string | null;
  watchlist: MarketQuote[];
}

export interface AddWatchlistResponse {
  status: "ok";
  stock: MarketQuote;
}

export interface RefreshResponse {
  status: "ok" | "partial" | "error";
  message: string;
  updated_at?: string | null;
  refreshed: number;
}

export type SortKey = "change_percent" | "name" | "turnover";
