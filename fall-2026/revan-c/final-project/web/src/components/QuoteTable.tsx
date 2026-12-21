"use client";
import { Fragment, useState } from "react";
import type { CompareResponse, CompareResult, Reference, Route } from "@/lib/types";
import {
  categoryText, chainName, flagLabel, flagText, formatDecimal, formatDelivery,
  formatMoney, formatPercent, formatRate, formatUtcDateTime, methodText, venueName,
} from "@/lib/format";
import type { ApiClient } from "@/lib/api";
import { HistoryChart } from "./HistoryChart";
import { CorridorMap } from "./CorridorMap";
import { Mark } from "./Mark";
import { RouteCard, routeTime } from "./Estimates";
import styles from "./QuoteTable.module.css";

type Row = Route | CompareResult;
const idOf = (r: Row) => "quote" in r ? String(r.quote_id) : r.route_id;
const speed = (q: CompareResult["quote"]) => q.delivery?.min_minutes === 1 && q.delivery.max_minutes === 1 ? "1 min" : formatDelivery(q.delivery?.min_minutes, q.delivery?.max_minutes, q.delivery?.speed_label);
const funding = (r: Route) => r.funding_method === "ach" ? "ACH" : "Debit card";

function ranked(data: CompareResponse, filtered: boolean): Row[] {
  const rows: Row[] = [...data.results];
  // Each direct_rank is relative to direct quotes alone, before inserting routes.
  if (!filtered) for (const route of [...(data.routes?.results ?? [])].reverse()) {
    rows.splice(route.direct_rank - 1, 0, route);
  }
  return rows;
}

interface Props {
  data: CompareResponse;
  filtered: boolean;
  currency: string;
  client: ApiClient;
}

export function QuoteTable({ data, filtered, currency, client }: Props) {
  const rows = ranked(data, filtered);
  const [showAll, setShowAll] = useState(false);
  const [open, setOpen] = useState<string | null>(null);
  const [selection, setSelection] = useState("");
  const [network, setNetwork] = useState("");
  const selected = rows.find(r => idOf(r) === selection) ?? rows[0];
  const route = selected && "asset" in selected ? selected : null;
  const direct = selected && "quote" in selected ? selected.quote : null;
  const alt = route?.alternatives.find(a => a.route_id === network);
  const best = data.results[0]?.quote;
  function selectRoute(id: string) {
    setSelection(id);
    setNetwork("");
    const overview = document.getElementById("markets");
    if (overview && overview.getBoundingClientRect().top < 0) overview.scrollIntoView?.();
  }
  const payout = alt?.recipient_amount ?? route?.recipient_amount ?? direct?.recipient_amount;
  return (
    <>
      <div className={styles.overview} id="markets">
        {selected && <div className={styles.payout} aria-live="polite">
          <div>
            {route ? "Estimated payout" : "Direct quote"}
            <strong>{formatDecimal(payout, 2)} <small>{currency}</small></strong>
            {route ? <>{route.asset} · {venueName(route.legs[0]?.venue ?? "")} → {venueName(route.offramp)}</> :
              direct && <>{direct.provider_name} · {categoryText(direct.pay_in?.category)}</>}
            <p>You pay {formatMoney(route?.sender_total ?? direct?.sender_total, "USD")} · {route ? "Est. " + routeTime(route, !!alt) : direct && speed(direct)}</p>
            {best && route && <p>Best direct · {best.provider_name} · {speed(best)}<br/><b>{formatMoney(best.recipient_amount, currency)}</b> for <span>{formatMoney(best.sender_total, "USD")}</span></p>}
          </div>
          <CorridorMap country={data.corridor.slice(3)} />
        </div>}
        {rows.length ? (
          <HistoryChart client={client} corridor={data.corridor} amount={data.amount}
            results={rows} checkedAt={data.checked_at} />
        ) : <p>No payout history for this selection.</p>}
      </div>
      {route && <>
        {alt ? <p className={styles.preview}>{chainName(alt.chain)} preview · Effective rate {formatRate(alt.effective_rate)} {currency}/USD. The source provides no step fees for this alternative.</p> :
          <Steps steps={route.legs.map((leg) => ({
            title: leg.leg === "onramp" ? `On-ramp · ${funding(route)}` : leg.leg === "transfer" ? "Network" : "Off-ramp",
            name: leg.leg === "transfer" ? chainName(route.chain) : venueName(leg.venue),
            value: formatMoney(leg.out_amount, leg.out_currency),
            note: leg.fee === null ? "Fee unknown" : formatMoney(leg.fee, leg.fee_currency) + " fee",
          }))} />}
        {route.alternatives.length > 0 && <div className={styles.networks} role="group" aria-label="Network">
          {[route, ...route.alternatives].map(n => {
            const active = n === (alt ?? route);
            return <button key={n.route_id} aria-pressed={active} onClick={() => setNetwork(n.route_id)}>
              {active && <span aria-hidden="true">✓</span>}<Mark name={n.chain}/><b>{chainName(n.chain)}</b>
              <span>{formatMoney(n.recipient_amount, currency)}</span>
            </button>;
          })}
        </div>}
      </>}
      {direct && <Steps steps={[
        {title:"Pay in", name:categoryText(direct.pay_in?.category), value:formatMoney(direct.sender_total,"USD"), note:methodText(direct.pay_in?.code)},
        {title:"Provider", name:direct.provider_name, value:formatRate(direct.rate) + " " + currency + "/USD", note:direct.fee?.amount ? formatMoney(direct.fee.amount,direct.fee.currency) + " fee" : "Fee unknown"},
        {title:"Payout", name:categoryText(direct.pay_out?.category), value:formatMoney(direct.recipient_amount,currency), note:speed(direct)},
      ]}/>}
      {!selected ? null : <>
        <h2 className={styles.title}>Compare routes</h2>
        <table className={styles.table}>
          <caption className="sr">Direct quotes and calculated routes by effective rate. Select a route to see its steps.</caption>
          <thead><tr>{["Route", "Pricing", "Arrival", "You pay", "Cost", `Recipient (${currency})`, ""].map(h => <th key={h}>{h}</th>)}</tr></thead>
          <tbody>
            {(showAll ? rows : rows.slice(0,5)).map(r => {
              const id = idOf(r);
              const q = "quote" in r ? r.quote : null;
              const name = "asset" in r ? r.asset : r.quote.provider_name;
              const method = "asset" in r ? chainName(r.chain) + " · " + funding(r) :
                categoryText(r.quote.pay_in?.category) + " → " + categoryText(r.quote.pay_out?.category) + (r.quote.payout_service ? " · " + r.quote.payout_service : "");
              const active = selected === r && !alt;
              const expanded = open === id;
              return <Fragment key={id}>
                <tr className={active ? styles.active : styles.row} onClick={() => selectRoute(id)}>
                  <td><button aria-label={`${name} ${method}`} aria-pressed={active} className={styles.select}>
                    <span aria-hidden="true">{active && "✓"}</span><Mark name={name}/>
                    <span>{name}<small>{method}</small></span>
                  </button>
                  {r.flags.filter(f => !["estimated","top_of_book","fee_date_unknown"].includes(f)).map(f => <small key={f} className={styles.flag} title={flagText(f)}>{flagLabel(f)}</small>)}</td>
                  <td>{q ? "Direct" : "Calculated"}</td>
                  <td>{"quote" in r ? speed(r.quote) : routeTime(r)}</td>
                  <td>{formatMoney(("quote" in r ? r.quote : r).sender_total,"USD")}</td>
                  <td>{formatPercent(r.implied_cost_pct)}</td>
                  <td className={styles.receive}>{formatMoney(("quote" in r ? r.quote : r).recipient_amount,currency)}</td>
                  <td><button aria-expanded={expanded} aria-label={`Details for ${name}, rank ${r.rank}`} onClick={e => {e.stopPropagation(); setOpen(expanded ? null : id);}}>⌄</button></td>
                </tr>
                {expanded && <tr className={styles.detailsRow}><td colSpan={7}>
                  {"quote" in r ? <QuoteDetails result={r} reference={data.reference}/> : <RouteCard route={r}/>}
                </td></tr>}
              </Fragment>;
            })}
          </tbody>
        </table>
        {rows.length > 5 && <button className={styles.more} onClick={() => setShowAll(!showAll)}>{showAll ? "Show fewer routes" : `View all ${rows.length} routes`}</button>}
        <p className={styles.foot}>{data.routes?.results.some(r => r.flags.includes("fee_date_unknown")) && "Some estimated fees have no verification date. "}{data.routes?.results.length ? "Stablecoin times are estimates from MIT DCI Money Map. ACH shows funding time. Network transfer and local payout add time. " : ""}Ranked by payout per dollar paid. Cost compares the effective rate with the reference rate{data.reference && ` (${formatRate(data.reference.rate)})`}. Prices are indicative. Reminx only compares transfers.</p>
      </>}
    </>
  );
}

function Steps({ steps }: { steps: { title:string; name:string; value:string; note:string }[] }) {
  return <ol className={styles.steps}>{steps.map((step,i) => <li key={step.title}>
    <div><span>{i+1}</span>{step.title}</div>
    <b><Mark name={step.name}/>{step.name}</b>
    {step.value}<small>{step.note}</small>
  </li>)}</ol>;
}
const INCLUSION_TEXT: Record<string, string> = {
  included_in_sender_total: "included in what you pay",
  added_on_top: "added on top of the amount sent",
};

function QuoteDetails({ result: r, reference }: { result: CompareResult; reference: Reference | null }) {
  const q = r.quote;
  const fee = q.fee;
  return (
    <dl className={styles.details}>
      <div><dt>Fee</dt><dd>{fee ? `${formatMoney(fee.amount, fee.currency)}${fee.inclusion && INCLUSION_TEXT[fee.inclusion] ? `, ${INCLUSION_TEXT[fee.inclusion]}` : ""}` : "unknown"}</dd></div>
      <div><dt>Effective rate</dt><dd>{formatRate(r.effective_rate)}</dd></div>
      <div><dt>Provider exchange rate</dt><dd>{formatRate(q.rate)}</dd></div>
      <div><dt>Reference rate</dt><dd>{reference ? `${formatRate(reference.rate)} (${reference.is_fallback ? "backup source, " : ""}${formatUtcDateTime(reference.observed_at)})` : "unknown"}</dd></div>
      <div><dt>At the reference rate they would get</dt><dd>{formatMoney(r.benchmark_recipient, q.receive_currency)}</dd></div>
      <div><dt>Cost in {q.send_currency}</dt><dd>{formatMoney(r.implied_cost, q.send_currency)} ({formatPercent(r.implied_cost_pct)})</dd></div>
      <div><dt>Pay with</dt><dd>{methodText(q.pay_in?.code)}</dd></div>
      <div><dt>Receive by</dt><dd>{methodText(q.pay_out?.code)}{q.payout_service ? `, ${q.payout_service}` : ""}</dd></div>
      <div><dt>Quote time</dt><dd>{formatUtcDateTime(q.observed_at)}</dd></div>
      <div><dt>Quote type</dt><dd>{q.quote_type === "indicative" ? "Indicative (not a guaranteed price)" : q.quote_type}</dd></div>
      <div><dt>Reminx quote id</dt><dd>{q.id}</dd></div>
      {r.flags.length > 0 && (
        <div className={styles.wide}><dt>Flags</dt><dd><ul>{r.flags.map((f) => <li key={f}>{flagText(f)}</li>)}</ul></dd></div>
      )}
    </dl>
  );
}
