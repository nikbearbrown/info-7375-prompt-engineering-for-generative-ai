"""JS4 C3b (added after the runs, 2026-12-06): F3's remote reading against Lever's workplaceType field, on the saved Day-2 snapshot.
No network. Writes out/<run>/c3b_remote.json and refuses to overwrite it.

    /usr/bin/python3 -B scripts/js4_check_remote.py --run 2026-12-06
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import js4claims  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args()
    r = js4claims.check_remote(ROOT / "snapshot" / a.run)
    r["added_after_the_runs"] = "C3b was not in PLAN.md v1; added 2026-12-06 after Ethan's review of Step 2, run on the saved Day-2 snapshot"
    out = ROOT / "out" / a.run / "c3b_remote.json"
    with open(out, "x") as f:
        f.write(json.dumps(r, indent=1) + "\n")
    print(json.dumps({"agree": r["agree"], "field_remote_f3_not": len(r["field_remote_f3_not"]),
                      "f3_remote_field_not": len(r["f3_remote_field_not"])}))


if __name__ == "__main__":
    main()
