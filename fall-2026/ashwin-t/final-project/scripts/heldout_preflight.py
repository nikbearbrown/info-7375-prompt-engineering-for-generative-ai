#!/usr/bin/env python3
"""Infrastructure preflight for the held-out rerun. Touches no held-out data.

Attempt 1 was lost because the Mac slept through 93% of it: the lid was closed
at 14:56 with the machine on battery, and `caffeinate -i -s` does not prevent
clamshell sleep (`-s` applies only on AC power). See eval/HELD-OUT-ATTEMPT-1.md.

So the rerun does not assert that the machine will stay awake. It checks, and
refuses to start if it cannot. Every check below is about the machine or about
a DEVELOPMENT scenario. Nothing here reads, runs or looks at a held-out
scenario -- a preflight that touched the held-out set would be the first step
of tuning against it.

    python3 scripts/heldout_preflight.py           # checks + timed live calls
    python3 scripts/heldout_preflight.py --full    # also one dev scenario end to end

Exit 0 ready, 1 not ready.
"""
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

#: A development scenario, named explicitly so it is obvious in review that the
#: preflight does not go near the seven.
PREFLIGHT_SCENARIO = "bad-config-deploy-01"

#: What a healthy call looked like in development: median 26.15 s over 66 calls,
#: max 33.51 s. A preflight call far outside that means the machine is not ready,
#: whatever the reason.
HEALTHY_MAX_S = 90.0

results = []


def check(name, ok, detail):
    results.append((name, ok, detail))
    print("  [%s] %-34s %s" % ("ok" if ok else "XX", name, detail))
    return ok


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout
    except Exception as exc:  # noqa: BLE001
        return "ERROR: %s" % exc


def main(argv):
    full = "--full" in argv[1:]
    print("Held-out rerun preflight")
    print("scenario used for live checks: %s (development split)" % PREFLIGHT_SCENARIO)
    print()

    print("the freeze")
    frozen = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "verify_freeze.py")],
                            capture_output=True, text=True)
    check("frozen files unchanged", frozen.returncode == 0,
          frozen.stdout.strip().splitlines()[-1] if frozen.stdout.strip() else "no output")

    print()
    print("power and sleep -- this is what attempt 1 got wrong")
    batt = run(["pmset", "-g", "batt"])
    on_ac = "AC Power" in batt
    charge = batt.split("\t")[1].split(";")[0].strip() if "\t" in batt else "?"
    check("connected to AC power", on_ac,
          "AC Power, %s" % charge if on_ac else "ON BATTERY (%s) -- plug it in" % charge)

    clam = run(["ioreg", "-r", "-k", "AppleClamshellState", "-d", "4"])
    closed = '"AppleClamshellState" = Yes' in clam
    check("lid open", not closed,
          "open" if not closed else "CLOSED -- clamshell sleep is what killed attempt 1")

    sleep_disabled = "1" in [ln.split()[-1] for ln in run(["pmset", "-g"]).splitlines()
                             if ln.strip().startswith("disablesleep")] or []
    check("sleep settings read", True,
          "disablesleep=%s" % ("1" if sleep_disabled else "0 (AC + lid open is enough)"))

    print()
    print("the model")
    try:
        import urllib.request
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=10) as r:
            tags = json.loads(r.read().decode())
        names = [m["name"] for m in tags.get("models", [])]
        check("ollama reachable", True, "%d model(s)" % len(names))
        check("qwen2.5:7b present", "qwen2.5:7b" in names, ", ".join(names) or "none")
    except Exception as exc:  # noqa: BLE001
        check("ollama reachable", False, str(exc))
        names = []

    print()
    print("disk")
    free_gb = shutil.disk_usage(ROOT).free / 1e9
    check("free space", free_gb > 5.0, "%.1f GB" % free_gb)

    print()
    print("live calls through the frozen adapter (both context lengths)")
    from agent import model as agent_model
    prompt = "Reply with exactly this JSON and nothing else: {\"ok\": true}"
    for num_ctx in (8192, 32768):
        os.environ["TRACECASE_OLLAMA_NUM_CTX"] = str(num_ctx)
        started = time.time()
        result, failure = agent_model.call_ollama(prompt, timeout=HEALTHY_MAX_S)
        took = time.time() - started
        if failure is not None:
            check("num_ctx %d" % num_ctx, False,
                  "%s: %s" % (failure["kind"], failure["reason"]))
        else:
            check("num_ctx %d" % num_ctx, took <= HEALTHY_MAX_S,
                  "%.1f s (development median was 26.1 s)" % took)
    os.environ.pop("TRACECASE_OLLAMA_NUM_CTX", None)

    if full:
        print()
        print("one development scenario, end to end, into a scratch directory")
        scratch = os.path.join(ROOT, ".preflight-scratch")
        os.makedirs(scratch, exist_ok=True)
        started = time.time()
        proc = subprocess.run(
            [sys.executable, "-m", "eval.baseline",
             "--bundle", os.path.join("faults", "scenarios", PREFLIGHT_SCENARIO),
             "--scenario-id", PREFLIGHT_SCENARIO,
             "--adapter", "ollama", "--experiment", "A",
             "--context-length", "8192",
             "--run-id", "preflight", "--out-dir", scratch,
             "--call-log-dir", os.path.join(scratch, "calls"),
             "--no-warm-up", "--quiet"],
            cwd=ROOT, capture_output=True, text=True)
        took = time.time() - started
        check("dev scenario completed", proc.returncode in (0, 1),
              "exit %d in %.0f s" % (proc.returncode, took))
        shutil.rmtree(scratch, ignore_errors=True)

    print()
    failed = [n for n, ok, _ in results if not ok]
    if failed:
        print("NOT READY -- %d check(s) failed: %s" % (len(failed), ", ".join(failed)))
        print("Fix these before running the rerun. Do not start it anyway and")
        print("hope; that is how attempt 1 was lost.")
        return 1
    print("READY. %d checks passed." % len(results))
    print("Keep the lid open and the power connected until the runner prints DONE.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
