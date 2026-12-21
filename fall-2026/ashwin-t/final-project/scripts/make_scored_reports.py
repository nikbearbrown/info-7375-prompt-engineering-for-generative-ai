#!/usr/bin/env python3
"""Produce results/<name>-scored.json for each frozen report. Reads no model.

Why a third copy of every report
--------------------------------
Three versions now exist side by side, and merging any two of them would
destroy the thing they are for:

``results/<name>.json``            the frozen original, emitted 2026-12-18 by
                                   the frozen harness, before any human had
                                   scored a held-out claim.
``results/<name>-corrected.json``  the same report with the two C-023
                                   reporting defects repaired. Same labels.
``results/<name>-scored.json``     this. Regenerated from the preserved run
                                   records and the *current* label files, then
                                   C-023-corrected.

What this does and does not do
------------------------------
It does **not** run a model. Nothing here contacts ollama or any adapter. It
reads the run folders and baseline records already on disk -- the preserved
execution evidence -- and the human labels in ``eval/labels/``, and it scores
them with the frozen ``eval/harness.py``. The agent's answers are fixed
history; only the human judgments of them are new.

Order matters, and it is the one Ashwin specified on 2026-12-19:

    "Generate fresh reports from the preserved execution evidence and current
    labels using the frozen scoring logic, then apply C-023 corrections to
    those reports."

That order is forced, not chosen. ``eval/report_correction.py`` repairs a
finished report's own numbers and explicitly reads no label file -- Ashwin
checked this and he is right; the ``label`` in its source is a *group* label,
a string naming an arm container, not a human label file. So corrections can
never inject a verdict. The labels have to enter through the harness, which is
the only thing that reads ``eval/labels/``, and the correction has to come
after, or the freshly regenerated report would carry the C-023 defects the
corrected companions exist to remove.

Why not just correct the frozen report again: the frozen report was emitted
before the labels existed. Its ``unscored`` counts are a true record of what
was known on 2026-12-18 and must stay that way.

    python3 scripts/make_scored_reports.py
    python3 scripts/make_scored_reports.py --check   # exit 1 if any is stale
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: One entry per frozen report. The flags are read back off the frozen reports
#: themselves (split, experiment, the directory every run_source points into,
#: the group names), so a change there shows up as a mismatch rather than as a
#: scored report quietly built from different inputs.
REPORTS = [
    {
        "name": "dev-A",
        "split": "dev",
        "experiment": "A",
        "baseline": "results/baseline",
        "subsets": None,
    },
    {
        "name": "dev-B",
        "split": "dev",
        "experiment": "B",
        "baseline": "results/baseline-B",
        "subsets": "evidence/subsets/B",
    },
    {
        "name": "held-out-A",
        "split": "held-out",
        "experiment": "A",
        "baseline": "results/heldout-2",
        "subsets": None,
    },
    {
        "name": "held-out-B",
        "split": "held-out",
        "experiment": "B",
        "baseline": "results/heldout-2-B",
        "subsets": "evidence/subsets/heldout-2-B",
    },
]

FROZEN_TIMESTAMP = "2026-12-19T22:30:00Z"


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def build_one(spec, out_path, quiet=False):
    """Harness over preserved evidence + current labels, then C-023."""
    # RELATIVE paths, run from ROOT. The harness echoes the --labels value it
    # was given into every per-scenario "decided_by", so an absolute path puts
    # the operator's home directory -- and their name -- into a committed
    # report. results/ is exempt from privacy_check.py's home-path scan under
    # C-017.3, so nothing would have caught it; the corrected companions say
    # "eval/labels/..." and these must match them exactly.
    command = [
        sys.executable,
        os.path.join("eval", "harness.py"),
        "--split", spec["split"],
        "--experiment", spec["experiment"],
        "--runs", os.path.join("evidence", "runs"),
        "--baseline", spec["baseline"],
        "--labels", os.path.join("eval", "labels"),
        "--run-manifest", os.path.join("eval", "RUN-MANIFEST.json"),
        "--freeze-id", "freeze-1-2026-12-18",
        "--now", FROZEN_TIMESTAMP,
        "--out", out_path,
        "--quiet",
    ]
    if spec["subsets"]:
        command += ["--subsets", spec["subsets"]]
    done = subprocess.run(command, capture_output=True, text=True, cwd=ROOT)
    # The harness exits 1 for a report that is "partial" -- truncated baseline
    # runs, scenarios outside a reporting group -- which is a true description
    # of this evaluation and is not a failure of this script. What must never
    # be tolerated is the harness not writing a report at all.
    if not os.path.exists(out_path):
        raise SystemExit(
            "harness wrote no report for %s (exit %d):\n%s\n%s"
            % (spec["name"], done.returncode, done.stdout, done.stderr)
        )
    if done.returncode not in (0, 1):
        raise SystemExit(
            "harness failed for %s (exit %d):\n%s\n%s"
            % (spec["name"], done.returncode, done.stdout, done.stderr)
        )

    corrected = subprocess.run(
        [sys.executable, os.path.join(ROOT, "eval", "report_correction.py"), out_path],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    if corrected.returncode != 0:
        raise SystemExit(
            "report_correction failed for %s:\n%s\n%s"
            % (spec["name"], corrected.stdout, corrected.stderr)
        )
    if not quiet:
        sys.stderr.write(corrected.stdout)

    # report_correction.py does NOT correct in place: corrected_path() appends
    # "-corrected" to the name it was given and writes a sibling. Reading back
    # the path we passed in returns the UNCORRECTED harness output, which is
    # how the first build of these reports shipped live_model_calls of 108
    # instead of 42 and carried no "correction" block at all. Caught by
    # diffing the three versions' model counts; the guard below is why it
    # cannot happen silently again.
    base, ext = os.path.splitext(out_path)
    produced = base + "-corrected" + ext
    if not os.path.exists(produced):
        raise SystemExit(
            "report_correction.py wrote no corrected file for %s. Expected "
            "%s." % (spec["name"], produced)
        )

    with open(produced, encoding="utf-8") as handle:
        report = json.load(handle)
    if "correction" not in report:
        raise SystemExit(
            "%s carries no 'correction' block, so C-023 was not applied."
            % spec["name"]
        )
    report["scoring"] = {
        "produced_by": "scripts/make_scored_reports.py",
        "produced_at": FROZEN_TIMESTAMP,
        "corrects": "results/%s.json" % spec["name"],
        "beside": "results/%s-corrected.json" % spec["name"],
        "what_is_new": (
            "human labels in eval/labels/ as of the close of both scoring "
            "passes; the run records and baseline records are the preserved "
            "ones and no model was called"
        ),
        "order": (
            "eval/harness.py (frozen) over preserved evidence + current "
            "labels, then eval/report_correction.py for C-023. The reverse "
            "order cannot work: report_correction.py reads no label file."
        ),
        "contract_changes": ["C-023", "C-026"],
    }
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if ROOT in payload or os.path.expanduser("~") in payload:
        raise SystemExit(
            "%s would embed an absolute path from this machine. The harness "
            "echoes its --labels/--runs arguments into decided_by, so they "
            "must be relative and the harness must run with cwd=ROOT."
            % spec["name"]
        )
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(payload)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the scored reports.")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if any scored report is missing or stale")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    # Every frozen original and corrected companion, hashed before and after.
    # They are preserved evidence; this script writes beside them, never over
    # them, and proves it rather than promising it.
    protected = {}
    for spec in REPORTS:
        for suffix in ("", "-corrected"):
            path = os.path.join(ROOT, "results", "%s%s.json" % (spec["name"], suffix))
            if os.path.exists(path):
                protected[path] = sha256(path)

    stale, written = [], []
    workspace = tempfile.mkdtemp(prefix="tracecase-scored-")
    try:
        for spec in REPORTS:
            scratch = os.path.join(workspace, "%s.json" % spec["name"])
            build_one(spec, scratch, quiet=args.quiet)
            target = os.path.join(ROOT, "results", "%s-scored.json" % spec["name"])

            if args.check:
                if not os.path.exists(target) or sha256(target) != sha256(scratch):
                    stale.append(target)
                continue

            shutil.copyfile(scratch, target)
            written.append(target)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    for path, before in protected.items():
        if sha256(path) != before:
            raise SystemExit(
                "FAILED: %s changed. Frozen originals and their corrected "
                "companions are preserved evidence and this script must only "
                "write beside them." % path
            )

    if args.check:
        for path in stale:
            print("stale or missing: %s" % os.path.relpath(path, ROOT))
        print("%d of %d scored reports up to date"
              % (len(REPORTS) - len(stale), len(REPORTS)))
        return 1 if stale else 0

    for path in written:
        print("wrote %s" % os.path.relpath(path, ROOT))
    print("%d frozen/corrected reports verified unchanged" % len(protected))
    return 0


if __name__ == "__main__":
    sys.exit(main())
