"""A proposal: the exact thing a yes covers (APPROVAL.md section 2). Claude Code's design.

item_from_job   one posting as an item, from the posting's own JSON
assemble        the six fields, the scope, the items and the time window, as one object
rebuild         the same proposal rebuilt from each posting's own page asked again (the effect boundary)
build_from_run  the proposal for a JS4 run: filter v1.1, the JS4 claims, fresh own-page lookups, the
                stage checks S1-S5, the attention budget; everything not offered goes to a queue

A proposal holds no time other than built_at and expires_at, so rebuilding it from unchanged pages
gives the same bytes and the same fingerprint."""
import copy
import datetime as dt
import json
import pathlib
import re

from js4 import checks as js4checks, lookup as js4lookup, sourcetext
from js5 import canon

VERSION = "js5-proposal/1"
TRACKER = "tracker/alex-morgan.jsonl"
PERSONA = "persona/alex_morgan.json"
FIELDS = ("version", "action", "target", "reason", "effects", "evidence", "rollback", "scope", "items",
          "built_at", "expires_at")
ITEM_FIELDS = ("key", "ats", "board", "id", "title", "url", "public_url", "location", "pay", "posted", "claims",
               "own_page_status", "posting_sha256", "checks")
REASON = ("Each posting passed filter v1.1 and the JS5 stage checks S1-S5, and each of its five JS4 claims "
          "(still listed, new, location, sponsorship, pay) was verified by JS4's independent checks.")
EFFECTS = ("One line per posting is appended to Alex's local tracker (tracker/alex-morgan.jsonl) with the status "
           "'to apply'. Nothing is sent to anyone. Applying is a separate step a person takes by hand, outside "
           "the agent.")
ROLLBACK = ("Incomplete. The tracker lines can be deleted by hand; each one names its decision_id. An application "
            "a person has already sent cannot be recalled.")
MONEY_TAIL_RE = re.compile(r"^(.*\$\s*[0-9][0-9,]*(?:\.[0-9]+)?\s*[kK]?(?:\s*(?:USD|per year|/year|annually|a year))?)")


def pay_short(sentence):
    """The pay sentence cut after its last dollar amount, for a person to read; None when there is none."""
    if not sentence:
        return None
    m = MONEY_TAIL_RE.match(sentence)
    return m.group(1).strip() if m else sentence[:160]


def posted_date(ats, job):
    d = sourcetext.fields(ats, job)["dates"]
    return d.get("first_published") or d.get("createdAt") or d.get("publishedAt")


def item_from_job(ats, token, job, claims, own_page_status):
    ident = canon.identity(ats, job)
    pid = str(job.get("id"))
    places = [ident["location"]] + [x for x in ident["other_locations"] if x != ident["location"]]
    return {
        "key": f"{ats}:{token}:{pid}",
        "ats": ats,
        "board": token,
        "id": pid,
        "title": ident["title"],
        "url": js4lookup.url_for(ats, token, pid),
        "public_url": job.get("absolute_url") or job.get("hostedUrl") or job.get("jobUrl"),
        "location": "; ".join(x for x in places if x),
        "pay": pay_short(ident["pay"]),
        "posted": posted_date(ats, job),
        "claims": dict(claims),
        "own_page_status": own_page_status,
        "posting_sha256": canon.fingerprint(ident),
    }


def assemble(items, scope, built_at, register, persona_sha256, evidence):
    t = canon.require_aware(built_at)
    return {
        "version": VERSION,
        "action": register["allowed_action"],
        "target": {"tracker": TRACKER, "persona": PERSONA, "persona_sha256": persona_sha256},
        "reason": REASON,
        "effects": EFFECTS,
        "evidence": dict(evidence, register_sha256=canon.fingerprint(register)),
        "rollback": ROLLBACK,
        "scope": copy.deepcopy(scope),
        "items": [copy.deepcopy(it) for it in items],
        "built_at": canon.iso(t),
        "expires_at": canon.iso(t + dt.timedelta(hours=register["proposal_window_hours"])),
    }


def job_from_answer(ats, body):
    """The posting JSON from its own page's answer (Greenhouse and Lever return the posting itself)."""
    job = json.loads(body)
    if not isinstance(job, dict) or "id" not in job:
        raise ValueError("the answer is not a posting")
    return job


def rebuild(prop, lookup, now, log=None):
    """The proposal again, with every item rebuilt from its own page asked now. The claims and the stage
    results are carried over; the posting's content, location, pay and status are read again, so any
    change Shreyash could read changes the fingerprint (APPROVAL.md section 3)."""
    canon.require_aware(now)
    out = copy.deepcopy(prop)
    items = []
    for it in prop.get("items") or []:
        status, body = lookup.get(it["url"], timeout=10)
        if log is not None:
            log.append({"key": it.get("key"), "url": it["url"], "status": status, "asked_at": canon.iso(now)})
        new = None
        if status == 200:
            try:
                job = job_from_answer(it["ats"], body)
                new = item_from_job(it["ats"], it["board"], job, it.get("claims") or {}, status)
                if "checks" in it:
                    new["checks"] = copy.deepcopy(it["checks"])
            except ValueError:
                new = None
        if new is None:
            new = dict(copy.deepcopy(it), own_page_status=status if status != 200 else "unreadable",
                       posting_sha256=None)
        items.append(new)
    out["items"] = items
    return out


# ---------------------------------------------------------------------------------------------------
# Building the proposal for a JS4 run (python3 -m js5 propose). Lives here, not in the gate: the gate
# only judges a proposal; it never builds the thing it judges.

def build_from_run(root, run_id, built_at, lookup, register, scope_boards, filter_cfg_path, persona_path):
    """Returns (proposal, queue). The queue lists every posting the run kept that is not offered, with
    its reason: skipped, held, escalated, or pending over the attention budget."""
    from js3 import filtering
    from js5 import stage

    root = pathlib.Path(root)
    run = root / "runs" / run_id
    report = json.loads((run / "report.json").read_text())
    persona = json.loads((root / persona_path).read_text())
    cfg = filtering.load_config(root / filter_cfg_path)
    raws = _raw_files(run)

    offered, queue, evaluated = [], [], []
    for k in report.get("kept") or []:
        key = k["posting"]
        ats, token, pid = key.split(":", 2)
        job = _job_from_raws(raws, ats, token, pid)
        claims = {c["type"]: c["result"] for c in k.get("claims") or []}
        v11 = filtering.evaluate(filtering.from_raw(ats, token, job), persona, cfg) if job else None
        url = js4lookup.url_for(ats, token, pid)
        status, fresh = None, None
        if url:
            try:
                status, body = lookup.get(url, timeout=10)
                if status == 200:
                    fresh = job_from_answer(ats, body)
            except (TimeoutError, ConnectionError, ValueError) as e:
                status = f"error: {e}"
        source = fresh or job
        result = stage.check_posting(ats, token, source, persona, status if isinstance(status, int) else None) \
            if source else None
        entry = {"key": key, "title": k.get("title"), "claims": claims, "own_page_status": status,
                 "v11": v11["verdict"] if v11 else "posting not in the run's saved bytes",
                 "stage": result["checks"] if result else None}
        evaluated.append(entry)
        bad_claims = sorted(t for t, r in claims.items() if r != "verified")
        if v11 is None or v11["verdict"] != "Relevant":
            queue.append(dict(entry, outcome="skip", reason=f"filter v1.1: {entry['v11']}"))
        elif result["outcome"] == "skip":
            queue.append(dict(entry, outcome="skip", reason=result["reason"]))
        elif result["outcome"] == "escalate":
            queue.append(dict(entry, outcome="escalate", reason=result["reason"]))
        elif result["outcome"] == "hold" or bad_claims or fresh is None:
            why = result["reason"] if result["outcome"] == "hold" else (
                f"claims not verified: {', '.join(f'{t} {claims[t]}' for t in bad_claims)}" if bad_claims
                else "its own page could not be read again")
            queue.append(dict(entry, outcome="hold", reason=why))
        else:
            it = item_from_job(ats, token, fresh, claims, status)
            it["checks"] = {n: c["outcome"] for n, c in result["checks"].items()}
            offered.append(it)

    offered.sort(key=lambda it: (it.get("posted") or "9999", it["key"]))
    budget = register["attention_budget"]
    for it in offered[budget:]:
        queue.append({"key": it["key"], "title": it["title"], "outcome": "pending-over-budget",
                      "reason": f"more than {budget} postings passed; this one waits for a later proposal (A6)"})
    items = offered[:budget]
    persona_sha = canon.sha256_hex((root / persona_path).read_bytes())
    evidence = {
        "report": f"runs/{run_id}/report.json",
        "report_sha256": canon.sha256_hex((run / "report.json").read_bytes()),
        "check_report": f"runs/{run_id}/check-report.json",
        "check_report_sha256": canon.sha256_hex((run / "check-report.json").read_bytes())
        if (run / "check-report.json").exists() else None,
        "stage_checks": "js5/stage.py S1-S5, results in each item's checks and in the queue file",
        "filter": filter_cfg_path,
        "filter_sha256": canon.sha256_hex((root / filter_cfg_path).read_bytes()),
    }
    scope = {"run_id": run_id, "run_date": run_id[:4] + "-" + run_id[4:6] + "-" + run_id[6:8],
             "boards": scope_boards,
             "boards_sha256": canon.sha256_hex((root / "boards.json").read_bytes()),
             "filter": "v1.1 + js5 stage checks S1-S5"}
    prop = assemble(items, scope=scope, built_at=built_at, register=register, persona_sha256=persona_sha,
                    evidence=evidence)
    v11_lines = [json.loads(x) for f in sorted(run.glob("*/filter.jsonl")) for x in f.read_text().splitlines() if x.strip()]
    v11_count = {v: sum(1 for l in v11_lines if l.get("verdict") == v) for v in ("Relevant", "Not Relevant", "I cannot tell")}
    counts = {"v11_evaluated": len(v11_lines), "v11_skipped": v11_count["Not Relevant"],
              "v11_unsure": v11_count["I cannot tell"], "v11_kept": v11_count["Relevant"],
              "evaluated": len(evaluated), "offered": len(items),
              "skipped": sum(1 for q in queue if q["outcome"] == "skip"),
              "held": sum(1 for q in queue if q["outcome"] == "hold"),
              "escalated": sum(1 for q in queue if q["outcome"] == "escalate"),
              "pending_over_budget": sum(1 for q in queue if q["outcome"] == "pending-over-budget")}
    return prop, {"run_id": run_id, "built_at": prop["built_at"], "counts": counts, "queue": queue,
                  "evaluated": evaluated}


def _raw_files(run):
    out = {}
    for f in sorted(run.glob("*/collect/*/raw/*-attempt*.json")):
        m = re.match(r"^(greenhouse|lever|ashby)-(.+)-attempt(\d+)\.json$", f.name)
        if m:
            out.setdefault((m.group(1), m.group(2)), f)
    return out


def _job_from_raws(raws, ats, token, pid):
    f = raws.get((ats, token))
    return sourcetext.find(ats, f.read_bytes(), pid) if f else None


def render_markdown(prop, queue, fp):
    """The proposal as Shreyash reads it before deciding."""
    L = [f"# Proposal for run {prop['scope']['run_id']}", "",
         f"- **Fingerprint:** `{fp}` (type the first 12 characters, `{fp[:12]}`, to decide)",
         f"- **Action:** `{prop['action']}`, and nothing else",
         f"- **Built:** {prop['built_at']}; **expires:** {prop['expires_at']} (no decision after that)",
         f"- **Boards:** {', '.join(prop['scope']['boards'])}",
         f"- **Effects:** {prop['effects']}",
         f"- **Rollback:** {prop['rollback']}", "",
         f"## Offered: {len(prop['items'])} posting(s)", ""]
    for i, it in enumerate(prop["items"]):
        L += [f"### {i + 1}. {it['title']}", "",
              f"- Board: {it['ats']} `{it['board']}`, posting `{it['id']}`, posted {it.get('posted')}",
              f"- Location: {it['location']}",
              f"- Pay: {it['pay']}",
              f"- Claims: " + ", ".join(f"{k} {v}" for k, v in sorted(it["claims"].items())),
              f"- Stage checks: " + ", ".join(f"{k} {v}" for k, v in sorted((it.get("checks") or {}).items())),
              f"- Read it: {it.get('public_url')}",
              f"- Own page (asked {it['own_page_status']}): {it['url']}",
              f"- posting_sha256: `{it['posting_sha256']}`", ""]
    c = queue["counts"]
    L += ["## Not offered", ""]
    if "v11_evaluated" in c:
        skipped_all = c["v11_skipped"] + c["skipped"]
        L += [f"Filter v1.1 evaluated {c['v11_evaluated']} postings in this run: it skipped {c['v11_skipped']}, was "
              f"unsure of {c['v11_unsure']} and kept {c['v11_kept']}. Of the {c['evaluated']} kept, the stage checks and "
              f"the claims offered {c['offered']}, skipped {c['skipped']}, held {c['held']}, escalated {c['escalated']}; "
              f"{c['pending_over_budget']} wait over budget. Skip rate: {skipped_all} of {c['v11_evaluated']} "
              f"({100 * skipped_all / max(1, c['v11_evaluated']):.1f}%).", ""]
    else:
        L += [f"Offered {c['offered']}.", ""]
    for q in queue["queue"]:
        L.append(f"- **{q['outcome']}** {q['title']} (`{q['key']}`): {q['reason']}")
    return "\n".join(L) + "\n"
