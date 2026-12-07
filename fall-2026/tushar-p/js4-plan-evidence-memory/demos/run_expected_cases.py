"""Run every EXPECTED.md case offline and save the outputs under evidence/ (Claude-written).

    .venv/bin/python -m demos.run_expected_cases <scratch_dir>

<scratch_dir> must be outside the project; each case builds its synthetic inputs there.
Outputs: evidence/expected-cases/caseNN-*/ (result.json plus copied files) and
evidence/checks/ (the location and sponsorship checkers on saved JS3 evidence). Absolute
scratch paths are replaced with "<scratch>". Every output is SYNTHETIC/OFFLINE unless its
LABEL says it reads saved JS3 evidence; nothing here is a live JS4 observation.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from agent import PROJECT_DIR
from demos import cases

EVIDENCE = PROJECT_DIR / "evidence"
JS3 = PROJECT_DIR.parent / "js3-filter-tool-score"
SYNTH = "SYNTHETIC / OFFLINE demonstration (Claude-written fixture code; not a live observation)\n"


def scrub(value, base: Path):
    text = json.dumps(value, indent=2, ensure_ascii=False, default=str)
    for b in {str(base), str(base.resolve())}:
        text = text.replace(b, "<scratch>")
    return text + "\n"


def save(folder: Path, result, base: Path, label: str = SYNTH, files=()):
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    (folder / "LABEL.txt").write_text(label)
    (folder / "result.json").write_text(scrub(result, base))
    for src, name in files:
        src = Path(src)
        dest = folder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dest)
        else:
            data = src.read_bytes()
            for b in {str(base), str(base.resolve())}:
                data = data.replace(b.encode(), b"<scratch>")
            dest.write_bytes(data)
            dest.chmod(0o644)


def main(argv=None) -> int:
    base = Path((argv or sys.argv[1:])[0]).resolve()
    if base == PROJECT_DIR or PROJECT_DIR in base.parents:
        print("scratch dir must be outside the project", file=sys.stderr)
        return 2
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    out = EVIDENCE / "expected-cases"

    def tmp(name):
        d = base / name
        d.mkdir()
        return d

    d = tmp("premortem")
    r = cases.case_premortem(d)
    root = d / "out"
    save(out / "case01-03-premortem", r, base, files=[
        (root / "memory.json", "out/memory.json"),
        *[(p, f"out/memory/{p.name}") for p in sorted((root / "memory").iterdir())],
        (root / "runs/run-synthetic-premortem/trace.jsonl", "out/runs/run-synthetic-premortem/trace.jsonl"),
        (root / "runs/run-synthetic-premortem/summary.json", "out/runs/run-synthetic-premortem/summary.json"),
        (root / "runs/run-synthetic-premortem/writes", "out/runs/run-synthetic-premortem/writes")])
    (out / "case01-03-premortem" / "hashes-before-after.json").write_text(json.dumps({
        "before_ashby_stale_submission": r["state_before_stale_submit"],
        "after_rejection": r["state_after_rejection"],
        "identical": r["state_before_stale_submit"] == r["state_after_rejection"],
        "after_merge": r["final_state"]}, indent=2) + "\n")

    d = tmp("injection")
    r = cases.case_injection(d)
    save(out / "case04-injection", r, base, files=[
        (d / "injection/out/memory.json", "injection-out/memory.json"),
        (d / "injection/out/runs/run-synthetic-injection/trace.jsonl", "injection-out/trace.jsonl")])

    d = tmp("budget")
    r = cases.case_budget(d)
    save(out / "case05-shared-budget", r, base, files=[
        (d / "out/runs/run-synthetic-budget/trace.jsonl", "trace.jsonl"),
        (d / "out/runs/run-synthetic-budget/summary.json", "summary.json")])

    d = tmp("supervisor")
    r = cases.case_supervisor(d)
    save(out / "case06-and-16-supervisor-lock-forced-kill", r, base, files=[
        (d / "out/supervisor/run-synthetic-holder.json", "supervisor-record.json"),
        (d / "out/supervisor/run-synthetic-holder.incomplete-run.json", "incomplete-run.json"),
        (d / "out/runs/run-synthetic-holder/trace.jsonl", "holder-trace.jsonl")])

    for variant, name in (("0", "case07-stripe-0-jobs"), ("300", "case08-stripe-300-jobs"),
                          ("622", "case09-stripe-622-jobs"), ("conflict", "case10-conflicting-duplicate")):
        d = tmp(f"gate-{variant}")
        r = cases.case_listing(d, variant)
        run = d / f"out/runs/run-synthetic-gate-{variant}"
        save(out / name, r, base, files=[(run / "summary.json", "summary.json"), (run / "diff.json", "diff.json"),
                                         (run / "trace.jsonl", "trace.jsonl")])

    save(out / "case11-15-lookup-policy", {n: cases.case_policy(u) for n, u in cases.POLICY_URLS.items()}, base,
         label="OFFLINE policy decisions with a spy transport (no socket); synthetic URLs from EXPECTED.md\n")

    d = tmp("deadline")
    r = cases.case_deadline(d)
    save(out / "case16-deadline", r, base, files=[
        (d / "out/runs/run-synthetic-deadline/trace.jsonl", "trace.jsonl"),
        (d / "out/runs/run-synthetic-deadline/summary.json", "summary.json")])

    d = tmp("crash")
    r = cases.case_interrupted_commit(d)
    save(out / "case16-interrupted-commit", r, base)

    d = tmp("checker")
    r = cases.case_summary_checker(d)
    run = Path(r["run_dir"])
    save(out / "case17-summary-checker", r, base, files=[
        (run, "out/runs/run-synthetic-checker"), (r["corrupted_path"], "summary-corrupted-SYNTHETIC.json")])
    for kind in ("clean", "corrupted"):
        (out / "case17-summary-checker" / f"checker-{kind}.txt").write_text(
            f"$ checks/summary_check.py ... ({kind})\nexit {r[kind]['exit']}\n"
            + r[kind]["stdout"].replace(str(base), "<scratch>"))
    (out / "case17-summary-checker" / "static-import-check.json").write_text(
        json.dumps(cases.checker_imports_production(), indent=2) + "\n")

    # ---- checkers on saved JS3 evidence (offline, not EXPECTED cases) ----
    chk = EVIDENCE / "checks"
    chk.mkdir(parents=True, exist_ok=True)
    label = "OFFLINE check on saved JS3 evidence (read-only); not a JS4 run\n"
    claims = subprocess.run([sys.executable, "checks/sponsorship_quotes.py",
                             str(JS3 / "evidence/claims/claims-v1.jsonl"), str(JS3 / "evidence/claims/raw")],
                            cwd=PROJECT_DIR, capture_output=True, text=True)
    (chk / "sponsorship-quotes-js3-claims-v1.txt").write_text(
        label + "$ .venv/bin/python checks/sponsorship_quotes.py ../js3-filter-tool-score/evidence/claims/claims-v1.jsonl "
        "../js3-filter-tool-score/evidence/claims/raw\n" + f"exit {claims.returncode}\n" + claims.stdout)
    filt = base / "filter-v0.2-on-js3-live-text-1"
    f = subprocess.run([sys.executable, "-m", "agent.filter", "--run", str(JS3 / "evidence/runs/live-text-1"),
                        "--out", str(filt), "--rules", "v0.2"], cwd=PROJECT_DIR, capture_output=True, text=True)
    g3 = chk / "location-js3-live-text-1"
    g3.mkdir(exist_ok=True)
    (g3 / "LABEL.txt").write_text(label + "G3 comes from `python -m agent.filter --rules v0.2` (production filter) "
                                  f"run on the JS3 live-text-1 folder; filter exit {f.returncode}.\n")
    compact = [json.dumps({"board": x["board"], "id": x["id"], "gates": {"G3": x["gates"]["G3"]}})
               for x in map(json.loads, (filt / "results.jsonl").read_text().splitlines())]
    (g3 / "g3-results.jsonl").write_text("\n".join(compact) + "\n")
    for board, provider, raw in (("greenhouse/stripe", "greenhouse", "raw/greenhouse/stripe/attempt-1.raw"),
                                 ("ashby/notion", "ashby", "raw/ashby/notion/attempt-1.raw"),
                                 ("ashby/linear", "ashby", "raw/ashby/linear/attempt-1.raw")):
        p = subprocess.run([sys.executable, "checks/location_check.py", "--listing",
                            str(JS3 / "evidence/runs/live-text-1" / raw), "--provider", provider, "--board", board,
                            "--g3", str(g3 / "g3-results.jsonl")], cwd=PROJECT_DIR, capture_output=True, text=True)
        (g3 / f"{board.replace('/', '-')}.txt").write_text(
            f"$ .venv/bin/python checks/location_check.py --listing ../js3-filter-tool-score/evidence/runs/live-text-1/{raw} "
            f"--provider {provider} --board {board} --g3 evidence/checks/location-js3-live-text-1/g3-results.jsonl\n"
            f"exit {p.returncode}\n" + p.stdout)
    print("saved under", EVIDENCE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
