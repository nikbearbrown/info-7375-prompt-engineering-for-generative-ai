import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ApiClient } from "@/lib/api";
import type { CompareResponse, HistoryPage, Quote } from "@/lib/types";
import { hourBuckets, niceTicks, picksFrom, pointsFrom, segments, type Series } from "@/lib/history";
import { DataStartNote, HistoryChart } from "@/components/HistoryChart";
import compareMxRaw from "./fixtures/compare-us-mx-100.json";
import historyRaw from "./fixtures/history-us-mx-100-wise.json";

const compareMx = compareMxRaw as unknown as CompareResponse;
const base = (historyRaw as unknown as HistoryPage).data[0]!;

function q(observed_at: string, recipient_amount: string | null, extra: Partial<Quote> = {}): Quote {
  return { ...base, observed_at, recipient_amount, ...extra };
}

describe("history helpers", () => {
  it("picks the top three payment methods even when a provider repeats", () => {
    const picks = picksFrom(compareMx.results);
    expect(picks.map(p => p.id)).toEqual(compareMx.results.slice(0, 3).map(({quote}) => quote.provider + ":" + quote.variant));
    expect(picks[0]).toMatchObject({ name: "1. Wise · Direct debit → Bank deposit", variant: "wise_v4_comparison:DIRECT_DEBIT>BANK_TRANSFER" });
  });

  it("makes points oldest first, keeps decimal strings, drops bad rows and duplicates", () => {
    const pts = pointsFrom([
      q("2026-12-17T22:03:00Z", "1958.78000000"),
      q("2026-12-17T22:03:00Z", "1.00"),
      q("2026-12-17T21:03:00Z", "1960.12345678"),
      q("2026-12-17T20:03:00Z", null),
      q("bad", "1"),
    ]);
    expect(pts.map((p) => p.value)).toEqual(["1960.12345678", "1958.78000000"]);
    expect(pts[0]!.y).toBeCloseTo(1960.12345678);
  });

  it("breaks the line at gaps longer than 3 hours", () => {
    const pts = pointsFrom(["01", "02", "06", "07"].map((h) => q(`2026-12-17T${h}:00:00Z`, "1")));
    expect(segments(pts).map((s) => s.length)).toEqual([2, 2]);
  });

  it("groups by UTC hour; the newest point of an hour wins", () => {
    const wise: Series = { id: "wise", name: "Wise", points: pointsFrom([q("2026-12-17T10:03:00Z", "1"), q("2026-12-17T10:40:00Z", "2"), q("2026-12-17T11:03:00Z", "3")]) };
    const wu: Series = { id: "western_union", name: "WU", points: pointsFrom([q("2026-12-17T10:02:00Z", "9")]) };
    const b = hourBuckets([wise, wu]);
    expect(b.hours.map((h) => new Date(h).toISOString())).toEqual(["2026-12-17T10:00:00.000Z", "2026-12-17T11:00:00.000Z"]);
    expect(b.at(wise, b.hours[0]!)?.value).toBe("2");
    expect(b.at(wu, b.hours[0]!)?.value).toBe("9");
    expect(b.at(wu, b.hours[1]!)).toBeUndefined();
  });

  it("makes round axis ticks", () => {
    expect(niceTicks(1948, 1966, 4).values).toEqual([1950, 1955, 1960, 1965]);
    expect(niceTicks(0.91, 0.95, 4)).toEqual({ values: [0.91, 0.92, 0.93, 0.94, 0.95], decimals: 2 });
    expect(niceTicks(100, 100).values.length).toBeGreaterThan(0);
  });


});

function fakeClient(history: ApiClient["history"]): ApiClient {
  return {
    routeHistory: async () => { throw new Error("unavailable"); },
    corridors: async () => [],
    dataStatus: async () => { throw new Error("not used"); },
    compare: async () => compareMx,
    history,
  };
}

const page = (data: Quote[], next_cursor: string | null = null): HistoryPage => ({ checked_at: "", stale_after_hours: 2, data, next_cursor, from: "", to: "" });

describe("HistoryChart", () => {
  it("asks for three distinct variants, draws lines, and has a table view", async () => {
    const now = Date.now();
    const iso = (hAgo: number) => new Date(now - hAgo * 3600_000).toISOString();
    const history = vi.fn<ApiClient["history"]>(async (p) =>
      page(p.provider === "wise"
        ? [q(iso(1), "1958.78000000"), q(iso(2), "1960.10000000")]
        : [q(iso(1), "1947.00000000", { sender_total: "101.99000000" })]),
    );
    render(<HistoryChart client={fakeClient(history)} corridor="US-MX" amount="100" results={compareMx.results} />);
    await waitFor(() => expect(screen.getByRole("img", { name: /Line chart/ })).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", {name:/Expand chart/}));
    expect(screen.getByRole("img")).toHaveAttribute("height","320");
    fireEvent.click(screen.getByRole("button", {name:/Compact chart/}));
    expect(screen.getByRole("img")).toHaveAttribute("height","136");
    expect(history).toHaveBeenCalledTimes(3);
    expect(history.mock.calls[0]![0]).toMatchObject({ corridor: "US-MX", amount: "100", provider: "wise", variant: "wise_v4_comparison:DIRECT_DEBIT>BANK_TRANSFER", limit: 200 });
    expect(screen.getByText(/Routes 1 and 2 have identical hourly payouts/)).toBeInTheDocument();
    const lines = screen.getByRole("img").querySelectorAll("polyline");
    expect(lines[0]).not.toHaveAttribute("stroke-dasharray");
    expect(lines[1]).toHaveAttribute("stroke-dasharray");
    const legend = screen.getByRole("list", { name: "Legend" });
    expect(within(legend).getAllByRole("listitem").map((li) => li.textContent)).toEqual([
      "1. Wise · Direct debit → Bank deposit",
      "2. Wise · Debit → Bank deposit",
      "3. Western Union · Bank account → Direct to Bank",
    ]);
    const table = screen.getByRole("table", { name: /Amount received by hour/ });
    const rows = within(table).getAllByRole("row");
    expect(rows).toHaveLength(1 + 2);
    expect(rows[1]).toHaveTextContent("1,958.78 MXN");
    expect(rows[1]).toHaveTextContent("1,947.00 MXN for 101.99 USD");
  });

  it("shows the tooltip from the keyboard with all series", async () => {
    const iso = new Date(Date.now() - 3600_000).toISOString();
    const history = vi.fn<ApiClient["history"]>(async (p) => page([q(iso, p.provider !== "wise" ? "1947.00" : p.variant?.includes("DIRECT_DEBIT") ? "1958.78" : "1938.06")]));
    render(<HistoryChart client={fakeClient(history)} corridor="US-MX" amount="100" results={compareMx.results} />);
    const hit = await screen.findByLabelText(/Chart points/);
    fireEvent.focus(hit);
    const tip = await screen.findByText(/Hourly check/);
    expect(tip.parentElement).toHaveTextContent("1,958.78 MXN");
    expect(tip.parentElement).toHaveTextContent("1,938.06 MXN");
    expect(tip.parentElement).toHaveTextContent("1,947.00 MXN");
  });

  it("shares a replay across chains, leaves missing hours blank and mixes direct quotes", async () => {
    const now = Date.now();
    const iso = (ago: number) => new Date(now - ago * 3600_000).toISOString();
    const routes = compareMx.routes!.results.slice(0, 3);
    const client = fakeClient(async () => page([q(iso(1), "1958.78"), q(iso(2), "1960")]));
    client.routeHistory = vi.fn(async () => ({
      from: iso(24), to: iso(0), currency: "MXN",
      data: [4, 3, 1].flatMap(ago => routes.map(route => ({
        route_id: route.route_id, as_of: iso(ago), sender_total: route.sender_total,
        recipient_amount: route.recipient_amount,
      }))),
    }));
    render(<HistoryChart client={client} corridor="US-MX" amount="100" results={[...routes, ...compareMx.results]} checkedAt={iso(0)} />);
    const chart = await screen.findByRole("img");
    expect(client.routeHistory).toHaveBeenCalledTimes(1);
    expect(chart.querySelectorAll("polyline")).toHaveLength(3);
    expect(chart.querySelectorAll("circle")).toHaveLength(3);
    expect(screen.getByRole("table")).toHaveTextContent("1,976.76 MXN");
    expect(screen.getByRole("table")).toHaveTextContent("1,928.53 MXN");
    fireEvent.change(screen.getByLabelText("Routes on chart"), { target: { value: "mixed" } });
    const legend = await screen.findByRole("list", { name: "Legend" });
    expect(legend).toHaveTextContent("Wise");
    expect(legend).toHaveTextContent("USDC");
    expect(screen.getByRole("table")).toHaveTextContent("1,958.78 MXN");
    expect(screen.getByText(/historical prices and current fee schedules/)).toBeInTheDocument();
  });

  it("shows a calculated route once and can switch to three direct histories", async () => {
    const now = new Date().toISOString();
    const history = vi.fn<ApiClient["history"]>(async () => page([q(now, "1900")]));
    const rows = [compareMx.routes!.results[0]!, ...compareMx.results];
    render(<HistoryChart client={fakeClient(history)} corridor="US-MX" amount="100" results={rows} checkedAt={now} />);
    const legend = await screen.findByRole("list", { name: "Legend" });
    expect(legend).toHaveTextContent("1. USDC · Base · ACH · Bitso");
    expect(legend).toHaveTextContent("3. Wise · Debit");
    expect(history).toHaveBeenCalledTimes(2);
    expect(screen.getByText(/Stablecoin history unavailable/)).toBeInTheDocument();
    expect(screen.getByRole("table")).toHaveTextContent("1,976.76 MXN");
    fireEvent.change(screen.getByLabelText("Routes on chart"), { target: { value: "direct" } });
    expect(await screen.findByRole("list", { name: "Legend" })).toHaveTextContent("3. Western Union");
    expect(screen.queryByText(/Stablecoin history unavailable/)).not.toBeInTheDocument();
  });

  it("switches to 7 days and asks again", async () => {
    const history = vi.fn<ApiClient["history"]>(async () => page([q(new Date().toISOString(), "1")]));
    render(<HistoryChart client={fakeClient(history)} corridor="US-MX" amount="100" results={compareMx.results} />);
    await screen.findByRole("img", { name: /Line chart/ });
    fireEvent.click(screen.getByRole("button", { name: "7 days" }));
    await waitFor(() => expect(history).toHaveBeenCalledTimes(6));
    const p = history.mock.calls[3]![0];
    expect(Date.parse(p.to!) - Date.parse(p.from!)).toBe(168 * 3600_000);
    expect(screen.getByRole("button", { name: "7 days" })).toHaveAttribute("aria-pressed", "true");
  });

  it("follows the cursor to a second page, but not further", async () => {
    const history = vi.fn<ApiClient["history"]>(async (p) => page([q(new Date().toISOString(), "1")], p.cursor ? "again" : "next"));
    render(<HistoryChart client={fakeClient(history)} corridor="US-MX" amount="100" results={compareMx.results.slice(0, 1)} />);
    await screen.findByRole("img", { name: /Line chart/ });
    expect(history).toHaveBeenCalledTimes(2);
    expect(history.mock.calls[1]![0].cursor).toBe("next");
  });

  it("shows an empty state and an error", async () => {
    const { unmount } = render(<HistoryChart client={fakeClient(async () => page([]))} corridor="US-MX" amount="100" results={compareMx.results} />);
    expect(await screen.findByText(/No stored quotes/)).toBeInTheDocument();
    unmount();
    render(<HistoryChart client={fakeClient(async () => { throw new Error("x"); })} corridor="US-MX" amount="100" results={compareMx.results} />);
    expect(await screen.findByRole("alert")).toBeInTheDocument();
  });

  it("says when the stored data starts", () => {
    const from = Date.parse("2026-12-10T00:00:00Z");
    const s: Series = { id: "wise", name: "Wise", points: pointsFrom([q("2026-12-16T18:03:00Z", "1")]) };
    render(<DataStartNote series={[s]} from={from} />);
    expect(screen.getByText(/since 2026-12-16 18:03 UTC/)).toBeInTheDocument();
  });
});
