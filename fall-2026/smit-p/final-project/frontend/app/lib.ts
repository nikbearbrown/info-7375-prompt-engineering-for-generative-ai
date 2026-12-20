import type { Fact, HoursFact, PriceFact } from "./types";

// Every amount is stored and checked in USD. The page can show them in the currency the budget was typed in,
// converted at the ECB rate recorded with the trip (setDisplayCurrency). The approval hash covers the USD plan.
export const CURRENCIES = ["USD", "EUR", "GBP", "INR", "JPY", "CAD", "AUD", "CNY", "SGD", "CHF", "MXN", "KRW", "THB",
  "NZD", "HKD", "ZAR", "BRL"] as const;
let display = { ccy: "USD", perUsd: 1 };
export function setDisplayCurrency(ccy: string, perUsd: number) { display = { ccy, perUsd }; }
export const displayCurrency = () => display.ccy;
export const money = (n: number | null | undefined) =>
  n === null || n === undefined ? "unavailable"
    : new Intl.NumberFormat("en-US", { style: "currency", currency: display.ccy, currencyDisplay: "narrowSymbol" }).format(n * display.perUsd);

export async function api<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(path, {
    method: body === undefined ? "GET" : "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const text = await r.text();
  let data: unknown;
  try { data = JSON.parse(text); } catch { throw new Error(`Backend returned ${r.status}: ${text.slice(0, 200)}`); }
  if (!r.ok) {
    const d = (data as { detail?: unknown }).detail;
    throw new Error(typeof d === "string" ? d : JSON.stringify(d));
  }
  return data as T;
}

export const isPrice = (f?: Fact): f is PriceFact => !!f && f.kind === "price";
export const isHours = (f?: Fact): f is HoursFact => !!f && f.kind === "hours";

export function hoursText(h?: HoursFact) {
  if (!h) return "no hours fact";
  const st = h.status ?? "open";
  if (st === "unknown") return "hours unknown";
  if (st === "closed") return "closed this day";
  return (h.windows ?? [[h.open ?? "?", h.close ?? "?"]]).map(([a, b]) => `${a}–${b}`).join(", ");
}

export const weekday = (iso: string) =>
  new Date(iso + "T12:00:00").toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
