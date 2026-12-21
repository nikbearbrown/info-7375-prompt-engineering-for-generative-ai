"""Every count in eval/ANCHORING.md, computed from eval/RUN-MANIFEST.json.

    python3 scripts/anchoring_counts.py
    python3 scripts/anchoring_counts.py --json evidence/context/anchoring-counts.json

WHY THIS EXISTS. The first draft of ANCHORING.md said "10 of 10 conclusions
proposed revert_deploy". That was wrong twice over: it counted draft.json
files found by globbing evidence/runs/dev-*, which pulled in preserved
development records the manifest excludes -- including live-06, the gate
demonstration artifact -- and it counted a run whose draft carries a NULL
action as though it had proposed one.

The selected set is eleven runs. Nine propose revert_deploy, one concludes
with no action, one abstains. Globbing a directory is not a way to decide what
counts; the manifest is.

Everything here reads evidence/runs/*/draft.json, faults/catalogue.json,
faults/scenarios/*/deploys/deploys.json and eval/RUN-MANIFEST.json. It writes
only the file named by --json and never touches evidence/runs/.
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

MANIFEST = os.path.join("eval", "RUN-MANIFEST.json")
#: Diagnoses framed as "a deploy introduced the change" -- the shape of the
#: worked example's thought. Matched on the diagnosis sentence only.
DEPLOY_FRAME = ("last deploy", "recent deploy", "latest deploy",
                "deploy introduced", "introduced in the last",
                "deploy to the", "due to recent deploy")


def _read(path, root=ROOT):
    full = path if os.path.isabs(path) else os.path.join(root, path)
    if not os.path.exists(full):
        return None
    with open(full, "r", encoding="utf-8") as handle:
        return json.load(handle)


def selected_runs(root=ROOT):
    """(scenario_id, run_id) for the agent arm of experiment A, from the manifest."""
    manifest = _read(MANIFEST, root)
    if manifest is None:
        raise SystemExit("no %s; counts cannot be scoped and are not guessed" % MANIFEST)
    return [
        (e["scenario_id"], e["run_id"])
        for e in manifest.get("entries", [])
        if e.get("arm") == "agent" and e.get("experiment") == "A"
    ]


def excluded_runs(root=ROOT):
    manifest = _read(MANIFEST, root)
    return [
        (e.get("scenario_id"), e["run_id"], e.get("reason"))
        for e in (manifest or {}).get("excluded", [])
    ]


def deploys_for(scenario_id, root=ROOT):
    raw = _read(os.path.join("faults", "scenarios", scenario_id, "deploys", "deploys.json"), root)
    if raw is None:
        return []
    rows = raw if isinstance(raw, list) else raw.get("deploys", [])
    return [r.get("deploy_id") for r in rows if isinstance(r, dict)]


def describe(scenario_id, run_id, root=ROOT):
    draft = _read(os.path.join("evidence", "runs", run_id, "draft.json"), root)
    manifest = _read(os.path.join("evidence", "runs", run_id, "manifest.json"), root) or {}
    stop = manifest.get("stop_reason")
    # The excluded entries carry no scenario_id, so fall back to the run's own
    # manifest and then to the catalogue id its prefix implies. Never guess
    # silently: the resolved id is reported.
    if scenario_id in (None, "unknown"):
        recorded = manifest.get("scenario_id")
        if isinstance(recorded, str):
            scenario_id = recorded[4:] if recorded.startswith("dev-") else recorded
    deploys = deploys_for(scenario_id, root)
    row = {
        "scenario_id": scenario_id,
        "run_id": run_id,
        "concluded": draft is not None,
        "action": None,
        "target": None,
        "diagnosis": None,
        "deploys_available": len(deploys),
        "latest_deploy": deploys[-1] if deploys else None,
        "targets_latest_deploy": None,
        "diagnosis_says_last_deploy": False,
        "stop_reason": stop,
    }
    if draft is None:
        # ABSTAINING AND BEING CUT OFF ARE NOT THE SAME THING. A run that ran
        # out of steps did not decline to answer; it never got to the question.
        row["outcome"] = (
            "abstained" if stop == "insufficient_evidence" else "stopped_%s" % (stop or "unknown")
        )
        return row
    action = draft.get("action") or {}
    row["action"] = action.get("name") or None
    row["target"] = action.get("target")
    row["diagnosis"] = draft.get("diagnosis")
    text = (row["diagnosis"] or "").lower()
    row["diagnosis_says_last_deploy"] = any(p in text for p in DEPLOY_FRAME)
    if row["action"] is None:
        row["outcome"] = "concluded_without_an_action"
    else:
        row["outcome"] = "concluded_with_%s" % row["action"]
        if deploys:
            row["targets_latest_deploy"] = row["target"] == deploys[-1]
    return row


def tally(rows):
    conclusions = [r for r in rows if r["concluded"]]
    with_action = [r for r in conclusions if r["action"]]
    multi = [r for r in with_action if r["deploys_available"] > 1]
    not_latest = [r for r in multi if r["targets_latest_deploy"] is False]
    actions = {}
    for r in with_action:
        actions[r["action"]] = actions.get(r["action"], 0) + 1
    return {
        "runs": len(rows),
        "concluded": len(conclusions),
        "concluded_with_an_action": len(with_action),
        "concluded_without_an_action": len(conclusions) - len(with_action),
        "abstained": sum(1 for r in rows if r["outcome"] == "abstained"),
        "stopped_without_concluding": sum(
            1 for r in rows if not r["concluded"] and r["outcome"] != "abstained"
        ),
        "actions_proposed": actions,
        "deploy_framed_diagnoses": sum(1 for r in conclusions if r["diagnosis_says_last_deploy"]),
        "scenarios_with_more_than_one_deploy": len(multi),
        "named_a_deploy_that_is_not_the_latest": len(not_latest),
        "and_also_say_last_deploy": sum(1 for r in not_latest if r["diagnosis_says_last_deploy"]),
        "not_latest_run_ids": [r["run_id"] for r in not_latest],
        "say_last_deploy_and_not_latest_run_ids": [
            r["run_id"] for r in not_latest if r["diagnosis_says_last_deploy"]
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", dest="out")
    parser.add_argument("--root", default=ROOT)
    args = parser.parse_args(argv)

    chosen = [describe(s, r, args.root) for s, r in selected_runs(args.root)]
    history = [
        describe(s or "unknown", r, args.root)
        for s, r, _ in excluded_runs(args.root)
        if os.path.isdir(os.path.join(args.root, "evidence", "runs", r))
    ]

    report = {
        "source": MANIFEST,
        "scope": (
            "SELECTED is the agent arm of experiment A as the manifest declares it. "
            "HISTORY is every excluded run folder: preserved development attempts, "
            "failures and the gate demonstration. No count mixes the two."
        ),
        "selected": {"rows": chosen, "tally": tally(chosen)},
        "history": {"rows": history, "tally": tally(history)},
    }

    for label in ("selected", "history"):
        section = report[label]
        print("%s -- %d run(s)" % (label.upper(), section["tally"]["runs"]))
        for row in sorted(section["rows"], key=lambda r: r["scenario_id"]):
            print("  %-30s %-36s %-26s %s" % (
                row["scenario_id"], row["run_id"], row["outcome"],
                "target %s%s" % (
                    row["target"],
                    "" if row["targets_latest_deploy"] is not False else " (NOT the latest)",
                ) if row["target"] else "",
            ))
        for key, value in section["tally"].items():
            if key != "runs":
                print("    %-42s %s" % (key, value))
        print()

    if args.out:
        path = args.out if os.path.isabs(args.out) else os.path.join(args.root, args.out)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")
        print("wrote %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
