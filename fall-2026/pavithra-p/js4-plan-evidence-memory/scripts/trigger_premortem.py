"""TRIGGERED ON PURPOSE: the premortem failure (PREMORTEM.md), a watcher killed in the middle of saving memory.

    python3 scripts/trigger_premortem.py --replay runs/<day-1 run id>

1. Copies the real memory versions into runs/<id>-premortem/memory-copy/ (the real memory/ is never touched).
2. Starts a real watcher B process on that copy, in REPLAY (board lists read from the saved Day 1 run, no network)
   and with no Claude calls, with the test-only pause between the temporary file and its version name.
3. When the watcher reports that it is paused, sends it SIGKILL.
4. Checks the five "safe" conditions from PREMORTEM.md section 3 and writes premortem-result.md.
"""
import argparse
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent4 import common, memory  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", required=True, help="runs/<id> of the Day 1 run")
    args = ap.parse_args()
    pol = common.policy()
    run_id = common.stamp() + "-premortem"
    run_dir = common.RUNS / run_id
    copy = run_dir / "memory-copy"
    copy.mkdir(parents=True)
    for n in memory.versions(common.MEMORY):
        shutil.copy2(memory.path_of(common.MEMORY, n), copy)
    n = memory.versions(copy)[-1]
    before = common.sha256_file(memory.path_of(copy, n))
    started = common.now_iso()

    cmd = [sys.executable, "-m", "agent4", "watcher", "--name", "B", "--run", run_id, "--memory", str(copy),
           "--replay", args.replay, "--no-claude", "--pause-before-link", "120"]
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    marker = run_dir / "paused-B.txt"
    t0 = time.monotonic()
    while not marker.exists() and proc.poll() is None and time.monotonic() - t0 < 300:
        time.sleep(0.2)
    reached = marker.exists()
    killed_at = None
    if reached:
        os.kill(proc.pid, signal.SIGKILL)
        killed_at = common.now_iso()
    out, _ = proc.communicate()

    tmp_files = sorted(p.name for p in copy.iterdir() if p.name.startswith(".tmp-B-"))
    after_versions = memory.versions(copy)
    try:
        m, state = memory.read_latest(copy)
        s1 = (m, memory.validate(state, m))
    except memory.MemoryUnreadable as e:
        s1 = (None, [str(e)])
    exit_file = run_dir / "exit-B.json"
    conditions = [
        ("1. there is no state.v%d.json (no half version)" % (n + 1), (n + 1) not in after_versions),
        ("2. the highest version is still v%d with the same sha256" % n,
         after_versions[-1] == n and common.sha256_file(memory.path_of(copy, n)) == before),
        ("3. the next read (S1) uses v%d and passes its edge condition" % n, s1[0] == n and s1[1] == []),
        ("4. the temporary file is left behind and is not read as memory", bool(tmp_files) and s1[0] == n),
        ("5. the killed watcher has no committed exit file", not exit_file.exists()),
    ]
    safe = reached and all(ok for _, ok in conditions)
    lines = [f"# Premortem trigger: TRIGGERED ON PURPOSE, run {run_id}", "",
             f"Started {started}. Real memory/ untouched; the watcher ran on a copy of versions {memory.versions(common.MEMORY)}.",
             f"Command: `{' '.join(Path(c).name if c == sys.executable else c for c in cmd)}`", "",
             f"Watcher B reached the pause before the link: {'yes' if reached else 'NO'}"
             + (f" ({marker.read_text().strip()})" if reached else ""),
             f"SIGKILL sent at {killed_at}; the process ended with code {proc.returncode} (-9 means killed by SIGKILL).", "",
             f"Before the kill: highest version v{n}, sha256 {before}.",
             f"After the kill: versions {after_versions}; temporary files left: {tmp_files}.", "",
             "## The five conditions (PREMORTEM.md section 3)", ""]
    lines += [f"- {'PASS' if ok else 'FAIL'}: {text}" for text, ok in conditions]
    lines += ["", f"Result: {'safe, all five hold' if safe else 'NOT safe, see the failed condition'}.", "",
              "## Watcher output before the kill", "", "```text", out.strip() or "(none)", "```"]
    pol.write_text(run_dir / "premortem-result.md", "\n".join(lines) + "\n")
    print("\n".join(lines[:16]))
    return 0 if safe else 1


if __name__ == "__main__":
    sys.exit(main())
