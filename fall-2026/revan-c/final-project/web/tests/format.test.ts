import { describe, expect, it } from "vitest";
import {
  countryName,
  excludedText,
  flagText,
  FLAG_TEXT,
  formatAge,
  formatDecimal,
  formatDelivery,
  formatMoney,
  formatPercent,
  formatRate,
  formatUtcDateTime,
  formatUtcTime,
  methodText,
} from "@/lib/format";

describe("formatDecimal", () => {
  it("rounds half-up and groups thousands", () => {
    expect(formatDecimal("1958.78000000", 2)).toBe("1,958.78");
    expect(formatDecimal("1976.76006000", 2)).toBe("1,976.76");
    expect(formatDecimal("0.005", 2)).toBe("0.01");
    expect(formatDecimal("0.004999", 2)).toBe("0.00");
    expect(formatDecimal("1234567.895", 2)).toBe("1,234,567.90");
    expect(formatDecimal("19.924500000000", 4)).toBe("19.9245");
    expect(formatDecimal("100", 0)).toBe("100");
  });

  it("keeps exact digits for long decimals (no float error)", () => {
    expect(formatDecimal("0.1000000000000000055511151231257827", 2)).toBe("0.10");
    expect(formatDecimal("9007199254740993.125", 2)).toBe("9,007,199,254,740,993.13");
  });

  it("uses a real minus sign and rounds negatives away from zero", () => {
    expect(formatDecimal("-7.125", 2)).toBe("−7.13");
    expect(formatDecimal("-1234.5", 0)).toBe("−1,235");
  });

  it("shows no minus sign for a negative that rounds to zero", () => {
    expect(formatDecimal("-0.001", 2)).toBe("0.00");
  });

  it("gives unknown for null and bad input, never 0", () => {
    for (const v of [null, undefined, "", "abc", "1e5", "NaN", "1,000"]) {
      expect(formatDecimal(v as string | null, 2)).toBe("unknown");
    }
  });
});

describe("money, rate, percent", () => {
  it("adds the currency", () => {
    expect(formatMoney("1958.78", "MXN")).toBe("1,958.78 MXN");
    expect(formatMoney("1.69000000", "USD")).toBe("1.69 USD");
    expect(formatMoney(null, "USD")).toBe("unknown");
    expect(formatMoney("5")).toBe("5.00");
  });
  it("formats rates with 4 places and percent with 2", () => {
    expect(formatRate("19.58780000")).toBe("19.5878");
    expect(formatPercent("1.6406")).toBe("1.64%");
    expect(formatPercent("-8.0450")).toBe("−8.05%");
    expect(formatPercent(null)).toBe("unknown");
  });
});

describe("time", () => {
  const now = new Date("2026-12-17T23:04:18Z");
  it("formats UTC time", () => {
    expect(formatUtcTime("2026-12-17T22:03:58.693Z")).toBe("22:03 UTC");
    expect(formatUtcDateTime("2026-12-17T22:03:58.693Z")).toBe("2026-12-17 22:03 UTC");
    expect(formatUtcTime("bad")).toBe("unknown");
    expect(formatUtcTime(null)).toBe("unknown");
  });
  it("formats age", () => {
    expect(formatAge("2026-12-17T23:04:00Z", now)).toBe("just now");
    expect(formatAge("2026-12-17T23:03:00Z", now)).toBe("1 minute ago");
    expect(formatAge("2026-12-17T22:03:58Z", now)).toBe("1 hour ago");
    expect(formatAge("2026-12-17T22:52:00Z", now)).toBe("12 minutes ago");
    expect(formatAge("2026-12-15T22:00:00Z", now)).toBe("2 days ago");
    expect(formatAge(null, now)).toBe("unknown");
  });
});

describe("text helpers", () => {
  it("formats delivery", () => {
    expect(formatDelivery(1, 1)).toBe("within minutes");
    expect(formatDelivery(60, 2880)).toBe("1 h – 2 days");
    expect(formatDelivery(null, null)).toBe("unknown");
    expect(formatDelivery(null, null, "Next day")).toBe("Next day");
  });
  it("formats methods and countries", () => {
    expect(methodText("DIRECT_DEBIT")).toBe("Direct debit");
    expect(methodText(null)).toBe("unknown");
    expect(countryName("MX")).toBe("Mexico");
  });
  it("has text for every flag in the API contract", () => {
    const flags = [
      "estimated", "top_of_book", "depth_unknown", "fee_unknown", "fee_model_unknown",
      "fee_date_unknown", "parallel_market", "spread_estimated", "stale", "negative_cost",
      "outlier", "reference_fallback",
    ];
    for (const f of flags) expect(FLAG_TEXT[f], f).toBeTruthy();
    expect(flagText("new_flag")).toBe("new_flag");
  });
  it("has text for every exclusion reason in the API contract", () => {
    const reasons = [
      "currency_mismatch", "quality_not_ok", "stale", "sender_total_unknown", "invalid_amount",
      "no_reference_rate", "reference_out_of_window", "chain_not_supported", "missing_leg_data",
      "stale_leg", "insufficient_liquidity", "below_minimum", "usd_payout", "above_maximum",
      "fees_exceed_amount",
    ];
    for (const r of reasons) expect(excludedText(r)).not.toBe(r);
  });
});

import { countryInSentence } from "@/lib/format";
describe("countryInSentence", () => {
  it("adds 'the' where English needs it", () => {
    expect(countryInSentence("PH")).toBe("the Philippines");
    expect(countryInSentence("DO")).toBe("the Dominican Republic");
    expect(countryInSentence("MX")).toBe("Mexico");
  });
});
