"""One search run: workers A and B as two separate processes at the same time, then the commit step.

python -m agent.js4 --run <run-id> --mode live|replay [--first-run] [--plant-error]
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--mode", required=True, choices=["live", "replay"])
    ap.add_argument("--first-run", action="store_true")
    ap.add_argument("--plant-error", action="store_true")
    a = ap.parse_args(argv)
    extra = ["--first-run"] if a.first_run else []
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    procs = [subprocess.Popen([sys.executable, "-m", "agent.worker", "--worker", w, "--run", a.run, "--mode", a.mode]
                              + extra, cwd=ROOT, env=env) for w in ("A", "B")]
    codes = [p.wait() for p in procs]
    if any(codes):
        print(f"a worker failed {codes}; the commit step does not run")
        return 2
    return subprocess.call([sys.executable, "-m", "agent.commit", "--run", a.run] + extra
                           + (["--plant-error"] if a.plant_error else []), cwd=ROOT, env=env)


if __name__ == "__main__":
    sys.exit(main())
