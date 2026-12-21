import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/api";
import type { ChatEvent, ChatOptions } from "@/lib/sse";
import type { ChatMessage } from "@/lib/types";
import { buildHistory, chatErrorText, questionsLeft, toolText, type Turn, MAX_ANSWER_CHARS } from "@/lib/chat";
import { Chat } from "@/components/Chat";

beforeEach(() => window.history.replaceState(null, "", "/?corridor=US-PH&amount=200"));

const turn = (id: number, status: Turn["status"], answer = `answer ${id}`): Turn => ({
  id, question: `question ${id}`, answer, status, tool: null, error: null, meta: null,
});

describe("buildHistory", () => {
  it("sends earlier done turns as text and ends with the new question", () => {
    const h = buildHistory([turn(1, "done"), turn(2, "error"), turn(3, "stopped"), turn(4, "fallback")], "new");
    expect(h).toEqual([
      { role: "user", content: "question 1" },
      { role: "assistant", content: "answer 1" },
      { role: "user", content: "question 4" },
      { role: "assistant", content: "answer 4" },
      { role: "user", content: "new" },
    ]);
  });
  it("cuts long answers and keeps at most 20 user messages", () => {
    const many = Array.from({ length: 25 }, (_, i) => turn(i + 1, "done"));
    const h = buildHistory(many, "new");
    expect(h.filter((m) => m.role === "user")).toHaveLength(20);
    expect(h[0]).toEqual({ role: "user", content: "question 7" });
    const long = buildHistory([turn(1, "done", "x".repeat(9000))], "q");
    expect(long[1]!.content).toHaveLength(MAX_ANSWER_CHARS);
  });
  it("drops the oldest turns until the body is under 60 KB", () => {
    const big = Array.from({ length: 12 }, (_, i) => turn(i + 1, "done", "y".repeat(7000)));
    const h = buildHistory(big, "q");
    expect(new TextEncoder().encode(JSON.stringify({ messages: h })).length).toBeLessThanOrEqual(60_000);
    expect(h.at(-1)).toEqual({ role: "user", content: "q" });
    expect(h.at(-3)!.content).toBe("question 12");
  });
  it("counts questions left and names tools and errors", () => {
    expect(questionsLeft(Array.from({ length: 20 }, (_, i) => turn(i, "done")))).toBe(0);
    expect(toolText("compare_routes")).toMatch(/Comparing/);
    expect(toolText("other")).toBe("Looking up data…");
    expect(chatErrorText("budget_exhausted")).toMatch(/daily limit/);
    expect(chatErrorText("rate_limited", 12)).toBe("Too many questions. Wait 12 seconds, then ask again.");
  });
});

// A fake stream that plays events and then returns the last one.
function fakeStream(events: ChatEvent[], hold?: Promise<void>) {
  return vi.fn(async (_messages: ChatMessage[], opts: ChatOptions) => {
    for (const ev of events.slice(0, -1)) opts.onEvent(ev);
    if (hold) await hold;
    const last = events.at(-1)!;
    opts.onEvent(last);
    return last;
  });
}

const DONE: ChatEvent = { kind: "done", text: "**Wise** gives 12,691.15 PHP.\n\n- fast\n- cheap", stop_reason: "end_turn", passes: 2, tools: 1, cost_usd: 0.0012, seconds: 7.4, model: "claude-haiku-5-5", request_id: "r1" };

describe("Chat", () => {
  it("shows example questions for the selected country and amount", () => {
    render(<Chat stream={fakeStream([DONE])} />);
    const list = screen.getByRole("list", { name: "Example questions" });
    expect(within(list).getAllByRole("button")[0]).toHaveTextContent("What is the cheapest way to send $200 to the Philippines?");
  });

  it("streams tool status and text, then shows the final Markdown answer", async () => {
    let release: () => void = () => {};
    const hold = new Promise<void>((r) => { release = r; });
    const stream = fakeStream([
      { kind: "tool", name: "compare_routes", status: "start" },
      DONE,
    ], hold);
    render(<Chat stream={stream} />);
    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "Cheapest to PH?" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(await screen.findByText("Comparing providers, routes and banks…")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Stop" })).toBeInTheDocument();
    await act(async () => release());
    const log = screen.getByRole("log");
    await waitFor(() => expect(within(log).getByText("Wise").tagName).toBe("STRONG"));
    expect(within(log).getAllByRole("listitem").map((li) => li.textContent)).toEqual(["fast", "cheap"]);
    expect(log).toHaveTextContent("Answer in 7 s by Claude Haiku 5.5.");
    expect(stream.mock.calls[0]![0]).toEqual([{ role: "user", content: "Cheapest to PH?" }]);
  });

  it("sends the history as text with the next question", async () => {
    const stream = fakeStream([DONE]);
    render(<Chat stream={stream} />);
    fireEvent.click(screen.getAllByRole("button", { name: /cheapest way/ })[0]!);
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await screen.findByText(/Answer in/);
    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "And cash pickup?" } });
    fireEvent.keyDown(screen.getByLabelText("Your question"), { key: "Enter" });
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(stream).toHaveBeenCalledTimes(2));
    expect(stream.mock.calls[1]![0]).toEqual([
      { role: "user", content: "What is the cheapest way to send $200 to the Philippines?" },
      { role: "assistant", content: DONE.kind === "done" ? DONE.text : "" },
      { role: "user", content: "And cash pickup?" },
    ]);
  });

  it("does not render raw HTML or images from the answer", async () => {
    const evil: ChatEvent = { ...DONE, text: 'Hi <script>alert(1)</script><b>x</b> ![p](https://evil.example/p.png) [link](https://wise.com)' } as ChatEvent;
    render(<Chat stream={fakeStream([evil])} />);
    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "q" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    const log = await screen.findByRole("log");
    await screen.findByText(/Answer in/);
    expect(log.querySelector("script")).toBeNull();
    expect(log.querySelector("b")).toBeNull();
    expect(log.querySelector("img")).toBeNull();
    const a = within(log).getByRole("link", { name: "link" });
    expect(a).toHaveAttribute("rel", "noopener noreferrer nofollow");
  });

  it("shows stream errors and HTTP errors in plain words, and the question can be asked again", async () => {
    const stream = fakeStream([{ kind: "error", code: "budget_exhausted", message: "x", request_id: null }]);
    render(<Chat stream={stream} />);
    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "q1" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(await screen.findByText(/daily limit/)).toBeInTheDocument();
    stream.mockImplementationOnce(async () => { throw new ApiError("m", 429, "rate_limited", "r", 9); });
    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "q2" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(await screen.findByText("Too many questions. Wait 9 seconds, then ask again.")).toBeInTheDocument();
    // Failed turns are not sent as history.
    stream.mockImplementationOnce(async (m: ChatMessage[]) => { expect(m).toEqual([{ role: "user", content: "q3" }]); return DONE; });
    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "q3" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(stream).toHaveBeenCalledTimes(3));
  });

  it("shows Markdown tables as real tables in a scroll box", async () => {
    const table: ChatEvent = { ...DONE, text: "| Option | They receive |\n|---|---|\n| Wise | 1,958.78 MXN |\n| Western Union | 1,947.00 MXN |" } as ChatEvent;
    render(<Chat stream={fakeStream([table])} />);
    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "q" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await screen.findByText(/Answer in/);
    const region = screen.getByRole("region", { name: "Table" });
    const t = within(region).getByRole("table");
    expect(within(t).getAllByRole("columnheader").map((h) => h.textContent)).toEqual(["Option", "They receive"]);
    expect(within(t).getAllByRole("row")).toHaveLength(3);
    expect(screen.getByRole("log")).not.toHaveTextContent("|---|");
  });

  it("shows the plain fallback with a note", async () => {
    render(<Chat stream={fakeStream([{ kind: "fallback", reason: "model_error", text: "1. Wise: 12,691.15 PHP" }])} />);
    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "q" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(await screen.findByText(/AI model is not available/)).toBeInTheDocument();
    expect(screen.getByRole("log")).toHaveTextContent("Wise: 12,691.15 PHP");
  });

  it("stops a running answer", async () => {
    const stream = vi.fn((_m: ChatMessage[], opts: ChatOptions) => new Promise<ChatEvent>((_, reject) => {
      opts.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
    }));
    render(<Chat stream={stream} />);
    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "q" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    fireEvent.click(await screen.findByRole("button", { name: "Stop" }));
    expect(await screen.findByText("Stopped.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send" })).toBeInTheDocument();
  });

  it("starts a new chat", async () => {
    render(<Chat stream={fakeStream([DONE])} />);
    fireEvent.change(screen.getByLabelText("Your question"), { target: { value: "q" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await screen.findByText(/Answer in/);
    fireEvent.click(screen.getByRole("button", { name: "New chat" }));
    expect(screen.getByRole("list", { name: "Example questions" })).toBeInTheDocument();
  });
});

it("reviews locally, keeps deferred text and cancels approval after edits", async () => {
  const stream = fakeStream([DONE]);
  render(<Chat stream={stream} />);
  const click = (name:string) => fireEvent.click(screen.getByRole("button", {name}));
  const change = (value:string) => fireEvent.change(screen.getByLabelText("Your question"), {target:{value}});
  change("Send $500 to India by cash pickup");
  click("Send");
  const review = screen.getByRole("region", {name:"Review request"});
  for (const label of ["Transfer amount","Destination country","Delivery method","Data sources","Anthropic","$500","India","Cash pickup"])
    expect(review).toHaveTextContent(label);
  click("Defer");
  expect(stream).not.toHaveBeenCalled();
  click("Review deferred request");
  click("Edit");
  change("Send $600 to Mexico");
  expect(screen.queryByRole("button",{name:"Approve"})).toBeNull();
  click("Send");
  click("Refuse");
  expect(screen.getByLabelText("Your question")).toHaveValue("");
  expect(stream).not.toHaveBeenCalled();
  change("Send $700 to Mexico");
  click("Send");
  click("Approve");
  await waitFor(()=>expect(stream).toHaveBeenCalledTimes(1));
  expect(stream.mock.calls[0]![0]).toEqual([{role:"user",content:"Send $700 to Mexico"}]);
});

it("prefers a conversational amount correction over the prior amount", async () => {
  const {reviewFields} = await import("@/lib/review");
  const messages: ChatMessage[] = [{role:"user",content:"around $750, to India"}];
  expect(reviewFields(messages).amount).toBe("$750");
  messages.push({role:"user",content:"okay lets do 500 then, i usually use wise but is there anything cheaper?"});
  expect(reviewFields(messages)).toMatchObject({amount:"$500",country:"India (earlier question)"});
  messages.push({role:"user",content:"what about 2 days?"});
  expect(reviewFields(messages).amount).toBe("$500 (earlier question)");
});

it("keeps a direct quote visible alongside better estimates and opens the matching dashboard", async () => {
  const common = {sender_total:"500", recipient_amount:"45000",effective_rate:"90",flags:[]};
  const coin = {...common,asset:"USDC",chain:"ethereum",offramp:"coindcx",funding_method:"ach",
    legs:[{leg:"onramp",venue:"coinbase",fee:"0",fee_currency:"USD"}],fees_checked_on:null};
  const direct = {...common,provider_name:"Wise",pay_in_method:"direct_debit",pay_in:"bank_account",
    pay_out:"bank_deposit",fee:"3",fee_currency:"USD",observed_at:"2026-12-20T17:00:00Z"};
  const onDashboard = vi.fn();
  const stream = fakeStream([{...DONE,kind:"done",text:"Current options.",comparison:{
    amount:"500",currency:"INR",corridor:"US-IN",checked_at:direct.observed_at,filtered:false,
    rows:[coin,{...coin,funding_method:"card"},{...coin,asset:"USDT"},direct],
  }} as ChatEvent]);
  render(<Chat stream={stream} onDashboard={onDashboard}/>);
  fireEvent.click(screen.getAllByRole("button",{name:/cheapest way/})[0]!);
  fireEvent.click(screen.getByRole("button",{name:"Approve"}));
  const paths = await screen.findByRole("region",{name:"Payment paths"});
  expect(paths).toHaveTextContent("Wise");
  expect(paths).toHaveTextContent("Stablecoin estimate");
  expect(paths).toHaveTextContent("CoinbaseEthereumCoinDCX");
  expect(paths.querySelectorAll("details")).toHaveLength(3);
  fireEvent.click(screen.getByText("Show 1 more option"));
  expect(paths).toHaveTextContent("USDT");
  fireEvent.click(screen.getByText(/View on dashboard/));
  expect(location.search).toBe("?corridor=US-IN&amount=500");
  expect(onDashboard).toHaveBeenCalledOnce();
});

const usdc = {
  sender_total:"500",recipient_amount:"48907.17",effective_rate:"97.81",flags:["estimated"],
  asset:"USDC",chain:"ethereum",offramp:"coindcx",funding_method:"ach",fees_checked_on:"2026-03-03",
  timing:{summary:"1–3 days",funding:"1–3 days",network:"3 min",payout:"5–30 min"},
  legs:[{leg:"onramp",venue:"coinbase",fee:"0",fee_currency:"USD"}],
};
const snapshot = {amount:"500",currency:"INR",corridor:"US-IN",checked_at:"2026-12-20T17:00:00Z",filtered:false};

it.each([
  ["flow","Buy USDC","How it moves"], ["fees","Coinbase fee","Rates and fees"],
  ["time","5–30 min","Estimated timing"], ["recipient","Unverified","Recipient checklist"],
] as const)("renders a single %s view and reviews follow-ups locally", async (view,detail,title) => {
  const stream = fakeStream([{...DONE,comparison:{...snapshot,view,rows:[usdc]}} as ChatEvent]);
  render(<Chat stream={stream}/>);
  fireEvent.click(screen.getAllByRole("button",{name:/cheapest way/})[0]!);
  fireEvent.click(screen.getByRole("button",{name:"Approve"}));
  expect(await screen.findByRole("region",{name:title})).toHaveTextContent(detail);
  expect(screen.queryByText(/Selected routes/)).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button",{name:view === "flow" ? "Fees" : "How it works"}));
  expect(screen.getByRole("region",{name:"Review request"})).toHaveTextContent("USDC via ACH for 500.00 USD to India");
  expect(stream).toHaveBeenCalledTimes(1);
});

it("includes Wise when requested and translates AC into a bank account", async () => {
  const {PaymentPaths} = await import("@/components/PaymentPaths");
  const direct = {sender_total:"500",recipient_amount:"45944",effective_rate:"91.88",flags:[],
    provider_name:"Western Union",pay_in_method:"AC",pay_in:"bank_account",pay_out:"bank_deposit",
    fee:"0",fee_currency:"USD",observed_at:snapshot.checked_at};
  render(<PaymentPaths question="Anything cheaper than Wise?" data={{...snapshot,rows:[
    usdc,{...usdc,funding_method:"card"},{...usdc,asset:"USDT"},direct,{...direct,provider_name:"Wise"},
  ]}}/>);
  expect(screen.getByText("USDC")).toBeInTheDocument();
  expect(screen.getAllByText("Bank account")).toHaveLength(2);
  expect(screen.getByRole("region")).toHaveTextContent("Wise");
  expect(screen.getByRole("region")).toHaveTextContent("Western Union");
});

it("shows the actual low and high on a history follow-up", async () => {
  const point = {recipient_amount:"45000",observed_at:snapshot.checked_at};
  const {PayoutRange} = await import("@/components/RouteFocus");
  render(<PayoutRange data={{...snapshot,partial:true,from:snapshot.checked_at,to:snapshot.checked_at,
    series:[{provider_name:"Wise",receive_currency:"INR",pay_in:"bank_account",pay_out:"bank_deposit",
      points:2,last:point,lowest:point,highest:{...point,recipient_amount:"46000"}}]}}/>);
  expect(screen.getByRole("region")).toHaveTextContent("High 46,000.00");
  expect(screen.getByText("Partial history")).toBeInTheDocument();
});

it("keeps currency amounts concise without changing exchange rates", async () => {
  const {formatChatMoney} = await import("@/lib/format");
  expect(formatChatMoney("48,725.59925357 INR and $784.51247540 at 97.4512 INR/USD"))
    .toBe("48,725.60 INR and $784.51 at 97.4512 INR/USD");
  expect(formatChatMoney("1 USD = 17.1234 MXN, so you get 1,712.3456 MXN"))
    .toBe("1 USD = 17.1234 MXN, so you get 1,712.35 MXN");
  expect(formatChatMoney("The rate is 17.1234 MXN per USD for $100.12345"))
    .toBe("The rate is 17.1234 MXN per USD for $100.12");
});

it("shows historical peaks, a route toggle and a shorter time window", async () => {
  const {ChatHistoryChart} = await import("@/components/ChatHistoryChart");
  const data = {...snapshot,from:"2026-12-13T17:00:00Z",to:snapshot.checked_at,hours:168,partial:false,series:[],
    lines:["ach:usdc:ethereum:coindcx","card:usdt:ethereum:coindcx"].map(route_id=>({
      route_id,currency:"INR",samples:[
        ["2026-12-15T18:00:00Z","49000","500"],[snapshot.checked_at,"48000","500"],
      ] as [string,string,string][],
    }))};
  render(<ChatHistoryChart data={data}/>);
  expect(await screen.findByRole("img")).toBeInTheDocument();
  expect(screen.getByText("High · 49,000.00 INR")).toBeInTheDocument();
  expect(screen.getByText(/Partial history/)).toBeInTheDocument();
  fireEvent.click(screen.getByText("24 hours"));
  expect(screen.getByText("High · 48,000.00 INR")).toBeInTheDocument();
  fireEvent.change(screen.getByRole("combobox"),{target:{value:data.lines[1]!.route_id}});
  expect(screen.getByText(/USDT · CARD · Ethereum · CoinDCX · Estimate/)).toBeInTheDocument();
});

it("separates CoinDCX account requirements from unverified recipient delivery", async () => {
  const {RouteFocus} = await import("@/components/RouteFocus");
  const {rerender} = render(<RouteFocus row={usdc} data={{...snapshot,rows:[usdc],view:"recipient"}}/>);
  expect(screen.getByText(/registered, verified account/)).toBeInTheDocument();
  expect(screen.getByText("Verification ↗")).toHaveAttribute("href",expect.stringContaining("support.coindcx.com"));
  expect(screen.queryByText(/Oldest fee/)).not.toBeInTheDocument();
  const row = {...usdc,legs:[{...usdc.legs[0]!,out_amount:"500.0",out_currency:"USDC"}]};
  rerender(<RouteFocus row={row} data={{...snapshot,rows:[row],view:"flow"}}/>);
  expect(screen.getByText(/500.00 USDC · Fee 0.00 USD/)).toBeInTheDocument();
  expect(screen.getByText(/Fees may have changed/)).toBeInTheDocument();
});
