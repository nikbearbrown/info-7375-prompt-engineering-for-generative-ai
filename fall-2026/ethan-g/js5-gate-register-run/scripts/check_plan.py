"""JS4 S0: check PLAN.md (sections 2-3) and print the result. Exit 0 if runnable, 1 if not.

    python3 -B scripts/check_plan.py [--out out/<run>/plan_check_A.txt]
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import plancheck  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args()
    r = plancheck.run_check()
    lines = [f"runnable: {'yes' if r['runnable'] else 'no'}", f"plan_executable_sha256: {r['plan_executable_sha256']}"]
    lines += [f"problem [{c}]: {m}" for c, m in r["problems"]]
    text = "\n".join(lines) + "\n"
    print(text, end="")
    if a.out:
        p = Path(a.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "x") as f:
            f.write(text)
    sys.exit(0 if r["runnable"] else 1)


if __name__ == "__main__":
    main()
