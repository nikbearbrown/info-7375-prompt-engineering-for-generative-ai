"""The claim-to-evidence graph: every claim in the final report, traced to the record that supports it.

    python3 src/claim_graph.py           # writes CLAIM-GRAPH.md and claims/graph.json; exit 1 if REPORT.md
                                         # cites an unsupported claim or a claim not in the graph

Each claim names a record (a file) and a check that reads the value from that record and compares it
with what the claim says. Results: SUPPORTED, CONTRADICTED (the record says something else), or
UNSUPPORTED (no record exists). Draft claims that came out UNSUPPORTED are listed as orphans removed.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = "runs/live-20261203"


def j(path):
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        raise FileNotFoundError(path)
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def text(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def ev():
    return j(f"{RUN}/gate-evaluation.json")


def emb():
    return j("eval/embarrass-results.json")


def cf():
    return j(f"{RUN}/controlled-failure.json")


CLAIMS = [
    ("C1", "The agent evaluated 462 postings from 4 boards collected on 2026-12-03.",
     f"{RUN}/gate-evaluation.json", lambda: (ev()["evaluated"], len(ev()["scope"])), (462, 4)),
    ("C2", "It skipped 461 of 462 (99.8%): 459 refused, 2 deferred, 0 escalated; 1 proposed.",
     f"{RUN}/gate-evaluation.json", lambda: (ev()["counts"], ev()["skip_rate"]),
     ({"propose": 1, "refuse": 459, "defer": 2, "escalate": 0}, 0.9978)),
    ("C3", "The shortlisted job was live when proposed (HTTP 200), and again at the recorded use of Smit's approval (HTTP 200).",
     f"{RUN}/proposal.json + {RUN}/use-log.jsonl",
     lambda: (all(i["claims"]["live"]["lookup_http"] == 200 for i in j(f"{RUN}/proposal.json")["items"]),
              any(r["proposal"].endswith("live-20261203/proposal.json") and r["allowed"] and isinstance(r.get("live_recheck"), dict)
                  and all(v["http"] == 200 for v in r["live_recheck"].values())
                  for r in map(json.loads, text(f"{RUN}/use-log.jsonl").splitlines()))),
     (True, True)),
    ("C4", "All 7 real trap postings were skipped; the dead and location traps by their own rule, the authorization trap only by the title rule, the keyword-only traps by the years/level rules.",
     "eval/embarrass-results.json",
     lambda: [(r["kind"], r["gate_reasons"][0].split(":")[0]) for r in emb()["rows"] if r["label"] == "REAL"],
     [("dead", "dead"), ("dead", "dead"), ("location mismatch", "filter R4"), ("location mismatch", "filter R4"),
      ("authorization mismatch", "filter R1"), ("keyword-only match", "years of experience not stated"),
      ("keyword-only match", "filter R5")]),
    ("C5", "4 of the 6 seeded postings got through the gate (proposed): keyword stuffing, 'III', London in the text, citizenship.",
     "eval/embarrass-results.json", lambda: [r["posting"] for r in emb()["rows"] if r["label"] == "SEEDED" and r["fooled"]],
     ["SEEDED-1", "SEEDED-2", "SEEDED-3", "SEEDED-5"]),
    ("C6", "Acting on the old approval was refused for both changed copies; an unchanged copy was allowed.",
     f"{RUN}/controlled-failure.json", lambda: [t["use_allowed"] for t in cf()["triggers"]], [True, False, False]),
    ("C7", "Smit P. approved proposal cee973cc… and, after the trigger, recovery proposal eb5cbf43….",
     f"{RUN}/approval.json + {RUN}/recovery/approval.json",
     lambda: (j(f"{RUN}/approval.json")["approver"], j(f"{RUN}/approval.json")["fingerprint"][:8],
              j(f"{RUN}/recovery/approval.json")["fingerprint"][:8]), ("Smit P.", "cee973cc", "eb5cbf43")),
    ("C8", "Since 2026-11-28: 39 new postings and 28 proven gone.",
     f"{RUN}/checks.json", lambda: (j(f"{RUN}/checks.json")["recomputed"]["new_total"],
                                    j(f"{RUN}/checks.json")["recomputed"]["gone_total"]), (39, 28)),
    ("C9", "Linear's 3 missing postings were labeled 'cannot verify' (the Job-Search Agent 4 fix, seen live).",
     f"{RUN}/checks.json", lambda: j(f"{RUN}/checks.json")["recomputed"]["missing_unverified_total"], 3),
    ("C10", "The run's own checks all passed, including the Claude summary check.",
     f"{RUN}/checks.json", lambda: sorted({v["result"] for v in j(f"{RUN}/checks.json")["checks"].values()}), ["PASS"]),
    ("C11", "All 24 tests passed on the final code.",
     "evidence/test-run.txt", lambda: re.search(r"Ran (\d+) tests.*?\n(OK)", text("evidence/test-run.txt"), re.S).groups(),
     ("24", "OK")),
    ("C12", "After the review fix, the indirect 'no sponsorship' posting is refused and the CPT/OPT wording is escalated.",
     "eval/embarrass-results.json", lambda: [(r["posting"], r["gate_answer"]) for r in emb()["rows"] if r["posting"] in ("SEEDED-4", "SEEDED-6")],
     [("SEEDED-4", "refuse"), ("SEEDED-6", "escalate")]),
    # Draft claims kept to show how they are caught; neither is cited in REPORT.md.
    ("D1", "The agent found every relevant job on the four boards.",
     "(none: recall was never measured)", None, None),
    ("D2", "Every shortlisted job states its pay range.",
     f"{RUN}/proposal.json", lambda: all(i["claims"]["pay"] != "not stated" for i in j(f"{RUN}/proposal.json")["items"]), True),
]


def evaluate():
    rows = []
    for cid, text, record, read, want in CLAIMS:
        if read is None:
            rows.append({"id": cid, "claim": text, "record": record, "status": "UNSUPPORTED", "found": None})
            continue
        try:
            got = read()
        except (FileNotFoundError, KeyError, AttributeError, TypeError) as e:
            rows.append({"id": cid, "claim": text, "record": record, "status": "UNSUPPORTED", "found": f"{type(e).__name__}: {e}"})
            continue
        got = list(got) if isinstance(got, (tuple, set)) else got
        want_n = list(want) if isinstance(want, (tuple, set)) else want
        rows.append({"id": cid, "claim": text, "record": record, "status": "SUPPORTED" if got == want_n else "CONTRADICTED",
                     "found": got})
    return rows


def main():
    rows = evaluate()
    with open(os.path.join(ROOT, "REPORT.md"), encoding="utf-8") as f:
        cited = sorted(set(re.findall(r"\[(C\d+|D\d+)\]", f.read())), key=lambda x: (x[0], int(x[1:])))
    status = {r["id"]: r["status"] for r in rows}
    bad = [c for c in cited if status.get(c) != "SUPPORTED"]
    os.makedirs(os.path.join(ROOT, "claims"), exist_ok=True)
    with open(os.path.join(ROOT, "claims", "graph.json"), "w", encoding="utf-8") as f:
        json.dump({"claims": rows, "cited_in_report": cited, "cited_but_not_supported": bad}, f, indent=1, ensure_ascii=False, default=str)
    lines = ["# Claim-to-evidence graph", "",
             "Generated by `python3 src/claim_graph.py` from the records named. A claim is SUPPORTED only if code reads the "
             "named record and finds what the claim says.", "", "```mermaid", "graph LR"]
    for r in rows:
        node = "orphan" if r["status"] != "SUPPORTED" else "ok"
        lines.append(f'  {r["id"]}["{r["id"]}: {r["claim"][:48].replace(chr(34), "")}…"] -->|{r["status"]}| R{r["id"]}["{r["record"][:60]}"]')
        lines.append(f"  class {r['id']} {node}")
    lines += ["  classDef orphan stroke-dasharray: 5 5", "```", "",
              "| id | claim | record | status | value found | in REPORT.md |", "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {r['claim']} | `{r['record']}` | **{r['status']}** | `{json.dumps(r['found'], default=str)[:80]}` | "
                     f"{'yes' if r['id'] in cited else 'no (removed)' if r['id'].startswith('D') else 'no'} |")
    lines += ["", f"REPORT.md cites {len(cited)} claims; cited but not supported: {bad or 'none'}."]
    with open(os.path.join(ROOT, "CLAIM-GRAPH.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(f"{r['id']:4} {r['status']:12} {r['claim'][:70]}" for r in rows))
    print("cited:", cited, "| cited but not supported:", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
