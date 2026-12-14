"""PREMORTEM.md trigger: the lost update, forced on purpose with two real OS
processes and a barrier, on a SCRATCH copy of the notes (out/premortem/).

    python3 -B demos/premortem_trigger.py

Interleaving forced: A reads v_k; B reads v_k; A writes; B writes from its
old copy. Run 1 uses a WRONG VERSION store (labeled) that ignores the
version. Run 2 uses agent/memory.Store (compare-and-swap).
"""

import json
import multiprocessing as mp
import os
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent import memory  # noqa: E402

OUT = ROOT / "out" / "premortem"


class WrongVersionStore(memory.Store):
    """WRONG VERSION (for the demonstration only): writes whatever it is
    given, ignoring base_version, like a plain json.dump would."""

    def write(self, state, base_version):
        cur = self.read()["version"]
        out = dict(state, version=cur + 1)
        self.path.write_text(json.dumps(out, indent=1) + "\n")
        return out["version"]


def real_notes():
    """Three real A and B notes from memory/notes.json, re-labeled for a
    scratch run so they can be written again."""
    n = json.loads((ROOT / "memory/notes.json").read_text())["notes"]
    keys = sorted(k for k, v in n.items() if "B" in v)[:3]
    a = [dict(n[k]["A"][0], run="premortem") for k in keys]
    b = [dict(n[k]["B"][0], run="premortem") for k in keys]
    return keys, a, b


def worker(name, store_cls, notes, known, path, barrier, a_done, log):
    store = store_cls(path, path.parent / (path.stem + "-versions"),
                      empty=memory.empty_notes)
    copy = store.read()                                   # step 1 / 2
    log.put(f"{name} read version {copy['version']}")
    barrier.wait()                                        # both have read
    if name == "B":
        a_done.wait()                                     # step 3 first
    s = copy
    for n in notes:
        s = memory.add_note(s, n, known)
    try:
        v = store.write(s, base_version=copy["version"])  # step 3 / 4
        log.put(f"{name} wrote from base v{copy['version']} -> v{v}")
    except memory.StaleWrite as e:
        log.put(f"{name} REJECTED: StaleWrite: {e}")
        cur = store.read()                                # re-read, recompute
        s = cur
        for n in notes:
            s = memory.add_note(s, n, known)
        v = store.write(s, base_version=cur["version"])
        log.put(f"{name} re-read v{cur['version']}, re-applied only its own "
                f"{len(notes)} notes -> v{v}")
        # PLAN v1 §4 S5->S6: did A's notes change after B sampled them?
        a_then = {k: x.get("A") for k, x in copy["notes"].items()}
        a_now = {k: x.get("A") for k, x in cur["notes"].items()}
        if a_then != a_now:
            log.put(f"{name}: S5->S6 check: A's notes changed after B "
                    "sampled (v" + str(copy["version"]) + " -> v"
                    + str(cur["version"]) + ") -> S6 would HALT")
    if name == "A":
        a_done.set()


def trial(label, store_cls):
    d = OUT / label
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    path = d / "notes.json"
    keys, a, b = real_notes()
    known = set(keys)
    ctx = mp.get_context("spawn")
    barrier, a_done, log = ctx.Barrier(2), ctx.Event(), ctx.Queue()
    ps = [ctx.Process(target=worker, args=(n, store_cls, notes, known, path,
                                           barrier, a_done, log))
          for n, notes in (("A", a), ("B", b))]
    [p.start() for p in ps]
    [p.join(60) for p in ps]
    lines = []
    while not log.empty():
        lines.append(log.get())
    final = json.loads(path.read_text())
    have = {k: sorted(v) for k, v in final["notes"].items()}
    lost = [k for k in keys if "A" not in have.get(k, [])]
    result = {"label": label, "pids": [p.pid for p in ps],
              "exitcodes": [p.exitcode for p in ps], "events": lines,
              "final_version": final["version"], "workers_per_key": have,
              "A_notes_lost_for": lost}
    (d / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    return result


def main():
    for label, cls in (("1-wrong-version-plain-overwrite", WrongVersionStore),
                       ("2-my-design-compare-and-swap", memory.Store)):
        r = trial(label, cls)
        print(f"== {label}")
        for e in r["events"]:
            print("  ", e)
        print(f"   final v{r['final_version']}; workers per key: "
              f"{r['workers_per_key']}")
        print(f"   A's notes lost for: {r['A_notes_lost_for'] or 'none'}")


if __name__ == "__main__":
    main()
