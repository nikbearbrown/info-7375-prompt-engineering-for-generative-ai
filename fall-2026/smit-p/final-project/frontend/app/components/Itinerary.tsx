import type { Block, Hotel, Issue, Plan } from "../types";
import { hoursText, isHours, isPrice, money, weekday } from "../lib";
import DayMap from "./DayMap";
import { CalendarX, Plane, Star } from "lucide-react";

// Unknown prices and opening hours are not mentioned on the schedule (Smit, 2026-12-10); the budget still says what is not counted.
export const SILENT = new Set(["price_unavailable", "hours_unknown"]);

export function BlockRow({ b, plan, mark, issues = [], n }: { b: Block; plan: Plan; mark?: "added" | "removed" | "modified"; issues?: Issue[]; n?: number }) {
  const price = plan.facts[b.cost_fact];
  const hours = plan.facts[b.hours_fact];
  const mine = issues.filter((i) => i.where === b.id && !SILENT.has(i.code));
  const k = b.kind ?? "see";
  const priced = isPrice(price) && price.status === "ok";
  const hUnknown = isHours(hours) && hours.status === "unknown";
  const quotes = [isHours(hours) && hours.raw ? `Listed hours: “${hours.raw}”` : null,
    isPrice(price) && price.raw ? `Listed price: “${price.raw}”` : null,
    isHours(hours) && hours.caveat ? `Note: ${hours.caveat}` : null,
    isPrice(price) && price.basis ? `Price basis: ${price.basis}` : null].filter(Boolean) as string[];
  return (
    <li className={`stop k-${k} ${mark ?? ""}`}>
      <div className="when">{b.start}<span>{b.slot}</span></div>
      <div className="rail"><span className="dot">{n ?? "•"}</span></div>
      <div className="stop-card">
        <div className="stop-top">
          {b.url ? <a className="stop-name" href={b.url} target="_blank" rel="noreferrer">{b.place}</a> : <span className="stop-name">{b.place}</span>}
          <span className={`kind k-${k}`}>{k}</span>
          {k === "event" && <span className="ribbon"><Star size={12} fill="currentColor" aria-hidden /> worth going</span>}
          {b.fixed && <span className="pill dark" style={{ height: 22 }}>fixed</span>}
          {mark && <span className={`mark ${mark}`}>{mark}</span>}
        </div>
        {b.summary && <p className="stop-sum">{b.summary.split(" Why it is in the plan:")[0]}</p>}
        <div className="facts">
          {priced && <span className="fact">{money(price.amount)}</span>}
          <span className="fact">{b.start}–{b.end}{isHours(hours) && !hUnknown ? ` · open ${hoursText(hours)}` : ""}</span>
          {b.area && <span className="fact">{b.area}</span>}
        </div>
        {quotes.length > 0 && (
          <details className="evidence"><summary>More details</summary>
            {quotes.map((q, i) => <div key={i} className="q">{q}</div>)}
          </details>
        )}
        {mine.map((i, j) => <div key={j} className={`issue ${i.level === "error" ? "bad" : "warn"}`}>{i.level === "error" ? "✕" : "!"} {i.code}: {i.detail}</div>)}
      </div>
    </li>
  );
}

export function DayNav({ plan }: { plan: Plan }) {
  return (
    <nav className="daynav" aria-label="Days">
      {plan.days.map((d) => (
        <a key={d.day} href={`#day-${d.day}`}><b>Day {d.day}</b><span>{weekday(d.date)}{d.area ? ` · ${d.area.split(",")[0]}` : d.travel_note ? " · travel" : ""}</span></a>
      ))}
    </nav>
  );
}

export default function Itinerary({ plan, issues, hotel }: { plan: Plan; issues: Issue[]; hotel?: Hotel | null }) {
  return (
    <div>
      {plan.days.map((d) => (
        <section key={d.day} id={`day-${d.day}`} className="day">
          <header className="day-head">
            <div className="day-no">{d.day}</div>
            <div className="day-title">
              <h3>{weekday(d.date)}</h3>
              <span className="muted small">{d.area ?? (d.travel_note ? "Travel day" : "No area")} · {d.blocks.length} stop{d.blocks.length === 1 ? "" : "s"}</span>
            </div>
          </header>
          <div className="day-body" style={d.blocks.length < 2 ? { gridTemplateColumns: "1fr" } : undefined}>
            {d.blocks.length === 0 ? (
              <div className="empty-day">
                <span className="e-ico">{d.travel_note ? <Plane size={20} aria-hidden /> : <CalendarX size={20} aria-hidden />}</span>
                <div>{d.travel_note ? <><b>{d.travel_note}</b><div className="muted small">No stops planned while you travel.</div></>
                  : <><b>Nothing scheduled</b><div className="muted small">No open, reachable listing fit this day.</div></>}</div>
              </div>
            ) : (
              <ul className="timeline">{d.blocks.map((b, i) => <BlockRow key={b.id} b={b} plan={plan} issues={issues} n={i + 1} />)}</ul>
            )}
            <DayMap blocks={d.blocks} hotel={hotel} />
          </div>
        </section>
      ))}
      <ul className="notes">{plan.notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
    </div>
  );
}
