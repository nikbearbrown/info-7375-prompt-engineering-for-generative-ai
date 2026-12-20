"use client";

import { useEffect, useState } from "react";
import type { Proposal, TripView } from "../types";
import { api, money, weekday } from "../lib";
import { BlockRow } from "./Itinerary";
import { Check, TriangleAlert, X } from "lucide-react";

// The human gate: the exact diff, its budget effect, the independent checks and the SHA-256 the decision binds to.
export default function GatePanel({ prop, base, onDecided, onClose }: {
  prop: Proposal; base: TripView; onDecided: (v: TripView, msg: string) => void; onClose: () => void;
}) {
  const [by, setBy] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const checks = prop.checks ?? [];
  const errors = checks.filter((c) => c.level === "error");
  const diff = prop.diff!;
  const after = prop.proposed_plan!;

  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onClose]);

  async function decide(decision: "approve" | "refuse" | "defer") {
    setBusy(true); setErr("");
    try {
      const r = await api<{ decision: { status: string; detail?: string }; trip: TripView }>(`/api/trips/gate/${prop.gate_id}/decide`,
        { decision, seen_sha256: prop.sha256, by });
      onDecided(r.trip, `Change ${r.decision.status} by ${by}${r.decision.detail ? ` (${r.decision.detail})` : ""}`);
    } catch (e) { setErr(String(e)); } finally { setBusy(false); }
  }

  const b0 = prop.budget_before?.total ?? 0, b1 = prop.budget_after?.total ?? 0;
  return (
    <>
      <div className="backdrop" onClick={onClose} />
      <aside className="drawer" role="dialog" aria-modal="true" aria-label="Review the change">
        <div className="drawer-head">
          <div>
            <div className="kicker">Review before it is saved</div>
            <h2 style={{ marginTop: 4 }}>Only day {diff.changed_days.join(", ")} changes</h2>
            <p className="muted small" style={{ marginTop: 4 }}>Proposed by {prop.engine === "claude" ? "the Claude edit agent" : "the rules editor (no Claude)"}
              {prop.trace && prop.trace.length > 0 && <> · {prop.trace.length} step(s): {prop.trace.map((t) => `${t.tool ?? ""}→${t.status}`).join(", ")}</>}</p>
          </div>
          <button className="btn btn-ghost btn-sm" onClick={onClose} aria-label="Close"><X size={16} aria-hidden /></button>
        </div>

        <div className="drawer-body">
          {base.plan.days.map((d) => {
            const dd = diff.days[String(d.day)];
            if (!dd) return <div key={d.day} className="diffday same"><span>Day {d.day} · {weekday(d.date)}</span><span>unchanged ✓</span></div>;
            const a = after.days.find((x) => x.day === d.day)!;
            const removed = d.blocks.filter((b) => dd.removed.includes(b.id));
            return (
              <div key={d.day} className="diffday changed">
                <div className="diffday-head"><span>Day {d.day} · {weekday(d.date)}</span>
                  <span className="small">+{dd.added.length} added · −{dd.removed.length} removed · {dd.modified.length} moved</span></div>
                <ul className="timeline">
                  {removed.map((b) => <BlockRow key={"r" + b.id} b={b} plan={base.plan} mark="removed" />)}
                  {a.blocks.map((b, i) => <BlockRow key={b.id} b={b} plan={after} issues={checks} n={i + 1}
                    mark={dd.added.includes(b.id) ? "added" : dd.modified.includes(b.id) ? "modified" : undefined} />)}
                </ul>
              </div>
            );
          })}
          {diff.shared.length > 0 && <div className="notice warn"><span className="n-ico"><TriangleAlert size={18} aria-hidden /></span>Shared items changed: {diff.shared.join(", ")}</div>}
          <div className="compare">
            <div><div className="kicker">Known cost before</div><div className="t-big">{money(b0)}</div></div>
            <div className="arrow">→</div>
            <div><div className="kicker">After</div><div className="t-big">{money(b1)} <span className={`small ${b1 > b0 ? "bad" : "ok"}`}>{b1 >= b0 ? "+" : "−"}{money(Math.abs(b1 - b0))}</span></div>
              <div className="muted xs">of {money(prop.budget_after?.budget)}</div></div>
          </div>
          <div className={`notice ${errors.length ? "warn" : ""}`}>
            <span className="n-ico">{errors.length ? <X size={18} aria-hidden /> : <Check size={18} aria-hidden />}</span>
            <div className="small">{errors.length === 0 ? <b className="ok">Independent checks: no errors</b> : <b className="bad">{errors.length} check error(s): approve is disabled</b>}
              {checks.length - errors.length > 0 && <span className="muted"> · {checks.length - errors.length} warning(s), e.g. prices or hours not listed</span>}
              {errors.map((c, i) => <div key={i} className="bad xs">{c.code} @ {String(c.where)}: {c.detail}</div>)}</div>
          </div>
        </div>

        <div className="drawer-foot">
          <div className="hash"><span className="xs">You are deciding on SHA-256</span><code>{prop.sha256}</code></div>
          <div className="decide">
            <input className="input" placeholder="Your name (required)" value={by} onChange={(e) => setBy(e.target.value)} aria-label="Your name" />
            <button className="btn btn-ghost" disabled={busy || !by.trim()} onClick={() => decide("defer")}>Defer</button>
            <button className="btn btn-ghost" disabled={busy || !by.trim()} onClick={() => decide("refuse")}>Refuse</button>
            <button className="btn btn-primary" disabled={busy || !by.trim() || errors.length > 0} onClick={() => decide("approve")}>Approve</button>
          </div>
          {err && <p className="bad small">{err}</p>}
        </div>
      </aside>
    </>
  );
}
