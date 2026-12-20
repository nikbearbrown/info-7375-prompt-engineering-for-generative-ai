"""Read-only checks of the evaluation build of 2026-12-13 (L01-L19 added), against my approved list and git HEAD.

Standard library only; it does not import evaluation_set.py. Each line is PASS, FAIL or INFO; exit 1 on any FAIL.
    python3 verify_build.py
Written by Claude Code on 2026-12-13.
"""
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JS5 = HERE.parent.parent
YASH = JS5.parent
REL = "fall-2026/yash-s/js5-gate-register-run"
RUN = "js5-live-2026-12-12"
DAY2 = "js4-plan-evidence-memory/runs/day2-2026-12-06/anthropic/raw-greenhouse-anthropic-attempt1-http200.json"
APPROVED = [  # the list I approved on 2026-12-13, in order
    ("live-proposed", "anthropic:5254364008"), ("live-proposed", "anthropic:5459191008"), ("live-proposed", "anthropic:5462966008"),
    ("live-proposed", "anthropic:5463598008"), ("live-proposed", "openai:01091aed-427d-4e10-8cdb-fb500cf55bb9"),
    ("live-escalated", "openai:4f2d9849-ad00-48d5-a22f-0cb943723999"),
    ("live-skipped", "anthropic:5496219008"), ("live-skipped", "anthropic:5502942008"), ("live-skipped", "anthropic:5498570008"),
    ("live-skipped", "anthropic:5390890008"), ("live-skipped", "anthropic:5432583008"),
    *[("live-dead", f"anthropic:{p}") for p in ("5413374008", "5421566008", "5415537008", "5286348008", "5375376008",
                                                 "5484144008", "5471539008", "5454142008")],
]
results = []


def check(ok, text):
    results.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + text)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def head(path):
    return subprocess.run(["git", "show", f"HEAD:{REL}/{path}"], cwd=JS5, capture_output=True).stdout


csv_now = (JS5 / "evaluation" / "expected.csv").read_bytes()
csv_head = head("evaluation/expected.csv")
cases = json.loads((JS5 / "evaluation" / "cases.json").read_text(encoding="utf-8"))["cases"]
cases_head = json.loads(head("evaluation/cases.json"))["cases"]
rows = list(csv.DictReader(io.StringIO(csv_now.decode("utf-8"), newline="")))
rows_head = list(csv.DictReader(io.StringIO(csv_head.decode("utf-8"), newline="")))

# counts and IDs
ids = [f"H{i:02d}" for i in range(1, 29)] + [f"S{i:02d}" for i in range(1, 7)] + [f"L{i:02d}" for i in range(1, 20)]
check(len(cases) == 53 and [c["case_id"] for c in cases] == ids, f"cases.json: exactly 53 cases, H01-H28, S01-S06, L01-L19 in order")
check([r["case_id"] for r in rows] == ids, "expected.csv: the same 53 case IDs, in the same order")
pids = [c["key"].split(":", 1)[1] for c in cases]
check(len(set(pids)) == 53, f"no duplicate posting IDs ({len(set(pids))} distinct of {len(pids)})")
check(all(r["key"] == c["key"] and r["title_untrusted"] == c["title_untrusted"] for r, c in zip(rows, cases)),
      "expected.csv's key and title match cases.json for every row")

# my 34 rows, unchanged
check(len(rows_head) == 34 and csv_now.startswith(csv_head), f"expected.csv starts with HEAD's {len(csv_head)} bytes exactly (my 34 rows untouched)")
check(b"\r" not in csv_now and csv_now.endswith(b"\n"), "expected.csv: LF line endings only, final newline")
check(cases[:34] == cases_head, "cases.json: the first 34 cases equal HEAD's, field for field")
check(all(r["expected"] in ("propose", "skip", "escalate") and r["my_reason"].strip() for r in rows[:34]),
      "H01-S06: every label and reason still present")
check(all(r["expected"] == "" and r["my_reason"] == "" for r in rows[34:]), "L01-L19: expected and my_reason blank (left for me)")
blank = [r["case_id"] for r in rows if not r["expected"].strip()]
check(blank == ids[34:], f"only L01-L19 have blank labels ({len(blank)} blank)")

# the LIVE cases match my approved list, with verified sources
live = cases[34:]
check([(c["kind"], c["key"]) for c in live] == APPROVED, "L01-L19: kinds and postings exactly as I approved, in order")
check(all(c["label"] == "LIVE" for c in live), "L01-L19: labeled LIVE")
prop = json.loads((JS5 / "proposals" / f"prop-{RUN}.json").read_text(encoding="utf-8"))
items = {it["key"]: it for it in prop["items"]}
pre = {p["key"]: p for p in prop["pre_review"]}
fresh = {}
for b, s in prop["sources"].items():
    raw = (JS5 / s["raw_file"]).read_bytes()
    fresh[b] = (json.loads(raw), sha(raw) == s["raw_sha256"], f"{REL.split('/')[-1]}/{s['raw_file']}", s["raw_sha256"])
lookups = {x["key"]: x for x in json.loads((JS5 / "runs" / RUN / "anthropic" / "lookups.json").read_text())["lookups"]}
day2_raw = (YASH / DAY2).read_bytes()
day2 = json.loads(day2_raw)
for c in live:
    b, pid = c["key"].split(":", 1)
    i = int(re.fullmatch(r"jobs\[(\d+)\]", c["source"]["json_path"]).group(1))
    if c["kind"] != "live-dead":
        doc, ok_sha, f, s = fresh[b]
        where = {"live-proposed": c["key"] in items and items[c["key"]]["batch"] == 2,
                 "live-escalated": pre.get(c["key"], {}).get("outcome") == "escalate",
                 "live-skipped": pre.get(c["key"], {}).get("outcome") == "skip"}[c["kind"]]
        ok = (ok_sha and c["source"]["file"] == f and c["source"]["raw_sha256"] == s and str(doc["jobs"][i]["id"]) == pid
              and c["liveness"] == {"listed": True} and where)
        check(ok, f"{c['case_id']} {c['kind']:<14} {c['key']}: in the fresh listing at {c['source']['json_path']}, sha256 verified, "
                  f"{'batch 2 of the proposal' if c['kind'] == 'live-proposed' else 'outcome in pre_review'}")
    else:
        rec = lookups[c["key"]]
        ev = (JS5 / "runs" / RUN / "anthropic" / rec["raw_file"]).read_bytes()
        lv = c["liveness"]
        ok = (rec["role"] == "not_listed" and rec["status"] == 404 and json.loads(ev).get("status") == 404
              and sha(ev) == rec["raw_sha256"] == lv["evidence_sha256"] and lv["listed"] is False and lv["lookup_status"] == 404
              and lv["observed"] == "2026-12-12" and (YASH / lv["evidence"]).is_file()
              and not any(str(j["id"]) == pid for j in fresh["anthropic"][0]["jobs"])
              and c["source"]["file"] == DAY2 and c["source"]["raw_sha256"] == sha(day2_raw) and str(day2["jobs"][i]["id"]) == pid)
        check(ok, f"{c['case_id']} {c['kind']:<14} {c['key']}: 404 file verified ({rec['raw_file']}), not in the fresh listing, "
                  f"text at JS4 Day 2 {c['source']['json_path']}")

print(f"\n{sum(results)} PASS, {len(results) - sum(results)} FAIL")
sys.exit(0 if all(results) else 1)
