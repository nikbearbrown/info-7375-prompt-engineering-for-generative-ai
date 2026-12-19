#!/usr/bin/env python3
"""Two reporting defects in the FROZEN harness, corrected beside the originals.

Ashwin found both on 2026-12-19, reading the held-out reports against the run
manifests. Neither can be fixed in place: `eval/harness.py` is inside
freeze-1-2026-12-18, and editing it would break the comparability between the
development and held-out reports that the freeze exists to create.

So this module does not touch the frozen harness and does not overwrite a
report. It reads a preserved report, corrects exactly two fields, and writes a
`-corrected.json` companion next to it. The originals stay as emitted, because
a report someone has edited is not a measurement.

The proposed in-place fix is written up as C-023 and applies only once the
freeze is deliberately lifted and every report re-emitted together.

---------------------------------------------------------------------------
DEFECT 1 -- rule D4 is applied before checking that an answer exists
---------------------------------------------------------------------------

`eval/RUBRIC.md` D4 says:

    "a CONFIDENT ANSWER on an `answerable: false` scenario is `incorrect`, by
     definition, and the harness applies that in code."

The precondition is a confident answer. `score_diagnosis` checks in this order:

    no_run -> parse_failure -> abstained -> answerable is False -> no_answer

so the fourth branch returns `incorrect` for ANY non-abstaining run on an
unanswerable scenario, including one that produced no diagnosis at all. The
`no_answer` branch added by C-021 sits below it and is unreachable in that
case.

Observed: `held2-exhausted-connection-pool-03-a1` and `held2-gc-pause-02-b1`
both stopped `tool_error` with `proposal_id: null` and no `draft.json`. Both
were reported as `incorrect`, with the reason "a confident answer on an
answerable:false scenario". There was no answer, confident or otherwise.

This is the code misapplying the rubric, not the rubric being wrong. The
rubric text needs no change.

Why it did not show in development: the bug only bites when a run has no
diagnosis AND the scenario is `answerable: false`. Development's two
`no_answer` runs were both on answerable scenarios, where the order of the two
branches does not matter. Held-out has three unanswerable scenarios and two of
the three tool_errors landed on them.

Severity: it converts "the run never answered" into "the run answered and was
wrong". That inflates the incorrect count and, worse, describes the agent as
confidently wrong when it in fact produced nothing -- the one direction of
error this project exists to avoid.

---------------------------------------------------------------------------
DEFECT 2 -- live_model_calls and adapters_that_served ignore the split
---------------------------------------------------------------------------

`evaluate_arm` filters per scenario at line 1702:

    run = runs_by_scenario.get(scenario["scenario_id"])

but the `model` block at lines 1853 and 1856 iterates the WHOLE index:

    sum(run.get("runtime_model_calls") or 0 for run in runs_by_scenario.values())

`runs_by_scenario` holds every agent run on disk for the experiment, all
eighteen scenarios, not the split's seven or eleven. So both the development
and the held-out report print the same combined total:

    experiment A   reported 108  = 66 development + 42 held-out
    experiment B   reported 102  = 61 development + 41 held-out

Every other field in the arm -- `scenarios_in_set`, `runs_found`,
`per_scenario`, all three numbers -- is correctly split-filtered. Only these
two leak.

Severity: lower than defect 1. No score is affected and no scenario is
miscounted; the figure is provenance, not a result. But it is a number in a
submitted report that is wrong by a factor of two and a half, and before the
held-out runs existed the development report said 66, so the figure silently
changed meaning when attempt 2 landed.

Usage
    python3 -m eval.report_correction results/held-out-A.json
    python3 -m eval.report_correction --all
    python3 -m eval.report_correction --all --check   # exit 1 if a copy is stale
"""
from __future__ import annotations

import argparse
import copy
import glob
import json
from pathlib import Path
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: The marker the frozen harness writes when it applies D4.
D4_MARKER = "rubric D4"


def run_folder_for(run_id):
    return os.path.join(ROOT, "evidence", "runs", run_id)


def run_produced_a_diagnosis(run_id):
    """Did this run actually produce a diagnosis? Read from the run folder.

    Deliberately reads the preserved run folder rather than the report: the
    report is what is being corrected, so trusting its own account of the run
    would be circular. `draft.json` is what the loop writes when it concludes
    (C-002); `proposal_id` in the manifest is null when it did not.
    """
    folder = run_folder_for(run_id)
    draft_path = os.path.join(folder, "draft.json")
    if os.path.isfile(draft_path):
        try:
            draft = json.loads(Path(draft_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None  # unreadable: say so rather than guess
        text = draft.get("diagnosis")
        return bool(isinstance(text, str) and text.strip())
    manifest_path = os.path.join(folder, "manifest.json")
    if not os.path.isfile(manifest_path):
        return None
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    return manifest.get("proposal_id") is not None


def correct_diagnosis(entry):
    """Defect 1, for one per-scenario entry. Returns (entry, changed)."""
    diagnosis = entry.get("diagnosis") or {}
    if diagnosis.get("outcome") != "incorrect":
        return entry, False
    if D4_MARKER not in str(diagnosis.get("decided_by", "")):
        return entry, False
    answered = run_produced_a_diagnosis(entry.get("run_id") or "")
    if answered is not False:
        # True, or unknown. A correction that fires when it cannot tell is a
        # second defect, not a fix.
        return entry, False
    fixed = copy.deepcopy(entry)
    fixed["diagnosis"] = {
        "outcome": "no_answer",
        "decided_by": "code (the run produced no diagnosis; stop_reason=%s) "
                      "[C-023 correction: the frozen harness reported this as "
                      "'incorrect' under rule D4, which requires a confident "
                      "answer. There was none.]" % entry.get("stop_reason"),
        "abstained": False,
        "stop_reason": entry.get("stop_reason"),
        "diagnosis": None,
        "true_cause": diagnosis.get("true_cause"),
        "corrected_from": {
            "outcome": diagnosis.get("outcome"),
            "decided_by": diagnosis.get("decided_by"),
        },
    }
    return fixed, True


def live_calls_for(entries):
    """Defect 2: sum runtime_model_calls over THIS report's runs only."""
    total, unknown = 0, []
    for entry in entries:
        run_id = entry.get("run_id")
        if not run_id:
            continue
        manifest_path = os.path.join(run_folder_for(run_id), "manifest.json")
        if not os.path.isfile(manifest_path):
            unknown.append(run_id)
            continue
        total += json.loads(Path(manifest_path).read_text(encoding="utf-8")).get("runtime_model_calls") or 0
    return total, unknown


def arm_containers(report):
    """Every place an arm summary lives: the top level, and each group.

    Ashwin, 2026-12-19: the first version of this module corrected only
    `report["arms"]`, so `held-out-B-corrected.json` said 1 incorrect and 1
    no_answer at the top while its two subgroups still said 2 incorrect and 0
    no_answer between them. A correction that reaches one copy of a number and
    not the other is worse than no correction, because the two now disagree and
    a reader cannot tell which was corrected.

    Yields (label, arms_dict).
    """
    if isinstance(report.get("arms"), dict):
        yield "", report["arms"]
    for key, group in (report.get("groups") or {}).items():
        if isinstance(group, dict) and isinstance(group.get("arms"), dict):
            yield str(key), group["arms"]


def correct_one_arm(label, arm_name, arm, notes):
    """Apply both corrections to a single arm summary. Mutates `arm`."""
    entries = arm.get("per_scenario") or []
    where = ("%s/%s" % (label, arm_name)) if label else arm_name

    changed_any = False
    for index, entry in enumerate(entries):
        fixed, changed = correct_diagnosis(entry)
        if changed:
            entries[index] = fixed
            changed_any = True
            notes.append("%s/%s: incorrect (D4) -> no_answer, the run produced "
                         "no diagnosis" % (where, entry.get("scenario_id")))
    if changed_any:
        counts = dict(arm.get("diagnosis") or {})
        recount = {key: 0 for key in counts}
        for entry in entries:
            outcome = (entry.get("diagnosis") or {}).get("outcome")
            if outcome in recount:
                recount[outcome] += 1
        counts.update(recount)
        arm["diagnosis"] = counts

    model = arm.get("model")
    if isinstance(model, dict) and arm_name == "agent":
        recounted, unknown = live_calls_for(entries)
        if recounted != model.get("live_model_calls"):
            notes.append("%s: live_model_calls %s -> %s (this %s only)"
                         % (where, model.get("live_model_calls"), recounted,
                            "group" if label else "split"))
            model["live_model_calls_as_frozen_harness_reported"] = \
                model.get("live_model_calls")
            model["live_model_calls"] = recounted
        if unknown:
            model["live_model_calls_unknown_for"] = sorted(unknown)


def partition_problems(report):
    """Where the groups partition the whole set, their buckets must add up.

    Only checked when the groups really are a complete partition: every
    scenario in exactly one group, and the group sizes summing to the arm's
    own `scenarios_in_set`. Groups that overlap or omit are a different
    reporting shape and adding their buckets would be meaningless.
    """
    problems = []
    groups = report.get("groups") or {}
    if not groups:
        return problems

    members, total = [], 0
    for group in groups.values():
        names = group.get("scenarios") or []
        members.extend(names)
        total += len(names)
    if len(set(members)) != total:
        return problems  # groups overlap; not a partition
    for arm_name, arm in (report.get("arms") or {}).items():
        if arm.get("scenarios_in_set") != total:
            continue  # groups do not cover the whole set
        overall = {k: v for k, v in (arm.get("diagnosis") or {}).items()
                   if isinstance(v, int)}
        summed = {key: 0 for key in overall}
        for group in groups.values():
            counts = ((group.get("arms") or {}).get(arm_name) or {}).get("diagnosis") or {}
            for key, value in counts.items():
                if isinstance(value, int) and key in summed:
                    summed[key] += value
        for key in sorted(overall):
            if overall[key] != summed[key]:
                problems.append(
                    "%s: overall %s=%d but the groups sum to %d"
                    % (arm_name, key, overall[key], summed[key]))
    return problems


def correct_report(report):
    """Return (corrected_report, notes). The input is not mutated."""
    out = copy.deepcopy(report)
    notes = []

    for label, arms in arm_containers(out):
        for arm_name, arm in arms.items():
            if isinstance(arm, dict):
                correct_one_arm(label, arm_name, arm, notes)

    residual = partition_problems(out)

    out["correction"] = {
        "applied_by": "eval/report_correction.py",
        "contract_change": "C-023",
        "why": "Two reporting defects in eval/harness.py, which is inside "
               "freeze-1-2026-12-18 and must not be edited before every report "
               "is re-emitted together. The original report is preserved "
               "unchanged beside this one.",
        "defects": [
            "rule D4 was applied before checking that a diagnosis exists, so a "
            "run that produced no answer was reported as a confident wrong one",
            "live_model_calls and adapters_that_served were summed over every run "
            "on disk rather than the split, or the group, being reported",
        ],
        "scores_affected": "diagnosis outcomes only, and only where a run produced "
                           "no diagnosis on an answerable:false scenario. No human "
                           "label was read, written or changed.",
        "applies_to": "the top-level arms AND every group's arms; a correction that "
                      "reached one and not the other would leave the report "
                      "disagreeing with itself",
        "subgroup_totals_reconcile": not residual,
        "subgroup_discrepancies": residual,
        "notes": notes,
    }
    return out, notes


def corrected_path(path):
    base, ext = os.path.splitext(path)
    return base + "-corrected" + ext


def process(path, check=False):
    report = json.loads(Path(path).read_text(encoding="utf-8"))
    fixed, notes = correct_report(report)
    target = corrected_path(path)
    payload = json.dumps(fixed, indent=2, sort_keys=False) + "\n"
    if check:
        if not os.path.isfile(target):
            print("  STALE  %s has no corrected companion" % os.path.relpath(path, ROOT))
            return 1
        if Path(target).read_text(encoding="utf-8") != payload:
            print("  STALE  %s is out of date" % os.path.relpath(target, ROOT))
            return 1
        print("  ok     %s" % os.path.relpath(target, ROOT))
        return 0
    with open(target, "w") as handle:
        handle.write(payload)
    print("  %s  (%d correction%s)"
          % (os.path.relpath(target, ROOT), len(notes), "" if len(notes) == 1 else "s"))
    for note in notes:
        print("      - %s" % note)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="C-023 report corrections")
    parser.add_argument("reports", nargs="*", help="report paths")
    parser.add_argument("--all", action="store_true", help="every report in results/")
    parser.add_argument("--check", action="store_true", help="exit 1 if any copy is stale")
    args = parser.parse_args(argv)

    paths = list(args.reports)
    if args.all:
        paths = sorted(
            p for p in glob.glob(os.path.join(ROOT, "results", "*.json"))
            if "-corrected" not in p and not p.endswith("-sleep-audit.json")
        )
    if not paths:
        parser.error("name a report or pass --all")

    worst = 0
    for path in paths:
        worst = max(worst, process(path, check=args.check))
    return worst


if __name__ == "__main__":
    sys.exit(main())
