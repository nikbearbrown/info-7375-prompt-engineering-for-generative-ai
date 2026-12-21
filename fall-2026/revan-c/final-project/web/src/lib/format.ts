// Display formatting. The page does no money math: these functions only round
// API decimal strings for display (half-up) and add thousands separators.
// They never use JavaScript floats for money.
import Decimal from "decimal.js";

const D = Decimal.clone({ precision: 40, rounding: Decimal.ROUND_HALF_UP });

export const UNKNOWN = "unknown";

function group(intPart: string): string {
  return intPart.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

// Rounds a decimal string to dp places and groups thousands: "1958.78000000" → "1,958.78".
// Negative numbers use a real minus sign (U+2212). Bad input → "unknown".
export function formatDecimal(value: string | null | undefined, dp: number): string {
  if (value === null || value === undefined || !/^-?\d+(\.\d+)?$/.test(value.trim())) return UNKNOWN;
  const fixed = new D(value.trim()).toFixed(dp, Decimal.ROUND_HALF_UP);
  const negative = fixed.startsWith("-");
  const body = negative ? fixed.slice(1) : fixed;
  const [intPart = "0", frac] = body.split(".");
  const isZero = /^[0.]+$/.test(body);
  const sign = negative && !isZero ? "−" : "";
  return sign + group(intPart) + (frac !== undefined ? "." + frac : "");
}

export function formatMoney(value: string | null | undefined, currency?: string | null, dp = 2): string {
  const n = formatDecimal(value, dp);
  if (n === UNKNOWN) return UNKNOWN;
  return currency ? `${n} ${currency}` : n;
}

export function formatRate(value: string | null | undefined, dp = 4): string {
  return formatDecimal(value, dp);
}

export function formatPercent(value: string | null | undefined, dp = 2): string {
  const n = formatDecimal(value, dp);
  return n === UNKNOWN ? UNKNOWN : `${n}%`;
}

// "22:03 UTC" for an ISO time. Bad input → "unknown".
export function formatUtcTime(iso: string | null | undefined): string {
  const t = parseTime(iso);
  if (t === null) return UNKNOWN;
  const d = new Date(t);
  const hh = String(d.getUTCHours()).padStart(2, "0");
  const mm = String(d.getUTCMinutes()).padStart(2, "0");
  return `${hh}:${mm} UTC`;
}

// "2026-12-17 22:03 UTC".
export function formatUtcDateTime(iso: string | null | undefined): string {
  const t = parseTime(iso);
  if (t === null) return UNKNOWN;
  return `${new Date(t).toISOString().slice(0, 10)} ${formatUtcTime(iso)}`;
}

// Local time in the user's time zone, for example "5:03 PM".
export function formatLocalTime(iso: string | null | undefined, locale?: string, timeZone?: string): string {
  const t = parseTime(iso);
  if (t === null) return UNKNOWN;
  return new Intl.DateTimeFormat(locale, { hour: "numeric", minute: "2-digit", timeZone }).format(new Date(t));
}

// "just now", "12 minutes ago", "3 hours ago", "2 days ago".
export function formatAge(iso: string | null | undefined, now: Date = new Date()): string {
  const t = parseTime(iso);
  if (t === null) return UNKNOWN;
  const minutes = Math.floor((now.getTime() - t) / 60000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return plural(minutes, "minute") + " ago";
  const hours = Math.floor(minutes / 60);
  if (hours < 48) return plural(hours, "hour") + " ago";
  return plural(Math.floor(hours / 24), "day") + " ago";
}

function plural(n: number, word: string): string {
  return `${n} ${word}${n === 1 ? "" : "s"}`;
}

function parseTime(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const t = Date.parse(iso);
  return Number.isNaN(t) ? null : t;
}

// "1–3 days" style text for a delivery window in minutes.
export function formatDelivery(min: number | null | undefined, max: number | null | undefined, label?: string | null): string {
  if (label) return label;
  if (min == null && max == null) return UNKNOWN;
  const lo = min ?? max!;
  const hi = max ?? min!;
  const unit = (m: number) => (m < 60 ? `${m} min` : m < 2880 ? `${Math.round(m / 60)} h` : `${Math.round(m / 1440)} days`);
  if (hi <= 1) return "within minutes";
  return lo === hi ? unit(hi) : `${unit(lo)} – ${unit(hi)}`;
}

// "DIRECT_DEBIT" → "Direct debit".
export function methodText(code: string | null | undefined): string {
  if (!code) return UNKNOWN;
  const s = code.toLowerCase().replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

// "MX" → "Mexico". Falls back to the code.
export function countryName(code: string, locale = "en"): string {
  try {
    return new Intl.DisplayNames([locale], { type: "region" }).of(code) ?? code;
  } catch {
    return code;
  }
}

// Plain-word text for each flag (compare, routes, banks).
export const FLAG_TEXT: Record<string, string> = {
  estimated: "Estimated, not a price from the provider",
  top_of_book: "Uses the best exchange price, which may cover only part of your transfer",
  depth_unknown: "The exchange order size at this price is unknown",
  fee_unknown: "A fee in this route is unknown",
  fee_model_unknown: "How a fee in this route is charged is unknown",
  fee_date_unknown: "The date the fees were checked is unknown",
  parallel_market: "The local exchange price differs from the official rate used for comparison",
  spread_estimated: "The bank does not publish its exchange-rate markup; it is estimated",
  stale: "Data is more than 2 hours old",
  negative_cost: "The estimated payout exceeds the official rate benchmark",
  outlier: "Unusual cost (more than 20%); check with the provider",
  reference_fallback: "Compared with a backup reference rate",
};

export function flagText(flag: string): string {
  return FLAG_TEXT[flag] ?? flag;
}

export const EXCLUDED_TEXT: Record<string, string> = {
  currency_mismatch: "Currency does not match the corridor",
  quality_not_ok: "The quote failed a data check",
  stale: "The quote is more than 2 hours old",
  sender_total_unknown: "The total the sender pays is unknown",
  invalid_amount: "The amount is not valid",
  no_reference_rate: "No reference rate to compare with",
  reference_out_of_window: "The reference rate is too far from the quote time",
  chain_not_supported: "The chain is not supported by a venue",
  missing_leg_data: "Data for one step is missing",
  stale_leg: "Data for one step is too old",
  insufficient_liquidity: "Not enough exchange orders for this amount",
  below_minimum: "Below the minimum amount",
  usd_payout: "The bank only pays out in USD here",
  above_maximum: "Above the maximum amount",
  fees_exceed_amount: "Fees are more than the amount",
};

export function excludedText(reason: string): string {
  return EXCLUDED_TEXT[reason] ?? reason;
}

export const NO_ROUTE_TEXT: Record<string, string> = {
  no_offramp: "No local exchange sells stablecoins for this currency in our data.",
  invalid_amount: "No route for this amount.",
};

export const NO_BANK_TEXT: Record<string, string> = {
  invalid_amount: "No bank estimate for this amount.",
  no_banks: "No bank fee data for this corridor.",
  no_reference_rate: "No reference rate, so no bank estimate.",
  reference_out_of_window: "The reference rate is too old for a bank estimate.",
};

// Short badge labels for flags. The long text is in FLAG_TEXT.
export const FLAG_LABEL: Record<string, string> = {
  estimated: "Estimated",
  top_of_book: "Best price only",
  depth_unknown: "Depth unknown",
  fee_unknown: "Fee unknown",
  fee_model_unknown: "Fee rule unknown",
  fee_date_unknown: "Fee date unknown",
  parallel_market: "Parallel market",
  spread_estimated: "Markup estimated",
  stale: "Old data",
  negative_cost: "Above official rate",
  outlier: "Unusual cost",
  reference_fallback: "Backup rate",
};

export function flagLabel(flag: string): string {
  return FLAG_LABEL[flag] ?? flag;
}

// "bank_account" → "Bank account". Pay-in and pay-out categories.
export function categoryText(category: string | null | undefined): string {
  return methodText(category);
}

// "100" → "$100", "10000" → "$10,000". Only for the fixed USD amount list.
export function amountLabel(amount: string): string {
  const n = formatDecimal(amount, 0);
  return n === UNKNOWN ? amount : `$${n}`;
}

export const VENUE_NAME: Record<string, string> = {
  coinbase: "Coinbase",
  bitso: "Bitso",
  mercado_bitcoin: "Mercado Bitcoin",
  coindcx: "CoinDCX",
  luno: "Luno",
  quidax: "Quidax",
  btcturk: "BtcTurk",
  coins_pro: "Coins.ph",
  indodax: "Indodax",
};

export const CHAIN_NAME: Record<string, string> = {
  base: "Base",
  solana: "Solana",
  arbitrum: "Arbitrum",
  polygon: "Polygon",
  ethereum: "Ethereum",
  tron: "Tron",
};

export const FUNDING_NAME: Record<string, string> = { ach: "bank transfer (ACH)", card: "debit card" };

// Known names, else "some_name" → "Some name".
export function venueName(v: string): string {
  return VENUE_NAME[v] ?? methodText(v);
}
export function chainName(c: string): string {
  return CHAIN_NAME[c] ?? methodText(c);
}
export function fundingName(f: string): string {
  return FUNDING_NAME[f] ?? methodText(f);
}

export const FEE_KIND_TEXT: Record<string, string> = {
  send: "Send fee",
  receive: "Receive fee",
  swift: "SWIFT fee",
  fx_spread: "Exchange-rate markup (estimated)",
};

// "2026-06" → "June 2026"; "2026-10-05" → "5 October 2026"; null → "unknown".
export function formatCheckDate(v: string | null | undefined): string {
  if (!v) return UNKNOWN;
  const m = /^(\d{4})-(\d{2})(?:-(\d{2}))?$/.exec(v);
  if (!m) return v;
  const month = new Date(Date.UTC(2000, Number(m[2]) - 1, 1)).toLocaleString("en", { month: "long", timeZone: "UTC" });
  return m[3] ? `${Number(m[3])} ${month} ${m[1]}` : `${month} ${m[1]}`;
}

// Country name for use inside a sentence: "the Philippines", "the Dominican Republic".
const WITH_THE = new Set(["PH", "DO", "US", "GB", "AE", "NL"]);
export function countryInSentence(code: string): string {
  const name = countryName(code);
  return WITH_THE.has(code) ? `the ${name}` : name;
}

// Round prose amounts only. Keep dates, exchange rates, IDs and links intact.
const CHAT_CURRENCIES = "USD|INR|MXN|PHP|BRL|NGN|IDR|TRY|ARS|DOP|GTQ";
// Links and rates ("1 USD = 17.1234 MXN", "17.1234 MXN per USD", "INR/USD") are matched
// without a captured amount, so they are returned unchanged.
const CHAT_MONEY = new RegExp(
  String.raw`https?:\/\/\S+` +
  String.raw`|\b[\d,]+(?:\.\d+)?\s*(?:${CHAT_CURRENCIES})\s*=\s*[$₹]?[\d,]+(?:\.\d+)?(?:\s*(?:${CHAT_CURRENCIES}))?` +
  String.raw`|\b[\d,]+(?:\.\d+)?\s+(?:${CHAT_CURRENCIES})\s+per\s+(?:${CHAT_CURRENCIES})\b` +
  String.raw`|(?:[$₹]|\b(?:${CHAT_CURRENCIES})\s+)([\d,]+\.\d{3,})` +
  String.raw`|\b([\d,]+\.\d{3,})(?=\s+(?:${CHAT_CURRENCIES})\b(?!\/))`,
  "g");

export function formatChatMoney(text:string) {
  return text.replace(CHAT_MONEY,
    (match, prefixAmount, suffixAmount) => {
      const value = prefixAmount ?? suffixAmount;
      if (!value) return match;
      const decimal = value.replaceAll(",","");
      const formatted = formatDecimal(decimal,2);
      if (formatted === UNKNOWN) return match;
      return match.replace(value, formatted === "0.00" && /[1-9]/.test(decimal) ? "<0.01" : formatted);
    });
}
