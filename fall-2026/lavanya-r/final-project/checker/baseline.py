"""The baseline: run every code-block command in order and flag the first failure.

The professor's comparison point. No Claude, no preflight, no prose steps, no promised-output
check and no signal lists: exit code 0 is pass, the first non-zero exit is fail, and the rest is
not run. It uses the same sandbox and the same environments as the README Checker, so the only
difference between the two is the checker's judgment.

  python -m checker.baseline MANIFEST.json --out OUT_DIR

Boundary: the baseline does not pass the human gate. It runs only the fixtures named in a
manifest in this repository, in the same sandbox (no host folders, no host environment, no
internet; container deleted afterwards).
"""
import argparse
import json
import os
import sys

from .extract import extract_code_steps


def run_baseline(readme_text, sandbox_factory, *, fixture=None, timeout_s=300):
    steps = extract_code_steps(readme_text)
    rows, failed = [], False
    with sandbox_factory() as box:
        if fixture:
            box.copy_in(fixture)
        for s in steps:
            if failed:
                rows.append({"step": s, "readme_line": s.readme_line, "label": "not run", "receipt": None})
                continue
            r = box.run(s.command, readme_line=s.readme_line, timeout_s=timeout_s)
            label = "pass" if r.exit_code == 0 and not r.timed_out else "fail"
            failed = label == "fail"
            rows.append({"step": s, "readme_line": s.readme_line, "label": label, "receipt": r})
    return rows


def save(out_dir, readme_path, rows):
    """Same receipt layout as the checker, so one scorer reads both."""
    os.makedirs(os.path.join(out_dir, "receipts"), exist_ok=True)
    lines = ["# Baseline report (run every code-block command, flag the first failure)", "",
             f"- README: `{readme_path}`", "",
             "| Step | README line | Command | Exit code | Result |", "|---|---|---|---|---|"]
    for row in rows:
        s, r = row["step"], row["receipt"]
        with open(os.path.join(out_dir, "receipts", f"step-{s.id:02d}.json"), "w") as f:
            json.dump({"step": s.to_dict(), "status": "ran" if r else "not run",
                       "verdict": None if row["label"] == "not run" else {"label": row["label"]},
                       "receipt": r.to_dict() if r else None}, f, indent=2)
        code = "not run" if r is None else str(r.exit_code)
        lines.append(f"| {s.id} | {s.readme_line} | `{s.command.replace('|', chr(92) + '|')}` | {code} | **{row['label']}** |")
    with open(os.path.join(out_dir, "report.md"), "w") as f:
        f.write("\n".join(lines) + "\n")


def main(argv=None):
    from .__main__ import IMAGE, _sandbox_for
    ap = argparse.ArgumentParser(prog="python -m checker.baseline")
    ap.add_argument("manifest")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    with open(a.manifest) as f:
        m = json.load(f)
    for fx in m["fixtures"]:
        readme_path = os.path.join(fx["path"], "README.md")
        with open(readme_path) as f:
            readme = f.read()
        rows = run_baseline(readme, _sandbox_for(IMAGE, fx.get("environment", "none")), fixture=fx["path"])
        save(os.path.join(a.out, fx["name"]), readme_path, rows)
        print(f"{fx['name']}: " + ", ".join(f"{r['readme_line']}:{r['label']}" for r in rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
