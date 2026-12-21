// History chart data. Pure functions, no network.
// Values stay API decimal strings for display. Number() is used only to place
// points on the screen (pixel positions), never for a shown money value.
import type { CompareResult, Quote, Route, RouteHistory } from "./types";
import { categoryText, chainName, methodText, venueName } from "./format";

export type Range = "24h" | "7d";
export const RANGE_HOURS: Record<Range, number> = { "24h": 24, "7d": 168 };

// A gap longer than this breaks the line (missed runs).
export const GAP_MS = 3 * 60 * 60 * 1000;

export type Pick = { id: string; name: string } & (
  | { provider: string; variant: string }
  | { route: Route }
);

// Keep the table order, including different payment methods from one provider.
export function picksFrom(rows: (CompareResult | Route)[]): Pick[] {
  return rows.slice(0, 3).map((row, i) => {
    if ("route_id" in row) {
      const funding = row.funding_method === "ach" ? "ACH" : "Card";
      return {
        id: row.route_id, route: row,
        name: `${i + 1}. ${row.asset} · ${chainName(row.chain)} · ${funding} · ${venueName(row.offramp)}`,
      };
    }
    const q = row.quote;
    const method = q.provider === "wise" ? methodText(q.pay_in?.code) : categoryText(q.pay_in?.category);
    const delivery = q.payout_service || categoryText(q.pay_out?.category);
    return {
      id: `${q.provider}:${q.variant}`, provider: q.provider, variant: q.variant,
      name: `${i + 1}. ${q.provider_name} · ${method} → ${delivery}`,
    };
  });
}

export interface Point {
  t: number; // ms since epoch
  value: string; // recipient_amount (decimal string)
  y: number; // Number(value), for placement only
  sender: string | null; // sender_total
  sendCurrency: string;
  receiveCurrency: string;
}

export interface Series {
  id: string;
  name: string;
  estimate?: boolean;
  currentOnly?: boolean;
  points: Point[]; // oldest first
}

export function routePoints(history: RouteHistory, route: Route): Point[] {
  return history.data.filter(p => p.route_id === route.route_id).map(p => ({
    t: Date.parse(p.as_of), value: p.recipient_amount, y: Number(p.recipient_amount),
    sender: p.sender_total, sendCurrency: "USD", receiveCurrency: history.currency,
  }));
}

// Quotes (newest first from the API) → points, oldest first. Drops rows without
// a recipient amount and duplicate times.
export function pointsFrom(quotes: Quote[]): Point[] {
  const byTime = new Map<number, Point>();
  for (const q of quotes) {
    if (q.recipient_amount === null || !/^-?\d+(\.\d+)?$/.test(q.recipient_amount)) continue;
    const t = Date.parse(q.observed_at);
    if (Number.isNaN(t) || byTime.has(t)) continue;
    byTime.set(t, {
      t,
      value: q.recipient_amount,
      y: Number(q.recipient_amount),
      sender: q.sender_total,
      sendCurrency: q.send_currency,
      receiveCurrency: q.receive_currency,
    });
  }
  return [...byTime.values()].sort((a, b) => a.t - b.t);
}

// Replayed observations are at UTC hour ends, except the last partial hour.
// Break even a single missing replay hour, regardless of that partial cutoff.
export function segments(points: Point[], gap = GAP_MS, hourly = false): Point[][] {
  const out: Point[][] = [];
  let cur: Point[] = [];
  for (const p of points) {
    const last = cur.at(-1);
    if (last && (hourly ? Math.floor(p.t / HOUR_MS) - Math.floor(last.t / HOUR_MS) > 1 : p.t - last.t > gap)) {
      out.push(cur);
      cur = [];
    }
    cur.push(p);
  }
  if (cur.length) out.push(cur);
  return out;
}

// About `count` round axis ticks between lo and hi, as fixed-decimal strings
// (axis labels, not data values).
export function niceTicks(lo: number, hi: number, count = 4): { values: number[]; decimals: number } {
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) return { values: [], decimals: 0 };
  if (hi === lo) {
    const pad = Math.abs(lo) * 0.01 || 1;
    lo -= pad;
    hi += pad;
  }
  const raw = (hi - lo) / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? 10 * mag;
  const decimals = Math.max(0, -Math.floor(Math.log10(step) + 1e-9) + (step / mag === 2.5 ? 1 : 0));
  const start = Math.ceil(lo / step - 1e-9) * step;
  const values: number[] = [];
  for (let v = start; v <= hi + step * 1e-9; v += step) values.push(Number(v.toFixed(decimals)));
  return { values, decimals };
}

// The point of a series nearest to time t, if within maxMs.
export function nearest(points: Point[], t: number, maxMs: number): Point | null {
  let best: Point | null = null;
  for (const p of points) if (!best || Math.abs(p.t - t) < Math.abs(best.t - t)) best = p;
  return best && Math.abs(best.t - t) <= maxMs ? best : null;
}

export const HOUR_MS = 3600_000;

// Groups each series by UTC hour (providers run once an hour, at different
// minutes). The newest point of an hour wins. Returns the hours, oldest first.
export function hourBuckets(series: Series[]): { hours: number[]; at: (s: Series, hour: number) => Point | undefined } {
  const maps = new Map<string, Map<number, Point>>();
  const hours = new Set<number>();
  for (const s of series) {
    const m = new Map<number, Point>();
    for (const p of s.points) {
      const h = Math.floor(p.t / HOUR_MS) * HOUR_MS;
      const old = m.get(h);
      if (!old || p.t > old.t) m.set(h, p);
      hours.add(h);
    }
    maps.set(s.id, m);
  }
  return { hours: [...hours].sort((a, b) => a - b), at: (s, h) => maps.get(s.id)?.get(h) };
}
