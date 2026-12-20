"""Wires check_sponsor into the JS5 loop: build -> attach_sponsor -> make_proposal -> (Arundhati decides) ->
authorize (G8 sponsor recheck, then JS5 G1-G7). Built 2026-12-19 to packet/plan.md and packet/gates.md (3f3b68b5)."""
from jsagent5 import gate

from . import approvals

from .sponsor_tool import NOT_CHECKED

# Posting ids are "<board>:<n>"; the posting data has no company field, so the employer is the board's company.
BOARD_EMPLOYER = {"stripe": "Stripe", "figma": "Figma", "notion": "Notion"}


def employer_for(posting_id):
    return BOARD_EMPLOYER.get(posting_id.split(":", 1)[0], "")


def _short(r):
    return {k: r.get(k) for k in ("employer", "result", "legal_entity", "csv_line", "dataset", "safeguard_off")} | \
        {"candidates": [c["company_name"] + f" (line {c['csv_line']})" for c in r.get("candidates", [])]}


def attach_sponsor(build, tool, employer_of=None):
    """Plan points 1, 5, 6. Each posting gets a `sponsor` dict. 'needs a person' -> held (not approvable, the run
    continues). No employer -> skipped 'no employer'. Budget-exceeded -> kept, marked 'not checked (budget)'."""
    employer_of = employer_of if employer_of is not None else {i["id"]: employer_for(i["id"]) for i in build["items"]}
    names = [employer_of.get(i["id"], "") for i in build["items"]]
    results = tool.check_all(names)
    by_key = {" ".join(k.split()).lower(): v for k, v in results.items()}
    items, held, skipped = [], [], list(build.get("skipped", []))
    for it in build["items"]:
        name = (employer_of.get(it["id"]) or "").strip()
        if not name:
            skipped.append(dict(it, reason="no employer"))
            continue
        r = by_key[" ".join(name.split()).lower()]
        it = dict(it, sponsor=_short(r))
        (held if r["result"] == "needs a person" else items).append(it)
    out = dict(build, items=items, held_needs_person=held, skipped=skipped)
    out["sponsor_summary"] = {"lookups": tool.lookups, "budget": tool.budget,
                              "by_result": {w: sum(1 for r in results.values() if r["result"] == w)
                                            for w in ("record found", "unknown", "needs a person", NOT_CHECKED)}}
    return out


def make_proposal(build, texts, now, held=(), sponsor_summary=None, **kw):
    """gate.make_proposal plus the held postings and the sponsor summary, fingerprinted again so the sponsor result
    of every item (inside items) and the held list are covered (gates Q2)."""
    p = gate.make_proposal(build, texts, now, **kw)
    del p["fingerprint"]
    p["kind"] = "final-proposal"
    p["held_needs_person"] = list(held)
    p["sponsor_summary"] = sponsor_summary or {}
    p["fingerprint"] = gate.fingerprint(p)
    return p


KEYS = ("result", "legal_entity", "csv_line")


def authorize(proposal, log_path, now, live, recheck, key_path=approvals.KEY_PATH):
    """G9 (signed approval, 2026-12-19, reviewer finding #1) first, then G8 (gates Q3): re-run check_sponsor for each
    approved item's employer and compare result, legal entity and CSV line with what was approved. Any failure blocks
    BEFORE G1-G7, so no live call is made."""
    g9 = approvals.verify(proposal, log_path, now, key_path)
    if g9:
        return {"status": "blocked", "fingerprint": proposal.get("fingerprint"), "at": now.isoformat(),
                "reasons": g9, "sponsor_rechecks": [], "live_checks": [], "open": []}
    reasons, rechecks = [], []
    for it in proposal["items"]:
        s = it.get("sponsor")
        if not s:
            reasons.append(f"G8 {it['id']}: no sponsor result was approved")
            continue
        if s["result"] == NOT_CHECKED:
            rechecks.append({"id": it["id"], "skipped": NOT_CHECKED})
            continue
        now_r = recheck(s["employer"])
        rechecks.append({"id": it["id"], "approved": {k: s.get(k) for k in KEYS}, "now": {k: now_r.get(k) for k in KEYS}})
        if any(now_r.get(k) != s.get(k) for k in KEYS):
            reasons.append(f"G8 {it['id']}: sponsor result changed since approval "
                           f"({s['result']}, {s.get('legal_entity')}, line {s.get('csv_line')}) -> "
                           f"({now_r.get('result')}, {now_r.get('legal_entity')}, line {now_r.get('csv_line')}); "
                           "needs a fresh proposal and yes")
    if reasons:
        return {"status": "blocked", "fingerprint": proposal.get("fingerprint"), "at": now.isoformat(),
                "reasons": reasons, "sponsor_rechecks": rechecks, "live_checks": [], "open": []}
    r = gate.authorize(proposal, log_path, now, live)
    r["sponsor_rechecks"] = rechecks
    return r
