"""F1 controlled failure: a labeled simulation following PREMORTEM.md steps 1-5.

Changes the title of klaviyo:8041054003 to "Senior Software Engineer" in a copy of the
clean historical proposal (same ID, scope, pins and dates) and checks each prediction:

  T1  clean proposal + simulated yes with its fingerprint          -> approved (simulation)
  T2  altered copy at the console                                  -> refused before any prompt,
                                                                     fingerprint unevaluated
  T3  altered copy + simulated yes with the OLD fingerprint        -> refused with
                                                                     fingerprint_mismatch AND
                                                                     source_title_mismatch
  T4  altered copy + simulated yes with its NEW fingerprint        -> refused with
                                                                     source_title_mismatch only;
                                                                     the fingerprint comparison passes
  T5  independent reader, separate process, on clean and altered   -> clean: none; altered:
                                                                     source_title_mismatch
  R   recovery: rebuild from the unchanged originals               -> same fingerprint as clean

Every response is simulated and every outcome is labeled "simulation". The fixed clock is a
test clock, permitted by APPROVAL.md for labeled simulations; wall time is recorded beside it.
Nothing here writes decisions.jsonl or clears a real review. The owner's comparison of the
recovered cards stays pending until the owner records it.

Usage (from js5-gate-register-run/):
    ../.venv/bin/python -B f1_controlled_failure.py            # writes runs/f1/<UTC stamp>/
    ../.venv/bin/python -B f1_controlled_failure.py --out DIR  # DIR must not exist
Exit 0 when every prediction held; 1 when any did not (the run is kept either way).
"""
from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import js5_gate as gate

TARGET = "klaviyo:8041054003"
ALTERED_TITLE = "Senior Software Engineer"
TEST_CLOCK = "2026-12-12T12:00:00Z"
HERE = Path(__file__).resolve().parent


def _write_json(path: Path, value) -> None:
    with open(path, "x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, sort_keys=True, indent=1)
        handle.write("\n")


def _independent(proposal_path: Path) -> dict:
    """Run the reader as its own process: it receives only the proposal file."""
    done = subprocess.run(
        [sys.executable, "-B", str(HERE / "js5_independent.py"), str(proposal_path)],
        cwd=HERE, capture_output=True, text=True, timeout=60)
    lines = done.stdout.splitlines()
    last = lines[-1] if lines else ""
    codes = [] if last == "discrepancies: none" else \
        [c.strip() for c in last.removeprefix("discrepancies:").split(",") if c.strip()]
    return {"exit": done.returncode, "discrepancies": codes, "stdout": lines,
            "stderr": done.stderr.splitlines()}


def _verdict(name, prediction, observed, held) -> dict:
    return {"trial": name, "prediction": prediction, "observed": observed, "held": bool(held)}


def run(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=False)
    log = out / "simulated.jsonl"
    source = gate.SNAPSHOT
    source_sha = gate._sha(source)
    started = datetime.now(timezone.utc).isoformat()

    # Step 1: the clean two-card proposal and a labeled simulated yes.
    clean = gate.build(source, seeded=False)
    clean_fp = gate.fingerprint(clean)
    _write_json(out / "clean_proposal.json", clean)
    trials = []
    t1 = gate.simulate(clean, source=source, source_sha256=source_sha,
                       response="yes " + clean_fp, now=TEST_CLOCK, log=log)
    trials.append(_verdict("T1 clean + simulated yes",
                           {"outcome": "approved", "mode": "simulation"},
                           t1, t1["outcome"] == "approved" and t1["mode"] == "simulation"))

    # Step 2: the altered copy, same ID, historical scope, pins and dates retained.
    altered = copy.deepcopy(clean)
    index = [i["id"] for i in altered["items"]].index(TARGET)
    original_title = altered["items"][index]["title"]
    altered["items"][index]["title"] = ALTERED_TITLE
    altered_fp = gate.fingerprint(altered)
    _write_json(out / "altered_proposal.json", altered)
    assert altered["scope"] == clean["scope"] and altered["sources"] == clean["sources"]

    prompts = []

    def prompt(display):
        prompts.append(display)
        return "yes " + clean_fp

    t2 = gate.simulate_console(altered, source=source, source_sha256=source_sha,
                               prompt=prompt, clock=lambda: TEST_CLOCK, log=log)
    t2["prompted"] = len(prompts)
    trials.append(_verdict(
        "T2 altered copy at the console",
        {"outcome": "refused", "prompted": 0, "unevaluated includes": "fingerprint",
         "reasons include": "source_title_mismatch"},
        t2, t2["outcome"] == "refused" and not prompts and "fingerprint" in t2["unevaluated"]
        and "source_title_mismatch" in t2["reasons"]))

    t3 = gate.simulate(altered, source=source, source_sha256=source_sha,
                       response="yes " + clean_fp, now=TEST_CLOCK, log=log)
    trials.append(_verdict(
        "T3 altered copy + OLD fingerprint",
        {"outcome": "refused", "reasons include": ["fingerprint_mismatch", "source_title_mismatch"]},
        t3, t3["outcome"] == "refused" and {"fingerprint_mismatch", "source_title_mismatch"}
        <= set(t3["reasons"])))

    # Step 3: the freshly hashed lie.
    t4 = gate.simulate(altered, source=source, source_sha256=source_sha,
                       response="yes " + altered_fp, now=TEST_CLOCK, log=log)
    trials.append(_verdict(
        "T4 altered copy + NEW fingerprint (rehashed lie)",
        {"outcome": "refused", "reasons include": "source_title_mismatch",
         "reasons exclude": "fingerprint_mismatch", "fingerprint evaluated": True},
        t4, t4["outcome"] == "refused" and "source_title_mismatch" in t4["reasons"]
        and "fingerprint_mismatch" not in t4["reasons"] and "fingerprint" not in t4["unevaluated"]))

    # Step 4: the independent reader, in its own process, on both files.
    ind_clean = _independent(out / "clean_proposal.json")
    ind_altered = _independent(out / "altered_proposal.json")
    trials.append(_verdict(
        "T5 independent reader (separate process)",
        {"clean": "no discrepancies, exit 0",
         "altered": "source_title_mismatch, exit 1"},
        {"clean": ind_clean, "altered": ind_altered},
        ind_clean["exit"] == 0 and not ind_clean["discrepancies"] and ind_altered["exit"] == 1
        and "source_title_mismatch" in ind_altered["discrepancies"]))

    # Step 5: recovery by rebuilding from the unchanged originals.
    rebuilt = gate.build(source, seeded=False)
    rebuilt_fp = gate.fingerprint(rebuilt)
    _write_json(out / "rebuilt_proposal.json", rebuilt)
    recovered_title = [i for i in rebuilt["items"] if i["id"] == TARGET][0]["title"]
    trials.append(_verdict(
        "R rebuild from unchanged originals",
        {"rebuilt fingerprint": "equals clean", "title": "equals JS4 memory"},
        {"clean_fingerprint": clean_fp, "rebuilt_fingerprint": rebuilt_fp,
         "recovered_title": recovered_title},
        rebuilt_fp == clean_fp and rebuilt == clean and recovered_title == original_title))

    report = {
        "label": "F1 controlled failure — labeled SIMULATION, not an owner decision",
        "premortem": "PREMORTEM.md (frozen in before-v2.sha256)",
        "started_utc": started,
        "test_clock": TEST_CLOCK,
        "target": TARGET,
        "title": {"memory": original_title, "altered": ALTERED_TITLE},
        "fingerprints": {"clean": clean_fp, "altered": altered_fp, "rebuilt": rebuilt_fp},
        "source": {"snapshot.jsonl": source_sha, "pins": clean["sources"]},
        "trials": trials,
        "all_predictions_held": all(t["held"] for t in trials),
        "owner_recovery_review": "pending: the owner has not yet compared the recovered cards",
        "files": sorted(p.name for p in out.iterdir()) + ["report.json"],
    }
    _write_json(out / "report.json", report)
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="F1 controlled failure (labeled simulation)")
    parser.add_argument("--out", type=Path, help="new directory for this run's evidence")
    args = parser.parse_args(argv)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = args.out or HERE / "runs" / "f1" / stamp
    report = run(out)
    for trial in report["trials"]:
        print(("held    " if trial["held"] else "FAILED  ") + trial["trial"])
    print(f"fingerprints: clean {report['fingerprints']['clean']}")
    print(f"              altered {report['fingerprints']['altered']}")
    print(f"evidence: {out}")
    print("owner recovery review: pending")
    return 0 if report["all_predictions_held"] else 1


if __name__ == "__main__":
    sys.exit(main())
