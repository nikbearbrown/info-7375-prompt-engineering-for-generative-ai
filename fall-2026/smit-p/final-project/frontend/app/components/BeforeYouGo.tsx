import type { BeforeYouGo as B, WeatherDay } from "../types";
import { weekday } from "../lib";
import { CloudRain, CloudSnow, CloudSun, CloudSunRain, Star, Stamp, Sun } from "lucide-react";
const IC = { size: 26, strokeWidth: 1.6, "aria-hidden": true } as const;

const wxIcon = (d: WeatherDay) => {
  if ((d.tmax_c ?? 10) <= 1) return <CloudSnow {...IC} />;
  if ((d.precip_mm ?? 0) >= 5 || (d.precip_prob_pct ?? 0) >= 60) return <CloudRain {...IC} />;
  if ((d.precip_mm ?? 0) >= 1 || (d.precip_prob_pct ?? 0) >= 35) return <CloudSunRain {...IC} />;
  return (d.tmax_c ?? 0) >= 26 ? <Sun {...IC} /> : <CloudSun {...IC} />;
};
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export default function BeforeYouGo({ b }: { b: B }) {
  const w = b.weather;
  const events = [...b.events].sort((x, y) => Number(!!y.notable) - Number(!!x.notable));
  return (
    <div className="byg">
      <div className="card wide">
        <div className="section-head" style={{ marginBottom: 10 }}>
          <h3 style={{ margin: 0 }}>Weather</h3>
          {w && <span className={`pill ${w.kind === "forecast" ? "ok" : "warn"}`}>{w.kind === "forecast" ? "Forecast" : "Last year, observed — not a forecast"}</span>}
        </div>
        {w ? (
          <>
            <div className="wx">
              {w.days.map((d) => (
                <div key={d.date} className="wx-day">
                  <div className="xs muted">{weekday(d.date)}</div>
                  <div className="ic" aria-hidden>{wxIcon(d)}</div>
                  <b>{d.tmax_c?.toFixed(0)}° <span className="muted" style={{ fontWeight: 500 }}>{d.tmin_c?.toFixed(0)}°</span></b>
                  <div className="xs muted">{d.precip_mm?.toFixed(1)} mm{d.precip_prob_pct != null ? ` · ${d.precip_prob_pct}%` : ""}</div>
                </div>
              ))}
            </div>
          </>
        ) : <p className="warn small">Weather unavailable.</p>}
      </div>

      <div className="card">
        <h3>Pack</h3>
        <ul className="checklist">{b.packing.map((p, i) => <li key={i}><span><b>{p.item}</b><div className="muted xs">{p.why}</div></span></li>)}</ul>
        {b.documents.length > 0 && <div className="notice" style={{ marginTop: 12 }}><span className="n-ico"><Stamp size={18} aria-hidden /></span><span className="small">{b.documents.join(" ")}</span></div>}
      </div>

      <div className="card">
        <h3>Book ahead?</h3>
        {b.advance_bookings.length === 0 ? <p className="muted small">No planned stop mentions reservations in its guide listing. That is not proof none are needed.</p> : (
          <ul>{b.advance_bookings.map((x, i) => (
            <li key={i} className="passage"><b className="small">Day {x.day} · {x.place}</b>
              <p>“{x.quote}”</p></li>
          ))}</ul>
        )}
        <h3 style={{ marginTop: 16 }}>Getting around</h3>
        {b.local_transport.length === 0 ? <p className="muted small">The guide had no matching passage.</p> :
          [...b.local_transport, ...b.stay_safe.map((p) => ({ ...p, heading: `Stay safe: ${p.heading}` }))].map((p, i) => (
            <details key={i} className="passage"><summary>{p.heading} <span className="muted xs" style={{ fontWeight: 400 }}>· {p.page}, rev {p.revid}</span></summary>
              <p>{p.text}</p></details>
          ))}
      </div>

      <div className="card wide">
        <div className="section-head" style={{ marginBottom: 4 }}>
          <h3 style={{ margin: 0 }}>Events during your trip</h3>
          {events.length > 0 && <span className="pill">{events.filter((e) => e.notable).length} worth going · {events.length} found</span>}
        </div>
        {events.length ? (
          <>
            <p className="muted xs" style={{ marginBottom: 6 }}>Only events with their own Wikipedia article, or named in the travel guide, go into the itinerary. Classes, workshops and meetups never do.</p>
            <ul>{events.map((e, i) => {
              const d = e.first_date ?? e.date ?? "";
              return (
                <li key={i} className={`event ${e.notable ? "" : "dim"}`}>
                  <div className="cal"><i>{d ? MON[Number(d.slice(5, 7)) - 1] : "—"}</i><b>{d ? Number(d.slice(8, 10)) : "?"}</b></div>
                  <div>
                    <div style={{ display: "flex", gap: 8, alignItems: "baseline", flexWrap: "wrap" }}>
                      <a href={e.url} target="_blank" rel="noreferrer">{e.name}</a>
                      {e.notable && <span className="ribbon"><Star size={12} fill="currentColor" aria-hidden /> worth going · in plan</span>}
                    </div>
                    <div className="muted xs">{e.when ?? e.time ?? ""}{e.venue ? ` · ${e.venue}` : ""}</div>
                    {e.notable_reason && <div className="xs" style={{ marginTop: 2 }}>{e.notable_reason}</div>}
                  </div>
                </li>
              );
            })}</ul>
          </>
        ) : <p className="muted small">{b.events_status === "ok" ? "No events listed on Google for these dates. Google mostly lists the coming weeks." : b.events_status}</p>}
      </div>
    </div>
  );
}
