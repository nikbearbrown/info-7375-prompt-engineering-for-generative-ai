import { useRef, useState } from "react";
import Decimal from "decimal.js";
import type { ChatHistory } from "@/lib/chat";
import { HOUR_MS, type Series } from "@/lib/history";
import { chainName, formatMoney, formatUtcDateTime, methodText, venueName } from "@/lib/format";
import { writeSelection } from "@/lib/selection";
import { QUOTE_AMOUNTS } from "@/lib/types";
import { Chart } from "./HistoryChart";
import styles from "./PaymentPaths.module.css";

function routeLabel(id: string) {
  const [funding, asset, network, exchange] = id.split(":");
  return [asset?.toUpperCase(), funding?.toUpperCase(), chainName(network ?? ""), venueName(exchange ?? "")].join(" · ");
}

export function ChatHistoryChart({data, onDashboard}: {data:ChatHistory; onDashboard?:()=>void}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [expanded,setExpanded] = useState(false);
  const [hours,setHours] = useState(data.hours ?? 24);
  const [selected,setSelected] = useState("");
  const end = Date.parse(data.to);
  const start = end - hours * HOUR_MS;
  const routes = data.lines?.filter(l => l.route_id) ?? [];
  const route = routes.find(r => r.route_id === selected) ?? routes[0];
  const direct = data.lines?.filter(l => !l.route_id) ?? [];
  const lines = route ? [route,...direct.slice(0,2)] : direct.slice(0,3);
  const series:Series[] = lines.map(line => ({
    id:line.route_id ?? line.provider_name!,
    name:line.route_id ? routeLabel(line.route_id) + " · Estimate" :
      [line.provider_name,methodText(line.pay_in),line.pay_out?.includes("_") ? methodText(line.pay_out) : line.pay_out].filter(Boolean).join(" · "),
    estimate:!!line.route_id,
    points:line.samples.map(([iso,value,sender])=>({t:Date.parse(iso),value,y:Number(value),sender,
      sendCurrency:"USD",receiveCurrency:line.currency})).filter(p=>p.t>=start && p.t<=end).sort((a,b)=>a.t-b.t),
  }));
  const amount = QUOTE_AMOUNTS.find(a=>Number(a)===Number(data.amount));
  const options = [...new Set([data.hours ?? 24,24,168])].sort((a,b)=>a-b);
  return <section className={styles.paths} aria-label="Payout history">
    <div className={styles.line}>
      <b>Payout history · {formatMoney(data.amount,"USD")}</b>
      {onDashboard && amount && <button onClick={()=>{
        writeSelection({amount,corridor:data.corridor,payIn:"",payOut:""});
        onDashboard();
      }}>View on dashboard ↗</button>}
    </div>
    <div className={styles.filters}>
      {options.map(h=><button key={h} aria-pressed={hours===h} onClick={()=>setHours(h)}>
        {h===168 ? "7 days" : h+" hours"}
      </button>)}
      {routes.length>1 && <select aria-label="Stablecoin route" value={route?.route_id} onChange={e=>setSelected(e.target.value)}>
        {routes.map(r=><option key={r.route_id} value={r.route_id}>{routeLabel(r.route_id!)}</option>)}
      </select>}
    </div>
    <small>{formatUtcDateTime(new Date(start).toISOString())} – {formatUtcDateTime(data.to)}</small>
    {data.partial && <small>Some history requests were incomplete. Coverage is shown per route.</small>}
    {route && <small>Stablecoin estimates use historical prices and the fee schedules stored today.</small>}
    {series.some(s=>s.points.length>0) ? <>
      <Chart key={hours+selected} series={series} height={220} t0={start} now={end} range={hours<=24?"24h":"7d"}/>
      <button onClick={()=>{dialog.current?.showModal(); setExpanded(true);}}>Expand payout chart ↗</button>
      <dialog className={styles.dialog} ref={dialog} onClose={()=>setExpanded(false)} aria-label="Expanded payout chart">
        <div className={styles.line}>
          <b>{formatMoney(data.amount,"USD")} · {formatUtcDateTime(new Date(start).toISOString())} – {formatUtcDateTime(data.to)}</b>
          <button onClick={()=>dialog.current?.close()}>Close</button>
        </div>
        {expanded && <Chart series={series} height={370} t0={start} now={end} range={hours<=24?"24h":"7d"}/>}
      </dialog>
    </> : <p>No observations in this window.</p>}
    {series.map(s=>{
      const first=s.points[0], last=s.points.at(-1);
      if (!first || !last) return <small key={s.id}>{s.name} · No data</small>;
      const low=s.points.reduce((a,b)=>new Decimal(b.value).lt(a.value)?b:a);
      const high=s.points.reduce((a,b)=>new Decimal(b.value).gt(a.value)?b:a);
      const coverage = new Set(s.points.map(p=>Math.floor(p.t/HOUR_MS))).size;
      return <div className={styles.focus} key={s.id}>
        <b>{s.name}</b>
        <small>Sender total at latest observation · {formatMoney(last.sender,"USD")}</small>
        <small>{coverage < hours || first.t-start>HOUR_MS || end-last.t>HOUR_MS ? "Partial history · " : ""}
          {s.points.length} observations since {formatUtcDateTime(new Date(first.t).toISOString())}</small>
        {([["High",high],["Low",low],["Latest",last]] as const).map(([label,p])=>
          <div className={styles.line} key={label}><span>{label} · {formatMoney(p.value,p.receiveCurrency)}</span>
            <small>{formatUtcDateTime(new Date(p.t).toISOString())}</small></div>)}
      </div>;
    })}
  </section>;
}
