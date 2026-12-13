"""Build the reviewable proposal (APPROVAL.md sections 2-4, 11) and render its view.

The view (PROPOSAL.md) is rendered only from the proposal object. It ends with the exact fingerprinted
JSON, so every fingerprinted value is visible (test_proposal.test_view_embeds_exact_object).
"""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .canon import fingerprint, normalize

PERMITS = ["create one local file out/approved/<fingerprint>.json holding this proposal and the decision (create-only)",
           "show that file to Aditya as the reading list he approved for Priya"]
DOES_NOT_PERMIT = ["applying to any job", "emailing, messaging or calling anyone", "logging in to any site",
                   "fetching anything (JS5 makes no network requests)", "approving any other or changed proposal",
                   "treating needs-a-person, overflow or skipped items as approved", "sending or publishing anything"]
PRIYA = "Priya Nair (the candidate). She is fictional, so in this project the question goes to Aditya as her operator and stays open."


def _utc(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _fmt(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def expiry(boards, hours):
    first = min(_utc(b["observed_utc"]) for b in boards)
    exp = first + timedelta(hours=hours)
    local = exp.astimezone(ZoneInfo("America/New_York"))
    return _fmt(exp), local.strftime("%A %Y-%m-%d %H:%M:%S %Z (America/New_York)")


def _rank_key(r):
    return (-(r["filter"]["score"] or 0), r["key"])


def _questions(r):
    qs = []
    if "LOCATION_CONFLICT" in r["reasons"]:
        qs.append({"to": PRIYA, "reason": "LOCATION_CONFLICT",
                   "question": f"The workplace signals conflict (see the workplace evidence). Would you take this role if it is hybrid or "
                               f"on-site in {r['location']}? Only the employer can say what its policy is; the agent will not contact them.",
                   "evidence_needed": "the workplace evidence below, the observation time, and the source pointer"})
    if "GRAD_WINDOW_CONFLICT" in r["reasons"]:
        qs.append({"to": PRIYA, "reason": "GRAD_WINDOW_CONFLICT",
                   "question": "The posting states two graduation conditions (quoted under level). You graduated in 2025-12. "
                               "Which one applies to you, and do you want to ask the employer?",
                   "evidence_needed": "the two quoted sentences, the observation time, and the source pointer"})
    if "LOCATION_UNCLEAR" in r["reasons"] or "FILTER_CANNOT_TELL" in r["reasons"]:
        qs.append({"to": "Aditya Raj (reviewer)", "reason": ",".join(x for x in r["reasons"] if x in ("LOCATION_UNCLEAR", "FILTER_CANNOT_TELL")),
                   "question": "The screen could not read this posting well enough. Read it and decide whether to keep it.",
                   "evidence_needed": "the source record at the pointer below"})
    return qs


def _item(r, prior, rank=None):
    it = {"key": r["key"], "title": r["title"], "board": r["board"], "location": r["location"],
          "url_text_only_never_fetched": r["url"], "source": r["source"],
          "filter_score": r["filter"]["arithmetic"], "claims": r["claims"], "flags": r["flags"],
          "reasons": r["reasons"],
          "prior_human_label": prior.get(r["key"], "none on record")}
    if rank is not None:
        it["rank"] = rank
    return it


def _skip_line(r):
    ev = []
    for reason in r["reasons"]:
        field = {"LOCATION": "workplace", "AUTH_EXPLICIT": "authorization", "LEVEL_EXCLUDED": "level", "GRAD_WINDOW": "level",
                 "DEAD": "observation", "NOT_OBSERVED": "observation", "LOCATION_CONFLICT": "workplace",
                 "GRAD_WINDOW_CONFLICT": "level"}.get(reason)
        c = next((c for c in r["claims"] if c["field"] == field), None) if field else None
        q = next((e for e in (c or {}).get("evidence", []) if e.get("kind") in ("quote", "field")), None)
        text = (q.get("text") if q and q["kind"] == "quote" else f"{q['field']} = {q['value']}" if q else (c or {}).get("value"))
        ev.append({"reason": reason, "evidence": text if text is not None else r["filter"]["arithmetic"]})
    return {"key": r["key"], "title": r["title"], "location": r["location"], "reasons": r["reasons"], "evidence": ev,
            "source": r["source"]}


def build(data, results, prior_labels, batch=1, plant=None):
    scope, boards = data["scope"], data["boards"]
    budget = scope["attention_budget"]
    prior = {k: f"{v['label']}: {v['reason']} ({v['sheet_id']}, Aditya, JS3; {v['source']})" for k, v in prior_labels.items()}
    inc = sorted((r for r in results if r["disposition"] == "INCLUDE"), key=_rank_key)
    lo, hi = budget * (batch - 1), budget * batch
    covered = [_item(r, prior, rank=i + 1) for i, r in enumerate(inc) if lo <= i < hi]
    overflow = [{"rank": i + 1, "key": r["key"], "title": r["title"], "filter_score": r["filter"]["arithmetic"]}
                for i, r in enumerate(inc) if i >= hi]
    earlier = [r["key"] for i, r in enumerate(inc) if i < lo]
    needs = []
    for r in sorted((r for r in results if r["disposition"] == "DEFER"), key=lambda r: r["key"]):
        it = _item(r, prior)
        it["questions"] = _questions(r)
        needs.append(it)
    rejected = sorted(r["key"] for r in results if "FILTER_REJECT" in r["reasons"])
    skipped = [_skip_line(r) for r in sorted(results, key=lambda r: r["key"])
               if r["disposition"] == "SKIP" and "FILTER_REJECT" not in r["reasons"]]
    keys_blob = ("\n".join(rejected) + "\n").encode()
    exp_utc, exp_local = expiry([b for b in boards if b["provider"] != "planted"] or boards, scope["expiry_hours"])
    n = {"postings_in_scoped_captures": sum(b["jobs"] for b in boards),
         "carried_forward_from_js3_not_in_scope": sum(1 for r in results if r["source"] is None),
         "frozen_filter_keep": sum(1 for r in results if r["filter"]["verdict"] == "keep"),
         "frozen_filter_cannot_tell": sum(1 for r in results if r["filter"]["verdict"] == "cannot_tell"),
         "frozen_filter_reject": len(rejected),
         "include": len(inc), "defer": len(needs),
         "skip_after_filter": len(skipped), "covered": len(covered), "overflow": len(overflow),
         "earlier_batches": len(earlier)}
    n["screen_population"] = n["frozen_filter_keep"] + n["frozen_filter_cannot_tell"] + n["carried_forward_from_js3_not_in_scope"]
    p = {
        "schema": "js5-proposal/1",
        "label": ("DELIBERATELY PLANTED RUN (controlled failure, plant: " + plant + "). Not for approval.") if plant else
                 ("Corrected proposal (rules S1.1: every quote reproduces the source text; review X1)"
                  if scope["rules_version"] == "S1.1" else "Proposal for Aditya's review"),
        "persona": "Priya Nair (fictional persona, JS1)",
        "purpose": "A reading list for Priya: postings worth her reading time, as observed on the dates below. "
                   "It does not say that any job is open today, that she is eligible, or that applying is wise.",
        "permits": PERMITS, "does_not_permit": DOES_NOT_PERMIT,
        "scope": {"boards": boards, "per_job": [{"key": k, **v} for k, v in sorted(data["per_job"].items())],
                  "carried_forward": scope["carried_forward"], "inputs": data["inputs"], "rules_version": scope["rules_version"],
                  "batch": batch, "earlier_batches": earlier, "plant": plant,
                  "observation_note": "Every claim is 'observed in this capture at this time'. A 2026-12-06 capture cannot establish that a job is live today."},
        "expires_utc": exp_utc, "expires_local": exp_local, "attention_budget": budget,
        "decision_covers": [it["key"] for it in covered], "covered": covered, "needs_a_person": needs,
        "overflow": overflow, "skipped_after_filter": skipped,
        "filter_rejected": {"count": len(rejected), "keys_file": "filter_rejected_keys.txt",
                            "keys_sha256": hashlib.sha256(keys_blob).hexdigest()},
        "counts": n,
    }
    return normalize(p), keys_blob


# ------------------------------------------------------------------ the view

def _ev(e):
    if e["kind"] == "quote":
        return "“" + e["text"].replace("|", "\\|") + "”"
    if e["kind"] == "field":
        return f"`{e['field']}` = `{json.dumps(e['value'], ensure_ascii=False)}`"
    if e["kind"] == "pointer":
        return f"`{e['pointer']}`"
    return "; ".join(f"{k}: {v}" for k, v in e.items() if k != "kind")


def _claims_table(it):
    rows = ["| claim | value | evidence |", "|---|---|---|"]
    for c in it["claims"]:
        ev = "<br>".join(_ev(e) for e in c["evidence"]) or "—"
        rows.append(f"| {c['field']} | {str(c['value']).replace('|', '/')} | {ev} |")
    return "\n".join(rows)


def render(p, fp):
    L = [f"# {p['label']}", "",
         f"- **Fingerprint:** `{fp}` (sha256 of the canonical JSON at the end of this page; recompute with `python3 -m js5 show proposal.json`)",
         f"- **Expires:** {p['expires_utc']} = {p['expires_local']}",
         f"- **Observation:** {p['scope']['observation_note']}",
         f"- **Persona:** {p['persona']}. **Purpose:** {p['purpose']}",
         f"- **An approval permits only:** " + "; ".join(p["permits"]) + ".",
         f"- **It never permits:** " + "; ".join(p["does_not_permit"]) + ".",
         f"- **Attention budget:** {p['attention_budget']} covered items per decision; batch {p['scope']['batch']}.", ""]
    L += [f"## THIS DECISION COVERS EXACTLY ({len(p['decision_covers'])} items)", ""]
    L += [f"{i + 1}. `{k}`" for i, k in enumerate(p["decision_covers"])] or ["(nothing: there is nothing to approve)"]
    L += ["", "A decision must list exactly these keys in `covers` (APPROVAL.md §8, G8).", ""]
    for it in p["covered"]:
        L += [f"### {it['rank']}. {it['title']} (`{it['key']}`)", "",
              f"- board `{it['board']}` · source `{it['source']['file']}` `{it['source']['pointer']}` (body sha256 `{it['source']['body_sha256'][:16]}…`)",
              f"- frozen filter: {it['filter_score']} · flags: {', '.join(it['flags']) or 'none'}",
              f"- Aditya's prior label: {it['prior_human_label']}",
              f"- posting URL (text only; never fetched): {it['url_text_only_never_fetched']}", "", _claims_table(it), ""]
    L += [f"## NOT COVERED BY THIS DECISION: needs a person ({len(p['needs_a_person'])})", ""]
    for it in p["needs_a_person"]:
        L += [f"### {it['title']} (`{it['key']}`): {', '.join(it['reasons'])}", ""]
        for q in it["questions"]:
            L += [f"- **Question for {q['to']}**", f"  - {q['question']}", f"  - Evidence they need: {q['evidence_needed']}"]
        L += ["", f"- source `{it['source']['file']}` `{it['source']['pointer']}` · frozen filter: {it['filter_score']} · prior label: {it['prior_human_label']}", "",
              _claims_table(it), ""]
    L += [f"## NOT COVERED BY THIS DECISION: overflow ({len(p['overflow'])})", ""]
    L += [f"- rank {o['rank']}: `{o['key']}` {o['title']} ({o['filter_score']})" for o in p["overflow"]] or ["(none)"]
    L += ["", f"## NOT COVERED BY THIS DECISION: skipped after the frozen filter ({len(p['skipped_after_filter'])})", "",
          "| key | title | location | reasons | evidence |", "|---|---|---|---|---|"]
    for s in p["skipped_after_filter"]:
        ev = "<br>".join(f"{e['reason']}: {str(e['evidence']).replace('|', '/')}" for e in s["evidence"])
        L.append(f"| `{s['key']}` | {s['title'] or '—'} | {s['location'] or '—'} | {', '.join(s['reasons'])} | {ev} |")
    fr = p["filter_rejected"]
    L += ["", f"## NOT COVERED BY THIS DECISION: rejected by the frozen JS3 filter v1.1 ({fr['count']})", "",
          f"The sorted keys are in `{fr['keys_file']}` (sha256 `{fr['keys_sha256']}`).", "",
          "## Counts", ""] + [f"- {k}: {v}" for k, v in sorted(p["counts"].items())]
    L += ["", "## How to decide", "",
          "Run `python3 -m js5 decision-template <this proposal.json>`, fill in `outcome`, `decided_utc` and `reason` yourself, save it in "
          "`decisions/`, then run `python3 -m js5 gate <proposal.json> <decision.json>`. The template alone is not a decision.", "",
          "## The exact fingerprinted object", "", "```json", json.dumps(p, sort_keys=True, indent=1, ensure_ascii=False), "```", ""]
    return "\n".join(L)
