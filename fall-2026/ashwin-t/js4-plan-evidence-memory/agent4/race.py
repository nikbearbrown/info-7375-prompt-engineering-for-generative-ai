"""SEEDED premortem trigger: two real watcher processes read the same notes revision, then both write.

`race(root, raws, safe=True)` starts one OS process per board. Each process parses its board's saved raw
response, reads shared/notes.json, writes a marker, and waits at a file barrier until both processes have
read the same revision. Then both submit at once.

safe=True   the production protocol (watcher.submit: expected revision/hash, lock, reread, rebase once).
safe=False  WRONG VERSION, labeled: read, wait, then os.replace the merged snapshot with no lock and no
            revision check. This is the lost update the premortem predicts. It exists only here.

No network is used. Everything happens under `root`, which must be a seeded demo or test folder.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from . import greenhouse, schema
from .canon import bytes_hash, pretty_bytes, utc_now, write_json
from .watcher import merge, notes_store, submit

BARRIER_TIMEOUT = 20.0


def _barrier(bdir: Path, board: str, rev: int):
    (bdir / f"{board}.read").write_text(str(rev))
    end = time.monotonic() + BARRIER_TIMEOUT
    while len(list(bdir.glob("*.read"))) < 2:
        if time.monotonic() > end:
            raise TimeoutError("barrier: the other watcher never read the notes")
        time.sleep(0.005)
    (bdir / "go").touch()


def _notes_for(raw_path: Path, board: str, run_id: str, observed_utc: str):
    raw = raw_path.read_bytes()
    parsed = greenhouse.parse_list(raw, board)
    sha = bytes_hash(raw)
    note = {"watcher": f"watcher-{board}", "run_id": run_id, "mode": "seeded", "observed_utc": observed_utc,
            "status": "incomplete" if parsed["problems"] else "complete", "count": len(parsed["postings"]),
            "meta_total": parsed["meta_total"], "source_sha256": sha, "source_raw": str(raw_path.name),
            "problems": parsed["problems"]}
    pnotes = [{"key": p["key"], "board": board, "id": p["id"], "title": p["title"], "location": p["location"]["name"],
               "updated_at": p["updated_at"], "source_sha256": sha, "run_id": run_id, "watcher": note["watcher"]}
              for p in parsed["postings"]]
    return note, pnotes


def unsafe_submit(store, namespace, board, note, pnotes, after_read):
    """WRONG VERSION (premortem control). Never used by the agent."""
    doc, rev, _ = store.read()
    after_read(rev)
    new = merge(doc, namespace, board, note, pnotes)
    store.path.parent.mkdir(parents=True, exist_ok=True)
    tmp = store.path.with_name(f".{store.path.name}.{os.getpid()}.unsafe.tmp")
    tmp.write_bytes(pretty_bytes(new))
    os.replace(tmp, store.path)
    return {"result": "overwrote-without-check", "from_revision": rev, "revision": new["revision"]}


def worker_main(argv) -> int:
    root, board, raw_path, safe, run_id, observed = argv
    root = Path(root)
    store = notes_store(root)
    note, pnotes = _notes_for(Path(raw_path), board, run_id, observed)
    bdir = root / "barrier"
    events = root / f"worker-{board}.jsonl"

    def hook(rev):
        if not (bdir / f"{board}.read").exists():
            _barrier(bdir, board, rev)

    def log(e):
        with open(events, "a") as fh:
            fh.write(json.dumps(dict(e, utc=utc_now(), pid=os.getpid())) + "\n")

    if safe == "1":
        res = submit(store, "seeded", board, note, pnotes, rebases=1, after_read=hook, log=log)
    else:
        res = unsafe_submit(store, "seeded", board, note, pnotes, hook)
    log({"event": "result", **res})
    return 0


def race(root: Path, raws: dict, safe: bool, run_id: str, observed_utc: str) -> dict:
    root = Path(root)
    (root / "barrier").mkdir(parents=True, exist_ok=True)
    store = notes_store(root)
    before = store.read()
    procs = [subprocess.Popen([sys.executable, "-m", "agent4.race", str(root), b, str(p), "1" if safe else "0",
                               run_id, observed_utc], cwd=str(Path(__file__).resolve().parent.parent))
             for b, p in raws.items()]
    codes = [p.wait(timeout=60) for p in procs]
    doc, rev, h = store.read()
    doc = doc or schema.empty("seeded")
    boards_now = {bk: n["run_id"] for bk, n in doc["boards"].items()}
    per_board = {b: sum(1 for v in doc["postings"].values() if v["board"] == b and v["run_id"] == run_id)
                 for b in raws}
    worker_events = {b: [json.loads(l) for l in (root / f"worker-{b}.jsonl").read_text().splitlines()]
                     for b in raws if (root / f"worker-{b}.jsonl").exists()}
    result = {"safe": safe, "exit_codes": codes, "revision_before": before[1], "revision_after": rev,
              "board_note_run_ids": boards_now, "postings_from_this_race": per_board,
              "both_updates_kept": all(boards_now.get(f"greenhouse/{b}") == run_id for b in raws),
              "worker_events": worker_events}
    write_json(root / "race-result.json", result)
    return result


if __name__ == "__main__":
    sys.exit(worker_main(sys.argv[1:]))


JS1_OCT31 = "../js1-contract-and-watch/runs/2026-10-31T16-09-43Z/raw-response.json"
JS2_NOV9 = "../js2-loop-tools-diff/runs/2026-11-09T20-21-52Z-live/raw/greenhouse__{board}__attempt-1.json"


def premortem_trigger(project: Path, out: Path) -> int:
    """SEEDED trigger for PREMORTEM.md. Saved real responses only; no network.

    Revision 1: klaviyo notes from JS1's saved 2026-10-31 response. Then two watcher processes race to add the
    saved 2026-11-09 klaviyo and hubspotjobs responses from JS2, once with the wrong version and once with the design.
    """
    import shutil
    project, out = Path(project), Path(out)
    if out.exists():
        print(f"{out} exists; refusing to overwrite an earlier trigger")
        return 2
    src = out / "sources"
    src.mkdir(parents=True)
    shutil.copy(project / JS1_OCT31, src / "klaviyo-2026-10-31.json")
    for b in ("klaviyo", "hubspotjobs"):
        shutil.copy(project / JS2_NOV9.format(board=b), src / f"{b}-2026-11-09.json")
    results = {}
    for label, safe in (("wrong-version", False), ("design", True)):
        root = out / label
        root.mkdir()
        note, pnotes = _notes_for(src / "klaviyo-2026-10-31.json", "klaviyo", "js1-2026-10-31-seeded",
                                  "2026-10-31T16:09:43Z")
        r1 = submit(notes_store(root), "seeded", "klaviyo", note, pnotes, rebases=0)
        assert r1["revision"] == 1, r1
        results[label] = race(root, {b: src / f"{b}-2026-11-09.json" for b in ("klaviyo", "hubspotjobs")},
                              safe=safe, run_id="js2-2026-11-09-seeded", observed_utc="2026-11-09T20:21:52Z")
        results[label]["kept_board_notes"] = {bk: n["run_id"] for bk, n in notes_store(root).read()[0]["boards"].items()}
    write_json(out / "trigger-result.json", {"label": "SEEDED premortem trigger (saved responses, no network)",
                                             "utc": utc_now(), "results": results})
    for label, r in results.items():
        print(f"{label}: revision {r['revision_before']} -> {r['revision_after']}; both updates kept: "
              f"{r['both_updates_kept']}; board notes now from {r['kept_board_notes']}")
    return 0


DEC6_LIVE = "runs/2026-12-06T18-57-28Z-live/raw/list__greenhouse__{board}__attempt-1.json"


def premortem_trigger_dec6(project: Path, out: Path) -> int:
    """SEEDED trigger for Ashwin's premortem (MY-DECISIONS.md Part B). Saved responses only; no network.

    Both copies start from EMPTY notes (revision 0) in their own folder under `out`; the live state/ and shared/
    folders are never opened. Two watcher processes race to write the 2026-12-06 live list responses (klaviyo and
    hubspotjobs), once with the labeled wrong version and once with the design.
    """
    import shutil
    project, out = Path(project), Path(out)
    if out.exists():
        print(f"{out} exists; refusing to overwrite an earlier trigger")
        return 2
    boards = ("klaviyo", "hubspotjobs")
    src = out / "sources"
    src.mkdir(parents=True)
    sources = {}
    for b in boards:
        orig = project / DEC6_LIVE.format(board=b)
        shutil.copy(orig, src / f"{b}-2026-12-06.json")
        sources[b] = {"copied_from": DEC6_LIVE.format(board=b), "sha256": bytes_hash((src / f"{b}-2026-12-06.json").read_bytes()),
                      "postings": len(greenhouse.parse_list((src / f"{b}-2026-12-06.json").read_bytes(), b)["postings"])}
    results = {}
    for label, safe in (("wrong-version", False), ("design", True)):
        root = out / label
        root.mkdir()
        results[label] = race(root, {b: src / f"{b}-2026-12-06.json" for b in boards}, safe=safe,
                              run_id="live-2026-12-06-seeded", observed_utc="2026-12-06T18:57:28Z")
        doc = notes_store(root).read()[0] or schema.empty("seeded")
        results[label]["kept_board_notes"] = {bk: n["run_id"] for bk, n in doc["boards"].items()}
    write_json(out / "trigger-result.json", {
        "label": "SEEDED premortem trigger for MY-DECISIONS Part B (saved 2026-12-06 live responses, no network, "
                 "empty notes at revision 0, live memory untouched)",
        "utc": utc_now(), "sources": sources, "results": results})
    for b, s in sources.items():
        print(f"source {b}: {s['postings']} postings, sha256 {s['sha256'][:12]}…")
    for label, r in results.items():
        print(f"{label}: exit codes {r['exit_codes']}; revision {r['revision_before']} -> {r['revision_after']}; "
              f"postings kept {r['postings_from_this_race']}; both updates kept: {r['both_updates_kept']}")
        for b, evs in r["worker_events"].items():
            print(f"  {b}: " + "; ".join(e["event"] + (f" ({e['result']})" if 'result' in e else "") for e in evs))
    return 0
