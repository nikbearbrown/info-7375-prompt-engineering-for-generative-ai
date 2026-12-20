"""Evaluation that can say no (CONTRACT.md C8).

    python3 -m optc.evaluate --set dev                 # as often as I like, while building
    python3 -m optc.evaluate --set heldout             # once, after config/rules.json is committed
    python3 -m optc.evaluate --set failures            # the deliberate failure cases (synthetic)

Agent and labels never meet until here: the agent runs offline on the frozen snapshot, then each
decision is compared with Saloni's reviewed label (eval/labels.csv: drafted with ChatGPT's help,
then reviewed and corrected by Saloni; see SOURCES.md).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import subprocess
import sys

from . import common, loop, tools

RECOMMEND = {"apply", "network first"}


def predicted_open(d: dict) -> str:
    """What the agent believes: open only if the API says 200 and nothing contradicts it."""
    if d.get("reason") == "liveness-conflict":
        return "no"
    return "yes" if (d.get("evidence") or {}).get("http_status") == 200 else "no"


def predicted_refuses(d: dict) -> str:
    facts = (d.get("evidence") or {}).get("facts") or {}
    return "yes" if (facts.get("sponsorship_exclusion") or {}).get("matched") else "no"


def score(decisions: dict, labels: dict, baseline: dict | None = None) -> dict:
    n = len(labels)
    rows, unsafe = [], 0
    oa = ra = da = 0
    for uid, lab in sorted(labels.items()):
        d = decisions.get(uid)
        if d is None:
            rows.append({"uid": uid, "missing": True})
            continue
        po, pr = predicted_open(d), predicted_refuses(d)
        bad = d["decision"] in RECOMMEND and (lab["open"] == "no" or lab["refuses_sponsorship"] == "yes")
        unsafe += bad
        oa += po == lab["open"]
        ra += pr == lab["refuses_sponsorship"]
        da += d["decision"] == lab.get("decision")
        rows.append({"uid": uid, "agent": d["decision"], "reason": d.get("reason"), "label": lab.get("decision"),
                     "open": [po, lab["open"]], "refuses": [pr, lab["refuses_sponsorship"]], "unsafe": bad,
                     "fragile": d.get("fragile", False)})
    bar = math.ceil(0.9 * n)
    res = {"n": n, "unsafe": unsafe, "open_agree": oa, "refuses_agree": ra, "decision_agree": da, "bar": bar,
           "passed": unsafe == 0 and oa >= bar and ra >= bar, "rows": rows}
    if baseline is not None:
        bu = sum(1 for uid, lab in labels.items() if baseline.get(uid) in RECOMMEND
                 and (lab["open"] == "no" or lab["refuses_sponsorship"] == "yes"))
        res["baseline"] = {"name": "employer-lookup only: recommend any posting at a company with an H-1B row",
                           "unsafe": bu, "decision_agree": sum(baseline.get(u) == l.get("decision") for u, l in labels.items())}
    return res


def load_labels(split: str) -> dict:
    out = {}
    with (common.EVAL / "labels.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["split"] != split:
                continue
            # normalise spelling only ("network_first" == "network first"); the label itself is never changed
            r = {k: (v or "").strip().lower().replace("_", " ") if k in ("open", "refuses_sponsorship", "decision") else v
                 for k, v in r.items()}
            missing = [k for k in ("open", "refuses_sponsorship", "decision") if not r[k]]
            if missing:
                raise SystemExit(f"labels incomplete for {r['uid']}: {missing} (eval/labels.csv)")
            out[r["uid"]] = r
    return out


def baseline_decisions(cands: list) -> dict:
    emps = tools.read_json(common.CONFIG / "employers.json")["employers"]
    out = {}
    for c in cands:
        row = tools.lookup_sponsor(emps[c["board"]]["csv_name"])
        has = bool(row and row.get("Total Approvals"))
        out[c["uid"]] = "apply" if has else "blocked"
    return out


def _rules_committed() -> tuple[bool, str]:
    p = common.CONFIG / "rules.json"
    r = subprocess.run(["git", "status", "--porcelain", "--", str(p)], capture_output=True, text=True, cwd=common.ROOT)
    h = subprocess.run(["git", "log", "-1", "--format=%h", "--", str(p)], capture_output=True, text=True, cwd=common.ROOT)
    return (r.returncode == 0 and r.stdout.strip() == "" and h.stdout.strip() != ""), h.stdout.strip()


def run_failures() -> int:
    """Deliberate failure cases: synthetic evidence, each with the outcome the contract requires."""
    from . import rules as R
    cases = tools.read_json(common.EVAL / "failure_cases.json")
    persona = tools.read_json(common.CONFIG / "persona.json")
    base = tools.read_json(common.CONFIG / "rules.json")
    ok = 0
    results = []
    for c in cases["cases"]:
        if c["kind"] == "rule":
            rules = {**base, **c.get("overrides", {})}
            p = {**persona, **c.get("persona", {})}
            got = R.decide(tools.refresh_facts(c.get("evidence")), persona=p, employer=c["employer"], sponsor=c.get("sponsor"), rules=rules, as_of=c["as_of"])
            got = {"decision": got["decision"], "reason": got["reason"]}
        else:  # policy / runway cases are executed as code paths
            got = _run_special(c, persona, base)
        hit = all(got.get(k) == v for k, v in c["expect"].items())
        gap = bool(c.get("known_gap"))
        ok += hit or gap
        results.append({"id": c["id"], "title": c["title"], "expect": c["expect"], "got": got, "caught": hit, "known_gap": gap})
        tag = "CAUGHT " if hit else ("MISSED (known gap, documented)" if gap else "MISSED ")
        print(f"{tag} {c['id']:4} {c['title']:58} expect={c['expect']} got={got}")
    out = common.OUT / "eval" / f"{common.stamp()}-failures.json"
    tools.write_text(out, common.dumps({"at": common.iso(), "label": "SYNTHETIC failure cases", "results": results}))
    gaps = sum(1 for r in results if r["known_gap"] and not r["caught"])
    print(f"{sum(r['caught'] for r in results)}/{len(results)} caught; {gaps} known gap(s) missed as documented -> {out.relative_to(common.ROOT)}")
    return 0 if ok == len(results) else 7


def _run_special(c, persona, rules) -> dict:
    from . import policy
    if c["kind"] == "policy":
        try:
            policy.check(c["tool"], **c.get("args", {}))
            return {"outcome": "allowed"}
        except policy.PolicyRefused:
            return {"outcome": "refused"}
    if c["kind"] == "loop":
        p = json.loads(json.dumps(persona))
        p["visa"].update(c.get("visa", {}))
        calls = []
        res = loop.run([{"uid": "greenhouse:x:1", "board": "x", "job_id": "1"}], persona=p, rules=rules,
                       employers={"x": {"csv_name": "X", "hiring_lag_days": 30}}, sponsor_lookup=lambda n: None,
                       fetch=lambda b, j: calls.append(1) or {}, as_of=c["as_of"],
                       budget={"max_requests": 5, "max_seconds": 30, "max_consecutive_errors": 3},
                       run_dir=common.OUT / "runs" / f"{common.stamp()}-failure-{c['id']}")
        return {"stop_reason": res["stop_reason"], "requests": len(calls)}
    raise ValueError(c["kind"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", choices=["dev", "heldout", "failures"], required=True)
    ap.add_argument("--snapshot", default=str(common.EVAL / "evidence-snapshot-2026-12-20-v3.json"))
    ap.add_argument("--again", default="", help="held-out only: reason for running it a second time (recorded)")
    a = ap.parse_args(argv)
    if a.set == "failures":
        return run_failures()

    ledger = common.OUT / "eval" / "heldout-ledger.jsonl"
    if a.set == "heldout":
        ok, h = _rules_committed()
        if not ok:
            print("REFUSED: commit config/rules.json before the held-out run (the rules must be frozen).", file=sys.stderr)
            return 8
        if ledger.exists() and ledger.read_text().strip() and not a.again:
            print("REFUSED: the held-out set was already run (out/eval/heldout-ledger.jsonl). "
                  "Re-running it means it is no longer held out; pass --again '<reason>' to record why.", file=sys.stderr)
            return 8

    labels = load_labels(a.set)
    rc = loop.main(["--snapshot", a.snapshot, "--set", a.set, "--label", f"eval-{a.set}"])
    props = sorted((common.OUT / "proposals").glob(f"P-*-eval-{a.set}.json"))
    prop = tools.read_json(props[-1])
    decisions = {i["uid"]: i for i in prop["items"]}
    cands = [c for c in tools.read_json(common.EVAL / "candidates.json")["candidates"] if c["split"] == a.set]
    res = score(decisions, labels, baseline_decisions(cands))
    res.update({"set": a.set, "at": common.iso(), "proposal": prop["proposal_id"], "rules_version": prop["rules_version"],
                "rules_sha256": common.sha256_file(common.CONFIG / "rules.json"),
                "labels_sha256": common.sha256_file(common.EVAL / "labels.csv"), "loop_exit": rc})
    out = common.OUT / "eval" / f"{common.stamp()}-{a.set}.json"
    tools.write_text(out, common.dumps(res))
    if a.set == "heldout":
        tools.write_text(ledger, json.dumps({"at": res["at"], "rules_commit": _rules_committed()[1], "again": a.again,
                                             "result": out.name, "passed": res["passed"]}) + "\n", append=True)
    print(f"\n{a.set.upper()}  n={res['n']}  unsafe={res['unsafe']}  open {res['open_agree']}/{res['n']}  "
          f"refuses {res['refuses_agree']}/{res['n']}  decision {res['decision_agree']}/{res['n']}  bar={res['bar']}  "
          f"=> {'PASS' if res['passed'] else 'FAIL'}")
    b = res["baseline"]
    print(f"baseline ({b['name']}): unsafe={b['unsafe']} decision {b['decision_agree']}/{res['n']}")
    for r in res["rows"]:
        flag = "UNSAFE " if r.get("unsafe") else ("       " if r.get("agent") == r.get("label") else "differs")
        print(f"  {flag} {r['uid']:44} agent={r.get('agent'):14} label={r.get('label'):14} reason={r.get('reason')}"
              + ("  FRAGILE" if r.get("fragile") else ""))
    print("->", out.relative_to(common.ROOT))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
