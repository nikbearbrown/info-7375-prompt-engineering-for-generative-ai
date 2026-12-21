"""The shared notes file (PLAN §6, v1.1 §10.4-10.5, PREMORTEM.md).

append(): the real writer. Read, (barrier), write with expected_version; on StaleWrite re-read and re-merge once;
on a second StaleWrite save the note to state/pending/ and stop. naive_append(): the deliberately broken writer used to
trigger the premortem (read, barrier, write; no version, no lock). Notes are data: stored as JSON strings, never run."""
import json, time
from pathlib import Path
from js4.memory import Store, StaleWrite, now


def append(path, note, barrier=None, events=None, pending_dir=None):
    events = events if events is not None else []
    st = Store(path); note = {**note, "at": note.get("at") or now()}
    for attempt in (1, 2):
        snap = st.read()
        if barrier is not None and attempt == 1: barrier.wait()
        try:
            v = st.write({"notes": snap.data.get("notes", []) + [note]}, snap.version, note.get("worker", "?"))
            events.append({"event": "written", "worker": note.get("worker"), "version": v, "attempt": attempt, "at": now()})
            return v
        except StaleWrite as e:
            events.append({"event": "StaleWrite", "worker": note.get("worker"), "read_version": snap.version, "attempt": attempt, "detail": str(e), "at": now()})
    pd = Path(pending_dir or Path(path).parent / "pending"); pd.mkdir(parents=True, exist_ok=True)
    (pd / f"note-{note.get('worker')}-{int(time.time()*1000)}.json").write_text(json.dumps(note, ensure_ascii=False))
    events.append({"event": "pending-saved", "worker": note.get("worker"), "at": now()})
    return None


def naive_append(path, note, barrier=None, events=None):
    """BROKEN ON PURPOSE (premortem trigger): load, wait, save. No version check, no lock."""
    events = events if events is not None else []
    p = Path(path); data = json.loads(p.read_text()) if p.exists() else {"notes": []}
    if barrier is not None: barrier.wait()
    data["notes"] = data["notes"] + [{**note, "at": note.get("at") or now()}]
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    events.append({"event": "naive-saved", "worker": note.get("worker"), "notes_in_file_after_my_save": len(data["notes"]), "at": now()})
