"use client";

import { useState } from "react";
import type { Budget, BudgetEntered, Plan } from "../types";
import { isPrice, money } from "../lib";

const CATS = [
  { k: "transport", label: "Getting there", c: "#14122b" },
  { k: "lodging", label: "Stay", c: "#2a62ea" },
  { k: "eat", label: "Food", c: "#e07a2e" },
  { k: "do", label: "Sights & activities", c: "#1f8f6a" },
];

export default function BudgetPanel({ budget, plan, entered }: { budget: Budget; plan: Plan; entered?: BudgetEntered | null }) {
  const [open, setOpen] = useState(false);
  const kindOf: Record<string, string> = {};
  plan.days.forEach((d) => d.blocks.forEach((b) => { kindOf[b.cost_fact] = b.kind === "eat" || b.kind === "drink" ? "eat" : "do"; }));
  const cat = (fact: string, label: string) => (fact === plan.transport.cost_fact ? "transport" : label.startsWith("Lodging") ? "lodging" : kindOf[fact] ?? "do");
  const sums: Record<string, number> = {};
  budget.all_lines.forEach((l) => { if (l.status === "ok" && l.amount) sums[cat(l.fact, l.label)] = (sums[cat(l.fact, l.label)] ?? 0) + l.amount; });
  const scale = Math.max(budget.budget, budget.total) || 1;
  const over = budget.total > budget.budget;
  const pct = Math.round((budget.total / (budget.budget || 1)) * 100);

  return (
    <div className="card">
      <div className="kicker">Known cost · whole party</div>
      <div className="budget-top" style={{ marginTop: 6 }}>
        <div className={`budget-total ${over ? "bad" : ""}`}>{money(budget.total)}</div>
        <div style={{ textAlign: "right" }}>
          <div className="small muted">of {money(budget.budget)}</div>
          <div className={`small ${over ? "bad" : "ok"}`} style={{ fontWeight: 650 }}>{over ? `${money(-budget.remaining)} over` : `${money(budget.remaining)} left`} · {pct}%</div>
        </div>
      </div>
      <div className="meter" role="img" aria-label={`${pct}% of budget used by known costs`}>
        {CATS.map((c) => sums[c.k] ? <i key={c.k} style={{ width: `${(sums[c.k] / scale) * 100}%`, background: c.c }} /> : null)}
      </div>
      <div className="legend">{CATS.filter((c) => sums[c.k]).map((c) => <span key={c.k} style={{ ["--c" as string]: c.c }}>{c.label} {money(sums[c.k])}</span>)}</div>
      {entered && (
        <p className="fx-note">
          In {entered.currency} at the ECB reference rate of {entered.rate_date}: 1 USD = {(1 / entered.rate_to_usd).toLocaleString("en-US", { maximumFractionDigits: 2 })} {entered.currency}.
          Prices are looked up in USD and converted; your bank&apos;s rate will differ a little.
        </p>
      )}
      {/* No banner for unpriced items (Smit, 2026-12-13); "Show every line" still lists them as unavailable. */}
      <button className="link-btn" style={{ marginTop: 12 }} onClick={() => setOpen(!open)}>{open ? "Hide the arithmetic" : "Show every line"}</button>
      {open && (
        <div className="lines">
          {budget.all_lines.map((l, i) => {
            const f = plan.facts[l.fact];
            return (
              <div key={i} className="line">
                <span>{l.label}{l.unit ? <span className="muted"> ({l.unit})</span> : null}</span>
                <span className={`l-amt ${l.status === "ok" ? "" : "warn"}`}>{l.status === "ok" ? money(l.amount) : l.status}</span>
                {isPrice(f) && (
                  <span className="l-basis">{f.assumption ? "Your assumption · " : f.estimate ? "Estimate · " : ""}{f.basis}</span>
                )}
              </div>
            );
          })}
          <div className="line total"><span>Known total{budget.incomplete && <span className="warn"> (incomplete)</span>}</span><span className="l-amt">{money(budget.total)}</span></div>
          <p className="muted xs">USD. Scope: {budget.scope}.</p>
        </div>
      )}
    </div>
  );
}
