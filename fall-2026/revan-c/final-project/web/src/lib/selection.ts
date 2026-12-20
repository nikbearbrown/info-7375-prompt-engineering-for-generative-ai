// The selection (corridor, amount, methods) lives in the URL query, so links
// can be shared. The URL is an external store for useSyncExternalStore.
import { useSyncExternalStore } from "react";
import { QUOTE_AMOUNTS } from "./types";

export interface Selection {
  corridor: string;
  amount: string;
  payIn: string; // "" = all
  payOut: string; // "" = all
}

export const DEFAULT_SELECTION: Selection = { corridor: "US-MX", amount: "100", payIn: "", payOut: "" };

// Reads the selection from a query string. Bad values fall back to the defaults.
export function selectionFromQuery(search: string): Selection {
  const p = new URLSearchParams(search);
  const corridor = (p.get("corridor") ?? "").toUpperCase();
  const amount = p.get("amount") ?? "";
  const cat = (v: string | null) => (v && /^[a-z_]{1,40}$/.test(v) ? v : "");
  return {
    corridor: /^US-[A-Z]{2}$/.test(corridor) ? corridor : DEFAULT_SELECTION.corridor,
    amount: (QUOTE_AMOUNTS as readonly string[]).includes(amount) ? amount : DEFAULT_SELECTION.amount,
    payIn: cat(p.get("pay_in")),
    payOut: cat(p.get("pay_out")),
  };
}

export function selectionToQuery(s: Selection): string {
  const p = new URLSearchParams({ corridor: s.corridor, amount: s.amount });
  if (s.payIn) p.set("pay_in", s.payIn);
  if (s.payOut) p.set("pay_out", s.payOut);
  return `?${p.toString()}`;
}

// The URL query is the single source of the selection (an external store).
const URL_EVENT = "reminx:url";
function subscribeUrl(onChange: () => void) {
  window.addEventListener("popstate", onChange);
  window.addEventListener(URL_EVENT, onChange);
  return () => {
    window.removeEventListener("popstate", onChange);
    window.removeEventListener(URL_EVENT, onChange);
  };
}
const urlSnapshot = () => window.location.search;
const serverSnapshot = () => null; // static build: no URL yet

export function writeSelection(s: Selection) {
  window.history.replaceState(null, "", selectionToQuery(s));
  window.dispatchEvent(new Event(URL_EVENT));
}


// The selection from the URL; null during the static build (no URL yet).
export function useUrlSelection(): Selection | null {
  const search = useSyncExternalStore(subscribeUrl, urlSnapshot, serverSnapshot);
  return search === null ? null : selectionFromQuery(search);
}
