export function formatNumber(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "--";
  return new Intl.NumberFormat("zh-CN", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}

export function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "--";
  const sign = value > 0 ? "+" : "";
  return `${sign}${formatNumber(value, 2)}%`;
}

export function formatSigned(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "--";
  const sign = value > 0 ? "+" : "";
  return `${sign}${formatNumber(value, 2)}`;
}

export function formatTurnover(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "--";
  if (Math.abs(value) >= 100_000_000) return `${formatNumber(value / 100_000_000, 2)} 亿`;
  if (Math.abs(value) >= 10_000) return `${formatNumber(value / 10_000, 2)} 万`;
  return formatNumber(value, 0);
}

export function changeClass(value: number | null | undefined): string {
  if (!value) return "text-muted";
  return value > 0 ? "text-rise" : "text-fall";
}

export function maxTimestamp(values: Array<string | null | undefined>): string | null {
  const filtered = values.filter((item): item is string => Boolean(item));
  if (!filtered.length) return null;
  return filtered.sort().at(-1) ?? null;
}
