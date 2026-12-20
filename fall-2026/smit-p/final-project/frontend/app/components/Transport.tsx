"use client";

import { useState } from "react";
import type { Fare, TransportOption } from "../types";
import { money } from "../lib";
import { CarFront, Plane, TrainFront, TriangleAlert, type LucideIcon } from "lucide-react";

const ICON: Record<string, LucideIcon> = { flight: Plane, drive: CarFront, "train/bus": TrainFront };
const hm = (t?: string) => t?.slice(11, 16) ?? "";
const dur = (m: number | null) => (m == null ? "" : `${Math.floor(m / 60)}h ${String(m % 60).padStart(2, "0")}m`);
const dayDiff = (a: string, b: string) => Math.round((Date.parse(b.slice(0, 10)) - Date.parse(a.slice(0, 10))) / 86400000);

function Offer({ f, chosen }: { f: Fare; chosen: boolean }) {
  const code = f.legs[0]?.flight_number?.split(" ")[0] ?? f.airlines[0]?.slice(0, 2).toUpperCase() ?? "✈";
  const plus = dayDiff(f.depart, f.arrive);
  return (
    <div className={`offer ${chosen ? "chosen" : ""}`}>
      <div className="offer-main">
        <div className="carrier" aria-hidden>{code}</div>
        <div>
          <div className="offer-times">
            <div><div className="t-big">{hm(f.depart)}</div><div className="t-sub">{f.from} · {f.depart.slice(5, 10)}</div></div>
            <div>
              <div className="route-line">{f.layovers.map((_, i) => <span key={i} className="stop" style={{ left: `${((i + 1) / (f.layovers.length + 1)) * 100}%` }} />)}</div>
              <div className="route-cap">{dur(f.total_minutes)} · {f.stops === 0 ? "nonstop" : `${f.stops} stop${f.stops > 1 ? "s" : ""} ${f.layovers.map((l) => l.airport).join(", ")}`}</div>
            </div>
            <div><div className="t-big">{hm(f.arrive)}{plus > 0 && <span className="t-plus">+{plus}</span>}</div><div className="t-sub">{f.to} · {f.arrive.slice(5, 10)}</div></div>
          </div>
        </div>
      </div>
      <div className="offer-price">
        <div className="p">{money(f.price)}</div>
        <div className="t-sub">round trip, all travelers</div>
        {chosen && <span className="pill blue" style={{ marginTop: 6 }}>In your plan</span>}
      </div>
      <div className="offer-meta">
        <span>{f.airlines.join(" + ") || "airline not given"}</span>
        <span>·</span><span className="mono">{f.legs.map((l) => l.flight_number).join(" → ")}</span>
        {f.layovers.some((l) => l.overnight) && <><span>·</span><span className="warn">overnight layover</span></>}
      </div>
    </div>
  );
}

export default function Transport({ options, chosen }: { options: TransportOption[]; chosen: string }) {
  const [all, setAll] = useState(false);
  if (!options.length) return <div className="notice warn"><span className="n-ico"><TriangleAlert size={18} aria-hidden /></span>Origin not found, so there are no ways to get there.</div>;
  const fl = options.find((o) => o.mode === "flight");
  const fares = fl?.fares ?? [];
  const pick = fl?.chosen_fare ?? 0;
  const ordered = fares.map((f, i) => ({ f, i })).sort((a, b) => Number(b.i === pick) - Number(a.i === pick));
  const shown = all ? ordered : ordered.slice(0, 3);
  return (
    <div>
      <div className="modes">
        {options.map((o) => (
          <div key={o.mode} className={`mode ${o.mode === chosen ? "chosen" : ""}`} title={o.price.basis ?? o.price.reason}>
            <span className="m-ico">{(() => { const I = ICON[o.mode] ?? Plane; return <I size={18} strokeWidth={1.8} aria-hidden />; })()}</span>
            <div>
              <b>{o.mode}{o.mode === chosen ? " · in plan" : ""}</b>
              <span className="muted xs">
                {o.price.status === "ok" ? money(o.price.usd) : "price unavailable"}
                {o.door_to_door_h != null ? ` · ${o.door_to_door_h} h` : ""}
                {o.sensible === false ? " · too short to fly" : ""}
                {o.price.assumption ? " · your fuel assumptions" : ""}
              </span>
            </div>
          </div>
        ))}
      </div>

      {fl && fares.length > 0 ? (
        <>
          <div className="offers">{shown.map(({ f, i }) => <Offer key={i} f={f} chosen={i === pick && chosen === "flight"} />)}</div>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap", marginTop: 10 }}>
            <span className="muted xs">
              Searched {fl.departure_airports?.map((a) => a.iata).join("/")} → {fl.arrival_airports?.map((a) => a.iata).join("/")} · prices change often
            </span>
            <span style={{ display: "flex", gap: 12 }}>
              {fares.length > 3 && <button className="link-btn" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show all ${fares.length} fares`}</button>}
              {fl.google_flights_url && <a className="link-btn" href={fl.google_flights_url} target="_blank" rel="noreferrer">Open in Google Flights ↗</a>}
            </span>
          </div>
        </>
      ) : fl && chosen === "flight" ? (
        <div className="notice warn"><span className="n-ico"><Plane size={18} aria-hidden /></span>
          <div><b>No fare found.</b> {fl.price.reason ?? fl.price.basis} <span className="muted">Flight time shown is an estimate ({fl.time_basis}).</span></div></div>
      ) : null}
    </div>
  );
}
