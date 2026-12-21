#!/usr/bin/env python3
"""What is left to score, by hand, and what is already done.

The second and third of the three numbers (CONTRACT §5) come from a person.
This counts what that person still has in front of them. It writes nothing,
decides nothing, and will never fill a label in -- it reads
``eval/labels/*.json`` and reports.

A claim with no ``support_label`` is **unscored**, which is not a pass, and
this script prints it as unscored however long it has been sitting there.

    python3 scripts/scoring_progress.py
    python3 scripts/scoring_progress.py --remaining      # just the to-do list
    python3 scripts/scoring_progress.py --json
"""

import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
LABELS = os.path.join(PROJECT_ROOT, "eval", "labels")
MANIFEST = os.path.join(PROJECT_ROOT, "eval", "RUN-MANIFEST.json")
CATALOGUE = os.path.join(PROJECT_ROOT, "faults", "catalogue.json")

VALID_LABELS = ("supported", "partial", "unsupported", "unscorable")
VALID_VERDICTS = ("correct", "incorrect")

# Scoring order. Experiment A and experiment B are the scored evaluation; P2
# is the prompt comparison and is optional -- D6 was closed on operational
# reliability, explicitly not on accuracy, so nothing depends on scoring it.
GROUPS = [
    ("A", "agent", "required"),
    ("A", "baseline", "required"),
    ("B", "agent", "required"),
    ("B", "baseline", "required"),
    ("P2", "agent", "optional"),
]


def load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def _baseline_record(run_id):
    """Find a baseline run record under results/, wherever it was written.

    This used to look in exactly two folders, ``results/baseline`` and
    ``results/baseline-B``, which are the *development* baselines. The
    held-out baselines are in ``results/heldout-2`` and
    ``results/heldout-2-B``, so for every held-out baseline run this returned
    ``None`` and the caller fell through to ``False``.

    That was half of why four baseline diagnoses were missed (C-026). A run
    that genuinely abstained would have been reported as outstanding work, and
    -- worse in practice -- nothing anywhere compared the set of runs that need
    labels against the set that have them, so a run with no label file at all
    was invisible rather than wrong.

    Hard-coding a third and fourth folder would fix today and break the next
    time a results directory is added, which is exactly the failure being
    repaired. So this walks every immediate subdirectory of ``results/``, in
    sorted order for determinism, and takes the first match.
    """
    results = os.path.join(PROJECT_ROOT, "results")
    if not os.path.isdir(results):
        return None
    for folder in sorted(os.listdir(results)):
        path = os.path.join(results, folder, "%s.json" % run_id)
        if os.path.isfile(path):
            record = load(path)
            if record is not None:
                return record
    return None


def abstained(run_id, arm):
    """Did the run decline to answer?

    The label file does not carry this -- it carries ``abstained_override``,
    which is for correcting a misread -- so it is read from the source
    record. An abstention has nothing to be right or wrong about, so pass 2
    does not apply to it and it is not counted as outstanding work.
    ``queue-backlog-03-baseline-b`` is the case that matters: it abstained
    with the words *"I don't know yet"*, which lands in ``diagnosis_text``
    and would otherwise look like a diagnosis awaiting a verdict.
    """
    if arm == "baseline":
        record = _baseline_record(run_id)
        if record is not None:
            return bool(record.get("abstained"))
        return False
    path = os.path.join(PROJECT_ROOT, "evidence", "runs", run_id, "manifest.json")
    record = load(path) or {}
    return record.get("stop_reason") in ("insufficient_evidence", "tool_error")


def collect():
    manifest = load(MANIFEST) or {"entries": []}
    by_run = {e["run_id"]: e for e in manifest.get("entries", [])}
    catalogue = {c["scenario_id"]: c for c in (load(CATALOGUE) or [])}

    rows = []

    # Every run the manifest declares, whether or not a label file exists for
    # it. Walking only the labels directory -- which is what this did until
    # 2026-12-19 -- means a run with no label file is not reported as
    # outstanding; it is not reported at all. Four held-out baseline
    # diagnoses sat unscored behind that gap and were found by Ashwin reading
    # results/held-out-B-corrected.json, not by this script, whose entire job
    # it was. See C-026.
    on_disk = {name[:-5] for name in os.listdir(LABELS)
               if name.endswith(".json") and not name.startswith("_")
               and "TEMPLATE" not in name}
    for run_id in sorted(by_run):
        if run_id in on_disk:
            continue
        entry = by_run[run_id]
        scenario = catalogue.get(entry["scenario_id"], {})
        rows.append({
            "run_id": run_id,
            "scenario_id": entry["scenario_id"],
            "experiment": entry["experiment"],
            "arm": entry["arm"],
            "answerable": scenario.get("answerable"),
            "abstained": abstained(run_id, entry["arm"]),
            "missing_label": True,
            "claims": 0,
            "claims_scored": 0,
            "claims_invalid_label": 0,
            "diagnosis_text": None,
            "diagnosis_verdict": None,
            "scored_by": None,
            "rubric_version": None,
        })

    for name in sorted(os.listdir(LABELS)):
        if not name.endswith(".json") or name.startswith("_") or "TEMPLATE" in name:
            continue
        run_id = name[:-5]
        entry = by_run.get(run_id)
        if entry is None:
            rows.append({"run_id": run_id, "undeclared": True})
            continue
        data = load(os.path.join(LABELS, name)) or {}
        claims = data.get("claims") or []
        scored = [c for c in claims if c.get("support_label") in VALID_LABELS]
        bad = [c for c in claims
               if c.get("support_label") is not None
               and c.get("support_label") not in VALID_LABELS]
        scenario = catalogue.get(entry["scenario_id"], {})
        rows.append({
            "run_id": run_id,
            "scenario_id": entry["scenario_id"],
            "experiment": entry["experiment"],
            "arm": entry["arm"],
            "answerable": scenario.get("answerable"),
            "abstained": abstained(run_id, entry["arm"]),
            "claims": len(claims),
            "claims_scored": len(scored),
            "claims_invalid_label": len(bad),
            "diagnosis_text": data.get("diagnosis_text"),
            "diagnosis_verdict": data.get("diagnosis_verdict"),
            "scored_by": data.get("scored_by"),
            "rubric_version": data.get("rubric_version"),
        })
    return rows


def needs_a_verdict(row):
    """Pass 2 applies only where there is a diagnosis to judge.

    An abstention has nothing to be right or wrong about, and an
    ``answerable: false`` scenario is decided by the harness in code. Both
    leave ``diagnosis_verdict`` null on purpose, so neither is counted here
    as outstanding work.
    """
    if row.get("undeclared"):
        return False
    if row.get("missing_label"):
        # No label file exists, so there is no diagnosis_text to inspect. An
        # abstention or an answerable:false scenario is still excluded -- those
        # are decided in code and need nothing from a person either way -- but
        # anything else counts as outstanding. "We have not looked" must never
        # read the same as "nothing to do".
        if row.get("answerable") is False or row.get("abstained"):
            return False
        return True
    if row.get("answerable") is False:
        return False
    if row.get("abstained"):
        return False
    return bool(row.get("diagnosis_text"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--remaining", action="store_true",
                        help="print only the runs with outstanding work")
    args = parser.parse_args(argv)

    rows = collect()
    if args.json:
        json.dump({"runs": rows}, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0

    undeclared = [r for r in rows if r.get("undeclared")]
    rows = [r for r in rows if not r.get("undeclared")]

    if not args.remaining:
        print("Human scoring: what is done and what is left")
        print()
        head = "%-14s %-10s %6s %8s %9s %8s %9s" % (
            "experiment", "arm", "runs", "claims", "scored", "verdicts", "given")
        print(head)
        print("-" * len(head))
        for experiment, arm, need in GROUPS:
            group = [r for r in rows
                     if r["experiment"] == experiment and r["arm"] == arm]
            if not group:
                continue
            claims = sum(r["claims"] for r in group)
            scored = sum(r["claims_scored"] for r in group)
            wanted = [r for r in group if needs_a_verdict(r)]
            given = [r for r in wanted
                     if r["diagnosis_verdict"] in VALID_VERDICTS]
            print("%-14s %-10s %6d %8d %9s %8d %9d" % (
                "%s (%s)" % (experiment, need), arm, len(group), claims,
                "%d" % scored, len(wanted), len(given)))
        print("-" * len(head))
        total_claims = sum(r["claims"] for r in rows)
        total_scored = sum(r["claims_scored"] for r in rows)
        wanted = [r for r in rows if needs_a_verdict(r)]
        given = [r for r in wanted if r["diagnosis_verdict"] in VALID_VERDICTS]
        print("%-14s %-10s %6d %8d %9d %8d %9d" % (
            "total", "", len(rows), total_claims, total_scored,
            len(wanted), len(given)))
        print()
        required = [r for r in rows if r["experiment"] in ("A", "B")]
        req_claims = sum(r["claims"] for r in required)
        req_scored = sum(r["claims_scored"] for r in required)
        req_wanted = [r for r in required if needs_a_verdict(r)]
        req_given = [r for r in req_wanted
                     if r["diagnosis_verdict"] in VALID_VERDICTS]
        print("Required for the freeze (experiments A and B only):")
        print("  pass 1  claim support     %3d of %3d claims scored"
              % (req_scored, req_claims))
        print("  pass 2  diagnosis verdict %3d of %3d runs judged"
              % (len(req_given), len(req_wanted)))
        print()
        print("P2 is the prompt comparison and is optional: D6 closed on")
        print("operational reliability, explicitly not on accuracy, so no")
        print("decision on record depends on scoring it.")
        print()

    outstanding = []
    for row in sorted(rows, key=lambda r: (r["experiment"], r["arm"], r["run_id"])):
        unscored = row["claims"] - row["claims_scored"]
        no_verdict = needs_a_verdict(row) and row["diagnosis_verdict"] not in VALID_VERDICTS
        if unscored or no_verdict or row["claims_invalid_label"]:
            outstanding.append((row, unscored, no_verdict))

    if outstanding:
        print("Outstanding, in scoring order:")
        for row, unscored, no_verdict in outstanding:
            bits = []
            if unscored:
                bits.append("%d claim%s" % (unscored, "" if unscored == 1 else "s"))
            if no_verdict:
                bits.append("diagnosis")
            if row["claims_invalid_label"]:
                bits.append("%d INVALID label(s)" % row["claims_invalid_label"])
            tag = "" if row["experiment"] in ("A", "B") else "   (optional)"
            print("  eval/labels/%-40s %s%s"
                  % (row["run_id"] + ".json", ", ".join(bits), tag))
    else:
        print("Nothing outstanding. Pick the numbers up with:")
        print("  python3 -m eval.harness --split dev --experiment A "
              "--run-manifest eval/RUN-MANIFEST.json --baseline results/baseline")

    if undeclared:
        print()
        print("Label files for runs the manifest does not declare (these are")
        print("scored by nobody and counted by nothing -- delete or declare them):")
        for row in undeclared:
            print("  %s" % row["run_id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
