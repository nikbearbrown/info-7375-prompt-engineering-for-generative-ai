"""Shared notes in the versioned store (PLAN.md steps 4 and 5).

File data: {"entries": [entry, ...]}. Every entry carries run_id, worker
and posting_id. Each worker makes ONE batched write per run:

  read (v, sha) -> [hook] -> write(existing + entries, v, sha)

On StaleWrite: both versions and hashes are logged, the file is re-read
once, and the SAME entries are re-applied (nothing is recomputed, no Claude
call). Stale again: NotesStopped, and the run reports it.

`hook(worker, attempt)` runs between a worker's read and its write. Tests and
the premortem demo use it to force the PREMORTEM.md interleaving without
depending on timing.

`version_check=False` exists only for the premortem demo: it writes without
comparing versions, which is the lost update PREMORTEM.md predicts.

NOTES_PATH: PLAN.md v2 says out/notes/notes.json, but agent/policy.py only
allows replacing files under out/state/. See the stage-3 handoff note.
"""

from pathlib import Path

from js4.store import StaleWrite

NOTES_PATH = Path("out") / "state" / "notes.json"
REQUIRED = ("run_id", "worker", "posting_id")


class NotesError(Exception):
    """Entries that cannot be written as given."""


class NotesStopped(Exception):
    """A worker's write was stale twice; the run stops."""


def make_entry(run_id, worker, posting_id, **fields):
    return {"run_id": run_id, "worker": worker, "posting_id": posting_id,
            **fields}


def _validate(entries, run_id, worker):
    if not entries:
        raise NotesError("empty batch: a worker with nothing to write "
                         "makes no write")
    seen = set()
    for entry in entries:
        missing = [k for k in REQUIRED if k not in entry]
        if missing:
            raise NotesError(f"entry missing {missing}: {entry!r}")
        if entry["run_id"] != run_id or entry["worker"] != worker:
            raise NotesError(f"entry {entry!r} is not from run {run_id} "
                             f"worker {worker}")
        pid = entry["posting_id"]
        if not isinstance(pid, int) or isinstance(pid, bool):
            raise NotesError(f"posting_id {pid!r} is not an integer")
        if pid in seen:
            raise NotesError(f"posting {pid} twice in one batch")
        seen.add(pid)


def _existing(data):
    if data is None:
        return []
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        raise NotesError("notes file has no entries list")
    return data["entries"]


def _merge(existing, entries, run_id, worker):
    """existing + entries; refuse if this run/worker already wrote any."""
    keys = {(e.get("run_id"), e.get("worker"), e.get("posting_id"))
            for e in existing}
    clash = [e["posting_id"] for e in entries
             if (run_id, worker, e["posting_id"]) in keys]
    if clash:
        raise NotesError(f"run {run_id} worker {worker} already has notes "
                         f"for {clash[:5]}")
    return {"entries": list(existing) + [dict(e) for e in entries]}


def write_batch(store, run_id, worker, entries, trace, hook=None,
                version_check=True):
    """Write one worker's entries. Returns {"version", "sha256", "attempts"}.

    entries are computed once by the caller and never recomputed here.
    """
    entries = list(entries)
    _validate(entries, run_id, worker)
    attempt = 1
    while True:
        data, version, sha = store.read()
        trace.log("notes_read", worker=worker, attempt=attempt,
                  version=version, sha256=sha)
        if hook:
            hook(worker, attempt)
        new_data = _merge(_existing(data), entries, run_id, worker)
        if not version_check:
            new_version, new_sha = store.unchecked_write(new_data, version + 1)
            trace.log("notes_write_UNCHECKED", worker=worker,
                      version=new_version, sha256=new_sha,
                      entries=len(entries))
            return {"version": new_version, "sha256": new_sha,
                    "attempts": attempt}
        try:
            new_version, new_sha = store.write(new_data, version, sha)
        except StaleWrite as exc:
            trace.log("notes_stale", worker=worker, attempt=attempt,
                      **exc.as_dict())
            if attempt >= 2:
                trace.log("notes_stopped", worker=worker,
                          reason="stale twice")
                raise NotesStopped(f"worker {worker}: stale twice "
                                   f"({exc})") from exc
            attempt += 1
            trace.log("notes_reapply", worker=worker, attempt=attempt,
                      entries=len(entries), recomputed=False,
                      claude_calls=0)
            continue
        trace.log("notes_write", worker=worker, attempt=attempt,
                  from_version=version, version=new_version,
                  sha256=new_sha, entries=len(entries))
        return {"version": new_version, "sha256": new_sha,
                "attempts": attempt}


def entries_for_run(data, run_id):
    """Only this run's entries (the summary must not see older notes)."""
    return [e for e in _existing(data) if e.get("run_id") == run_id]
