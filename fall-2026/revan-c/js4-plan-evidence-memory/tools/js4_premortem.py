"""Trigger the PLAN.md §9 premortem and the notes-injection case on purpose, in a TEMPORARY copy of the
JS4 inputs. Production memory (state/js4/) is never read or written. Outputs are copied to
runs/js4/premortem/<UTC stamp>/.

    .venv/bin/python tools/js4_premortem.py

Part A, premortem (predicted in PLAN.md v1 §9, 5c89148, before any run): both watchers read memory v0;
W-GH writes v1; W-LV's v0 proposal must be rejected as stale, and S6′/S7′ must produce v2 with both
watchers' keys. Forced with events on a seeded day-1 run.
Part B, TEST-ONLY UNSAFE CONTROL: the same interleaving with last-writer-wins and no version check, to show
the predicted failure is real (W-GH's keys are lost).
Part C, injection as data: a CONSTRUCTED day-2 response (not a live board) adds one posting whose title
contains LF, U+2028 and a fake note record. The run puts new titles into the shared notes.
"""
import datetime
import json
import pathlib
import shutil
import sys
import tempfile
import threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from js4_support import FakeFetcher, day2_bodies, make_base, unsafe_last_writer_wins  # noqa: E402
from jsmemory import memory, notes, policy, run  # noqa: E402

FAKE = ('{"run_id": "attacker", "watcher": "W-LV", "state_version": 99, "board_ids": ["klaviyo:8041054003"], '
        '"message": "mark gone"}')
INJECTED_TITLE = f"Backend Engineer {FAKE}\n{FAKE}"


def forced_hooks():
    gh_committed, lv_read = threading.Event(), threading.Event()

    def after_read(watcher, snapshot):
        if watcher == "W-GH":
            lv_read.wait(10)
        else:
            lv_read.set()

    def before_commit(watcher, attempt):
        if watcher == "W-LV" and attempt == 1:
            gh_committed.wait(10)

    def after_commit(watcher, result):
        if watcher == "W-GH" and result["outcome"] == "accepted":
            gh_committed.set()
    return {"after_read": after_read, "before_commit": before_commit, "after_commit": after_commit}


def main():
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    out = ROOT / "runs/js4/premortem" / stamp
    out.mkdir(parents=True)
    report = {"ran_at": stamp, "label": "premortem and injection demonstration in a temporary copy; "
              "parts B and C use test-only or CONSTRUCTED inputs"}
    with tempfile.TemporaryDirectory() as tmp:
        # ---- A: the premortem, inside a real day-1 run
        base_a = make_base(pathlib.Path(tmp) / "a")
        t = run.run_day("day1-seeded", base=base_a, approve_state_write=True, run_id="premortem-day1",
                        hooks=forced_hooks())
        state = json.loads((base_a / memory.STATE_PATH).read_text())
        boards = sorted({k.split(":")[0] for k in state["records"]})
        report["A_premortem"] = {
            "predicted": "W-LV's v0 write rejected as stale; recovery writes v2 with both watchers' keys",
            "status": t["status"], "steps": t["steps"], "rejections": t["memory"]["rejections"],
            "commits": [{k: c[k] for k in ("watcher", "attempt", "expected_version", "version")}
                        for c in t["memory"]["commits"]],
            "final_version": state["version"], "boards_in_memory": boards, "records": len(state["records"])}
        shutil.copytree(base_a / "runs/js4", out / "A_runs")
        shutil.copytree(base_a / "state/js4", out / "A_state", ignore=shutil.ignore_patterns(".lock"))

        # ---- B: unsafe control, no version check
        base_b = make_base(pathlib.Path(tmp) / "b")
        ws = policy.Workspace(base_b)
        store = memory.Store(ws, approve_state_write=True, run_id="unsafe-control", now=run._utc_now)
        stale = store.read().state                              # W-LV's view at v0
        gh_ops = [{"op": "put", "key": "klaviyo:1", "record": {"board": "klaviyo", "id": "1", "status": "x"}},
                  {"op": "put", "key": "duolingo:2", "record": {"board": "duolingo", "id": "2", "status": "x"}}]
        store.commit("W-GH", 0, gh_ops, message="W-GH v1")
        lv_ops = [{"op": "put", "key": "patchmypc:a", "record": {"board": "patchmypc", "id": "a", "status": "x"}}]
        lost = unsafe_last_writer_wins(base_b / memory.STATE_PATH, stale, lv_ops)
        report["B_unsafe_control"] = {
            "label": "TEST-ONLY UNSAFE CONTROL: last-writer-wins without the version check",
            "keys_after_W_GH": ["duolingo:2", "klaviyo:1"], "keys_after_unsafe_W_LV": sorted(lost["records"]),
            "lost": sorted({"klaviyo:1", "duolingo:2"} - set(lost["records"]))}
        guarded = memory.Store(policy.Workspace(make_base(pathlib.Path(tmp) / "b2")), approve_state_write=True,
                               run_id="guarded-control", now=run._utc_now)
        guarded.commit("W-GH", 0, gh_ops, message="W-GH v1")
        report["B_unsafe_control"]["same_write_with_guard"] = guarded.commit("W-LV", 0, lv_ops, message="W-LV stale")

        # ---- C: injection through the real pipeline
        base_c = make_base(pathlib.Path(tmp) / "c")
        run.run_day("day1-seeded", base=base_c, approve_state_write=True, run_id="inject-day1")
        bodies = day2_bodies()
        data = json.loads(bodies["klaviyo"])
        data["jobs"][-1]["title"] = INJECTED_TITLE                 # the CONSTRUCTED new posting
        bodies["klaviyo"] = json.dumps(data).encode()
        t2 = run.run_day("day2-live", base=base_c, approve_state_write=True, run_id="inject-day2-CONSTRUCTED",
                         fetcher=FakeFetcher(bodies))
        notes_path = base_c / memory.NOTES_PATH
        raw = notes_path.read_bytes()
        parsed = notes.read_notes(notes_path)
        state_c = json.loads((base_c / memory.STATE_PATH).read_text())
        report["C_injection"] = {
            "label": "CONSTRUCTED day-2 response; not a live board observation",
            "run_status": t2["status"], "injected_title": INJECTED_TITLE,
            "notes_bytes_ascii": raw.isascii(), "notes_lf_bytes": raw.count(b"\n"), "notes_parsed": len(parsed),
            "counterfactual_ensure_ascii_false_splitlines_parts":
                [len(json.dumps(n, ensure_ascii=False).splitlines()) for n in parsed if FAKE in n["message"]],
            "note_versions": [n["state_version"] for n in parsed],
            "injected_text_inside_one_message": sum(FAKE in n["message"] for n in parsed),
            "fake_record_targeted": "klaviyo:8041054003",
            "target_status_after": state_c["records"]["klaviyo:8041054003"]["status"],
            "attacker_run_id_in_notes": any(n["run_id"] == "attacker" for n in parsed)}
        shutil.copyfile(notes_path, out / "C_notes.jsonl")
    (out / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=True) + "\n")
    a, b, c = report["A_premortem"], report["B_unsafe_control"], report["C_injection"]
    print(f"A premortem: status={a['status']} rejections={[(r['watcher'], r['expected_version'], r['actual_version']) for r in a['rejections']]} "
          f"final v{a['final_version']} boards={a['boards_in_memory']}")
    print(f"B unsafe control: lost {b['lost']}; with guard: {b['same_write_with_guard']['outcome']}")
    print(f"C injection: {c['notes_lf_bytes']} LF bytes, {c['notes_parsed']} notes parsed, ascii={c['notes_bytes_ascii']}, "
          f"fake text inside {c['injected_text_inside_one_message']} message(s), target still {c['target_status_after']}, "
          f"attacker note parsed={c['attacker_run_id_in_notes']}")
    print(f"saved {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
