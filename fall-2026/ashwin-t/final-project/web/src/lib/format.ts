/**
 * Formatting rules, in one place because they encode judgements.
 *
 * `seconds` never rounds a sub-second latency to "0s", and `fingerprint`
 * always shows 12 characters because 12 is what the gate asks a person to
 * type when they approve. Matching that exactly means the string on screen is
 * the string they compare against, with no mental arithmetic in between.
 */

export const FINGERPRINT_PREFIX = 12;

export function shortHash(value: string | null | undefined, chars = FINGERPRINT_PREFIX): string {
  if (!value) return "—";
  return value.slice(0, chars);
}

export function seconds(value: number | null | undefined): string {
  if (value == null) return "—";
  if (value < 1) return `${value.toFixed(2)}s`;
  if (value < 60) return `${value.toFixed(1)}s`;
  const m = Math.floor(value / 60);
  const s = Math.round(value % 60);
  if (m < 60) return `${m}m ${String(s).padStart(2, "0")}s`;
  const h = Math.floor(m / 60);
  return `${h}h ${String(m % 60).padStart(2, "0")}m`;
}

export function integer(value: number | null | undefined): string {
  if (value == null) return "—";
  return value.toLocaleString("en-US");
}

export function percent(numerator: number, denominator: number): string {
  if (!denominator) return "—";
  return `${Math.round((numerator / denominator) * 100)}%`;
}

export function clockTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  return iso.replace("T", " ").replace("Z", "");
}

export function countdown(secondsLeft: number | null | undefined): string {
  if (secondsLeft == null) return "—";
  if (secondsLeft <= 0) return "expired";
  const m = Math.floor(secondsLeft / 60);
  const s = secondsLeft % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

/** Pretty-print JSON held in a string, leaving non-JSON untouched. */
export function maybeJson(text: string): string {
  try {
    return JSON.stringify(JSON.parse(text), null, 2);
  } catch {
    return text;
  }
}
