import { useState } from "react";
import type { ChatComparison, Payment } from "@/lib/chat";
import { chainName, flagText, formatMoney, formatRate, formatUtcDateTime, methodText, venueName } from "@/lib/format";
import { QUOTE_AMOUNTS } from "@/lib/types";
import { writeSelection } from "@/lib/selection";
import { FeeDate, RouteFocus, paymentName, payIn } from "./RouteFocus";
import { Mark } from "./Mark";
import styles from "./PaymentPaths.module.css";

function steps(row: Payment, currency: string) {
  if ("asset" in row) return [
    row.funding_method === "ach" ? "ACH" : methodText(row.funding_method),
    venueName(row.legs.find(l => l.leg === "onramp")?.venue ?? ""),
    chainName(row.chain), venueName(row.offramp), currency,
  ];
  if ("provider_name" in row) return [
    payIn(row), row.provider_name, row.payout_service || methodText(row.pay_out),
  ];
  return ["USD", row.name, currency];
}

function Path({row, currency, checked}: {row: Payment; currency: string; checked:string}) {
  const name = paymentName(row);
  const label = "asset" in row ? "Stablecoin estimate" : "provider_name" in row ? "Direct quote" : "Bank estimate";
  return <details className={styles.path}>
    <summary>
      <div className={styles.line}>
        <span className={styles.brand}><Mark name={name}/>{name}</span>
        <strong>{formatMoney(row.recipient_amount, currency)}</strong>
      </div>
      <div className={styles.line}>
        <span>{label}</span><span>Pay {formatMoney(row.sender_total, "USD")}</span>
      </div>
      <div className={styles.flow}>{steps(row, currency).map((step,i) => <span key={i}>{step}</span>)}</div>
      {row.difference && <small>
        {"provider_name" in row ? "Payout" : "Estimated payout"} vs {row.difference.provider} · {row.difference.amount.startsWith("-") ? "" : "+"}{formatMoney(row.difference.amount,currency)}
      </small>}
      {"asset" in row && <FeeDate date={row.fees_checked_on} checked={checked}/>}
      {row.flags?.includes("stale") && <b>Old data</b>}
      <div className={styles.more}>Rate &amp; details</div>
    </summary>
    <div className={styles.info}>
      <div>Effective rate · {formatRate(row.effective_rate)} {currency}/USD</div>
      {"asset" in row && <>
        {row.legs.map((leg,i) => <div key={i}>
          {leg.leg === "transfer" ? chainName(row.chain) : venueName(leg.venue)} fee · {leg.fee == null ? "Unknown" : formatMoney(leg.fee,leg.fee_currency)}
        </div>)}
        {row.timing && <div>Estimated time · {row.timing.summary}</div>}
      </>}
      {"name" in row && <div>Range · {formatMoney(row.recipient_min)} – {formatMoney(row.recipient_max,currency)}</div>}
      {"provider_name" in row ? <>
        <div>Fee · {row.fee == null ? "Unknown" : formatMoney(row.fee,row.fee_currency)}</div>
        <div>Observed {formatUtcDateTime(row.observed_at)}</div>
      </> : <div>Fees checked · {row.fees_checked_on || "Unknown"}</div>}
      {(row.flags ?? []).filter(f => f !== "estimated").map(f => <div key={f}>{flagText(f)}</div>)}
    </div>
  </details>;
}

export function PaymentPaths({data, onDashboard, question = ""}: {question?:string; data: ChatComparison; onDashboard?: () => void}) {
  const [all,setAll] = useState(false);
  const {rows, currency, corridor} = data;
  const focused = data.view && data.view !== "compare";
  // Preserve the best rate and named options before filling with distinct alternatives.
  const picks = new Set<Payment>();
  const names = new Set<string>();
  function add(row?: Payment, repeat = false) {
    if (!row || picks.size >= 3 || (!repeat && names.has(paymentName(row)))) return;
    picks.add(row);
    names.add(paymentName(row));
  }
  add(rows[0]);
  for (const row of rows) if (question.toLowerCase().includes(paymentName(row).toLowerCase())) add(row);
  add(rows.find(r => "provider_name" in r));
  add(rows.find(r => "asset" in r));
  for (const row of rows) add(row);
  for (const row of rows) add(row,true);
  const amount = QUOTE_AMOUNTS.find(a => Number(a) === Number(data.amount));
  return <section className={styles.paths} aria-label="Payment paths">
    <div className={styles.line}>
      <b>{formatMoney(data.amount,"USD")} → {currency}</b>
      {amount && !data.filtered && onDashboard && <button onClick={() => {
        writeSelection({corridor, amount, payIn:"", payOut:""});
        onDashboard();
      }}>View on dashboard ↗</button>}
    </div>
    {focused && rows[0] ? <RouteFocus data={data} row={rows[0]}/> : <>
    <small>{data.filtered ? "Filtered direct quotes" : "Selected routes"} by effective rate · Recipient payout</small>
    {rows.map((row,i) => (all || picks.has(row)) && <Path checked={data.checked_at} key={i} row={row} currency={currency}/>)}
    {rows.length > 3 && <button onClick={() => setAll(!all)} aria-expanded={all}>
      {all ? "Show fewer" : "Show " + (rows.length - 3) + (rows.length === 4 ? " more option" : " more options")}
    </button>}
    </>}
    {data.view !== "recipient" && <small>Checked {formatUtcDateTime(data.checked_at)} · Payouts can change</small>}
  </section>;
}
