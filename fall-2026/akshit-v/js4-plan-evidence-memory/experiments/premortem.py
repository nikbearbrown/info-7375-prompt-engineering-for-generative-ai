"""The premortem, triggered on purpose (PLAN.md section 7): the lost update on the shared notes.

    python -B experiments/premortem.py
Prediction (written in PLAN.md v1, before the build): both workers read notes version N, each adds a
note, both write; the second write silently erases the first worker's note.
For each mode (naive check-then-write, then the real protocol), on a fresh copy of the real notes file:
  two processes A and B read version N  ->  A is told to write  ->  A finishes  ->  B is told to write.
Records the versions, what each process did, and whether A's note survived.
Writes out/premortem/report.json and report.md.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent4 import notes, policy, store  # noqa: E402

OUT = policy.OUT / "premortem"


def wait_for(p: Path, timeout=20):
    end = time.time() + timeout
    while not p.exists():
        if time.time() > end:
            raise SystemExit(f"timeout waiting for {p}")
        time.sleep(0.02)


def trial(mode: str) -> dict:
    folder = policy.check_write(OUT / mode)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    barrier = folder / "barrier"
    barrier.mkdir()
    path = folder / "notes.json"
    shutil.copyfile(notes.NOTES, path)
    before = store.read(path)
    procs = {r: subprocess.Popen([sys.executable, "-B", str(ROOT / "experiments" / "premortem_writer.py"), mode, r,
                                  str(path), str(barrier)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, encoding="utf-8") for r in "AB"}
    wait_for(barrier / "read_A")
    wait_for(barrier / "read_B")
    read_versions = {r: int((barrier / f"read_{r}").read_text()) for r in "AB"}
    (barrier / "go_A").write_text("go")
    out_a = procs["A"].communicate()[0]
    (barrier / "go_B").write_text("go")
    out_b = procs["B"].communicate()[0]
    after = store.read(path)
    ns = after["doc"]["data"]["notes"]
    survived = {r: any(n.get("worker") == f"premortem-{r}" for n in ns) for r in "AB"}
    return {"mode": mode, "notes_before": len(before["doc"]["data"]["notes"]), "version_before": before["version"],
            "both_read_version": read_versions,
            "A": json.loads(out_a.strip().splitlines()[-1]), "B": json.loads(out_b.strip().splitlines()[-1]),
            "version_after": after["version"], "notes_after": len(ns), "survived": survived,
            "lost_update": not all(survived.values())}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    results = [trial("naive"), trial("protocol")]
    policy.write_bytes(OUT / "report.json", (json.dumps(results, indent=1) + "\n").encode("utf-8"))
    lines = ["# Premortem: the lost update, triggered on purpose", "",
             "Prediction (PLAN.md v1, before the build): both workers read the notes at version N, each adds its note, "
             "both write; the second write silently erases the first worker's note.", "",
             "| mode | both read | A did | B did | version after | notes before → after | A's note survived | B's note survived | lost update |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['mode']} | v{r['both_read_version']['A']} / v{r['both_read_version']['B']} | {r['A']['result']} "
                     f"(v{r['A']['version']}) | {r['B']['result']} (v{r['B']['version']}) | v{r['version_after']} | "
                     f"{r['notes_before']} → {r['notes_after']} | {r['survived']['A']} | {r['survived']['B']} | "
                     f"**{r['lost_update']}** |")
    lines += ["", "Both trials ran on a copy of the real notes file after the day-2 run; the real file was not touched.",
              "Raw results: `out/premortem/report.json`; each trial's notes file and its version history: `out/premortem/<mode>/`."]
    policy.write_bytes(OUT / "report.md", ("\n".join(lines) + "\n").encode("utf-8"))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
