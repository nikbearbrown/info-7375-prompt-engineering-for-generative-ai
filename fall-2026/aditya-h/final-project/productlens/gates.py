"""Human gates bound to exactly what the operator saw (gates.md).

Each gate renders its content to text. The sha256 of that text is shown to the
operator and stored with the decision. An approval is valid only while the
current content still renders to the same hash and it is under 24 hours old.
The typed operator name is local accountability, not authentication.
"""

from datetime import timedelta

from .util import iso, now_utc, parse_iso, sha256_text

EXPIRY = timedelta(hours=24)
DECISIONS = ("approve", "refuse", "defer")


class GateError(Exception):
    pass


# ---------------------------------------------------------------- rendering

def render_gate1(c):
    lines = [
        f"GATE 1 · RESEARCH PLAN APPROVAL · run {c['run_id']}",
        f"Mode: {c['mode'].upper()}  ·  Model: {c['model']}",
        f"Scenario: {c['scenario_id']} {c['name']}",
        f"Feature: {c['feature']}",
        f"Business objective: {c['objective']}",
        "",
        "Research questions:",
        *[f"  - [{q['section']}] {q['question']}" for q in c["questions"]],
        "",
        "Sources (research may use only these):",
    ]
    for s in c["sources"]:
        lines += [
            f"  {s['id']}  {s['publisher']}: {s['title']}",
            f"        {s['url']}  (accessed {s['accessed']})  content sha256 {s['fingerprint'][:16]}…",
        ]
        if s.get("caveat"):
            lines.append(f"        caveat: {s['caveat']}")
        if s.get("license"):
            lines.append(f"        licence: {s['license']}")
        if s.get("attribution"):
            lines.append(f"        credit: {s['attribution']}")
    lim = c["budget"]
    lines += [
        "",
        "Out of scope: " + "; ".join(c["exclusions"]),
        f"Budget: {lim['max_calls']} model calls · {lim['max_active_seconds']}s active time · "
        f"${lim['max_cost_usd']} reported cost · {lim['max_revisions_per_section']} revision per section",
        "Data leaving this machine: " + c["data_leaving"],
    ]
    return "\n".join(lines)


def render_gate2(c):
    b = c["brief"]
    lines = [
        f"GATE 2 · FINAL BRIEF APPROVAL · run {c['run_id']}",
        f"Mode: {b['mode'].upper()}" + ("  ·  SEEDED RUN (contains a planted test error)" if b.get("seeded") else ""),
        "",
        brief_text(b),
        "",
        "Downgraded claims (failed a code check):",
        *([f"  - {d['claim_id']}: {', '.join(d['flags'])}" for d in c["downgrades"]] or ["  none"]),
        "Unresolved evaluator findings:",
        *([f"  - [{i['severity']}] {i['target_id']}: {i['reason']}" for i in c["open_issues"]] or ["  none"]),
        "Incomplete sections: " + (", ".join(c["incomplete"]) or "none"),
        "Budget used: {calls} calls · {active_seconds:.0f}s · ${cost_usd:.4f}".format(**c["usage"]),
        "Approving writes this brief to out/ only. It does not publish, share or act on it.",
    ]
    return "\n".join(lines)


def brief_text(b):
    """Plain-text brief, shared by Gate 2 and the Markdown export so they cannot drift."""
    lines = [f"DECISION BRIEF · {b['scenario_id']} {b['name']}", f"Feature: {b['feature']}", f"Objective: {b['objective']}"]
    if b["mode"] == "mock":
        lines.append("MOCK: not a model output. Produced by deterministic fixtures to show workflow behaviour.")
    lines += ["", "Summary:", *[f"  {s}" for s in b["summary"]]]
    for name in ("market", "customer", "risk"):
        sec = b["sections"].get(name) or {}
        lines += ["", f"{name.upper()} FINDINGS:"]
        for cl in sec.get("claims", []):
            ev = f' — {cl["source_id"]}: "{cl["quote"]}"' if cl["status"] == "supported" else ""
            lines.append(f"  [{cl['status']}] {cl['id']}: {cl['text']}{ev}")
        for u in sec.get("unknowns", []):
            lines.append(f"  [unknown] {u}")
    risk = b["sections"].get("risk") or {}
    lines += ["", "RISKS (score = likelihood × impact; judgement, not probability):"]
    for r in sorted(risk.get("risks", []), key=lambda r: (-r["likelihood"] * r["impact"], -r["impact"], r["id"])):
        lines.append(f"  {r['id']} score {r['likelihood'] * r['impact']}: {r['scenario']} | signal: {r.get('early_signal', '')} | mitigation: {r.get('mitigation', '')}")
    lines += ["", "EXPERIMENTS:"]
    for e in risk.get("experiments", []):
        lines.append(f"  {e['id']}: {e['hypothesis']} | method: {e['method']} | cohort: {e.get('cohort', '')} | metric: {e['metric']} | threshold: {e['threshold']} | decision rule: {e.get('decision_rule', '')}")
    lines += ["", "This brief supports a decision; it does not make one. The build/no-build decision stays with the PM."]
    return "\n".join(lines)


RENDER = {1: render_gate1, 2: render_gate2}


def gate_hash(gate, content):
    return sha256_text(RENDER[gate](content))


# ---------------------------------------------------------------- decisions

def blocking_issues(gate, content):
    """Gate 2 cannot be approved with an unresolved critical issue or incomplete section (T25)."""
    if gate != 2:
        return []
    out = [f"unresolved critical issue on {i['target_id']}" for i in content["open_issues"] if i["severity"] == "critical"]
    out += [f"incomplete section {s}" for s in content["incomplete"]]
    return out


def decide(gate, content, decision, operator, seen_hash, reason="", now=None):
    """Record a decision. The operator must quote the hash of what they saw (T21)."""
    if decision not in DECISIONS:
        raise GateError(f"unknown decision {decision!r}")
    if not (operator or "").strip():
        raise GateError("operator name is required")
    current = gate_hash(gate, content)
    if seen_hash != current:
        raise GateError("hash mismatch: the content changed since it was shown; review it again")
    if decision == "approve":
        blocks = blocking_issues(gate, content)
        if blocks:
            raise GateError("approval blocked: " + "; ".join(blocks))
        if gate == 2 and content["open_issues"] and not reason.strip():
            raise GateError("open non-critical issues: record your reason for accepting them")
    if decision == "refuse" and not reason.strip():
        raise GateError("record a reason for refusing")
    ts = now or now_utc()
    return {
        "gate": gate,
        "decision": decision,
        "operator": operator.strip(),
        "reason": reason.strip(),
        "ts": iso(ts),
        "expires": iso(ts + EXPIRY),
        "run_id": content["run_id"],
        "seen_hash": seen_hash,
    }


def approval_problem(record, gate, content, now=None):
    """None if the approval still authorises work; otherwise why not (T21-T24)."""
    if not record or record.get("decision") != "approve":
        return "no approval recorded"
    if record.get("gate") != gate or record.get("run_id") != content["run_id"]:
        return "approval is for a different gate or run"
    if record["seen_hash"] != gate_hash(gate, content):
        return "approved content, sources, configuration or budget changed since approval"
    if (now or now_utc()) > parse_iso(record["expires"]):
        return "approval expired (older than 24 hours)"
    return None


def prompt_gate(gate, content, ask=input, say=print):
    """Show the gate in the terminal and collect a decision. `ask`/`say` are injectable for tests."""
    text = RENDER[gate](content)
    h = sha256_text(text)
    blocks = blocking_issues(gate, content)
    say("─" * 78)
    say(text)
    say("─" * 78)
    say(f"sha256 of what you just saw: {h}")
    if blocks:
        say("Approval is not available: " + "; ".join(blocks))
    options = "[r]efuse  [d]efer" if blocks else "[a]pprove  [r]efuse  [d]efer"
    while True:
        choice = ask(f"{options} > ").strip().lower()[:1]
        decision = {"a": "approve", "r": "refuse", "d": "defer"}.get(choice)
        if decision and not (decision == "approve" and blocks):
            break
        say("Please choose one of: " + options)
    operator = ""
    while not operator.strip():
        operator = ask("Your name (recorded with this decision) > ")
    reason = ""
    needs_reason = decision == "refuse" or (decision == "approve" and gate == 2 and content["open_issues"])
    if needs_reason:
        while not reason.strip():
            reason = ask("Reason (required) > ")
    else:
        reason = ask("Reason (optional) > ")
    return decide(gate, content, decision, operator, h, reason)
