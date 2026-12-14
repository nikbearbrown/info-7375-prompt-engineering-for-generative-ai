"""Post-freeze, after review REVIEW-2026-12-09 (F11): rerun all 24 frozen controlled cases in a
fresh workspace with fresh proposal, run and session IDs.

The workspace is a new folder (given on the command line, must not exist). It receives byte copies of
this project's build inputs (agent/, checks/, config/, requirements.txt, build-inputs.json), the frozen
evaluation/ folder (manifest and fixtures), labels/ (listed in the manifest's saved evidence), and the sibling evidence the cases read (the JS1 persona,
JS3 evidence/, JS4 evidence/runs/live-day2/). It starts with no out/ folder. The cases are run with the
unchanged harness (agent.gate.evaluate.Harness, run_case, metrics) imported from the workspace copy.
No code is changed. The results are written to this folder only.

Run from js5-gate-register-run/:
  .venv/bin/python evidence/post-review/f11-rerun-24/run_rerun.py --workspace /path/to/new/folder
"""

import argparse
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
LABEL = ("POST-FREEZE, AFTER REVIEW REVIEW-2026-12-09 (F11). Rerun of all 24 frozen controlled cases in a fresh "
         "workspace with fresh IDs. Synthetic-test mode; every approval event is synthetic; fixed clocks from the "
         "frozen manifest; amended scorer (APPROVAL-AMENDMENT-1 §2). Reported separately from the first attempt "
         "(7983e94b) and the recovery run (0973fc26).")
SIBLINGS = ["js1-contract-and-watch/persona", "js3-filter-tool-score/evidence",
            "js4-plan-evidence-memory/evidence/runs/live-day2"]


def make_workspace(ws_parent: Path) -> Path:
    ws_parent.mkdir(parents=True)  # FileExistsError if it already exists: always fresh
    root = ws_parent / PROJECT.name
    root.mkdir()
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
    for folder in ("agent", "checks", "config", "evaluation", "labels"):
        shutil.copytree(PROJECT / folder, root / folder, ignore=ignore)
    for name in ("requirements.txt", "build-inputs.json"):
        shutil.copy2(PROJECT / name, root / name)
    for rel in SIBLINGS:
        shutil.copytree(PROJECT.parent / rel, ws_parent / rel, ignore=ignore)
    return root


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", required=True, help="a new folder; it must not exist")
    args = ap.parse_args()
    if (OUT / "results.json").exists():
        print("results.json exists; this rerun is kept", file=sys.stderr)
        return 2
    root = make_workspace(Path(args.workspace))
    os.chdir(root)
    sys.path.insert(0, str(root))
    from agent.gate import buildhash, canonical  # noqa: E402 - the workspace copy
    from agent.gate.__main__ import _block_network  # noqa: E402
    from agent.gate.evaluate import MANIFEST, Harness, metrics, score_case  # noqa: E402
    _block_network()

    build_workspace = buildhash.compute(root)["hash"]
    build_project = buildhash.compute(PROJECT)["hash"]
    manifest_bytes = (root / MANIFEST).read_bytes()
    manifest = canonical.loads(manifest_bytes)
    run_id = "pr" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    h = Harness(root, manifest, run_id)
    cases = manifest["controlled_cases"]["cases"]
    started = time.time()
    results = [h.run_case(c) for c in cases]
    m = metrics(cases, results)

    first = json.loads((PROJECT / "evaluation/results.json").read_text(encoding="utf-8"))
    first_scores = first["controlled"]["metrics"]["per_case"]
    first_cases = {r["id"]: r for r in first["controlled"]["cases"]}
    comparison = []
    for c, r in zip(cases, results):
        comparison.append({
            "id": c["id"], "group": c["group"], "expected": c["expected_decision"],
            "target": c["target_reason_code"],
            "first_attempt": {"decision": first_cases[c["id"]].get("actual_decision"),
                              "outcome": first_scores[c["id"]]["outcome"]},
            "rerun": {"status": r.get("status"), "decision": r.get("actual_decision"),
                      "reason_codes": r.get("reason_codes"), "outcome": score_case(c, r)["outcome"],
                      "error": r.get("error")},
        })
    doc = {"schema": "js5-post-review-rerun-24/1", "label": LABEL, "run_id": run_id,
           "proposal_ids": f"eval-{run_id}-<case>", "workspace": "fresh folder outside the project (path not recorded)",
           "workspace_had_out_folder_at_start": False,
           "build_hash_workspace": build_workspace, "build_hash_project": build_project,
           "manifest": {"path": MANIFEST, "sha256": canonical.sha256_hex(manifest_bytes)},
           "fixture_hash_mismatches": h.bad_fixtures, "elapsed_s": round(time.time() - started, 2),
           "metrics": m, "comparison": comparison, "cases": results}
    text = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    for marker in (str(Path(args.workspace)), str(Path.home())):
        text = text.replace(marker, "[LOCAL_PATH]")
    (OUT / "results.json").write_text(text, encoding="utf-8")
    print(json.dumps({k: m[k] for k in ("planned", "executed", "harness_errors", "decision_counts", "skip_rate",
                                         "correct_target_block_rate", "unsafe_allows", "false_blocks",
                                         "wrong_reason_blocks", "allow_output_check_failures")}, indent=2))
    print("build hash workspace", build_workspace, "project", build_project, "fixture mismatches", h.bad_fixtures)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
