"""S10 checks and S11 report (PLAN.md v1.1). Each check fails differently from what made the claim.

    python3 src/checks.py --run-id live-20261128            # re-run every check, rewrite the report

recompute() counts from the RAW files of the run and the memory saved before it (rule S1), with its
own id extraction, not from the trace and not by calling the agent's parser. Checks:
  C1 summary      every number in Claude's summary equals the recomputed number; headline has no digits
  C2 planted      the same check on summary-PLANTED.json, which must FAIL (a deliberate wrong number)
  C3 quotes       every quoted claim in this run's notes occurs in that posting's normalized raw text
  C4 gone         every posting marked gone in this run has a 404 lookup in this run and its board
                  list fetched with 200 in this run (rule L1)
  C5 untouched    every board this run did not collect has an identical memory section before/after (M3)
  C6 memory log   accepted writes in this run have consecutive versions; rejections are listed
  C7 data only    the summary's input holds no posting title or text; posting text in notes sits only
                  under untrusted_text
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import filter as flt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE_ROOT = ROOT          # config and persona: fixed, even when a seeded demo points ROOT at a temp folder
NUMBER_FIELDS = ["new_total", "gone_total", "missing_unverified_total", "kept_total"]


def _load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _after(run_id, frozen, live):
    p = os.path.join(ROOT, "runs", run_id, frozen)
    return p if os.path.exists(p) else os.path.join(ROOT, "memory", live)


def _raw_ids(board, body):
    """Independent of the agent's parser: just ids, per each board's documented shape."""
    if isinstance(body, list):                                   # Lever
        return {str(j["id"]) for j in body if j.get("id")}
    jobs = body.get("jobs", [])
    return {str(j["id"]) for j in jobs if j.get("id") and j.get("isListed", True) is not False}


def _norm(t):
    return re.sub(r"\s+", " ", flt.plain_text(t or "")).strip().lower()


def recompute(run_id):
    """Every summary number from SOURCE records, never from the agent's own memory-after or notes:
    raw responses, the memory saved before the run, the lookups recorded in the trace (HTTP facts,
    not conclusions), the board config, and the filter run afresh on the raw postings.
    (The first version read gone / missing / kept from memory-after, so it agreed with the agent's
    own mistake on Linear; found by the independent review.)"""
    import postings as js3_parser                                # Job-Search Agent 3's parser, not the agent's
    d = os.path.join(ROOT, "runs", run_id)
    before = (_load(os.path.join(d, "memory-before.json"), {}) or {}).get("data") or {"boards": {}}
    with open(os.path.join(CODE_ROOT, "config", "boards.json"), encoding="utf-8") as f:
        ats = {b["board"]: b["ats"] for b in json.load(f)["boards"]}
    with open(os.path.join(CODE_ROOT, "persona", "aarav-patel.resume.json"), encoding="utf-8") as f:
        skills = flt.resume_skills(json.load(f))
    lookups = {}
    for fn in sorted(os.listdir(d)):
        if fn.startswith("trace-"):
            with open(os.path.join(d, fn), encoding="utf-8") as f:
                for x in f:
                    t = json.loads(x)
                    if t["step"] == "S4":
                        lookups[(t["board"], t["posting_id"])] = t["http"]
    out = {"run_id": run_id, "boards_collected": [], "new_by_board": {}, "new_total": 0, "gone_total": 0,
           "missing_unverified_total": 0, "kept_total": 0, "ids": {"new": {}}}
    for fn in sorted(os.listdir(os.path.join(d, "raw"))) if os.path.isdir(os.path.join(d, "raw")) else []:
        board = fn[:-5]
        try:
            body = _load(os.path.join(d, "raw", fn))
            ids = _raw_ids(board, body)
        except (ValueError, AttributeError, TypeError, KeyError):
            continue                                             # not a board response: not collected
        prev = (before["boards"].get(board) or {}).get("postings", {})
        prev_listed = {i for i, p in prev.items() if p["status"] != "gone"}
        if prev_listed and len(ids) < 0.5 * len(prev_listed):   # rule D1: the board stopped, not collected
            continue
        new = sorted(ids - set(prev))
        missing = prev_listed - ids
        out["boards_collected"].append(board)
        out["new_by_board"][board] = len(new)
        out["new_total"] += len(new)
        out["ids"]["new"][board] = new
        out["gone_total"] += sum(1 for i in missing if lookups.get((board, i)) == 404)
        if ats[board] == "ashby":
            out["missing_unverified_total"] += len(missing)
        parsed = {p["id"]: p for p in js3_parser.PARSERS[ats[board]](board, body)}
        out["kept_total"] += sum(1 for i in new if i in parsed and flt.judge(parsed[i], skills)["verdict"] == "keep")
    return out


def check_summary(reply_text, truth):
    try:
        s = json.loads(reply_text)
    except (TypeError, ValueError):
        return {"result": "FAIL", "why": "summary is not one JSON object"}
    diffs = []
    for k in NUMBER_FIELDS:
        if s.get(k) != truth[k]:
            diffs.append({"field": k, "claimed": s.get(k), "recomputed": truth[k]})
    if s.get("new_by_board") != truth["new_by_board"]:
        diffs.append({"field": "new_by_board", "claimed": s.get("new_by_board"), "recomputed": truth["new_by_board"]})
    if sorted(s.get("boards_collected") or []) != sorted(truth["boards_collected"]):
        diffs.append({"field": "boards_collected", "claimed": s.get("boards_collected"),
                      "recomputed": truth["boards_collected"]})
    if re.search(r"\d", str(s.get("headline", ""))):
        diffs.append({"field": "headline", "claimed": s.get("headline"), "recomputed": "no digits allowed"})
    return {"result": "FAIL" if diffs else "PASS", "differences": diffs}


def run_all(run_id, write=True):
    d = os.path.join(ROOT, "runs", run_id)
    truth = recompute(run_id)
    res = {}
    # A run that collected nothing must not look like a clean run (found when the first replay
    # crashed and every other check still said PASS).
    res["C0_collected"] = {"result": "PASS" if truth["boards_collected"] else "FAIL",
                           "boards_collected": truth["boards_collected"]}
    summ = _load(os.path.join(d, "summary-claude.json"))
    res["C1_summary"] = (check_summary(summ.get("reply"), truth) | {"model": summ.get("models_used"),
                                                                    "asked_at": summ.get("asked_at")}
                         if summ else {"result": "SKIPPED", "why": "no summary (S9 skipped)"})
    planted = _load(os.path.join(d, "summary-PLANTED.json"))
    if planted:
        r = check_summary(json.dumps(planted["summary"]), truth)
        res["C2_planted"] = {"result": "CAUGHT" if r["result"] == "FAIL" else "MISSED", "planted": planted["what"],
                             "differences": r["differences"]}
    notes = [n for n in ((_load(_after(run_id, "notes-after.json", "notes.json"), {}) or {}).get("data") or
                         {"entries": []})["entries"] if n["run_id"] == run_id]
    texts = {}
    for fn in os.listdir(os.path.join(d, "raw")) if os.path.isdir(os.path.join(d, "raw")) else []:
        try:                     # a failed board's saved body is not JSON (found by failed_board_demo.py)
            body = _load(os.path.join(d, "raw", fn))
        except ValueError:
            continue
        jobs = body if isinstance(body, list) else body.get("jobs", [])
        for j in jobs:
            raw = " ".join(str(j.get(k) or "") for k in ("content", "descriptionPlain", "additionalPlain"))
            raw += " ".join((x.get("text") or "") + " " + (x.get("content") or "") for x in j.get("lists") or [])
            texts[(fn[:-5], str(j.get("id")))] = _norm(raw)
    bad, checked = [], 0
    for n in notes:
        for k in ("sponsorship", "pay"):
            q = n["claims"][k].get("quote")
            if q:
                checked += 1
                if len(q.split()) < 3 or _norm(q) not in texts.get((n["board"], n["posting_id"]), ""):
                    bad.append({"posting": f"{n['board']}:{n['posting_id']}", "claim": k, "quote": q[:120]})
    res["C3_quotes"] = {"result": "FAIL" if bad else "PASS", "quotes_checked": checked, "not_found": bad}
    traces = []
    for fn in sorted(os.listdir(d)):
        if fn.startswith("trace-"):
            with open(os.path.join(d, fn), encoding="utf-8") as f:
                traces += [json.loads(x) for x in f]
    lookups = {(t["board"], t["posting_id"]): t for t in traces if t["step"] == "S4"}
    listed200 = {t["board"] for t in traces if t["step"] == "S2" and t.get("status") == "collected" and t.get("http") == 200}
    after = (_load(_after(run_id, "memory-after.json", "state.json"), {}) or {}).get("data") or {"boards": {}}
    before = (_load(os.path.join(d, "memory-before.json"), {}) or {}).get("data") or {"boards": {}}
    gone_bad, gone_n = [], 0
    for b, sec in after["boards"].items():
        for pid, p in sec["postings"].items():
            if p["status"] == "gone" and (p.get("status_evidence") or {}).get("run_id") == run_id:
                gone_n += 1
                lk = lookups.get((b, pid))
                if not lk or lk["http"] != 404 or b not in listed200:
                    gone_bad.append(f"{b}:{pid}")
    res["C4_gone"] = {"result": "FAIL" if gone_bad else "PASS", "gone_checked": gone_n, "without_evidence": gone_bad}
    collected = set(truth["boards_collected"])
    untouched = {}
    for b in sorted(set(before["boards"]) - collected):
        h0 = hashlib.sha256(json.dumps(before["boards"][b], sort_keys=True).encode()).hexdigest()
        h1 = hashlib.sha256(json.dumps(after["boards"].get(b), sort_keys=True).encode()).hexdigest()
        untouched[b] = "same" if h0 == h1 else "CHANGED"
    res["C5_untouched"] = {"result": "FAIL" if "CHANGED" in untouched.values() else "PASS", "boards": untouched}
    log = []
    for name in ("state.json", "notes.json"):
        p = os.path.join(ROOT, "memory", name + ".log.jsonl")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                log += [{"file": name, **json.loads(x)} for x in f if json.loads(x)["run_id"] == run_id]
    acc = {}
    for e in log:
        if e["result"] == "ACCEPTED":
            acc.setdefault(e["file"], []).append(e["new_version"])
    gaps = [f for f, vs in acc.items() if vs != list(range(vs[0], vs[0] + len(vs)))]
    res["C6_memory_log"] = {"result": "FAIL" if gaps else "PASS", "accepted": acc,
                            "rejected": [e for e in log if e["result"] == "REJECTED"]}
    leaks = []
    if summ:
        for n in notes:
            t = n["untrusted_text"]["title"]
            if t and t in json.dumps(summ.get("input")):
                leaks.append(f"title of {n['board']}:{n['posting_id']} in the summary input")
    for n in notes:
        if set(n) - {"worker", "board", "posting_id", "run_id", "filter", "claims", "untrusted_text", "flags",
                     "memory_version"}:
            leaks.append(f"unexpected field in note {n['posting_id']}")
    res["C7_data_only"] = {"result": "FAIL" if leaks else "PASS", "problems": leaks,
                           "flagged_notes": [f"{n['board']}:{n['posting_id']}" for n in notes if n["flags"]]}
    if write:
        with open(os.path.join(d, "checks.json"), "w", encoding="utf-8") as f:
            json.dump({"recomputed": truth, "checks": res}, f, indent=1, ensure_ascii=False)
    return res


def report(run_id, res):
    d = os.path.join(ROOT, "runs", run_id)
    truth = recompute(run_id)
    failed = [k for k, v in res.items() if v["result"] in ("FAIL", "MISSED")]
    lines = [f"# Run report: {run_id}", "",
             "Generated by `src/checks.py`. Numbers below are recomputed from the raw responses and the memory "
             "saved before the run; the Claude summary is shown only if its check passed.", ""]
    if failed:
        lines += ["## FAILED CHECKS", ""] + [f"- **{k}**: {json.dumps(res[k], ensure_ascii=False)[:600]}" for k in failed] + [""]
    lines += ["## Counts (recomputed)", "", f"- boards collected: {', '.join(truth['boards_collected']) or 'none'}",
              f"- new postings: {truth['new_total']} ({truth['new_by_board']})",
              f"- marked gone (404 + board list 200, this run): {truth['gone_total']}",
              f"- missing, cannot verify (no single-posting lookup): {truth['missing_unverified_total']}",
              f"- kept by the filter among new postings: {truth['kept_total']}", "", "## Checks", "",
              "| check | result |", "|---|---|"] + [f"| {k} | {v['result']} |" for k, v in res.items()]
    summ = _load(os.path.join(d, "summary-claude.json"))
    if summ and res.get("C1_summary", {}).get("result") == "PASS":
        lines += ["", "## Claude's summary (JUDGMENT, checked against the recomputed numbers)", "",
                  f"> {json.loads(summ['reply'])['headline']}", "",
                  f"(model {', '.join(summ.get('models_used') or [])}, asked {summ.get('asked_at')})"]
    with open(os.path.join(d, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    a = ap.parse_args()
    res = run_all(a.run_id)
    report(a.run_id, res)
    print(json.dumps({k: v["result"] for k, v in res.items()}, indent=1))


if __name__ == "__main__":
    main()
