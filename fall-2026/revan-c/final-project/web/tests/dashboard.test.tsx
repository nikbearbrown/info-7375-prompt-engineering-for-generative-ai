import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, type ApiClient } from "@/lib/api";
import type { CompareRequest, CompareResponse, Corridor, DataStatus } from "@/lib/types";
import { Dashboard } from "@/components/Dashboard";
import { selectionFromQuery, selectionToQuery } from "@/lib/selection";
import { FreshnessBadge } from "@/components/FreshnessBadge";
import compareMxRaw from "./fixtures/compare-us-mx-100.json";
import corridorsRaw from "./fixtures/corridors.json";
import statusRaw from "./fixtures/data-status.json";

const compareMx = compareMxRaw as unknown as CompareResponse;
const corridors = (corridorsRaw as { data: Corridor[] }).data;
const status = statusRaw as DataStatus;

function fakeClient(compare: (req: CompareRequest) => Promise<CompareResponse>): ApiClient & { calls: CompareRequest[] } {
  const calls: CompareRequest[] = [];
  return {
    calls,
    routeHistory: async () => { throw new Error("unavailable"); },
    corridors: async () => corridors,
    dataStatus: async () => status,
    compare: (req: CompareRequest) => { calls.push(req); return compare(req); },
    history: async () => { throw new Error("not used"); },
  };
}

beforeEach(() => window.history.replaceState(null, "", "/"));
afterEach(() => vi.useRealTimers());

describe("selection in the URL", () => {
  it("reads good values and drops bad ones", () => {
    expect(selectionFromQuery("?corridor=us-in&amount=500&pay_out=cash_pickup")).toEqual({ corridor: "US-IN", amount: "500", payIn: "", payOut: "cash_pickup" });
    expect(selectionFromQuery("?corridor=<x>&amount=123&pay_in=DROP%20TABLE")).toEqual({ corridor: "US-MX", amount: "100", payIn: "", payOut: "" });
  });
  it("writes only set filters", () => {
    expect(selectionToQuery({ corridor: "US-MX", amount: "100", payIn: "", payOut: "" })).toBe("?corridor=US-MX&amount=100");
  });
});

describe("Dashboard", () => {
  it("shows the ranked quotes, the best first, with API numbers", async () => {
    const client = fakeClient(async () => compareMx);
    render(<Dashboard client={client} />);
    expect(screen.getByRole("status", { name: /loading quotes/i })).toBeInTheDocument();
    expect(await screen.findByText(/Best direct quote:/)).toHaveTextContent("Wise — they receive 1,958.78 MXN when you pay 100.00 USD. 33 quotes compared.");
    const rows = within(screen.getByRole("table", { name: /Direct quotes/ })).getAllByRole("row");
    expect(rows[1]).toHaveTextContent("1–3 days (ACH)");
    expect(rows).toHaveLength(1 + 5); // header + first five routes
    expect(within(rows[1]!).getByText("1,976.76 MXN")).toBeInTheDocument();
    expect(within(rows[2]!).getByText("1,958.78 MXN")).toBeInTheDocument();
    expect(within(rows[2]!).getByText("1.64%")).toBeInTheDocument();
    expect(client.calls[0]).toEqual({ corridor: "US-MX", amount: "100", include_routes: true, include_banks: true });
    expect(screen.getByRole("heading", { name: "Send $100 to Mexico" })).toBeInTheDocument();
  });

  it("previews alternate payouts without carrying over fees and switches to direct steps", async () => {
    render(<Dashboard client={fakeClient(async () => compareMx)} />);
    const networks = await screen.findByRole("group", { name: "Network" });
    expect(screen.getByText("15.54 MXN fee")).toBeInTheDocument();
    const eth = within(networks).getByRole("button", { name: /Ethereum/ });
    fireEvent.click(eth);
    expect(eth).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText(/Ethereum preview/)).toHaveTextContent("19.7654");
    expect(screen.queryByText("15.54 MXN fee")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Wise Bank account/ }));
    expect(screen.getByText("Pay in")).toBeInTheDocument();
    expect(networks).not.toBeInTheDocument();
  });

  it("shows all rows and opens a breakdown", async () => {
    render(<Dashboard client={fakeClient(async () => compareMx)} />);
    fireEvent.click(await screen.findByRole("button", { name: "View all 37 routes" }));
    expect(within(screen.getByRole("table", { name: /Direct quotes/ })).getAllByRole("row")).toHaveLength(38);
    const toggle = screen.getByRole("button", { name: "Details for Wise, rank 1" });
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText("1.69 USD, included in what you pay")).toBeInTheDocument();
    expect(screen.getByText("Indicative (not a guaranteed price)")).toBeInTheDocument();
  });

  it("sends a filter, updates the URL, and keeps the method options", async () => {
    const client = fakeClient(async () => compareMx);
    render(<Dashboard client={client} />);
    await screen.findByText(/Best direct quote:/);
    const select = screen.getByLabelText("They receive by");
    expect(within(select).getAllByRole("option").map((o) => o.getAttribute("value"))).toEqual(["", "bank_deposit", "cash_pickup", "mobile_wallet"]);
    fireEvent.change(select, { target: { value: "cash_pickup" } });
    await waitFor(() => expect(client.calls).toHaveLength(2));
    expect(client.calls[1]).toMatchObject({ pay_out: ["cash_pickup"] });
    expect(window.location.search).toBe("?corridor=US-MX&amount=100&pay_out=cash_pickup");
  });

  it("reads the selection from the link", async () => {
    window.history.replaceState(null, "", "/?corridor=US-IN&amount=500");
    const client = fakeClient(async () => compareMx);
    render(<Dashboard client={client} />);
    await waitFor(() => expect(client.calls[0]).toMatchObject({ corridor: "US-IN", amount: "500" }));
  });

  it("shows the empty state with a hint when a filter is set", async () => {
    window.history.replaceState(null, "", "/?corridor=US-MX&amount=100&pay_in=wallet");
    render(<Dashboard client={fakeClient(async () => ({ ...compareMx, results: [] }))} />);
    expect(await screen.findByText(/No direct quotes for this amount and these methods/)).toBeInTheDocument();
    expect(screen.getByText(/Any method/, { selector: "p" })).toBeInTheDocument();
  });

  it("shows a rate-limit error with the wait time and retries", async () => {
    let fail = true;
    const client = fakeClient(async () => {
      if (fail) throw new ApiError("too many requests; try again later", 429, "rate_limited", "req-1", 20);
      return compareMx;
    });
    render(<Dashboard client={client} />);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Too many requests. Wait 20 seconds, then try again.");
    expect(alert).toHaveTextContent("req-1");
    fail = false;
    fireEvent.click(within(alert).getByRole("button", { name: "Try again" }));
    expect(await screen.findByText(/Best direct quote:/)).toBeInTheDocument();
  });

  it("shows a network error", async () => {
    render(<Dashboard client={fakeClient(async () => { throw new ApiError("The API cannot be reached. Check your connection.", 0, "network_error"); })} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("The API cannot be reached.");
  });

  it("keeps the old table while a new comparison loads", async () => {
    let resolveSecond: (v: CompareResponse) => void = () => {};
    let n = 0;
    const client = fakeClient(() => (++n === 1 ? Promise.resolve(compareMx) : new Promise((r) => { resolveSecond = r; })));
    render(<Dashboard client={client} />);
    await screen.findByText(/Best direct quote:/);
    fireEvent.change(screen.getByLabelText("Amount you send"), { target: { value: "500" } });
    expect(await screen.findByText("Updating…")).toBeInTheDocument();
    expect(screen.getByText(/Best direct quote:/)).toBeInTheDocument();
    await act(async () => resolveSecond({ ...compareMx, amount: "500" }));
    await waitFor(() => expect(screen.queryByText("Updating…")).not.toBeInTheDocument());
  });
});

describe("FreshnessBadge", () => {
  it("shows the UTC time and the age", () => {
    const s: DataStatus = { checked_at: "x", stale_after_hours: 2, data: [
      { job: "remittance:wise", last_run: null, last_success_at: "2026-12-17T23:02:00Z", stale: false },
    ] };
    render(<FreshnessBadge status={s} error={false} now={new Date("2026-12-17T23:14:00Z")} />);
    expect(screen.getByRole("status")).toHaveTextContent("Quotes updated at 23:02 UTC");
    expect(screen.getByRole("status")).toHaveTextContent("12 minutes ago");
  });
  it("warns about old quotes and names the job", () => {
    const s: DataStatus = { checked_at: "x", stale_after_hours: 2, data: [
      { job: "remittance:wise", last_run: null, last_success_at: "2026-12-17T19:00:00Z", stale: true },
    ] };
    render(<FreshnessBadge status={s} error={false} />);
    expect(screen.getByRole("status")).toHaveTextContent("Warning: some quotes are old.");
    expect(screen.getByRole("status")).toHaveTextContent("Not updated in the last 2 hours: Wise quotes.");
  });
  it("lists sources that did not report and keeps the data time", () => {
    const s: DataStatus = { checked_at: "x", stale_after_hours: 2, data: [
      { job: "remittance:wise", last_run: null, last_success_at: "2026-12-17T23:02:00Z", stale: false },
      { job: "fx", last_run: null, last_success_at: null, last_data_at: "2026-12-17T22:11:00Z", stale: false,
        issues: [{ provider: "Quidax", message: "quidax_tickers: no usdcusdt buy price" }, { provider: "", message: "deadline" }] },
    ] };
    render(<FreshnessBadge status={s} error={false} now={new Date("2026-12-17T23:14:00Z")} />);
    const badge = screen.getByRole("status");
    expect(badge).toHaveTextContent("Quotes updated at 23:02 UTC");
    expect(badge).not.toHaveTextContent("Warning: some quotes are old.");
    expect(badge).not.toHaveTextContent("Not updated");
    expect(badge).toHaveTextContent(
      "Some sources did not report in the last update: Quidax, reference exchange rates and exchange prices. Data from the other sources is up to date.",
    );
    expect(badge).toHaveTextContent("Quidax: quidax_tickers: no usdcusdt buy price");
  });
  it("says when the status check failed", () => {
    render(<FreshnessBadge status={null} error />);
    expect(screen.getByRole("status")).toHaveTextContent("Data freshness is unknown");
  });
});
