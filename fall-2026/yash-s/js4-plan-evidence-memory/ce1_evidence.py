"""Save the evidence of the CE1 race (PREMORTEM.md), from the two committed race tests.

    JS4_CONTENTION=1 python3 ce1_evidence.py --out demo/ce1-race/<python>

This runs tests/test_ce1_race.py's two tests UNCHANGED. The only addition is that each
test's temporary memory folder is copied to --out when the test body ends (pass or fail),
just before the folder is deleted. evidence.json is then computed from the copied files.

Label: TEST. Every memory file here is CONSTRUCTED by the test (helpers.temp_memory) in a
temporary folder. Nothing reads or writes memory/ or runs/, and nothing uses the network.
--out must not exist yet (create-only), so evidence is never overwritten.
"""
import argparse
import contextlib
import datetime
import hashlib
import json
import os
import shutil
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCENARIOS = {
    "scenario-A-v1.0-lock": "test_v10_design_loses_an_update",
    "scenario-B-v1.1-stable-lock": "test_stable_lock_rejects_the_stale_write_and_one_rebuild_keeps_both",
}
LOG_FIELDS = ("t", "who", "event", "expected", "found", "new_version", "snapshot", "sha256", "reason")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(folder):
    """Facts recomputed from the copied files only."""
    log = [json.loads(x) for x in (folder / "write-log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    current = json.loads((folder / "postings.json").read_bytes())
    files = {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)} for p in sorted(folder.iterdir())}
    on_disk = {f["sha256"] for f in files.values()}
    accepted = [e for e in log if e["event"] == "accepted"]
    return {
        "write_log": [{k: e.get(k) for k in LOG_FIELDS if k in e} for e in log],
        "final_postings_json": {"version": current["version"], "written_by": current["written_by"],
                                "posting_keys": sorted(current["postings"]), "sha256": sha256(folder / "postings.json")},
        "files": files,
        "accepted_writes": len(accepted),
        "accepted_versions_in_order": [e["new_version"] for e in accepted],
        "accepted_writes_with_no_copy_left_on_disk": [
            {"who": e["who"], "new_version": e["new_version"], "sha256": e["sha256"]}
            for e in accepted if e["sha256"] not in on_disk],
        "rejected_writes": [{"who": e["who"], "expected": e["expected"], "found": e["found"], "reason": e["reason"]}
                            for e in log if e["event"] == "rejected"],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run the two CE1 race tests and keep their memory folders.")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.environ.get("JS4_CONTENTION") != "1":
        print("REFUSED: the race tests are held; set JS4_CONTENTION=1", file=sys.stderr)
        return 2
    out = Path(a.out).resolve()
    if out.exists():
        print(f"REFUSED: {out} already exists (evidence is create-only)", file=sys.stderr)
        return 2
    for forbidden in (HERE / "memory", HERE / "runs"):
        if out == forbidden or forbidden in out.parents:
            print(f"REFUSED: test evidence may not go under {forbidden.name}/", file=sys.stderr)
            return 2
    out.mkdir(parents=True)

    sys.path.insert(0, str(HERE / "tests"))
    import helpers
    import test_ce1_race

    original, dest = helpers.temp_memory, {}

    @contextlib.contextmanager
    def keeping_a_copy():
        with original() as store:
            try:
                yield store
            finally:
                shutil.copytree(store.folder, dest["path"])

    helpers.temp_memory = keeping_a_copy
    report = {"label": "TEST: CONSTRUCTED memory, made by the committed race tests in a temporary folder and copied here",
              "run_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "python": sys.version.split()[0], "scenarios": {}}
    for name, method in SCENARIOS.items():
        dest["path"] = out / name
        print(f"\n=== {name}: tests/test_ce1_race.py CE1Race.{method}", flush=True)
        result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(test_ce1_race.CE1Race(method))
        entry = {"test": f"tests/test_ce1_race.py::CE1Race::{method}", "test_passed": result.wasSuccessful(),
                 "skipped": len(result.skipped)}
        if (out / name).is_dir():
            entry.update(summarize(out / name))
        report["scenarios"][name] = entry
    helpers.temp_memory = original
    (out / "evidence.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({n: {k: s.get(k) for k in ("test_passed", "accepted_versions_in_order",
                                                 "accepted_writes_with_no_copy_left_on_disk", "rejected_writes")}
                      for n, s in report["scenarios"].items()}, indent=1))
    return 0 if all(s["test_passed"] for s in report["scenarios"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
