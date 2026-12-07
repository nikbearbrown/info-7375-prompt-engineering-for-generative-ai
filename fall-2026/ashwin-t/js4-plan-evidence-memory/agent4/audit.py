"""S6: audit the RENDERED report, after rendering, against the raw evidence (PLAN.md R1 counterexample).

The audit reads the candidate report's text, not the renderer's inputs. For each line it extracts what is
displayed (numbers, quoted literals, qualifiers) and compares that with values recomputed from the saved raw
bytes (rawread), the baseline snapshot, the historical memory file and trace.jsonl. checks.json is consulted
only to confirm that each displayed qualifier "(check: X)" is the result S4 actually recorded.

Rules:
- the header line must equal the manifest's run id, mode and baseline revision exactly;
- every other line containing a digit must carry a known claim tag or be a validated shortlist heading;
- every claim in claims.json must be displayed exactly once;
- displayed numbers must match the recomputed numbers (counts exactly, pay amounts within the source's
  compensation amounts, HTTP statuses from the trace);
- the proposed memory must agree with the displayed counts.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import rawread

TAG = re.compile(r"^- \[([A-Za-z0-9_.-]+)\] (.*)$")
HEAD = re.compile(r"^### (\".*\") \((greenhouse/[a-z0-9-]+/[0-9]+)\)$")
QUAL = re.compile(r"\(check: ([a-z-]+)(?:;[^)]*)?\)$")
NUM = re.compile(r"\d[\d,]*")
LIT = re.compile(r"\"(?:[^\"\\]|\\.)*\"")


def nums(s: str) -> list:
    return [int(x.replace(",", "")) for x in NUM.findall(s) if x.replace(",", "")]


def _trace_status(trace: list, url: str, category: str):
    att = [e for e in trace if e.get("event") == "attempt" and e.get("url") == url and e.get("category") == category]
    return att[-1].get("status") if att else None


def run_audit(run_dir: Path, report_text: str, proposal: dict, historical_doc=None) -> dict:
    run_dir = Path(run_dir)
    manifest = json.loads((run_dir / "manifest.json").read_text())
    claims = {c["claim_id"]: c for c in json.loads((run_dir / "claims.json").read_text())}
    checks_doc = json.loads((run_dir / "checks.json").read_text())
    checks = checks_doc["claims"]
    baseline = json.loads((run_dir / "baseline-memory.json").read_text())
    notes_snap = json.loads((run_dir / "notes-snapshot.json").read_text())
    trace = [json.loads(l) for l in (run_dir / "trace.jsonl").read_text().splitlines() if l.strip()]
    failures, seen = [], []
    raw_cache = {}

    def jobs_for(claim):
        rel = claim["source"]["raw"]
        if rel not in raw_cache:
            raw_cache[rel] = rawread.jobs_by_id(rawread.raw_bytes(run_dir, rel))
        return raw_cache[rel]

    lines = report_text.split("\n")
    expected_header = (f"Run: {manifest['run_id']} · mode: {manifest['mode']} · "
                       f"memory baseline revision {manifest['baseline']['revision']}")
    if len(lines) < 2 or lines[1] != expected_header:
        failures.append({"line": 2, "why": "header does not match the manifest", "shown": lines[1] if len(lines) > 1 else None})
    for i, line in enumerate(lines, 1):
        if i == 2 or not re.search(r"\d", line):
            continue
        m_h = HEAD.match(line)
        if m_h:
            key = m_h.group(2)
            title = json.loads(m_h.group(1))
            any_claim = next((c for c in claims.values() if c["posting_key"] == key), None)
            if not any_claim:
                failures.append({"line": i, "why": f"heading names {key}, which has no claims"})
            elif jobs_for(any_claim).get(key.rsplit("/", 1)[1], {}).get("title") != title:
                failures.append({"line": i, "why": "displayed title differs from the raw title", "shown": title})
            continue
        m = TAG.match(line)
        if not m:
            failures.append({"line": i, "why": "number outside a tagged claim line", "shown": line[:200]})
            continue
        tag, body = m.group(1), m.group(2)
        q = QUAL.search(body)
        shown_q = q.group(1) if q else None
        body_nq = body[:q.start()] if q else body
        if tag.startswith("seen-"):
            board = tag[len("seen-"):]
            bk = f"greenhouse/{board}"
            if f"count-{board}" in claims:   # usable this run: the time the watcher recorded in the notes
                when = (notes_snap["boards"].get(bk) or {}).get("observed_utc") or ""
            else:                            # not usable: memory's own last complete observation
                when = ((baseline["boards"].get(bk) or {}).get("last_complete") or {}).get("observed_utc") or ""
            if nums(body) != nums(when):
                failures.append({"line": i, "why": "displayed observation time differs from notes/memory",
                                 "shown": nums(body), "expected": nums(when)})
            continue
        if tag.startswith("absent-") or tag == "hist-summary":
            failures += _audit_absence(i, tag, body_nq, shown_q, run_dir, trace, baseline, historical_doc, checks_doc)
            continue
        claim = claims.get(tag)
        if claim is None:
            failures.append({"line": i, "why": f"tag [{tag}] is not a claim of this run"})
            continue
        seen.append(tag)
        if shown_q != checks[tag]["result"]:
            failures.append({"line": i, "why": f"qualifier {shown_q!r} but S4 recorded {checks[tag]['result']!r}"})
        failures += _audit_claim(i, claim, body_nq, run_dir, jobs_for, baseline, trace, manifest)
    for cid, c in claims.items():
        n = seen.count(cid)
        if n != 1:
            failures.append({"line": None, "why": f"claim {cid} displayed {n} times"})
    failures += _audit_proposal(claims, proposal, manifest, baseline)
    return {"passed": not failures, "failures": failures, "claims_displayed": len(set(seen)),
            "claims_total": len(claims)}


def _audit_claim(i, claim, body, run_dir, jobs_for, baseline, trace, manifest) -> list:
    k = claim["kind"]
    shown = nums(body.replace(claim["claim_id"], ""))
    if k == "count":
        board = claim["claim_id"][len("count-"):]
        ids = {f"greenhouse/{board}/{x}" for x in jobs_for(claim)}
        rem = {key for key, p in baseline["postings"].items() if p["board"] == board}
        gone = {key for key in rem - ids if baseline["postings"][key]["status"] != "verified-not-listed"}
        truth = [len(ids), len(ids - rem), len(ids & rem), len(gone)]
        return [] if shown == truth else [{"line": i, "why": "displayed counts differ from the raw recount",
                                           "shown": shown, "recomputed": truth}]
    job = jobs_for(claim).get(claim["posting_key"].rsplit("/", 1)[1])
    if job is None:
        return [{"line": i, "why": "posting not in raw"}]
    if k == "pay":
        shown_amounts = [int(x.replace(",", "")) for x in re.findall(r"\$([\d,]+)", body)]
        other = nums(re.sub(r"\$[\d,]+", "", body))
        src = rawread.comp_amounts(rawread.text_of(job.get("content") or ""))
        bad = sorted(set(shown_amounts) - src)
        out = []
        if bad:
            out.append({"line": i, "why": "displayed pay amount not in the source's compensation text",
                        "shown": bad, "source_amounts": sorted(src)})
        if other:
            out.append({"line": i, "why": "unexplained number on the pay line", "shown": other})
        # PLAN section 10 (2026-12-06): a displayed unit or currency must appear in the clause around that range,
        # not anywhere in the posting ("annual" in a bonus paragraph does not make a salary range per year).
        text = rawread.text_of(job.get("content") or "")
        for lo, hi, cur, unit in re.findall(r"\$([\d,]+)–\$([\d,]+) (\w+|currency not stated), (per \w+|unit not stated)", body):
            clause = rawread.pay_clause(text, int(lo.replace(",", "")), int(hi.replace(",", "")))
            if clause is None:
                out.append({"line": i, "why": "displayed pay range not found as a range in the source text",
                            "shown": [lo, hi]})
                continue
            if unit != "unit not stated" and not re.search(rawread.UNIT_WORDS.get(unit, r"(?!)"), clause, re.I):
                out.append({"line": i, "why": f"'{unit}' shown but the source's pay clause does not say so",
                            "clause": clause})
            if cur != "currency not stated" and not re.search(rawread.CURRENCY_WORDS.get(cur, r"(?!)"), clause):
                out.append({"line": i, "why": f"currency '{cur}' shown but the source's pay clause does not say so",
                            "clause": clause})
        return out
    if k == "location":
        lits = LIT.findall(body)
        shown_loc = json.loads(lits[0]) if lits else None
        raw_loc = (job.get("location") or {}).get("name")
        return [] if shown_loc == raw_loc else [{"line": i, "why": "displayed location differs from raw",
                                                 "shown": shown_loc, "raw": raw_loc}]
    if k == "sponsorship":
        text = rawread.squash(rawread.text_of(job.get("content") or ""))
        bad = [s for s in (json.loads(x) for x in LIT.findall(body)) if rawread.squash(s) not in text]
        rest = nums(LIT.sub("", body))
        out = [{"line": i, "why": "displayed wording not in the source", "shown": bad}] if bad else []
        return out + ([{"line": i, "why": "unexplained number", "shown": rest}] if rest else [])
    if k == "listed":
        from .config import job_url
        board = claim["posting_key"].split("/")[1]
        st = _trace_status(trace, job_url(board, claim["posting_key"].rsplit("/", 1)[1]), "liveness")
        expect = [st] if st is not None and "rechecked" in body else []
        return [] if shown == expect else [{"line": i, "why": "displayed HTTP status differs from the trace",
                                            "shown": shown, "trace": expect}]
    if k == "new":
        return [] if shown == [baseline["revision"]] else [{"line": i, "why": "wrong baseline revision shown",
                                                            "shown": shown}]
    if k == "remote":
        return [] if not shown else [{"line": i, "why": "unexplained number", "shown": shown}]
    return [{"line": i, "why": f"no audit rule for kind {k}"}]


def _audit_absence(i, tag, body, shown_q, run_dir, trace, baseline, historical_doc, checks) -> list:
    absence = {f"absent-{a['board']}-{a['id']}": a for a in checks.get("_absence", [])}
    if tag == "hist-summary":
        h = checks.get("_historical")
        if not h or historical_doc is None:
            return [{"line": i, "why": "historical summary shown but no historical check was recorded"}]
        hist_ids = {p["id"] for p in historical_doc["postings"].values()}
        raw = rawread.ids_in(rawread.raw_bytes(run_dir, h["klaviyo_raw"]))
        rechecked = len([e for e in trace if e.get("event") == "attempt" and e.get("category") == "historical"
                         and e.get("kind") == "initial" and e.get("url", "").rsplit("/", 1)[1] in hist_ids
                         and f"greenhouse/klaviyo/{e.get('url', '').rsplit('/', 1)[1]}" not in baseline["postings"]])
        seen_utc = next(iter(historical_doc["postings"].values()))["first_observed"]["observed_utc"]
        expect = nums(seen_utc) + [len(hist_ids), len(hist_ids - raw), rechecked]
        return [] if nums(body) == expect else [{"line": i, "why": "historical summary differs from recount",
                                                 "shown": nums(body), "recomputed": expect}]
    a = absence.get(tag)
    if a is None:
        return [{"line": i, "why": f"absence line [{tag}] has no recorded recheck"}]
    mem = historical_doc if a["memory_label"] != "this memory" else baseline
    rec = (mem or {"postings": {}})["postings"].get(f"greenhouse/{a['board']}/{a['id']}")
    if rec is None:
        return [{"line": i, "why": "absence line names a posting that is not in that memory"}]
    seen_utc = (rec["last_observed"] or rec["first_observed"])["observed_utc"]
    st = _trace_status(trace, a["url"], "historical")
    expect = nums(f"greenhouse/{a['board']}/{a['id']}") + nums(seen_utc) + ([st] if st is not None else [])
    out = [] if nums(body) == expect else [{"line": i, "why": "absence line differs from memory/trace",
                                            "shown": nums(body), "recomputed": expect}]
    if shown_q != a["result"]:
        out.append({"line": i, "why": f"qualifier {shown_q!r} but recheck recorded {a['result']!r}"})
    return out


def _audit_proposal(claims, proposal, manifest, baseline) -> list:
    out = []
    if proposal is None:
        return out
    if proposal["revision"] != baseline["revision"] + 1:
        out.append({"line": None, "why": "proposal revision is not baseline + 1"})
    for cid, c in claims.items():
        if c["kind"] != "count":
            continue
        board = cid[len("count-"):]
        posts = [p for p in proposal["postings"].values() if p["board"] == board]
        listed_now = [p for p in posts if p["last_observed"] and p["last_observed"]["run_id"] == manifest["run_id"]]
        new_now = [p for p in posts if p["first_observed"]["run_id"] == manifest["run_id"]]
        if len(listed_now) != c["value"]["observed"] or len(new_now) != c["value"]["new"]:
            out.append({"line": None, "why": f"proposed memory disagrees with the {board} counts",
                        "proposal": [len(listed_now), len(new_now)],
                        "claim": [c["value"]["observed"], c["value"]["new"]]})
    return out
