/** Treasury-facing formatters (AED-first Mashreq demo). */

export function formatMoney(value: string | number, currency = "AED"): string {
  const n = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(n)) return String(value);
  const abs = Math.abs(n);
  const sign = n < 0 ? "−" : "";
  if (abs >= 1_000_000_000) {
    return `${sign}${currency} ${(abs / 1_000_000_000).toFixed(2)}bn`;
  }
  if (abs >= 1_000_000) {
    return `${sign}${currency} ${(abs / 1_000_000).toFixed(2)}m`;
  }
  if (abs >= 1_000) {
    return `${sign}${currency} ${abs.toLocaleString("en-AE", { maximumFractionDigits: 0 })}`;
  }
  return `${sign}${currency} ${abs.toLocaleString("en-AE", { maximumFractionDigits: 2 })}`;
}

export function formatMetric(value: string, unit: string, currency?: string | null): string {
  if (unit === "ratio") {
    const n = Number(value);
    if (!Number.isFinite(n)) return value;
    if (n > 2) return n.toFixed(2);
    return `${(n * 100).toFixed(n >= 0.1 ? 1 : 2)}%`;
  }
  if (unit === "money") return formatMoney(value, currency ?? "AED");
  if (unit === "count") {
    const n = Number(value);
    return Number.isFinite(n) ? n.toLocaleString("en-AE") : value;
  }
  if (currency) return `${value} ${currency}`;
  return value;
}

export function formatAsOf(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("en-AE", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
    timeZone: "UTC",
  }) + " UTC";
}

export function statusTone(status: string): "good" | "watch" | "bad" | "neutral" {
  if (status === "ok" || status === "fresh" || status === "certified") return "good";
  if (status === "amber" || status === "aging" || status === "provisional" || status === "refer") {
    return "watch";
  }
  if (status === "breach" || status === "stale" || status === "decline") return "bad";
  return "neutral";
}
