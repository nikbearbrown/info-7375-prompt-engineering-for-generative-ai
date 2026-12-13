"""Make the SEEDED planted-error summary for the trace recount (EVIDENCE.md).

Usage (from the js4-plan-evidence-memory folder):
    python3 scripts/plant_summary_error.py runs/20261206T190004Z fixtures/seeded/SEEDED_summary_planted_wrong.json

Copies the run's real summary.json, changes exactly one number (requests_used becomes 99), labels
the copy SEEDED, and writes it to the given path. The run's own summary.json is never changed.
Written by Claude Code (claude-opus-5-5), 2026-12-06. Stdlib only.
"""
import json
import sys

run_dir, out = sys.argv[1].rstrip("/"), sys.argv[2]
s = json.load(open(f"{run_dir}/summary.json", encoding="utf-8"))
true_value = s["requests_used"]
s["requests_used"] = 99
s["label"] = "SEEDED"
s["seeded_note"] = (f"SEEDED by scripts/plant_summary_error.py from {run_dir}/summary.json: requests_used changed "
                    f"from {true_value} to 99 on purpose; every other field is a copy")
with open(out, "w", encoding="utf-8") as f:
    json.dump(s, f, indent=2)
    f.write("\n")
print(f"wrote {out}: requests_used {true_value} -> 99 (planted)")
