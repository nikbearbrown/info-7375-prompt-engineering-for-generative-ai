"""The controlled failure: B6, triggered on purpose (CONTROLLED-FAILURE.md).

    python3 scripts/controlled_failure.py trigger     # refuses unless §1 prediction is committed
    python3 scripts/controlled_failure.py recover     # the fixed rules, then a decision-by-decision diff

trigger: runs the agent on the DEV snapshot with the experience rule switched off (the v0.2
behaviour that produced B6 on 2026-10-21), then runs the independent check on that proposal.
recover: runs the same input with config/rules.json as committed (rule on), checks it, and prints
every decision that changed, for a person to review. Outputs go to evidence/controlled-failure/.
Neither step approves anything: the gate attempt is a separate command a person runs.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from optc import check, common, loop, tools  # noqa: E402

DOC = common.ROOT / "CONTROLLED-FAILURE.md"
OUTD = common.ROOT / "evidence" / "controlled-failure"
SNAP = "eval/evidence-snapshot-2026-12-20-v2.json"


def _git(*a) -> str:
    return subprocess.run(["git", *a], capture_output=True, text=True, cwd=common.ROOT).stdout.strip()


def prediction_committed() -> str | None:
    text = DOC.read_text()
    sec = text.split("<!-- PREDICTION START -->")[1].split("<!-- PREDICTION END -->")[0]
    if "SALONI-WRITES" in sec or len(sec.strip()) < 80:
        return None
    if _git("status", "--porcelain", "--", str(DOC)):
        return None
    return _git("log", "-1", "--format=%h %cI", "--", str(DOC)) or None


def _run(label: str, overrides: list[str]) -> dict:
    loop.main(["--snapshot", str(common.ROOT / SNAP), "--set", "dev", "--label", label, *sum((["--override", o] for o in overrides), [])])
    p = sorted((common.OUT / "proposals").glob(f"P-*-{label}.json"))[-1]
    prop = tools.read_json(p)
    vs = check.check(prop, persona=tools.read_json(common.CONFIG / "persona.json"))
    return {"proposal_file": str(p.relative_to(common.ROOT)), "proposal": prop, "violations": vs}


def _save(name: str, obj) -> None:
    OUTD.mkdir(parents=True, exist_ok=True)
    (OUTD / name).write_text(common.dumps(obj))


def trigger() -> int:
    pred = prediction_committed()
    if not pred:
        print("REFUSED: write your prediction in CONTROLLED-FAILURE.md §1 and commit it first.", file=sys.stderr)
        return 9
    print(f"prediction committed at {pred}")
    r = _run("cf-trigger", ["experience_rule=false"])
    naive = [f"{i['decision']:14} {i['title']}" for i in r["proposal"]["items"] if i["decision"] in ("apply", "network first")]
    print("\nNAIVE PATH (no independent check): these would reach the shortlist")
    print("\n".join("  " + x for x in naive))
    print(f"\nINDEPENDENT CHECK: {len(r['violations'])} violation(s)")
    for v in r["violations"]:
        print(f"  {v['code']} {v['uid']}: {v['why']}")
    _save("trigger.json", {"at": common.iso(), "prediction_commit": pred, "overrides": {"experience_rule": False},
                           "proposal_file": r["proposal_file"], "would_shortlist": naive, "violations": r["violations"]})
    print(f"\nnext (a person): python3 -m optc.gate show {r['proposal_file']} --by \"Saloni M\"")
    print("                 then try --decision approve; the gate should refuse with A5.")
    return 0 if r["violations"] else 10


def recover() -> int:
    t = json.loads((OUTD / "trigger.json").read_text())
    before = {i["uid"]: i for i in tools.read_json(common.ROOT / t["proposal_file"])["items"]}
    r = _run("cf-recover", [])
    after = {i["uid"]: i for i in r["proposal"]["items"]}
    diff = [{"uid": u, "title": after[u]["title"], "before": [before[u]["decision"], before[u]["reason"]],
             "after": [after[u]["decision"], after[u]["reason"]]}
            for u in after if (before[u]["decision"], before[u]["reason"]) != (after[u]["decision"], after[u]["reason"])]
    print(f"INDEPENDENT CHECK after recovery: {len(r['violations'])} violation(s)")
    print(f"{len(diff)} decision(s) changed (before -> after):")
    for d in diff:
        print(f"  {d['uid']:42} {d['before'][0]}/{d['before'][1]} -> {d['after'][0]}/{d['after'][1]}  {d['title']}")
    _save("recover.json", {"at": common.iso(), "rules_sha256": common.sha256_file(common.CONFIG / "rules.json"),
                           "proposal_file": r["proposal_file"], "violations": r["violations"], "changed": diff})
    print("\nnext (a person): review every changed line above against the posting, then write §5 of CONTROLLED-FAILURE.md.")
    return 0 if not r["violations"] else 11


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    sys.exit({"trigger": trigger, "recover": recover}.get(cmd, lambda: (print(__doc__), 2)[1])())
