"use client";

import { useState } from "react";
import type { TripInput } from "../types";
import PlaceInput from "./PlaceInput";
import { CarFront, Plane } from "lucide-react";
import { CURRENCIES } from "../lib";

const INTERESTS = ["museums", "history", "food", "outdoors", "views", "nightlife", "shows", "shopping", "family"];
const PACES: TripInput["pace"][] = ["relaxed", "moderate", "packed"];
const MODES: TripInput["transport_mode"][] = ["auto", "flight", "drive"];

function plusDays(n: number) {
  const d = new Date();
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
}

export default function TripForm({ busy, compact, onSubmit }: { busy: boolean; compact?: boolean; onSubmit: (t: TripInput) => void }) {
  const [t, setT] = useState<TripInput>({
    origin: "Boston, MA", destination: "", start_date: plusDays(30), end_date: plusDays(33),
    travelers: 2, budget: 2500, currency: "USD", pace: "moderate", interests: ["museums", "food", "views"],
    transport_mode: "auto", mpg: 30, gas_usd_per_gal: 3.5,
  });
  const [more, setMore] = useState(!compact);
  const set = <K extends keyof TripInput>(k: K, v: TripInput[K]) => setT((x) => ({ ...x, [k]: v }));
  const toggle = (i: string) =>
    set("interests", t.interests.includes(i) ? t.interests.filter((x) => x !== i) : [...t.interests, i]);

  return (
    <form className="search" onSubmit={(e) => { e.preventDefault(); onSubmit(t); }} aria-label="Plan a trip">
      <div className="search-row">
        <PlaceInput label="From" value={t.origin} onChange={(v) => set("origin", v)} placeholder="City you leave from" />
        <PlaceInput label="To" value={t.destination} onChange={(v) => set("destination", v)} placeholder="Any city, anywhere" />
        <label className="field"><span className="field-label">Depart</span>
          <input type="date" required value={t.start_date} onChange={(e) => set("start_date", e.target.value)} /></label>
        <label className="field"><span className="field-label">Return</span>
          <input type="date" required value={t.end_date} min={t.start_date} onChange={(e) => set("end_date", e.target.value)} /></label>
        <label className="field"><span className="field-label">Travelers</span>
          <input type="number" min={1} max={8} value={t.travelers} onChange={(e) => set("travelers", Number(e.target.value))} /></label>
        <div className="field budget-field"><span className="field-label">Budget</span>
          <div className="budget-input">
            <select aria-label="Budget currency" value={t.currency} onChange={(e) => set("currency", e.target.value)}>
              {CURRENCIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
            <input type="number" aria-label={`Budget in ${t.currency}`} min={1} step="any"
              value={t.budget} onChange={(e) => set("budget", Number(e.target.value))} />
          </div></div>
        <div className="go">
          <button className="btn btn-primary btn-lg" disabled={busy || !t.destination.trim()}>
            {busy ? <><span className="spinner" style={{ width: 18, height: 18, borderColor: "rgb(255 255 255 / .35)", borderTopColor: "#fff" }} /> Planning</> : <>Plan trip <span aria-hidden>→</span></>}
          </button>
        </div>
      </div>

      <div className="search-more">
        {compact && <button type="button" className="link-btn" onClick={() => setMore(!more)}>{more ? "Hide preferences" : "Preferences"}</button>}
        {more && (<>
          <div className="seg" role="group" aria-label="Pace">
            {PACES.map((p) => <button type="button" key={p} className={t.pace === p ? "on" : ""} onClick={() => set("pace", p)}>{p}</button>)}
          </div>
          <div className="seg" role="group" aria-label="Getting there">
            {MODES.map((m) => <button type="button" key={m} className={t.transport_mode === m ? "on" : ""} onClick={() => set("transport_mode", m)}>
              {m === "auto" ? "Best way" : m === "flight" ? <><Plane size={15} aria-hidden /> Fly</> : <><CarFront size={15} aria-hidden /> Drive</>}</button>)}
          </div>
          {t.transport_mode !== "flight" && (
            <>
              <label className="mini-field" title="Your assumption, used only for the driving fuel estimate">mpg
                <input type="number" min={5} value={t.mpg} onChange={(e) => set("mpg", Number(e.target.value))} /></label>
              <label className="mini-field" title="Your assumption, used only for the driving fuel estimate">gas $/gal
                <input type="number" step="0.01" min={0} value={t.gas_usd_per_gal} onChange={(e) => set("gas_usd_per_gal", Number(e.target.value))} /></label>
            </>
          )}
          <div className="chips" role="group" aria-label="Interests">
            {INTERESTS.map((i) => (
              <label key={i} className={`chip ${t.interests.includes(i) ? "on" : ""}`}>
                <input type="checkbox" checked={t.interests.includes(i)} onChange={() => toggle(i)} />{i}
              </label>
            ))}
          </div>
        </>)}
      </div>
      {!compact && (
        <div className="examples" style={{ padding: "4px 16px 8px" }}>
          <span className="muted xs">Try</span>
          {["Kyoto, Japan", "Paris, France", "Austin, TX", "Lisbon, Portugal"].map((d) => (
            <button type="button" key={d} className="pill" onClick={() => set("destination", d)}>{d}</button>
          ))}
        </div>
      )}
    </form>
  );
}
