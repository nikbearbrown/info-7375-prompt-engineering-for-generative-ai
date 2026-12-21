"use client";
// Step 6d: chat with the Reminx agent (POST /v1/agent/chat, SSE).
import { useEffect, useRef, useState } from "react";
import { ChatHistoryChart } from "./ChatHistoryChart";
import { PayoutRange } from "./RouteFocus";
import { PaymentPaths } from "./PaymentPaths";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { streamChat, type ChatEvent } from "@/lib/sse";
import {
  buildHistory,
  errorFrom,
  chatErrorText,
  exampleQuestions,
  MAX_QUESTION_CHARS,
  questionsLeft,
  toolText,
  type Turn,
} from "@/lib/chat";
import { useUrlSelection, DEFAULT_SELECTION } from "@/lib/selection";
import { reviewFields } from "@/lib/review";
import type { ChatMessage, CompareResponse } from "@/lib/types";
import { formatChatMoney, amountLabel, countryInSentence, chainName, formatMoney, formatRate, venueName } from "@/lib/format";
import styles from "./Chat.module.css";

interface Props {
  onDashboard?: () => void;
  comparison?: CompareResponse;
  stream?: typeof streamChat; // tests pass a fake
}

export function Chat({ stream = streamChat, comparison, onDashboard }: Props) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [review, setReview] = useState<{ messages: ChatMessage[]; body: string } | null>(null);
  const [deferred, setDeferred] = useState<string[]>([]);
  const [announce, setAnnounce] = useState("");
  const abortRef = useRef<AbortController | null>(null);
  const nextId = useRef(1);
  const logRef = useRef<HTMLDivElement>(null);
  const sel = useUrlSelection() ?? DEFAULT_SELECTION;
  const busy = turns.some((t) => t.status === "streaming");
  const left = questionsLeft(turns);
  const examples = exampleQuestions(countryInSentence(sel.corridor.slice(3)), amountLabel(sel.amount));

  // Keep the newest text in view.
  const lastAnswer = turns.at(-1)?.answer;
  const lastCards = turns.at(-1)?.comparison ?? turns.at(-1)?.history;
  useEffect(() => {
    const el = logRef.current;
    if (!el) return;
    const latest = el.lastElementChild;
    el.scrollTop = lastCards && latest
      ? el.scrollTop + latest.getBoundingClientRect().top - el.getBoundingClientRect().top
      : el.scrollHeight;
  }, [turns.length, lastAnswer, lastCards, review]);

  // Stop a running answer when the panel goes away.
  useEffect(() => () => abortRef.current?.abort(), []);

  const update = (id: number, patch: (t: Turn) => Partial<Turn>) =>
    setTurns((all) => all.map((t) => (t.id === id ? { ...t, ...patch(t) } : t)));

  function ask(text: string) {
    const question = text.trim().slice(0, MAX_QUESTION_CHARS);
    if (!question || busy || left === 0) return;
    const messages = buildHistory(turns, question);
    setReview({ messages, body: JSON.stringify({ messages }) });
    setDraft("");
  }

  async function approve() {
    if (busy || abortRef.current || !review) return;
    const { messages, body: approvedBody } = review;
    const question = messages.at(-1)!.content;
    const id = nextId.current++;
    setReview(null);
    setTurns((all) => [...all, { id, question, answer: "", status: "streaming", tool: null, error: null, meta: null }]);
    setDraft("");
    setAnnounce("Answer started.");
    const ac = new AbortController();
    abortRef.current = ac;
    const onEvent = (ev: ChatEvent) => {
      if (ev.kind === "tool") update(id, () => ({ tool: ev.status === "start" ? ev.name : null }));
      else if (ev.kind === "text") update(id, (t) => ({ answer: t.answer + ev.text, tool: null }));
      else if (ev.kind === "done")
        update(id, () => ({ answer: ev.text, comparison: ev.comparison, history: ev.history, status: "done", tool: null, meta: { seconds: ev.seconds, model: ev.model } }));
      else if (ev.kind === "fallback") update(id, () => ({ answer: ev.text, status: "fallback", tool: null }));
      else if (ev.kind === "error") update(id, () => ({ status: "error", tool: null, error: chatErrorText(ev.code) }));
    };
    try {
      const last = await stream(messages, { approvedBody, signal: ac.signal, onEvent });
      setAnnounce(last.kind === "error" ? "The answer failed." : "Answer ready.");
    } catch (e) {
      if (e instanceof DOMException && e.name === "AbortError") {
        update(id, () => ({ status: "stopped", tool: null }));
        setAnnounce("Answer stopped.");
      } else {
        update(id, () => ({ status: "error", tool: null, error: errorFrom(e) }));
        setAnnounce("The answer failed.");
      }
    } finally {
      if (abortRef.current === ac) abortRef.current = null;
    }
  }

  function newChat() {
    abortRef.current?.abort();
    setTurns([]);
    setDeferred([]);
    setReview(null);
    setDraft("");
  }

  return (
    <section className={styles.chat} aria-labelledby="chat-title">
      <div className={styles.head}>
        <h2 id="chat-title" className={styles.h2}>Ask Reminx</h2>
        {(turns.length > 0 || deferred.length > 0 || review) && (
          <button type="button" className={styles.linkButton} onClick={newChat}>
            New chat
          </button>
        )}
      </div>
      {review ? <RequestReview messages={review.messages} onDecision={(action) => {
        const question = review.messages.at(-1)!.content;
        if (action === "approve") { void approve(); return; }
        if (action === "edit") setDraft(question);
        if (action === "defer") setDeferred(all => [...all, question]);
        setReview(null);
        setAnnounce(action === "refuse" ? "Request cancelled." : "");
      }} /> : <>
      <div className={styles.log} ref={logRef} role="log" aria-label="Chat messages">
        {turns.length === 0 && (
          <div className={styles.welcome}>
            <p>Ask about sending {amountLabel(sel.amount)} to {countryInSentence(sel.corridor.slice(3))}.</p>
            <ul className={styles.examples} aria-label="Example questions">
              {examples.map((q) => (
                <li key={q}>
                  <button type="button" onClick={() => ask(q)} disabled={busy}>
                    {q}
                  </button>
                </li>
              ))}
            </ul>
            {comparison && <Breakdown data={comparison} />}
          </div>
        )}
        {turns.map((t) => (
          <article key={t.id} className={styles.turn}>
            <p className={styles.question}>
              <span className={styles.sr}>You asked: </span>
              {t.question}
            </p>
            <div className={styles.answer}>
              <span className={styles.sr}>Reminx answered: </span>
              {t.status === "fallback" && (
                <p className={styles.note}>The AI model is not available. These are the plain results, without AI text.</p>
              )}
              {t.answer && (
                <div className={styles.markdown}>
                  <Markdown
                    remarkPlugins={[remarkGfm]}
                    skipHtml
                    disallowedElements={["img"]}
                    components={{
                      // Wide tables scroll inside the chat instead of breaking the layout.
                      table: ({ children }) => (
                        <div className={styles.tableScroll} tabIndex={0} role="region" aria-label="Table">
                          <table>{children}</table>
                        </div>
                      ),
                      a: ({ href, children }) => (
                        <a href={href} target="_blank" rel="noopener noreferrer nofollow">
                          {children}
                        </a>
                      ),
                    }}
                  >
                    {formatChatMoney(t.answer)}
                  </Markdown>
                </div>
              )}
              {t.status === "streaming" && (
                <p className={styles.status}>{t.tool ? toolText(t.tool) : t.answer ? "" : "Thinking…"}</p>
              )}
              {t.status === "stopped" && <p className={styles.note}>Stopped.</p>}
              {t.status === "error" && <p className={styles.error}>{t.error}</p>}
              {t.comparison && <PaymentPaths question={t.question} data={t.comparison} onDashboard={onDashboard}/>}
              {t.history?.lines ? <ChatHistoryChart data={t.history} onDashboard={onDashboard}/> : t.history && <PayoutRange data={t.history}/>}
              {t === turns.at(-1) && t.comparison && !draft && left > 0 && (
                <div className={styles.suggestions}>
                  {followUps(t.comparison).map(([label,query]) =>
                    <button key={label} type="button" onClick={() => ask(query)}>{label}</button>)}
                </div>
              )}
              {t.meta && (
                <p className={styles.meta}>
                  Answer in {t.meta.seconds.toFixed(0)} s{t.meta.model ? ` by ${modelName(t.meta.model)}` : ""}.
                </p>
              )}
            </div>
          </article>
        ))}
      </div>
      <p className={styles.sr} aria-live="polite">{announce}</p>
      {deferred.length > 0 && <div className={styles.deferred}>
        <span>Deferred in this chat ({deferred.length})</span>
        <button type="button" className={styles.linkButton} disabled={busy || !!draft || !left}
          onClick={() => {ask(deferred[0]!); setDeferred(all => all.slice(1));}}>Review deferred request</button>
      </div>}
      {left === 0 ? (
        <p className={styles.note}>
          This chat has reached {turns.length} questions.{" "}
          <button type="button" className={styles.linkButton} onClick={newChat}>Start a new chat</button>
        </p>
      ) : (
        <form
          className={styles.form}
          onSubmit={(e) => {
            e.preventDefault();
            void ask(draft);
          }}
        >
          <label htmlFor="chat-input" className={styles.sr}>Your question</label>
          <textarea
            id="chat-input"
            value={draft}
            maxLength={MAX_QUESTION_CHARS}
            rows={1}
            placeholder={turns.length ? "Ask a follow-up" : "Ask a question"}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                e.preventDefault();
                void ask(draft);
              }
            }}
          />
          {busy ? (
            <button type="button" onClick={() => abortRef.current?.abort()}>Stop</button>
          ) : (
            <button type="submit" aria-label="Send" disabled={!draft.trim()}>→</button>
          )}
        </form>
      )}
      </>}
      <p className={styles.privacy}>
        Review before sending to Claude. Omit personal details. Verify prices.
      </p>
    </section>
  );
}

function followUps(data: NonNullable<Turn["comparison"]>): [string,string][] {
  const row = data.rows[0];
  if (!row) return [];
  const name = "asset" in row ? row.asset + " via " + row.funding_method.toUpperCase() :
    "provider_name" in row ? row.provider_name : row.name;
  const transfer = formatMoney(data.amount, "USD") + " to " + countryInSentence(data.corridor.slice(3));
  const subject = name + " for " + transfer;
  const questions: [string,string,string][] = [
    ["flow","How it works","How does the money move with " + subject + "?"],
    ["fees","Fees","What fees apply to " + subject + "?"],
    ["time","Timing","How long does it take with " + subject + "?"],
    ["recipient","Recipient setup","What does the recipient need for " + subject + "?"],
  ];
  if (data.view === "recipient") questions.unshift(["compare","Bank options","Which direct bank deposits are available for " + transfer + "?"]);
  if (data.view === "fees" || data.view === "time") questions.unshift(["history","7-day history","How did payouts change over the last 7 days for " + subject + "?"]);
  return questions.filter(([view]) => view !== data.view).slice(0,3).map(([,label,query]) => [label,query]);
}

function modelName(model: string): string {
  const m = /^claude-([a-z]+)-(\d+)-(\d+)/.exec(model);
  return m ? `Claude ${m[1]!.charAt(0).toUpperCase()}${m[1]!.slice(1)} ${m[2]}.${m[3]}` : model;
}

function Breakdown({ data }: { data: CompareResponse }) {
  const route = data.routes?.results[0];
  const sell = route?.legs.find(leg => leg.leg === "offramp");
  if (!route || !sell) return null;
  const quote = data.results[0]?.quote;
  return (
    <div className={styles.breakdown}>
      <h3>Top routes by effective rate</h3>
      <div><span>{route.asset} · {chainName(route.chain)}<small>Pay {formatMoney(route.sender_total, "USD")}</small></span><b>{formatMoney(route.recipient_amount, sell.out_currency)}</b></div>
      {quote && <div><span>{quote.provider_name} · Direct<small>Pay {formatMoney(quote.sender_total, quote.send_currency)}</small></span><b>{formatMoney(quote.recipient_amount, quote.receive_currency)}</b></div>}
      <details>
        <summary>{venueName(sell.venue)} conversion</summary>
        <div>Sell <b>{formatMoney(sell.in_amount, sell.in_currency)}</b></div>
        <div>Exchange rate <b>{formatRate(sell.rate)} {sell.out_currency}</b></div>
        <div>Off-ramp fee <b>{formatMoney(sell.fee, sell.fee_currency)}</b></div>
        <div>Net payout <b>{formatMoney(sell.out_amount, sell.out_currency)}</b></div>
      </details>
      <p>Estimated from the best bid. It can change before you sell. {sell.checked_on ? `Fee checked ${sell.checked_on}.` : "Fee date unknown."}</p>
    </div>
  );
}

function RequestReview({messages, onDecision}: {
  messages: ChatMessage[];
  onDecision: (action: "approve" | "refuse" | "defer" | "edit") => void;
}) {
  const fields = reviewFields(messages);
  return <section className={styles.review} aria-label="Review request">
    <div className={styles.reviewBody}>
      <h3>Review request</h3>
      <p className={styles.question}>{messages.at(-1)!.content}</p>
      <button type="button" className={styles.linkButton} onClick={() => onDecision("edit")}>Edit</button>
      <dl>
        <dt>Transfer amount</dt><dd>{fields.amount}</dd>
        <dt>Destination country</dt><dd>{fields.country}</dd>
        <dt>Delivery method</dt><dd>{fields.method}</dd>
      </dl>
      <p>Edit your question if these details look wrong.</p>
      <h4>Data sources</h4>
      <p>Provider quotes, price history, rates, network fees and bank estimates.</p>
      <h4>Information sent</h4>
      <p>Anthropic (Claude) receives your question, included history and tool results. Reminx cannot move money or send alerts.</p>
      {messages.length > 1 && <details>
        <summary>Included chat history ({messages.length - 1} messages)</summary>
        {messages.slice(0,-1).map((m,i) => <p key={i}><strong>{m.role === "user" ? "You" : "Reminx"}</strong> {m.content}</p>)}
      </details>}
    </div>
    <div className={styles.decisions}>
      <button type="button" onClick={() => onDecision("approve")}>Approve</button>
      <button type="button" onClick={() => onDecision("refuse")}>Refuse</button>
      <button type="button" onClick={() => onDecision("defer")}>Defer</button>
    </div>
  </section>;
}
