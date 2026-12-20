import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { CompareResponse } from "@/lib/types";
import { BanksSection, ExcludedSummary, MarketNote, RoutesSection } from "@/components/Estimates";
import { hasMarketGap } from "@/components/Dashboard";
import { formatCheckDate } from "@/lib/format";
import mxRaw from "./fixtures/compare-us-mx-100.json";
import gtRaw from "./fixtures/compare-us-gt-100.json";
import ngRaw from "./fixtures/compare-us-ng-1000.json";
import doRaw from "./fixtures/compare-us-do-1000.json";

const mx = mxRaw as unknown as CompareResponse;
const gt = gtRaw as unknown as CompareResponse;
const ng = ngRaw as unknown as CompareResponse;
const dr = doRaw as unknown as CompareResponse;

describe("RoutesSection", () => {
  it("shows one card per route with the 3 steps, rank and flags in plain words", () => {
    render(<RoutesSection routes={mx.routes} country="Mexico" />);
    const cards = screen.getAllByRole("article");
    expect(cards).toHaveLength(mx.routes!.results.length);
    const first = cards[0]!;
    expect(within(first).getByRole("heading")).toHaveTextContent("USDC on Base → Bitso");
    expect(first).toHaveTextContent("Pay by bank transfer (ACH)");
    expect(first).toHaveTextContent("They receive about 1,976.76 MXN");
    expect(first).toHaveTextContent("Would rank #1 among the direct quotes.");
    expect(within(first).getAllByRole("listitem")[0]).toHaveTextContent("Buy 100.00 USDC on Coinbase (fee 0.00 USD)");
    expect(first).toHaveTextContent("Sell on Bitso at 19.9230: 1,976.76 MXN (fee 15.54 MXN)");
    expect(first).toHaveTextContent("Uses the best exchange price");
    expect(first).toHaveTextContent("Oldest known fee check: June 2026");
    expect(first).toHaveTextContent("Other chains: Solana 1,976.76 MXN, Ethereum 1,976.54 MXN");
    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("Estimated");
  });

  it("gives the reason when there is no route", () => {
    render(<RoutesSection routes={gt.routes} country="Guatemala" />);
    expect(screen.queryAllByRole("article")).toHaveLength(0);
    expect(screen.getByText("No local exchange sells stablecoins for this currency in our data.")).toBeInTheDocument();
  });

  it("counts excluded routes by reason", () => {
    render(<RoutesSection routes={ng.routes} country="Nigeria" />);
    expect(screen.getByText("2 routes not shown")).toBeInTheDocument();
    expect(screen.getByText("Not enough exchange orders for this amount: 2")).toBeInTheDocument();
  });
});

describe("BanksSection", () => {
  it("shows typical amount, range, breakdown and safe source links", () => {
    render(<BanksSection banks={mx.banks} currency="MXN" />);
    const first = screen.getAllByRole("article")[0]!;
    expect(within(first).getByRole("heading")).toHaveTextContent("Citi Standard Account");
    expect(first).toHaveTextContent("They receive about 1,951.62 MXN");
    expect(first).toHaveTextContent("Range 1,931.71 MXN – 1,961.58 MXN");
    expect(first).toHaveTextContent("Would rank #2 among the direct quotes.");
    const table = within(first).getByRole("table");
    expect(within(table).getByRole("row", { name: /Exchange-rate markup \(estimated\) 2.00 USD 1.50 – 3.00/ })).toBeInTheDocument();
    expect(within(table).getByRole("row", { name: /Total 2.00 USD 1.50 – 3.00/ })).toBeInTheDocument();
    expect(first).toHaveTextContent("The bank does not publish its exchange-rate markup; it is estimated");
    expect(first).not.toHaveTextContent("Fees checked:"); // date unknown: the flag says it
    const links = within(first).getAllByRole("link");
    expect(links.map((a) => a.getAttribute("href"))).toEqual([
      "https://www.citi.com/online-services/wire-transfers",
      "https://www.bestexchangerates.com/rates/citibank-usd-to-mxn",
    ]);
    for (const a of links) expect(a).toHaveAttribute("rel", "noopener noreferrer nofollow");
  });

  it("counts excluded bank options", () => {
    render(<BanksSection banks={dr.banks} currency="DOP" />);
    expect(screen.getByText("4 bank options not shown")).toBeInTheDocument();
    expect(screen.getByText("The bank only pays out in USD here: 4")).toBeInTheDocument();
  });

  it("drops a source that is not an https link", () => {
    const bank = { ...mx.banks!.results[0]!, source: "javascript:alert(1) · https://ok.example/x" };
    render(<BanksSection banks={{ ...mx.banks!, results: [bank] }} currency="MXN" />);
    expect(screen.getAllByRole("link").map((a) => a.getAttribute("href"))).toEqual(["https://ok.example/x"]);
  });
});

describe("market note and helpers", () => {
  it("knows when the market gap note is needed", () => {
    expect(hasMarketGap(ng)).toBe(true);
    expect(hasMarketGap(mx)).toBe(false);
  });
  it("explains the negative cost", () => {
    render(<MarketNote country="Nigeria" />);
    expect(screen.getByRole("complementary")).toHaveTextContent("This is correct, not an error.");
  });
  it("renders nothing for no excluded items", () => {
    const { container } = render(<ExcludedSummary items={[]} noun="quote" />);
    expect(container).toBeEmptyDOMElement();
  });
  it("formats check dates", () => {
    expect(formatCheckDate("2026-06")).toBe("June 2026");
    expect(formatCheckDate("2026-10-05")).toBe("5 October 2026");
    expect(formatCheckDate(null)).toBe("unknown");
  });
});

it("shows estimated funding and destination payout separately", () => {
  const routes = structuredClone(mx.routes!);
  routes.results[0]!.timing = { summary: "1–3 days (ACH)", funding: "1–3 days", network: "Under 1 min", payout: "10–45 min" };
  render(<RoutesSection routes={routes} country="Mexico" />);
  expect(screen.getAllByText(/Estimated timing · 1–3 days/).length).toBeGreaterThan(0);
  expect(screen.getByText(/Network · Under 1 min/)).toHaveTextContent("Payout · 10–45 min");
});
