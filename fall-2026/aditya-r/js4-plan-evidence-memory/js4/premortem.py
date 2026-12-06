"""PREMORTEM P1, triggered on purpose (PLAN R8, E16).

Two real watcher processes share one sandbox memory and one notes file:
- the base v1 holds the 2026-10-30 Databricks capture (REPLAY);
- W-GH replays the 2026-11-10 Databricks, Figma and 404-board captures;
- W-AB replays the 2026-11-10 Notion capture.

Both stop after reading the head and wait at a barrier until both have read. The harness then releases W-GH
and lets it finish before releasing W-AB: the interleaving P1 predicts. The control runs the same interleaving
against LastWriterWinsStore, a planted wrong version that copies the JS2 save_state pattern
(read-modify-write, then os.replace).
"""
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from js4 import captures, memory

OCT30 = "raw/js1_20261030T213823Z_greenhouse_databricks.json.gz"
GH = ["raw/js2_20261110T232115022Z_01_greenhouse_databricks_a1.json.gz",
      "raw/js2_20261110T232115022Z_02_greenhouse_figma_a1.json.gz",
      "raw/js2_20261110T232115022Z_04_greenhouse_js2-no-such-board-zzz_a1.json.gz"]
AB = ["raw/js2_20261110T232115022Z_03_ashby_notion_a1.json.gz"]
S50 = "ashby:notion:85947779-6b87-466a-98bc-30a640448c28"


class LastWriterWinsStore(memory.VersionedStore):
    """PLANTED WRONG VERSION (control only). One seen.json, read-modify-write, os.replace; never rejects."""

    def head(self):
        p = self.dir / "seen.json"
        if not p.exists():
            return 0, None
        s = json.loads(p.read_bytes())
        return s["version"], s

    def write(self, state, *, based_on, writer, label, accepted_notes=(), changes=()):
        self.dir.mkdir(parents=True, exist_ok=True)
        obj = dict(state, version=based_on + 1, based_on_version=based_on, writer=writer, label=label,
                   written_utc=memory.utc_now(), accepted_notes=list(accepted_notes), changes=list(changes),
                   parent_sha256=None, schema=memory.SCHEMA)
        hist = self.dir / "history"
        hist.mkdir(exist_ok=True)
        (hist / f"seen.v{based_on + 1:04d}.{writer}.json").write_bytes(memory.canonical(obj))  # evidence only
        tmp = self.dir / f"seen.json.tmp-{writer}"
        tmp.write_bytes(memory.canonical(obj))
        os.replace(tmp, self.dir / "seen.json")
        return based_on + 1


def _watcher(root, sandbox, watcher, replays, trace, store, barrier=None):
    cmd = [sys.executable, "-m", "js4.watcher", "--watcher", watcher, "--memory", str(sandbox), "--root", str(root),
           "--trace", str(trace), "--store", store]
    for r in replays:
        cmd += ["--replay", r]
    if barrier:
        cmd += ["--barrier", str(barrier)]
    return subprocess.Popen(cmd, cwd=str(captures.ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def _wait_files(paths, timeout=180):
    end = time.monotonic() + timeout
    while not all(p.exists() for p in paths):
        if time.monotonic() > end:
            raise TimeoutError(f"barrier: {paths} never appeared")
        time.sleep(0.01)


def run(out_dir, root=captures.ROOT, control=False, archive=False):
    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    sandbox, barrier, trace = out_dir / "sandbox_memory", out_dir / "barrier", out_dir / "trace.jsonl"
    barrier.mkdir(parents=True)
    kind = "last-writer-wins-control" if control else "versioned"
    store = LastWriterWinsStore(sandbox) if control else memory.VersionedStore(sandbox)

    def log(event, **kw):
        with open(trace, "a", encoding="utf-8") as f:
            f.write(json.dumps({"watcher": "harness", "event": event, "monotonic_ns": time.monotonic_ns(),
                                "utc": memory.utc_now(), **kw}, sort_keys=True) + "\n")

    base = _watcher(root, sandbox, "W-GH", [OCT30], out_dir / "base_trace.jsonl", kind)  # setup, kept apart
    codes = {"base W-GH": base.wait()}
    log("base v1 written (Oct 30 Databricks, REPLAY)")
    gh = _watcher(root, sandbox, "W-GH", GH, trace, kind, barrier)
    ab = _watcher(root, sandbox, "W-AB", AB, trace, kind, barrier)
    _wait_files([barrier / "W-GH.read", barrier / "W-AB.read"])
    log("both watchers have read the head; releasing W-GH only")
    (barrier / "W-GH.go").touch()
    codes["W-GH"] = gh.wait()
    v2 = sandbox / "versions" / "seen.v0002.json"
    before = hashlib.sha256(v2.read_bytes()).hexdigest() if v2.exists() else None
    log("W-GH finished; releasing W-AB", v2_sha256=before)
    (barrier / "W-AB.go").touch()
    codes["W-AB"] = ab.wait()
    after = hashlib.sha256(v2.read_bytes()).hexdigest() if v2.exists() else None
    log("W-AB finished", v2_sha256=after)
    stderr = {"W-GH": gh.stderr.read(), "W-AB": ab.stderr.read()}

    n, final = store.head()
    cid = {r: captures.load_file(root, r)["capture_id"] for r in GH[:2] + AB}
    gh_ok = all(cid[r] in final["captures"] for r in GH[:2]) and any(
        e["e"] == "absent_from_verified_complete_board" for p in final["postings"].values() for e in p["events"])
    ab_ok = cid[AB[0]] in final["captures"] and S50 in final["postings"]
    notes = store.notes()
    accepted = set()
    if not control:
        for i in range(1, n + 1):
            accepted |= set(store.read(i)["accepted_notes"])
    else:
        accepted = set(final["accepted_notes"])
    ab1 = [x["note_id"] for x in notes if x["watcher"] == "W-AB" and x["attempt"] == 1]
    ab2 = [x["note_id"] for x in notes if x["watcher"] == "W-AB" and x["attempt"] == 2]
    events = [json.loads(l) for l in trace.read_text().splitlines()]
    events.sort(key=lambda e: e["monotonic_ns"])
    result = {
        "label": "TRIGGERED ON PURPOSE (sandbox; REPLAY of saved LIVE captures)",
        "store": kind, "exit_codes": codes, "stderr": {k: v[-500:] for k, v in stderr.items() if v},
        "log": [{k: e[k] for k in e if k != "monotonic_ns"} | {"t_ms": round((e["monotonic_ns"] - events[0]["monotonic_ns"]) / 1e6, 1)}
                for e in events],
        "rejections": store.rejections(),
        "accepted_v2_sha256_before": before, "accepted_v2_sha256_after": after,
        "final_version": n, "final_writer": final["writer"],
        "final_contains_gh_update": gh_ok, "final_contains_ab_update": ab_ok,
        "both_intended_observations_survived": gh_ok and ab_ok,
        "notes_total": len(notes), "notes_by_watcher_attempt": {
            f"{w} attempt {a}": sum(1 for x in notes if x["watcher"] == w and x["attempt"] == a)
            for w, a in sorted({(x["watcher"], x["attempt"]) for x in notes})},
        "rejected_attempt_notes_accepted": bool(set(ab1) & accepted) if ab1 and ab2 else None,
        "retry_notes_accepted": (set(ab2) <= accepted) if ab2 else None,
    }
    if control:
        result["rejected_attempt_notes_accepted"] = None
        result["retry_notes_accepted"] = None
    if archive:  # keep the evidence small: versions gzipped, with the sha256 of the uncompressed bytes
        vdir = out_dir / "versions"
        vdir.mkdir()
        src = sorted((sandbox / "versions").glob("seen.v*.json")) if not control else \
            sorted((sandbox / "history").glob("*.json")) + [sandbox / "seen.json"]
        result["versions_sha256"] = {}
        for p in src:
            b = p.read_bytes()
            result["versions_sha256"][p.name] = hashlib.sha256(b).hexdigest()
            (vdir / (p.name + ".gz")).write_bytes(gzip.compress(b, mtime=0))
        for name in ("NOTES.jsonl", "rejections.jsonl"):
            if (sandbox / name).exists():
                shutil.copy(sandbox / name, out_dir / name)
        shutil.rmtree(sandbox)
        shutil.rmtree(barrier)
    (out_dir / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    return result
