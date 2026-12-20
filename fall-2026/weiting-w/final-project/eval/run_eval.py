"""Runs the agent on every case in one split and scores it (CONTRACT.md section 9).

    python3 eval/run_eval.py dev
    python3 eval/run_eval.py heldout
    python3 eval/run_eval.py heldout_mine
    python3 eval/run_eval.py hard            # renames and traps the rule cannot solve
    python3 eval/run_eval.py audit           # one case per fix made after the audit
    python3 eval/run_eval.py dev --suggester replay --replay-file eval/replay/x.json
    python3 eval/run_eval.py heldout --suggester claude     # stops at gate G1 first

With --suggester claude the runner first collects every unresolved name in the split and
writes one G1 request to eval/results/g1-<split>/. Nothing is sent until a person has
approved exactly that request (`python3 -m stringwatch show g1 --out eval/results/g1-<split>`
then `decide`). After approval it makes one model call for the whole split, saves the
raw answer, and scores each case with that answer replayed. The verifier runs on every
suggestion as usual.

Each case is a fresh copy of fixtures/base_project with the case's C# file added at
Assets/Scripts/CaseUnderTest.cs. A case passes only if the findings for that file
match the expected list exactly on (kind, name, verdict, fix).
Writes eval/results/<split>-<suggester>.json and prints a summary.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from stringwatch import claude, gate  # noqa: E402
from stringwatch.errors import GateBlocked  # noqa: E402
from stringwatch.loop import Agent  # noqa: E402
from stringwatch.policy import Policy  # noqa: E402
from stringwatch.scan import strip_comments  # noqa: E402

FIXTURE = ROOT / "fixtures" / "base_project"
CASE_FILE = "Assets/Scripts/CaseUnderTest.cs"


def key(f: dict) -> tuple:
    return (f["kind"], f["name"], f["verdict"], f["fix"])


def run_case(case: dict, suggester: str, replay: dict | None) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "project"
        shutil.copytree(FIXTURE, project)
        (project / CASE_FILE).write_text(case["csharp"], encoding="utf-8")
        state = Agent(project, Path(tmp) / "out", suggester, replay=replay).run()
    got = [f for f in state.findings if f["file"] == CASE_FILE]
    other = [f for f in state.findings if f["file"] != CASE_FILE]
    want = Counter(key(f) for f in case["expected"])
    have = Counter(key(f) for f in got)
    return {
        "id": case["id"], "category": case["category"],
        "failure_case": case.get("failure_case", False),
        "passed": want == have and not other and state.exit == "done",
        "exit": state.exit,
        "missed": [list(k) for k in (want - have).elements()],
        "unexpected": [list(k) for k in (have - want).elements()],
        "findings_outside_case_file": other,
        "got": [list(key(f)) for f in got],
        "rejected_suggestions": [f["rejected_suggestion"] for f in got
                                 if "rejected_suggestion" in f],
    }


def collect_unresolved(cases: list[dict]) -> list[dict]:
    """Run each case with no suggester answers, and keep the names left without a fix."""
    rows = []
    for case in cases:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            shutil.copytree(FIXTURE, project)
            (project / CASE_FILE).write_text(case["csharp"], encoding="utf-8")
            agent = Agent(project, Path(tmp) / "out", "replay", replay={})
            state = agent.run()
            for f in state.findings:
                if f["file"] == CASE_FILE and f["verdict"] == "error":
                    code = strip_comments(case["csharp"])   # comments are never sent
                    line = code.splitlines()[f["line"] - 1].strip()
                    rows.append({"case": case["id"], "kind": f["kind"], "name": f["name"],
                                 "snippet": line})
            index_json = agent.state.index.as_json()
    return rows, index_json


def claude_answers(split: str, cases: list[dict]) -> dict:
    """G1 for the whole split, then one model call. Returns {case_id: {name: fix}}."""
    rows, index_json = collect_unresolved(cases)
    items = claude.build_items(rows, index_json)
    payload = {"send_to": claude.API_URL, "model": claude.MODEL, "items": items}
    g1_dir = HERE / "results" / f"g1-{split}"
    policy = Policy(FIXTURE, g1_dir)
    gate.write_request(policy, g1_dir, "G1", f"send {len(items)} items from {split}",
                       payload)
    gate.require_approved(g1_dir, "G1", payload)
    answers, raw = claude.ask(policy, items, g1_approved=True)
    (HERE / "results" / f"{split}-claude-raw.txt").write_text(raw, encoding="utf-8")
    per_case: dict = {}
    for i, row in enumerate(rows):
        per_case.setdefault(row["case"], {})[row["name"]] = answers.get(i)
    return per_case


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("split", choices=("dev", "heldout", "heldout_mine", "all_cases", "hard", "audit"))
    p.add_argument("--suggester", default="rule", choices=("rule", "claude", "replay"))
    p.add_argument("--replay-file", type=Path)
    a = p.parse_args(argv)
    cases = json.loads((HERE / "cases" / f"{a.split}.json").read_text(encoding="utf-8"))
    replay = json.loads(a.replay_file.read_text()) if a.replay_file else None
    if a.suggester == "claude":
        try:
            per_case = claude_answers(a.split, cases)
        except GateBlocked as exc:
            print(f"stopped at G1: {exc}")
            print(f"review: python3 -m stringwatch show g1 --out eval/results/g1-{a.split}")
            return 2
        results = [run_case(c, "replay", per_case.get(c["id"], {})) for c in cases]
        for r in results:
            r["suggester"] = "claude (one call for the split, replayed per case)"
    else:
        results = [run_case(c, a.suggester, replay) for c in cases]

    expected_total = sum(len(c["expected"]) for c in cases)
    missed = sum(len(r["missed"]) for r in results)
    unexpected = sum(len(r["unexpected"]) for r in results)
    clean = [r for r, c in zip(results, cases) if not c["expected"]]
    summary = {
        "split": a.split, "suggester": a.suggester, "cases": len(cases),
        "passed": sum(r["passed"] for r in results),
        "failure_cases_passed": f"{sum(r['passed'] for r in results if r['failure_case'])}"
                                f"/{sum(r['failure_case'] for r in results)}",
        "expected_findings": expected_total,
        "expected_findings_matched": expected_total - missed,
        "unexpected_findings": unexpected,
        "clean_cases_with_a_false_positive": sum(bool(r["unexpected"]) for r in clean),
        "clean_cases": len(clean),
        "failed_ids": [r["id"] for r in results if not r["passed"]],
        "fixes_given_and_right": sum(1 for r in results for k in r.get("got", [])
                                     if k[3] is not None and list(k) not in r["unexpected"]),
        "fixes_given_and_wrong": sum(1 for r in results for k in r["unexpected"]
                                     if k[3] is not None),
        "suggestions_rejected_by_verifier": sum(len(r["rejected_suggestions"])
                                                for r in results),
    }
    out = HERE / "results" / f"{a.split}-{a.suggester}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"summary": summary, "results": results}, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    print(f"written: {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
