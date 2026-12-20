"use client";

import { useState } from "react";
import type { Hotel, Hotels, Plan } from "../types";
import { money } from "../lib";
import { BedDouble } from "lucide-react";

const stars = (n: number | null) => (n ? "★".repeat(Math.round(n)) : "");

function Photo({ h, big }: { h: Hotel; big?: boolean }) {
  return h.image
    // eslint-disable-next-line @next/next/no-img-element -- remote Google Hotels thumbnail; next/image would need remote config for a changing host
    ? <img className={big ? "hotel-photo big" : "hotel-photo"} src={h.image} alt="" loading="lazy" referrerPolicy="no-referrer" />
    : <div className={big ? "hotel-photo big none" : "hotel-photo none"} aria-hidden><BedDouble size={big ? 34 : 22} strokeWidth={1.5} /></div>;
}

export default function Stay({ hotels, plan }: { hotels?: Hotels | null; plan: Plan }) {
  const [all, setAll] = useState(false);
  const lodging = plan.lodging;
  const rooms = lodging.rooms;
  if (!hotels || hotels.options.length === 0) {
    return (
      <div className="card">
        <b>{lodging.name ?? "No place to stay chosen"}</b>
        <p className="muted small">{lodging.nights} night{lodging.nights === 1 ? "" : "s"} · {rooms} room{rooms > 1 ? "s" : ""}.
          {" "}Hotel search needs a SerpApi key, so this is a lodging listing from the travel guide.</p>
      </div>
    );
  }
  const chosen = hotels.options.find((h) => h.id === lodging.place_id);
  const others = hotels.options.filter((h) => h.id !== lodging.place_id);
  const shown = all ? others : others.slice(0, 4);
  return (
    <div className="stay">
      {chosen && (
        <div className="hotel chosen-hotel">
          <Photo h={chosen} big />
          <div className="hotel-body">
            <div className="hotel-top">
              <span className="pill blue" style={{ height: 22 }}>Where you stay</span>
              {chosen.stars ? <span className="hotel-stars" aria-label={`${chosen.stars}-star`}>{stars(chosen.stars)}</span> : null}
            </div>
            <h3 className="hotel-name">{chosen.name}</h3>
            {chosen.description && <p className="muted small">{chosen.description}</p>}
            <div className="facts">
              {chosen.rating != null && <span className="fact">★ {chosen.rating.toFixed(1)}{chosen.reviews ? ` · ${chosen.reviews.toLocaleString()} reviews` : ""}</span>}
              {chosen.km_to_stops != null && <span className="fact">{chosen.km_to_stops} km from your stops</span>}
              {chosen.check_in_time && <span className="fact">check-in {chosen.check_in_time}</span>}
              {chosen.check_out_time && <span className="fact">check-out {chosen.check_out_time}</span>}
              {chosen.amenities.slice(0, 4).map((a) => <span key={a} className="fact">{a}</span>)}
            </div>
            <div className="hotel-foot">
              <div>
                <div className="hotel-price">{money(chosen.per_night)}<span className="muted small"> / night</span></div>
                <div className="muted xs">{money(chosen.per_night * rooms * hotels.nights)} for {hotels.nights} night{hotels.nights === 1 ? "" : "s"}
                  {rooms > 1 ? ` · ${rooms} rooms` : ""} · {hotels.check_in.slice(5)} → {hotels.check_out.slice(5)}</div>
              </div>
              {chosen.link && <a className="btn btn-ghost" href={chosen.link} target="_blank" rel="noreferrer">Hotel website ↗</a>}
            </div>
          </div>
        </div>
      )}
      {others.length > 0 && (
        <>
          <div className="section-sub">Other options</div>
          <div className="hotel-list">
            {shown.map((h) => (
              <div key={h.id} className="hotel">
                <Photo h={h} />
                <div className="hotel-body">
                  <div className="hotel-name sm">{h.link ? <a href={h.link} target="_blank" rel="noreferrer">{h.name}</a> : h.name}</div>
                  <div className="muted xs">{stars(h.stars)}{h.rating != null ? ` · ★ ${h.rating.toFixed(1)}` : ""}{h.reviews ? ` (${h.reviews.toLocaleString()})` : ""}{h.km_to_stops != null ? ` · ${h.km_to_stops} km` : ""}</div>
                </div>
                <div className="hotel-price sm">{money(h.per_night)}<span className="muted xs"> / night</span></div>
              </div>
            ))}
          </div>
          <div className="stay-actions">
            {others.length > 4 && <button className="link-btn" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show all ${others.length}`}</button>}
            {hotels.google_hotels_url && <a className="link-btn" href={hotels.google_hotels_url} target="_blank" rel="noreferrer">See more on Google Hotels ↗</a>}
          </div>
        </>
      )}
      <p className="muted xs" style={{ marginTop: 10 }}>Prices change often. Search only: nothing is booked.</p>
    </div>
  );
}
