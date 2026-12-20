"""Run the gate on a set of synthetic eval events and compare with their labels.

    python3 -m agent.eval_events eval/held_out
    python3 -m agent.eval_events eval/development --no-write

All events of a set form one snapshot. Liveness started at STARTED_AT; the gate runs at NOW (both SEEDED,
the clock the events were labelled for). A case passes only if outcome, reason and flags all equal the
labels. Event files are read, never changed. Writes <set>/results.json and <set>/results_report.md,
unless --no-write is given. Before the run, it checks FROZEN.sha256 if the set has one, and refuses to run
on a changed file.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from agent import evidence, gate

STARTED_AT = "2026-12-01T09:00:00Z"
NOW = "2026-12-01T12:00:00Z"
EVENT_GLOB = "[A-Z][0-9][0-9]_*.json"


def load_events(set_dir: Path) -> list[tuple[str, dict]]:
    return [(p.name, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(Path(set_dir).glob(EVENT_GLOB))]


def check_frozen(set_dir: Path) -> dict | None:
    manifest = Path(set_dir) / "FROZEN.sha256"
    if not manifest.is_file():
        return None
    frozen = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        sha, name = line.split("  ", 1)
        frozen[name] = sha
    actual = {n: hashlib.sha256((Path(set_dir) / n).read_bytes()).hexdigest() for n, _ in load_events(set_dir)}
    if actual != frozen:
        raise SystemExit(f"{manifest}: event files differ from the frozen hashes; refusing to evaluate")
    return {"manifest": str(manifest), "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "files_verified": len(frozen)}


def snapshot(events: list[dict]) -> evidence.Snapshot:
    posts = [{"board": e["board"], "ats": "lever" if e["board"] == "spotify" else "greenhouse", "id": e["id"],
              "title": e["title"], "url": e["url"], "labels": e["labels"],
              "liveness": {"status": e["liveness"],
                           "checked_at": STARTED_AT if e["liveness"] in ("live", "gone") else None},
              "text": e["text"], "location": "Synthetic", "score": 60, "synthetic": True} for e in events]
    return evidence.Snapshot(postings=posts, started_at=STARTED_AT, files={"eval/SYNTHETIC": "0" * 64},
                             root=None, synthetic=True)


def evaluate(set_dir: Path) -> dict:
    frozen = check_frozen(set_dir)
    events = load_events(set_dir)
    records = {(r["board"], r["id"]): r for r in gate.evaluate_all(snapshot([e for _, e in events]), NOW)}
    cases = []
    for name, e in events:
        r = records[(e["board"], e["id"])]
        expected = {"outcome": e["expected_outcome"], "reason": e["reason"], "flags": e["expected_flags"]}
        actual = {"outcome": r["outcome"], "reason": r["reason"], "flags": r["flags"]}
        cases.append({"event_id": e["event_id"], "file": name, "title": e["title"], "board": e["board"],
                      "expected": expected, "actual": actual, "pass": expected == actual,
                      "first_failing_checks": r["failing"], "text_screen": r["text_screen"], "label_note": e["note"]})
    passed = sum(c["pass"] for c in cases)
    return {"set": str(set_dir), "clock": {"liveness_started_at": STARTED_AT, "gate_now": NOW, "kind": "SEEDED"},
            "frozen_check": frozen, "total": len(cases), "passed": passed, "failed": len(cases) - passed,
            "cases": cases}


def report_md(res: dict) -> str:
    lines = [f"# Evaluation results: `{res['set']}`", "",
             f"- Clock (SEEDED, the clock the labels were written for): liveness started "
             f"`{res['clock']['liveness_started_at']}`, gate run `{res['clock']['gate_now']}`",
             f"- Frozen check: " + (f"{res['frozen_check']['files_verified']} files match `FROZEN.sha256` "
                                    f"(sha256 `{res['frozen_check']['manifest_sha256'][:16]}…`)"
                                    if res["frozen_check"] else "no FROZEN.sha256"),
             f"- Command: `python3 -m agent.eval_events {res['set']}`",
             f"- **Result: {res['passed']}/{res['total']} passed, {res['failed']} failed**", "",
             "A case passes only if outcome, reason and flags all match the label. Labels and cases were not "
             "changed for this run.", "",
             "| Event | Title | Expected | Actual | Result |", "|---|---|---|---|---|"]
    fmt = lambda x: f"{x['outcome']} `{x['reason']}`" + (f" [{', '.join(x['flags'])}]" if x["flags"] else "")
    for c in res["cases"]:
        lines.append(f"| {c['event_id']} | {c['title']} | {fmt(c['expected'])} | {fmt(c['actual'])} | "
                     f"{'PASS' if c['pass'] else '**FAIL**'} |")
    fails = [c for c in res["cases"] if not c["pass"]]
    lines += ["", "## Failures", ""]
    if not fails:
        lines.append("None. Every held-out case matched its frozen label on the first run.")
    for c in fails:
        lines += [f"### {c['event_id']} ({c['file']})", "",
                  f"- Expected: {fmt(c['expected'])}", f"- Gate returned: {fmt(c['actual'])}",
                  f"- Failing checks in order: {c['first_failing_checks']}", f"- Text screen: {c['text_screen']}",
                  f"- Label note: {c['label_note']}", ""]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    write = "--no-write" not in args
    dirs = [a for a in args if a != "--no-write"]
    if len(dirs) != 1:
        print("usage: python3 -m agent.eval_events <set dir> [--no-write]", file=sys.stderr)
        return 2
    set_dir = Path(dirs[0])
    res = evaluate(set_dir)
    if write:
        (set_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (set_dir / "results_report.md").write_text(report_md(res), encoding="utf-8")
    for c in res["cases"]:
        print(f"{c['event_id']}  {'PASS' if c['pass'] else 'FAIL'}  expected {c['expected']}  actual {c['actual']}")
    print(f"{res['passed']}/{res['total']} passed")
    return 0 if res["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
