"use client";

import { useEffect, useState } from "react";
import BeforeYouGo from "./components/BeforeYouGo";
import Brand from "./components/Brand";
import BudgetPanel from "./components/BudgetPanel";
import GatePanel from "./components/GatePanel";
import Itinerary, { DayNav, SILENT } from "./components/Itinerary";
import Transport from "./components/Transport";
import Stay from "./components/Stay";
import TripForm from "./components/TripForm";
import { api, money, setDisplayCurrency } from "./lib";
import type { Health, Proposal, TripInput, TripView } from "./types";
import { X } from "lucide-react";

const fmt = (iso: string) => new Date(iso + "T12:00:00").toLocaleDateString("en-US", { month: "short", day: "numeric" });

function StatusPills({ h }: { h: Health | null }) {
  if (!h) return null;
  const k = h.optional_keys ?? {};
  return (
    <div className="status">
      <span className={`pill ${h.claude ? "on" : "off"}`}><span className="dot" />{h.claude ? "Claude planner on" : "Rules planner (no Claude)"}</span>
      <span className={`pill ${k.SERPAPI_KEY ? "on" : "off"}`}><span className="dot" />{k.SERPAPI_KEY ? "Live fares & events" : "No fare source"}</span>
    </div>
  );
}

function Loading({ start }: { start: number }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 500); return () => clearInterval(t); }, []);
  return (
    <div className="loading" aria-live="polite">
      <div className="loading-head">
        <span className="spinner" />
        <div><b>Planning your trip</b> <span className="muted num">· {Math.floor((now - start) / 1000)} s</span>
          <div className="muted small">A first look-up of a city can take 20–60 s. This request reads:</div></div>
      </div>
      <div className="steps">{["Travel guide & districts", "Opening hours & prices", "Flights & fares", "Weather", "Events & notability", "Planner + checks"].map((s) => <span key={s} className="pill">{s}</span>)}</div>
      <div className="skel" style={{ height: 260 }} />
      <div className="layout" style={{ marginTop: 0 }}>
        <div style={{ display: "grid", gap: 14 }}><div className="skel" style={{ height: 120 }} /><div className="skel" style={{ height: 320 }} /></div>
        <div className="skel" style={{ height: 300 }} />
      </div>
    </div>
  );
}

function notableCount(view: TripView): string {
  const n = view.before_you_go.events.filter((e) => e.notable).length;
  return n === 0 ? "no notable events" : `${n} notable event${n > 1 ? "s" : ""}`;
}

export default function Planner() {
  const [view, setView] = useState<TripView | null>(null);
  const [prop, setProp] = useState<Proposal | null>(null);
  const [editDay, setEditDay] = useState(2);
  const [request, setRequest] = useState("");
  const [toast, setToast] = useState<{ text: string; err?: boolean } | null>(null);
  const [busy, setBusy] = useState<null | "plan" | "edit">(null);
  const [started, setStarted] = useState(0);
  const [health, setHealth] = useState<Health | null>(null);
  const [editSearch, setEditSearch] = useState(false);

  useEffect(() => { fetch("/api/health").then((r) => r.json()).then(setHealth).catch(() => {}); }, []);

  // ?trip=<id> reopens a planned trip (the backend keeps trips in memory until it restarts)
  useEffect(() => {
    const id = new URLSearchParams(window.location.search).get("trip");
    if (!id) return;
    api<TripView>(`/api/trips/${encodeURIComponent(id)}`).then((v) => { setView(v); setEditDay(Math.min(2, v.plan.days.length)); })
      .catch(() => setToast({ text: "That trip is no longer on the server (it keeps trips in memory until it restarts).", err: true }));
  }, []);
  useEffect(() => {
    if (view) window.history.replaceState(null, "", `?trip=${view.trip_id}`);
  }, [view]);

  async function plan(t: TripInput) {
    setBusy("plan"); setStarted(Date.now()); setToast(null); setProp(null); setView(null);
    try {
      const v = await api<TripView>("/api/trips", t);
      setView(v);
      setEditDay(Math.min(2, v.plan.days.length));
    } catch (e) { setToast({ text: String(e).replace(/^Error: /, ""), err: true }); } finally { setBusy(null); }
  }

  async function propose() {
    if (!view || !request.trim()) return;
    setBusy("edit"); setToast(null); setProp(null);
    try {
      const r = await api<Proposal>(`/api/trips/${view.trip_id}/edit`, { day: editDay, request });
      if (!r.gate_id) setToast({ text: r.message ?? r.status }); else setProp(r);
    } catch (e) { setToast({ text: String(e).replace(/^Error: /, ""), err: true }); } finally { setBusy(null); }
  }

  const warnings = view ? view.issues.filter((i) => i.level === "warning" && !SILENT.has(i.code)) : [];
  const errors = view ? view.issues.filter((i) => i.level === "error") : [];
  const stops = view ? view.plan.days.reduce((n, d) => n + d.blocks.length, 0) : 0;
  // Show amounts in the currency the budget was typed in (rate recorded with the trip); everything is stored in USD.
  const entered = view?.trip.budget.entered ?? null;
  setDisplayCurrency(entered?.currency ?? "USD", entered ? 1 / entered.rate_to_usd : 1);
  const fare = view?.transport_options.find((o) => o.mode === view.plan.transport.mode)?.price;
  const ideas = view ? [`make day ${editDay} more relaxed`, ...(view.claude_available ? [`swap day ${editDay} to museums and keep lunch`, `add a food market to day ${editDay}`] : [])] : [];

  return (
    <main className="shell">
      <div className="topbar"><Brand /><StatusPills h={health} /></div>

      {!view && !busy && (
        <section className="hero-wrap">
          <div className="hero">
            <span className="pill blue">Prices and opening times from real, dated sources</span>
            <h1>Plan the trip. <span className="hand">You</span> approve every change.</h1>
            <p>Tell Waypoint where and when. It finds fares, sights, food and events worth going to, checks every opening time, shows the exact budget arithmetic, and never changes a day without your sign-off.</p>
          </div>
          <div className="sample" aria-label="Example of a reviewed change (illustration)">
            <span className="sample-tag">Example</span>
            <div className="bubble me">Make day 2 more relaxed, keep lunch</div>
            <div className="bubble bot">
              <div className="kicker">Day 2 · Arashiyama</div>
              <div className="srow"><b>09:30</b> Tenryū-ji <span className="fact">¥500 pp</span></div>
              <div className="srow"><b>12:00</b> Shinpachi Tea House <span className="fact">open 9–18</span></div>
              <div className="srow"><b>15:00</b> Ōkōchi Sansō <span className="fact na">hours: check</span></div>
              <div className="srow muted"><b>−</b> <s>Monkey Park</s></div>
            </div>
            <div className="bubble ok-b">✓ Approved · <code>sha256 59c3d55e…</code></div>
          </div>
        </section>
      )}

      {view && !editSearch && busy !== "plan" && (
        <div className="recap">
          <b>{view.origin?.name ?? view.trip.origin} → {view.destination.name}</b><span className="sep">·</span>
          <span className="small">{fmt(view.trip.start_date)} – {fmt(view.trip.end_date)}</span><span className="sep">·</span>
          <span className="small">{view.trip.travelers} traveler{view.trip.travelers > 1 ? "s" : ""}</span><span className="sep">·</span>
          <span className="small">{money(view.budget.budget)} budget</span>
          <button className="btn btn-ghost btn-sm" onClick={() => setEditSearch(true)}>Edit search</button>
        </div>
      )}
      {/* kept mounted so the typed search survives while it is collapsed */}
      <div hidden={!!view && !editSearch && busy !== "plan"}>
        <TripForm busy={busy === "plan"} compact={!!view || busy === "plan"} onSubmit={(t) => { setEditSearch(false); plan(t); }} />
      </div>

      {!view && !busy && (
        <div className="promises">
          <div className="promise"><b>Nothing invented</b><span className="muted small">Every price and opening time links to the page and date it came from. Missing means “unavailable”, never a guess.</span></div>
          <div className="promise"><b>Change one day</b><span className="muted small">Ask for a change; only that day is rebuilt. You see the diff and its budget effect first.</span></div>
          <div className="promise"><b>Your approval, bound</b><span className="muted small">Approving signs the SHA-256 of exactly what you reviewed. A stale view is refused.</span></div>
        </div>
      )}

      {busy === "plan" && <Loading start={started} />}

      {view && (
        <>
          <section className="trip-hero" style={{ marginTop: 22 }}>
            {/* Remote Wikimedia photo shown as-is with its credit; not routed through the image optimizer. */}
            {/* eslint-disable-next-line @next/next/no-img-element */}
            {view.banner?.url && <img src={view.banner.url} alt={`${view.destination.name} banner photo`} />}
            {view.banner && <a className="photo-credit" href={view.banner.page} target="_blank" rel="noreferrer">Photo: {view.banner.artist} · {view.banner.license}</a>}
            <div className="trip-hero-body">
              <div>
                <div className="kicker" style={{ color: "rgb(255 255 255 / .8)" }}>{view.origin?.name ?? view.trip.origin} → {view.destination.country}</div>
                <h1>{view.destination.name}</h1>
                <div className="meta"><span>{fmt(view.trip.start_date)} – {fmt(view.trip.end_date)}</span><span>{view.trip.travelers} traveler{view.trip.travelers > 1 ? "s" : ""}</span><span>{view.trip.pace} pace</span></div>
              </div>
              <div className="pills">
                {errors.length > 0 && <span className="pill"><X size={14} aria-hidden /> {errors.length} error(s)</span>}
                {warnings.length > 0 && <span className="pill" title={Array.from(new Set(warnings.map((w) => w.code))).join(", ")}>! {warnings.length} to check</span>}
              </div>
            </div>
          </section>

          <div className="statbar">
            <div className="stat"><div className="k">Known cost</div><div className={`v ${view.budget.total > view.budget.budget ? "bad" : ""}`}>{money(view.budget.total)}</div><div className="s">of {money(view.budget.budget)}{view.budget.incomplete ? " · incomplete" : ""}</div></div>
            <div className="stat"><div className="k">Getting there</div><div className="v">{fare?.status === "ok" ? money(fare.usd) : "—"}</div><div className="s" style={{ textTransform: "capitalize" }}>{view.plan.transport.mode}{fare?.status === "ok" ? " · round trip" : " · price unavailable"}</div></div>
            <div className="stat"><div className="k">Stay</div><div className="v">{view.plan.lodging.nights} night{view.plan.lodging.nights === 1 ? "" : "s"}</div><div className="s">{view.plan.lodging.name ?? "no priced lodging"}</div></div>
            <div className="stat"><div className="k">Plan</div><div className="v">{stops} stops</div><div className="s">{view.plan.days.length} days · {notableCount(view)}</div></div>
          </div>

          <div className="layout">
            <div>
              <section className="section">
                <div className="section-head"><h2>Getting there</h2><span className="muted small">round trip</span></div>
                <Transport options={view.transport_options} chosen={view.plan.transport.mode} />
              </section>

              <section className="section">
                <div className="section-head"><h2>Where you&apos;ll stay</h2><span className="muted small">{view.plan.lodging.nights} night{view.plan.lodging.nights === 1 ? "" : "s"}</span></div>
                <Stay hotels={view.hotels} plan={view.plan} />
              </section>

              <section className="section">
                <div className="section-head"><h2>Itinerary</h2><span className="muted small">{view.plan.lodging.name ? `Staying at ${view.plan.lodging.name}` : ""}</span></div>
                <DayNav plan={view.plan} />
                <Itinerary plan={view.plan} issues={view.issues} hotel={view.hotels?.options.find((h) => h.id === view.plan.lodging.place_id) ?? null} />
              </section>

              <section className="section">
                <div className="section-head"><h2>Before you go</h2></div>
                <BeforeYouGo b={view.before_you_go} />
              </section>

            </div>

            <aside className="side">
              <BudgetPanel entered={entered} budget={view.budget} plan={view.plan} />
              <div className="card edit">
                <div className="kicker">Change one day</div>
                <h3 style={{ margin: "4px 0 10px" }}>What should be different?</h3>
                <div className="seg" role="group" aria-label="Day to change" style={{ flexWrap: "wrap" }}>
                  {view.plan.days.map((d) => <button key={d.day} className={editDay === d.day ? "on" : ""} onClick={() => setEditDay(d.day)}>Day {d.day}</button>)}
                </div>
                <textarea style={{ marginTop: 10 }} placeholder={`e.g. make day ${editDay} more relaxed`} value={request} onChange={(e) => setRequest(e.target.value)}
                  onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) propose(); }} />
                <div className="suggestions">{ideas.map((s) => <button key={s} className="pill" onClick={() => setRequest(s)}>{s}</button>)}</div>
                <div className="row">
                  <button className="btn btn-dark" style={{ flex: 1 }} disabled={!!busy || !request.trim()} onClick={propose}>
                    {busy === "edit" ? <><span className="spinner" style={{ width: 16, height: 16, borderColor: "rgb(255 255 255 / .3)", borderTopColor: "#fff" }} /> Proposing…</> : "Propose change"}
                  </button>
                </div>
                <p className="muted xs" style={{ marginTop: 8 }}>{view.claude_available ? "Nothing is saved until you approve the diff." : "Without Claude configured, only “make day N more relaxed” works."}</p>
              </div>
              {view.history.length > 0 && (
                <div className="card">
                  <div className="kicker">Decisions</div>
                  <ul className="history" style={{ marginTop: 8 }}>
                    {view.history.map((h, i) => (
                      <li key={i}><span className={`pill ${h.status === "approved" ? "ok" : h.status === "refused" ? "bad" : "warn"}`}>{h.status}</span>{" "}
                        <b>Day {h.day}</b> “{h.request}”<div className="muted xs">{h.by} · {h.at.replace("T", " ").slice(0, 16)} · <code>{h.sha256.slice(0, 12)}</code>{h.detail ? ` · ${h.detail}` : ""}</div></li>
                    ))}
                  </ul>
                </div>
              )}
            </aside>
          </div>

          {prop && <GatePanel prop={prop} base={view} onClose={() => setProp(null)}
            onDecided={(v, m) => { setView(v); setProp(null); setRequest(""); setToast({ text: m }); }} />}
        </>
      )}

      <footer className="footer">
        <span>Place data © Wikivoyage contributors, CC BY-SA 4.0 · Weather: Open-Meteo · Routes: OSRM / OpenStreetMap · Fares & events: Google via SerpApi</span>
        <span>Waypoint · INFO 7375 course project</span>
      </footer>

      {toast && <div className={`toast ${toast.err ? "err" : ""}`} role="status"><span>{toast.text}</span><button onClick={() => setToast(null)} aria-label="Dismiss">×</button></div>}
    </main>
  );
}
