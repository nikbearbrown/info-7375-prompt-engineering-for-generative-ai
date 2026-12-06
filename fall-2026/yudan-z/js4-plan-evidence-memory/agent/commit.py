"""After both workers: S6 score, S7 verify, S8 commit memory, S9 summary, S10 check summary.

python -m agent.commit --run <run-id> [--first-run] [--plant-error]
--plant-error writes, IN ADDITION, summary-planted.md with one number changed, and runs S10 on it (the
"42 in the trace, 99 in the claim" check). The real summary is unaffected.
"""
import argparse
import datetime
import json
import os
import re
import sys
import time

from agent import ats, filter as F
from agent import checks as C
from agent.policy import Policy
from agent.store import StaleWrite, VersionedStore
from agent.tools import http_get

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "runs", "state")
LOOKUP = {"greenhouse": "https://boards-api.greenhouse.io/v1/boards/{b}/jobs/{i}",
          "lever": "https://api.lever.co/v0/postings/{b}/{i}"}

TEMPLATE = """# Run {{run}} ({{mode}})

Memory before this run: version {{base_version}}. After: version {{new_version}}.
Baseline: postings are compared with memory as last refreshed; for this run's boards that was {{baseline}}.

| Board | Status | Listed | New since baseline | Still listed | Gone from listing |
|---|---|---|---|---|---|
{{board_rows}}

Totals over refreshed boards: listed {{listed}}, new {{new}}, still {{still}}, gone {{gone}}.
Boards not refreshed (memory carried forward unchanged): {{not_refreshed}}.

Checks (EVIDENCE.md): location {{loc_pass}} pass / {{loc_fail}} fail / {{loc_nc}} insufficient;
sponsorship quote exists {{q_pass}} pass / {{q_fail}} fail; sponsorship-excluding phrases found {{ph_pass}} pass / {{ph_fail}} fail; sponsorship negation consistent {{n_pass}} pass / {{n_fail}} fail;
pay quote exists {{pay_pass}} pass / {{pay_fail}} fail / {{pay_na}} with no pay;
liveness lookups {{lk_done}} done: {{lk_summary}}.
Claims withdrawn after a failed check: {{withdrawn}}.
"""


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def source(run, worker, b, key_url):
    return {"run": run, "worker": worker, "url": key_url, "fetched_at": b["fetched_at"], "kind": b["kind"]}


def verify(postings, cfg):
    """S6 + S7 (offline part): score with filter v4 and check every claim the summary relies on."""
    raws = {}
    results = {}
    tallies = {k: 0 for k in ("loc_pass", "loc_fail", "loc_nc", "q_pass", "q_fail", "n_pass", "n_fail",
                              "pay_pass", "pay_fail", "pay_na", "ph_pass", "ph_fail")}
    for key, p in postings.items():
        system, board, _ = key.split("/", 2)
        if (system, board) not in raws:
            raws[(system, board)] = p.pop("_raw_index", None)
        r = F.score({"key": key, "title": p["title"], "location": p["location"], "text": p["text"]}, cfg)
        claims, checks = {c["claim"]: c for c in r["claims"]}, {}
        # location: filter's claim vs a separately written rule
        loc_claim = claims["the job is in the US"]["label"]
        loc_check = C.location_check(p["location"])
        if loc_check in ("insufficient", "partly"):
            checks["location"] = {"status": "insufficient", "claim": loc_claim, "check": loc_check}
            tallies["loc_nc"] += 1
        else:
            agree = (loc_claim == "supported") == (loc_check == "us")
            checks["location"] = {"status": "pass" if agree else "fail", "claim": loc_claim, "check": loc_check}
            tallies["loc_pass" if agree else "loc_fail"] += 1
        # sponsorship: the quoted sentence must exist in the raw text, and its label must match the negation check
        sp = claims["the posting does not rule out sponsorship"]
        m = re.match(r"^'(.*)'$", sp["evidence"])
        if m and sp["label"] in ("supported", "contradicted"):
            exists = C.quote_exists(m.group(1), p["raw_content"])
            tallies["q_pass" if exists else "q_fail"] += 1
            neg = C.rules_out_sponsorship(m.group(1))
            consistent = not ((sp["label"] == "supported" and neg == "yes") or (sp["label"] == "contradicted" and neg == "no"))
            tallies["n_pass" if consistent else "n_fail"] += 1
            checks["sponsorship"] = {"status": "pass" if exists and consistent else "fail", "label": sp["label"],
                                     "quote_exists": exists, "negation_check": neg}
        # sponsorship ruled out by listed phrases: every phrase the filter names must occur in the raw text
        m2 = re.match(r"^phrases: \[(.*)\]$", sp["evidence"])
        if sp["label"] == "contradicted" and m2:
            phrases = re.findall(r"'([^']+)'", m2.group(1))
            norm = C.normalise(p["raw_content"]).lower()
            found = all(ph.lower() in norm for ph in phrases) and bool(phrases)
            tallies["ph_pass" if found else "ph_fail"] += 1
            checks["sponsorship"] = {"status": "pass" if found else "fail", "label": sp["label"],
                                     "phrases": phrases, "phrases_found": found}
        # pay
        pay = C.pay_claim(p["text"])
        pc = C.pay_check(pay, p["raw_content"])
        tallies[{"pass": "pay_pass", "fail": "pay_fail", "not-applicable": "pay_na"}[pc]] += 1
        if pay:
            checks["pay"] = {"status": pc, "claim": pay}
        withdrawn = [k for k, v in checks.items() if v["status"] == "fail"]
        results[key] = {"decision": r["decision"], "score": r["score"], "checks": checks, "withdrawn": withdrawn,
                        "pay": pay if "pay" not in withdrawn else None,
                        "in_us": (loc_check if checks["location"]["status"] == "pass" else
                                  ("insufficient" if checks["location"]["status"] == "insufficient" else "withdrawn")), "sponsorship_label": sp["label"] if "sponsorship" not in withdrawn else "withdrawn"}
    return results, tallies


def lookups(run_dir, run, boards, remaining, k_max, seed, trace, fetcher=http_get):
    """S7 live: seeded draw of gone and still postings on Greenhouse/Lever boards; one request each, no retry."""
    hosts = json.load(open(os.path.join(ROOT, "config", "allowlist.json")))["hosts"]
    policy = Policy(ROOT, hosts)
    gone, still = [], []
    for b in boards:
        if b.get("refreshed") and b["system"] in LOOKUP:
            gone += b["gone"]
            still += b["still"]
    n = min(k_max, remaining)
    picks = C.draw(gone, min(len(gone), n - min(2, n) if gone else 0), seed) if gone else []
    picks += C.draw(still, n - len(picks), seed + 1)
    out = {}
    for key in picks:
        system, board, pid = key.split("/", 2)
        url = LOOKUP[system].format(b=board, i=pid)
        policy.check_fetch(url)
        try:
            status, body = fetcher(url, 30)
        except OSError as e:
            status, body = None, str(e).encode()
        listed = key in still
        if status == 200:
            outcome = "still" if listed else "conflict"
        elif status is not None and 400 <= status < 500:
            outcome = "conflict" if listed else "gone-confirmed"
        else:
            outcome = "not-checked"
        out[key] = {"url": url, "status": status, "listed_today": listed, "outcome": outcome, "at": now_utc()}
        trace.append({"step": "S7", "event": "lookup", **out[key], "key": key})
    return out, picks


def build_memory(old, workers, run, verified, looked):
    """S8: new memory from the old one. Boards not refreshed are carried forward unchanged (PLAN v2 #1)."""
    mem = {}
    refreshed_boards = set()
    for w in workers:
        for b in w["boards"]:
            if b.get("refreshed"):
                refreshed_boards.add(f"{b['system']}/{b['board']}")
    for key, e in old.items():
        if e["board"] not in refreshed_boards:
            mem[key] = {**e, "this_run": "not-refreshed"}
    for w in workers:
        for b in w["boards"]:
            if not b.get("refreshed"):
                continue
            for key in b["new"] + b["still"]:
                p = w["postings"][key]
                src = source(run, w["worker"], b, p["url"])
                prev = old.get(key, {})
                v = verified.get(key, {})
                mem[key] = {"board": p["board"], "id": p["id"], "title": p["title"], "location": p["location"],
                            "url": p["url"], "status": "listed", "this_run": "new" if key in b["new"] else "still",
                            "first_seen": prev.get("first_seen", src), "last_listed": src,
                            "facts": {"in_us": {"value": v.get("in_us"), "source": src, "by": "checks.location_check"},
                                      "sponsorship_label": {"value": v.get("sponsorship_label"), "source": src,
                                                            "by": "filter v4, checked by quote and negation"},
                                      "pay": {"value": v.get("pay"), "source": src, "by": "checks.pay_claim, quote checked"},
                                      "decision_v4": {"value": v.get("decision"), "source": src, "by": "filter v4"}}}
                if key in looked:
                    mem[key]["lookup"] = looked[key]
            for key in b["gone"]:
                lk = looked.get(key)
                outcome = lk["outcome"] if lk else "gone-listing-only"
                mem[key] = {**old[key], "status": outcome if outcome != "conflict" else "conflict",
                            "this_run": "gone", "gone_source": source(run, w["worker"], b, b["url"]),
                            **({"lookup": lk} if lk else {})}
    return mem


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--first-run", action="store_true")
    ap.add_argument("--plant-error", action="store_true")
    a = ap.parse_args(argv)
    run_dir = os.path.join(ROOT, "runs", a.run)
    workers = [json.load(open(os.path.join(run_dir, f"worker-{w}.json"), encoding="utf-8")) for w in ("A", "B")]
    mode = workers[0]["mode"]
    budget = json.load(open(os.path.join(ROOT, "config", "budget.json")))
    trace = []
    # attach the raw content to each posting for the quote checks (read from the saved responses, not the parser)
    postings = {}
    for w in workers:
        for b in w["boards"]:
            if not b.get("refreshed"):
                continue
            path = (os.path.join(ROOT, "runs", "replay-source", f"{b['system']}-{b['board']}.json") if mode == "replay"
                    else os.path.join(run_dir, "evidence", f"{b['system']}-{b['board']}.json"))
            raw_by_id = {}
            data = json.loads(open(path, "rb").read())
            jobs = data if b["system"] == "lever" else data["jobs"]
            for j in jobs:
                if b["system"] == "lever":
                    content = (j.get("description") or "") + " " + " ".join(
                        f"{x.get('text', '')} {x.get('content', '')}" for x in j.get("lists") or []) + " " + (j.get("additional") or "")
                else:
                    content = j.get("content") or j.get("descriptionHtml") or ""
                raw_by_id[str(j["id"])] = content
            for key in b["new"] + b["still"]:
                p = dict(w["postings"][key])
                p["raw_content"] = raw_by_id.get(p["id"], "")
                postings[key] = p
    cfg = F.load(os.path.join(ROOT, "filter", "filter-v4.json"))
    verified, tallies = verify(postings, cfg)
    trace.append({"step": "S6-S7", "postings": len(postings), **tallies})
    looked, picks = {}, []
    if mode == "live":
        used = sum(w["requests"] for w in workers)
        remaining = budget["max_requests"] - used
        looked, picks = lookups(run_dir, a.run, [b for w in workers for b in w["boards"]], remaining,
                                budget["max_lookups"], budget["lookup_seed"], trace)
        trace.append({"step": "S7", "requests_used_by_workers": used, "remaining": remaining, "lookups": len(picks),
                      "seed": budget["lookup_seed"]})
    # S8 memory, compare-and-swap on the version the workers read
    store = VersionedStore(os.path.join(STATE, "memory.json"), "memory")
    base = workers[0]["memory_base_version"]
    assert base == workers[1]["memory_base_version"], "workers read different memory versions"
    old = store.read(first_run=a.first_run)[1] if base else {}
    new_mem = build_memory(old, workers, a.run, verified, looked)
    try:
        new_version = store.write(new_mem, base, "commit")
    except StaleWrite as e:
        trace.append({"step": "S8", "event": "stale-write rejected", "detail": str(e), "store_log": store.log})
        print(f"S8: {e}. PLAN §4: re-run the workers (S4) against the new base; nothing written.")
        json.dump(trace, open(os.path.join(run_dir, "commit-trace.json"), "w"), indent=1)
        return 4
    trace.append({"step": "S8", "event": "write", "base": base, "new": new_version, "entries": len(new_mem)})
    # S9 summary from the template, values from the trace/worker files
    boards = [b for w in workers for b in w["boards"]]
    rows, values = [], {"run": a.run, "mode": mode, "base_version": base, "new_version": new_version}
    for b in boards:
        name = f"{b['system']}/{b['board']}"
        if b.get("refreshed"):
            rows.append(f"| {name} | {b['status']} | {len(b['new']) + len(b['still'])} | {len(b['new'])} | {len(b['still'])} | {len(b['gone'])} |")
        else:
            rows.append(f"| {name} | not refreshed: {b.get('status')} | – | – | – | – |")
    lk = {}
    for v in looked.values():
        lk[v["outcome"]] = lk.get(v["outcome"], 0) + 1
    values.update({
        "board_rows": "\n".join(rows),
        "baseline": "memory version " + str(base) + (" (empty, first run)" if base == 0 else ""),
        "listed": sum(len(b["new"]) + len(b["still"]) for b in boards if b.get("refreshed")),
        "new": sum(len(b["new"]) for b in boards if b.get("refreshed")),
        "still": sum(len(b["still"]) for b in boards if b.get("refreshed")),
        "gone": sum(len(b["gone"]) for b in boards if b.get("refreshed")),
        "not_refreshed": ", ".join(f"{b['system']}/{b['board']}" for b in boards if not b.get("refreshed")) or "none",
        "lk_done": len(looked), "lk_summary": ", ".join(f"{k} {v}" for k, v in sorted(lk.items())) or "none (replay)",
        "withdrawn": sum(len(v["withdrawn"]) for v in verified.values()), **tallies})
    summary = C.render(TEMPLATE, values)
    # S10 (b): recompute new/still/gone from the RAW files and memory v base with the separate id extractor
    recomputed = dict(values)
    old_ids = set(old)
    rn = rs = rg = 0
    for b in boards:
        if not b.get("refreshed"):
            continue
        path = (os.path.join(ROOT, "runs", "replay-source", f"{b['system']}-{b['board']}.json") if mode == "replay"
                else os.path.join(run_dir, "evidence", f"{b['system']}-{b['board']}.json"))
        ids, _ = C.ids_in_raw(b["system"], open(path, "rb").read())
        today = {f"{b['system']}/{b['board']}/{i}" for i in ids}
        mine = {k for k in old_ids if k.startswith(f"{b['system']}/{b['board']}/")}
        rn, rs, rg = rn + len(today - mine), rs + len(today & mine), rg + len(mine - today)
    recomputed.update({"new": rn, "still": rs, "gone": rg, "listed": rn + rs})
    def s10(text, label):
        problems = C.check_summary(text, TEMPLATE, recomputed)
        trace.append({"step": "S10", "summary": label, "problems": problems})
        return problems
    problems = s10(summary, "summary.md")
    if problems:
        open(os.path.join(run_dir, "summary-WITHHELD.md"), "w", encoding="utf-8").write(summary)
        print("S10: summary WITHHELD:", problems)
    else:
        open(os.path.join(run_dir, "summary.md"), "w", encoding="utf-8").write(summary)
        print(summary)
    if a.plant_error:
        planted = summary.replace(f"new {values['new']},", f"new {values['new'] + 57},", 1)
        open(os.path.join(run_dir, "summary-planted.md"), "w", encoding="utf-8").write(planted)
        pp = s10(planted, "summary-planted.md (one number changed on purpose)")
        print("S10 on the planted summary:", "WITHHELD" if pp else "passed (the check FAILED to catch it)", pp)
    json.dump({"run": a.run, "verified": verified, "lookups": looked, "lookup_picks": picks},
              open(os.path.join(run_dir, "checks.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(trace, open(os.path.join(run_dir, "commit-trace.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0 if not problems else 5


if __name__ == "__main__":
    sys.exit(main())
