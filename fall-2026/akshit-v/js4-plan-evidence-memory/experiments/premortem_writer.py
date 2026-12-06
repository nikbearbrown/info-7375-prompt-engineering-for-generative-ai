"""One writer process for experiments/premortem.py. Not part of the agent.

    python -B experiments/premortem_writer.py <naive|protocol> <A|B> <notes path> <barrier dir>
Reads the notes, says "read" (a marker file), waits for the coordinator's signal, then writes its note.
Prints one JSON line describing what happened.
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent4 import store  # noqa: E402


def wait_for(p: Path, timeout=20):
    end = time.time() + timeout
    while not p.exists():
        if time.time() > end:
            raise SystemExit(f"timeout waiting for {p.name}")
        time.sleep(0.02)


def main():
    mode, role, path, barrier = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
    cur = store.read(path)
    base = cur["version"]
    data = json.loads(json.dumps(cur["doc"]["data"]))
    data["notes"].append({"worker": f"premortem-{role}", "kind": "premortem", "posting_id": None,
                          "title": None, "fields": {"written_by": role, "based_on": base}})
    (barrier / f"read_{role}").write_text(str(base))
    if mode == "naive":
        # Check now (passes: nobody has written yet), then write only after the signal.
        if store.read(path)["version"] != base:
            print(json.dumps({"role": role, "result": "refused at check"}))
            return
        wait_for(barrier / f"go_{role}")
        r = _blind_write(path, data, base, role)
        print(json.dumps({"role": role, "based_on": base, "result": "written", "version": r["version"]}))
        return
    wait_for(barrier / f"go_{role}")
    try:
        r = store.write(path, data, based_on=base, who=f"premortem-{role}")
        print(json.dumps({"role": role, "based_on": base, "result": "written", "version": r["version"]}))
    except store.StaleWrite as e:
        log = []
        r = store.update(path, lambda d: {**d, "notes": d["notes"] + [data["notes"][-1]]}, who=f"premortem-{role}",
                         log=log.append)
        print(json.dumps({"role": role, "based_on": base, "result": "stale write refused, then re-read and re-applied",
                          "refusal": str(e), "version": r["version"], "log": log}))


def _blind_write(path, data, base, role):
    """The write half of check-then-write (tests/wrong_versions.py): its check happened before the wait,
    so it writes version base+1 without looking again. Same as naive_check_then_write with time between."""
    import os, tempfile
    doc = {"version": base + 1, "based_on": base, "written_by": f"premortem-{role}", "written_at": store.now(), "data": data}
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    os.replace(tmp, path)
    return {"version": doc["version"]}


if __name__ == "__main__":
    main()
