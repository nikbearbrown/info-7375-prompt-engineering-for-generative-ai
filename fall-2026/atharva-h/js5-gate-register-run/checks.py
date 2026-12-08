"""S7, the evidence checks (PLAN.md "Evidence matrix"), and C4, which S9 uses on its own summary.

Each check reads a different source from the thing that made the claim:
- C1 present: reads TODAY'S saved raw response with json.loads, not the parser and not memory.
- C2 new: recomputes "new" from the two saved raw snapshots with json.loads, ignoring memory and the diff.
- C3 quotes: finds each quoted span (filter words, claim quotes, location, sponsorship, pay) in the posting's
  parsed text, produced from the hashed raw file (PLAN v1.1, #3). A found quote proves the text is there,
  not that its reading is right.
- C4 totals: recomputes every count in the summary from trace events. It never trusts the summary.

Pay (PLAN.md): only an amount or range actually stated, with currency, period, and any location
qualifier, quoted exactly. Never inferred, never converted. Several ranges: all are reported, and none is
chosen. Nothing found: "not stated".
v1.3: an amount counts as pay only when its own line, or the line just before it, has a pay word. The
v1.2 extractor took any dollar amount, and reported "$0 per paycheck" (a health plan) and a "$100 monthly
stipend" as pay. A sponsorship mention now needs "sponsor" with a visa or work-authorization word in the
same sentence; v1.2 flagged "company-sponsored social events".
- C5 since last run (v1.3): recomputes, per board, which postings left or arrived since the PREVIOUS run,
  from the previous run's saved raw file (named in memory) and today's, with json.loads. It is compared
  with memory.changes(), which decides absence from memory's presence flags.
"""
import gzip
import json
import re

import claims_step
import filter as F
from snapshot import file_stem

MONEY = r"(?:US)?\$\s?\d[\d,]*(?:\.\d+)?\s?[kK]?"
PAY = re.compile(MONEY + r"(?:\s?(?:-|–|—|to)\s?" + MONEY + r")?(?:\s?(?:USD|CAD))?"
                 r"(?:\s?(?:per|/|an?)\s?(?:year|yr|annum|hour|hr|month))?", re.I)
PERIOD = re.compile(r"\b(per year|/yr|/year|annual|annually|yearly|per annum|per hour|/hr|/hour|an hour|hourly|per month)\b", re.I)
PAY_WORD = re.compile(r"\b(salary|salaries|compensation|base pay|pay range|pay rate|wages?|hourly rate|OTE|on-target earnings)\b", re.I)
VISA_WORD = re.compile(r"\b(visas?|immigration|H-?1B|green card|work permit|work authori[sz]ation|employment authori[sz]ation)\b", re.I)


def raw_ids(system, compressed):
    data = json.loads(gzip.decompress(compressed))
    jobs = data if system == "lever" else data["jobs"]
    return {str(j["id"]) for j in jobs}


def pay_context(text, start, end):
    """The amount's own line plus the line before it: where v1.3 requires a pay word."""
    line_start = text.rfind("\n", 0, start) + 1
    prev_start = text.rfind("\n", 0, max(0, line_start - 1)) + 1
    line_end = text.find("\n", end)
    return text[prev_start:line_end if line_end != -1 else len(text)]


def pay_claim(p):
    """The pay the posting states, quoted, or "not stated". Never a computed number."""
    text = p.get("text") or ""
    quotes = []
    for m in PAY.finditer(text):
        q = m.group(0).strip()
        if not re.search(r"\d", q) or q in [x["quote"] for x in quotes]:
            continue
        context = pay_context(text, m.start(), m.end())
        if not PAY_WORD.search(context):
            continue  # v1.3: "$0 per paycheck", "$100 monthly stipend" are amounts, not pay
        period = PERIOD.search(context)
        quotes.append({"quote": q, "period_words": period.group(0) if period else None,
                       "pay_word": PAY_WORD.search(context).group(0)})
    if not quotes:
        return {"status": "not stated"}
    return {"status": "stated" if len(quotes) == 1 else "several amounts stated (none chosen)", "amounts": quotes}


def location_claim(p):
    locs = list(dict.fromkeys(p.get("locations") or []))
    return {"status": "stated", "quote": "; ".join(locs)} if locs else {"status": "not stated"}


def sponsorship_claim(p):
    v = F.evaluate(p, "1.2")
    if "R4" in v["rejected_by"]:
        return {"status": "refuses sponsorship", "quote": v["rejected_by"]["R4"]}
    for m in re.finditer(r"[^.\n]*\bsponsor\w*[^.\n]*", p.get("text") or "", re.I):
        if VISA_WORD.search(m.group(0)):  # v1.3: not "company-sponsored social events"
            return {"status": "mentions sponsorship with a visa or work-authorization word", "quote": m.group(0).strip()}
    m = re.search(r"[^.\n]*\b(H-?1B|immigration|work authori[sz]ation)\b[^.\n]*", p.get("text") or "", re.I)
    if m:
        return {"status": "mentions work authorization", "quote": m.group(0).strip()}
    return {"status": "not stated"}


def c1_present(tools, fresh, boards, claimed_present):
    """claimed_present: {board key: ids the report will call present}. Each is looked up in today's raw file."""
    results = []
    by = {f"{b['system']}/{b['token']}": b for b in boards}
    for key, ids in claimed_present.items():
        snap = fresh[key]
        if snap.get("status") not in ("ok",):
            results.append({"check": "C1", "board": key, "result": "fail", "why": "no successful response today"})
            continue
        today = raw_ids(by[key]["system"], tools.read_bytes(snap["raw"]))
        missing = sorted(set(ids) - today)
        results.append({"check": "C1", "board": key, "result": "pass" if not missing else "fail",
                        "claimed": len(ids), "missing_from_today": missing[:5], "missing_count": len(missing)})
    return results


def c2_new(tools, base, fresh, boards, diff_out):
    results = []
    by = {f"{b['system']}/{b['token']}": b for b in boards}
    for key, d in diff_out.items():
        if d["status"] != "ok":
            results.append({"check": "C2", "board": key, "result": "skip", "why": f"board {d['status']}: no diff claimed"})
            continue
        before = raw_ids(by[key]["system"], tools.read_bytes(base[key]["raw"]))
        after = raw_ids(by[key]["system"], tools.read_bytes(fresh[key]["raw"]))
        ok = sorted(after - before) == d["new"] and sorted(before - after) == d["absent"]
        results.append({"check": "C2", "board": key, "result": "pass" if ok else "fail",
                        "new": len(d["new"]), "recomputed_new": len(after - before),
                        "absent": len(d["absent"]), "recomputed_absent": len(before - after)})
    return results


def c5_since_last(tools, mem_before, fresh, boards, changes):
    """C5: for each board that succeeded today and has a previous successful snapshot in memory, recompute
    newly absent / newly present from the previous raw file and today's, and compare with memory's own
    decision (changes = {board: memory.changes(...)})."""
    results = []
    by = {f"{b['system']}/{b['token']}": b for b in boards}
    for key, ch in changes.items():
        prev = ((mem_before or {}).get("boards", {}).get(key) or {}).get("latest_successful_snapshot")
        if fresh[key].get("status") != "ok" or not prev:
            results.append({"check": "C5", "board": key, "result": "skip", "why": "no successful snapshot today, or none before"})
            continue
        before = raw_ids(by[key]["system"], tools.read_bytes(prev["raw"]))
        after = raw_ids(by[key]["system"], tools.read_bytes(fresh[key]["raw"]))
        ok = sorted(before - after) == ch["newly_absent"] and sorted(after - before) == ch["newly_present"]
        results.append({"check": "C5", "board": key, "result": "pass" if ok else "fail", "previous_raw": prev["raw"],
                        "previous_fetched": prev["fetched"], "newly_absent": len(ch["newly_absent"]),
                        "recomputed_absent": len(before - after), "newly_present": len(ch["newly_present"]),
                        "recomputed_present": len(after - before)})
    return results


def c3_quotes(postings, claim_records):
    """Every quoted span the agent will publish about a posting, found in its parsed text, or not."""
    results = []
    for p in postings:
        v = F.evaluate(p, "1.2")
        spans = [("filter " + r, w) for r, w in v["rejected_by"].items() if r != "R3"]
        spans += [("skill " + n, w) for n, w in v["skills"].items()]
        if v["title_signal"]:
            # Filter v1.2 records a bare "analyst" as the label "analyst", not the title's own text, so this
            # one is checked as FILTER.md defines the match: a whole word, case-insensitive, in the title.
            hit = re.search(r"\b" + re.escape(v["title_signal"]) + r"\b", p["title"] or "", re.I)
            results.append({"check": "C3", "key": p["key"], "what": "title signal (whole word, case-insensitive)",
                            "quote": v["title_signal"], "result": "pass" if hit else "fail"})
        loc, spon, pay = location_claim(p), sponsorship_claim(p), pay_claim(p)
        if loc.get("quote"):
            spans.append(("location", loc["quote"]))
        if spon.get("quote"):
            spans.append(("sponsorship", spon["quote"]))
        for a in pay.get("amounts", []):
            spans.append(("pay", a["quote"]))
        rec = claim_records.get(p["key"], {})
        for prop, lab in (rec.get("labels") or {}).items():
            if lab.get("quote"):
                spans.append((f"claim {prop} ({lab['status']})", lab["quote"]))
        for what, quote in spans:
            hit = claims_step.found(quote, p)  # exact span after whitespace collapse; no case folding
            results.append({"check": "C3", "key": p["key"], "what": what, "quote": quote,
                            "result": "pass" if hit else "fail"})
    return results


def e5_problems(verdicts):
    """E5: every verdict is version 1.2, and every reject names a rule and its words, or else is a score-only
    reject that gives its score below the threshold, the title signal, and the skills (PLAN v1.1, #2)."""
    bad = []
    for k, v in verdicts.items():
        if v.get("version") != "1.2":
            bad.append((k, "not a v1.2 verdict"))
        elif v["verdict"] == "reject" and not v["rejected_by"]:
            if not ("score" in v and "threshold" in v and "title_signal" in v and "skills" in v) or v["score"] >= v["threshold"]:
                bad.append((k, "a reject with no rule and no score-only reason"))
    return bad


def c4_totals(summary, events):
    """Recompute every count in summary["totals"] from trace events. Any mismatch is a fail."""
    recomputed = {
        "boards_ok": sum(1 for e in events if e["event"] == "diff" and e.get("status") == "ok"),
        "boards_failed": sum(1 for e in events if e["event"] == "diff" and e.get("status") == "failed"),
        "boards_suspect": sum(1 for e in events if e["event"] == "diff" and e.get("status") == "suspect"),
        "postings_present": sum(e.get("present", 0) for e in events if e["event"] == "diff" and e.get("status") == "ok"),
        "new": sum(e.get("new", 0) for e in events if e["event"] == "diff"),
        "absent": sum(e.get("absent", 0) for e in events if e["event"] == "diff"),
        "kept": sum(1 for e in events if e["event"] == "verdict" and e.get("verdict") == "keep"),
        "claims_skipped": sum(1 for e in events if e["event"] == "claims" and e.get("result") == "skipped"),
        "claims_unverified": sum(1 for e in events if e["event"] == "claims" and e.get("result") == "unverified"),
        "store_rejected": sum(1 for e in events if e["event"] == "store" and e.get("result") == "rejected"),
    }
    claimed = summary.get("totals", {})
    mismatches = {k: {"summary": claimed.get(k), "trace": v} for k, v in recomputed.items() if claimed.get(k) != v}
    extra = sorted(set(claimed) - set(recomputed))
    return {"check": "C4", "result": "pass" if not mismatches and not extra else "fail",
            "recomputed": recomputed, "mismatches": mismatches, "unrecomputable_fields": extra}
