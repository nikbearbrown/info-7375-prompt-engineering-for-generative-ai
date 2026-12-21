"""Exports: Markdown and a self-contained HTML page, both rendered from the approved brief.

Both embed the Gate 2 hash. They are pure functions of (brief, hash, state), so
re-rendering an approved brief reproduces the exported files exactly (T26).
"""

import html

LABEL_COLOURS = {"supported": "#1b7f3b", "hypothesis": "#8a6d00", "disputed": "#b3261e", "insufficient": "#5f6368"}


def render_markdown(brief, approved_hash, state):
    from .gates import brief_text  # same text the operator saw at Gate 2

    head = [
        f"# Decision brief: {brief['name']} ({brief['scenario_id']})",
        "",
        f"*Approved at Gate 2 by {state['gates']['gate2']['operator']} on {state['gates']['gate2']['ts']} · "
        f"run `{state['run_id']}` · mode **{brief['mode']}** · model `{brief['model']}` · approved sha256 `{approved_hash}`*",
        "",
    ]
    if brief["mode"] == "mock":
        head += ["> **MOCK: not a model output.** Deterministic fixtures, shown to demonstrate workflow behaviour.", ""]
    if brief.get("seeded"):
        head += ["> **SEEDED RUN:** this run contained a deliberately planted error for testing.", ""]
    body = ["```text", brief_text(brief), "```", "", "## Sources", ""]
    body += [f"- **{s['id']}** {s['publisher']}, *{s['title']}*, <{s['url']}> (accessed {s['accessed']}): \"{s['excerpt']}\""
             + (f" *Caveat: {s['caveat']}*" if s.get("caveat") else "")
             + (f"<br>Credit: {s['attribution']}" if s.get("attribution") else "")
             + (f"<br>Licence: {s['license']}" if s.get("license") else "") for s in brief["sources"]]
    return "\n".join(head + body) + "\n"


def _e(x):
    return html.escape(str(x if x is not None else ""))


def render_html(brief, approved_hash, state, events):
    g1, g2 = state["gates"].get("gate1", {}), state["gates"]["gate2"]
    usage = state["budget"]["usage"]
    limits = state["budget"]["limits"]
    banner = ""
    if brief["mode"] == "mock":
        banner += '<div class="banner mock">MOCK: not a model output. Deterministic fixtures demonstrating workflow behaviour.</div>'
    if brief.get("seeded"):
        banner += '<div class="banner seeded">SEEDED RUN: contains a deliberately planted error for testing.</div>'
    src = {s["id"]: s for s in brief["sources"]}

    def claim_li(c):
        colour = LABEL_COLOURS.get(c["status"], "#5f6368")
        ev = ""
        if c["status"] == "supported":
            s = src.get(c["source_id"], {})
            ev = (f'<details><summary>{_e(c["source_id"])} · {_e(s.get("publisher"))}</summary>'
                  f'<blockquote>“{_e(c["quote"])}”</blockquote><a href="{_e(s.get("url"))}">{_e(s.get("title"))}</a>'
                  + (f'<p class="flags">Caveat: {_e(s["caveat"])}</p>' if s.get("caveat") else "")
                  + (f'<p class="meta">Credit: {_e(s["attribution"])}</p>' if s.get("attribution") else "")
                  + (f'<p class="meta">Licence: {_e(s["license"])}</p>' if s.get("license") else "") + '</details>')
        flags = f'<span class="flags">{_e(", ".join(c.get("flags", [])))}</span>' if c.get("flags") else ""
        return f'<li><span class="lab" style="background:{colour}">{_e(c["status"])}</span> <b>{_e(c["id"])}</b> {_e(c["text"])} {flags}{ev}</li>'

    sections = ""
    for name in ("market", "customer", "risk"):
        sec = brief["sections"].get(name) or {}
        items = "".join(claim_li(c) for c in sec.get("claims", []))
        unknowns = "".join(f"<li class='unk'>Unknown: {_e(u)}</li>" for u in sec.get("unknowns", []))
        sections += f"<section><h2>{name.title()}</h2><ul>{items}{unknowns}</ul></section>"
    risk = brief["sections"].get("risk") or {}
    risks = "".join(
        f"<tr><td>{_e(r['id'])}</td><td>{r['likelihood'] * r['impact']}</td><td>{_e(r['scenario'])}</td><td>{_e(r.get('early_signal'))}</td><td>{_e(r.get('mitigation'))}</td></tr>"
        for r in sorted(risk.get("risks", []), key=lambda r: (-r["likelihood"] * r["impact"], -r["impact"], r["id"])))
    exps = "".join(
        f"<tr><td>{_e(e['id'])}</td><td>{_e(e['hypothesis'])}</td><td>{_e(e['metric'])}</td><td>{_e(e['threshold'])}</td><td>{_e(e.get('decision_rule'))}</td></tr>"
        for e in risk.get("experiments", []))
    trace = "".join(f"<li><code>{_e(ev['ts'][11:19])}</code> {_e(ev['event'])}</li>" for ev in events)
    summary = "".join(f"<li>{_e(s)}</li>" for s in brief["summary"])
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ProductLens brief · {_e(brief['name'])}</title>
<style>
body{{font:16px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;color:#1f1f1f}}
h1{{font-size:1.6rem;margin-bottom:.2rem}} .meta{{color:#5f6368;font-size:.9rem}}
.banner{{padding:.6rem 1rem;border-radius:6px;margin:1rem 0;font-weight:600}} .mock{{background:#fff4ce}} .seeded{{background:#fde7e9}}
.lab{{color:#fff;font-size:.75rem;padding:.1rem .45rem;border-radius:4px;text-transform:uppercase;letter-spacing:.03em}}
.flags{{color:#b3261e;font-size:.8rem}} li{{margin:.4rem 0}} .unk{{color:#5f6368;list-style:circle}}
blockquote{{margin:.3rem 0 .3rem 1rem;color:#333;border-left:3px solid #ddd;padding-left:.6rem}}
table{{border-collapse:collapse;width:100%;font-size:.9rem}} td,th{{border-bottom:1px solid #eee;padding:.35rem;text-align:left;vertical-align:top}}
.how{{background:#f6f8fa;border-radius:8px;padding:1rem;margin-top:2rem;font-size:.9rem}} code{{font-size:.85rem}}
</style></head><body>
<h1>{_e(brief['name'])}</h1>
<div class="meta">{_e(brief['feature'])}<br>Objective: {_e(brief['objective'])}</div>
{banner}
<section><h2>Summary</h2><ul>{summary}</ul>
<p class="meta">This brief supports a decision; it does not make one. The build/no-build decision stays with the PM.</p></section>
{sections}
<section><h2>Risks</h2><p class="meta">Score = likelihood × impact (judgement, not a probability).</p>
<table><tr><th>ID</th><th>Score</th><th>Scenario</th><th>Early signal</th><th>Mitigation</th></tr>{risks}</table></section>
<section><h2>Experiments</h2><table><tr><th>ID</th><th>Hypothesis</th><th>Metric</th><th>Threshold</th><th>Decision rule</th></tr>{exps}</table></section>
<div class="how"><h2>How this was made</h2>
<p>Run <code>{_e(state['run_id'])}</code> · mode <b>{_e(brief['mode'])}</b> · model <code>{_e(brief['model'])}</code></p>
<p>Gate 1 (research plan): {_e(g1.get('decision'))} by {_e(g1.get('operator'))} at {_e(g1.get('ts'))}, sha256 <code>{_e(str(g1.get('seen_hash'))[:16])}…</code><br>
Gate 2 (this brief): {_e(g2['decision'])} by {_e(g2['operator'])} at {_e(g2['ts'])}, sha256 <code>{_e(approved_hash)}</code></p>
<p>Budget used: {usage['calls']}/{limits['max_calls']} calls · {usage['active_seconds']:.0f}/{limits['max_active_seconds']}s active · ${usage['cost_usd']:.4f}/${limits['max_cost_usd']} reported cost</p>
<details><summary>Event trace ({len(events)} events)</summary><ul>{trace}</ul></details>
<p class="meta">Labels are set by code: “supported” means the quote was found word for word in the cited excerpt and every number in the claim appears in it. It does not guarantee the conclusion is right.</p>
</div></body></html>
"""


def verify_export(out_dir):
    """Check exported files against the content approved at Gate 2 (T26). Returns a list of problems."""
    import json
    from pathlib import Path

    from .gates import brief_text, gate_hash

    out = Path(out_dir)
    data = json.loads((out / "brief.json").read_text(encoding="utf-8"))
    content, approved = data["gate2_content"], data["approved_sha256"]
    problems = []
    if gate_hash(2, content) != approved:
        problems.append("brief.json no longer matches the approved hash")
    md = (out / "brief.md").read_text(encoding="utf-8")
    if brief_text(content["brief"]) not in md or approved not in md:
        problems.append("brief.md differs from the approved brief")
    page = (out / "brief.html").read_text(encoding="utf-8")
    for sec in content["brief"]["sections"].values():
        for c in sec.get("claims", []):
            if _e(c["text"]) not in page:
                problems.append(f"brief.html is missing claim {c['id']}")
    if approved not in page:
        problems.append("brief.html does not carry the approved hash")
    return problems
