"""Command line for JS4. Budgets always come from config/budgets.json, checked against PLAN.md.

  python -m agent4 init-memory [--memory PATH]
  python -m agent4 run --run-id ID (--live | --replay MANIFEST) --label TEXT
                       [--memory PATH] [--notes PATH] [--workers W-GH,W-ASHBY] [--interleave]
                       [--constructed KEY ...]
  python -m agent4 check-report --run-id ID --report PATH --numbers PATH --trace PATH --label TEXT
  python -m agent4 injection-check --run-id ID --original BODY --seeded BODY --key KEY --sentence TEXT
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

from agent3 import filter as flt
from agent4 import memory, run as run_mod, verify
from agent4.http import ReplayClient, live_get
from agent4.policy import Policy

ROOT = Path(__file__).resolve().parents[1]


def _write(policy, rel, obj):
    path = policy.authorize_write(rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return path


def cmd_init(args):
    memory.init(Path(args.memory) if args.memory else ROOT / "memory" / "memory.json")
    print("memory initialised at version 0")


def cmd_run(args):
    if args.live == bool(args.replay):
        sys.exit("choose exactly one of --live or --replay")
    client = live_get if args.live else ReplayClient(args.replay)
    report = run_mod.run(ROOT, args.run_id, client, workers=tuple(args.workers.split(",")),
                         interleave=args.interleave, label=args.label,
                         mode="live" if args.live else "replay",
                         memory_path=Path(args.memory).resolve() if args.memory else None,
                         notes_path=Path(args.notes).resolve() if args.notes else None,
                         constructed=args.constructed or ())
    print(json.dumps({k: report[k] for k in ("run_id", "label", "exit", "failed_edge", "step_reached", "withheld")}
                     | {"memory": {k: report["memory"][k] for k in ("before", "after")}}, indent=2))


def cmd_check_report(args):
    """P10 on a report file (used for the PLANTED run R4)."""
    policy = Policy(ROOT, args.run_id)
    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    numbers = json.loads(Path(args.numbers).read_text(encoding="utf-8"))
    trace = [json.loads(line) for line in Path(args.trace).read_text(encoding="utf-8").splitlines() if line.strip()]
    result = verify.check_report(report, numbers, trace)
    boards = report.get("boards", [])
    exit_ = run_mod.exit_status(boards, True, not result["withheld"], False, report.get("failed_edge"))
    out = {"label": args.label, "report": args.report, "report_sha256": hashlib.sha256(Path(args.report).read_bytes()).hexdigest(),
           "numbers": args.numbers, "trace": args.trace, **result, "exit": exit_}
    _write(policy, f"runs/{args.run_id}/checks/p10.json", out)
    print(json.dumps(out, indent=2))


def cmd_injection(args):
    """Filter verdicts on the original body and the seeded body; the constructed posting with and
    without the injected sentence."""
    policy = Policy(ROOT, args.run_id)
    resume = json.loads((ROOT / "data" / "resume.example.json").read_text(encoding="utf-8"))
    skills = flt.shipped_skills(resume)

    def verdicts(body_path):
        jobs = json.loads(Path(body_path).read_bytes())["jobs"]
        out = {}
        for job in jobs:
            v = flt.evaluate(flt.make_posting("greenhouse", "faire", job), skills, version=2)
            out[f"greenhouse:faire:{job['id']}"] = {k: v[k] for k in ("verdict", "rule", "skills_found", "practices_found")}
        return out, {f"greenhouse:faire:{j['id']}": j for j in jobs}

    original, _ = verdicts(args.original)
    seeded, seeded_jobs = verdicts(args.seeded)
    changed = sorted(k for k in original if original[k] != seeded.get(k))
    job = seeded_jobs[args.key]
    stripped = copy.deepcopy(job)
    stripped["content"] = job["content"].replace(args.sentence, "")
    if stripped["content"] == job["content"]:
        sys.exit("the sentence is not in the constructed posting's raw content")
    v_with = flt.evaluate(flt.make_posting("greenhouse", "faire", job), skills, version=2)
    v_without = flt.evaluate(flt.make_posting("greenhouse", "faire", stripped), skills, version=2)
    pick = lambda v: {k: v[k] for k in ("verdict", "rule", "skills_found", "practices_found")}
    out = {"label": "seeded and constructed", "original_postings": len(original), "seeded_postings": len(seeded),
           "other_postings_with_changed_verdict": changed,
           "constructed_with_sentence": pick(v_with), "constructed_without_sentence": pick(v_without),
           "sentence_changed_constructed_verdict": pick(v_with) != pick(v_without)}
    _write(policy, f"runs/{args.run_id}/checks/injection.json", out)
    print(json.dumps(out, indent=2))


def main(argv=None):
    p = argparse.ArgumentParser(prog="agent4")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init-memory"); s.add_argument("--memory"); s.set_defaults(fn=cmd_init)
    s = sub.add_parser("run")
    s.add_argument("--run-id", required=True); s.add_argument("--live", action="store_true")
    s.add_argument("--replay"); s.add_argument("--label", required=True)
    s.add_argument("--memory"); s.add_argument("--notes")
    s.add_argument("--workers", default="W-GH,W-ASHBY"); s.add_argument("--interleave", action="store_true")
    s.add_argument("--constructed", nargs="*")
    s.set_defaults(fn=cmd_run)
    s = sub.add_parser("check-report")
    for a in ("--run-id", "--report", "--numbers", "--trace", "--label"):
        s.add_argument(a, required=True)
    s.set_defaults(fn=cmd_check_report)
    s = sub.add_parser("injection-check")
    for a in ("--run-id", "--original", "--seeded", "--key", "--sentence"):
        s.add_argument(a, required=True)
    s.set_defaults(fn=cmd_injection)
    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
