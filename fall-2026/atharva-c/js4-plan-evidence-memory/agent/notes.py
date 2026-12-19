"""S6: two workers, one shared notes file (PLAN.md section 8, v1.1 change 6).

notes/notes.json (a versioned Store):
    {"notes": {uid: {"A": note, "B": note}}, "log": [{"worker", "run_id", "count", "at"}]}

A note has a fixed set of keys. Posting text enters ONLY as `quoted_title`, a
plain string: nothing reads it back as a key, a version, a status or an
instruction. Workers own only their own entries. On a stale write a worker
re-reads the newer notes, rebuilds only its own entries on top, and writes once
more (max_rebase=1); a second rejection is raised to the caller.
"""

from __future__ import annotations

from agent import scorers as S
from agent.memory import StaleWrite, now

WORKERS = {"A": (S.A_NAME, S.score_a), "B": (S.B_NAME, S.score_b)}
NOTE_KEYS = {"worker", "scheme", "keep", "why", "quoted_title", "run_id", "source"}
MAX_QUOTE = 200


def make_note(worker: str, p: dict, skills, run_id: str, source: str) -> dict:
    scheme, fn = WORKERS[worker]
    r = fn(p, skills)
    if worker == "A":
        why = f"score {r['score']} gates {r['gates'] or '-'} years {r['years']}"
    else:
        why = "; ".join(r["reasons"])
    return {"worker": worker, "scheme": scheme, "keep": bool(r["keep"]), "why": why,
            "quoted_title": str(p.get("title") or "")[:MAX_QUOTE], "run_id": run_id, "source": source}


def _apply(data: dict, worker: str, mine: dict, run_id: str) -> dict:
    new = {"notes": {u: dict(v) for u, v in (data.get("notes") or {}).items()},
           "log": list(data.get("log") or [])}
    for uid, note in mine.items():
        new["notes"].setdefault(uid, {})[worker] = note
    new["log"].append({"worker": worker, "run_id": run_id, "count": len(mine), "at": now()})
    return new


def worker_write(store, worker: str, postings, skills, run_id: str, source: str,
                 read_as=None, max_rebase: int = 1) -> dict:
    """Score `postings` with this worker and write its notes. read_as=(version, data)
    lets a test or the premortem say which (possibly old) version the worker read."""
    mine = {p["uid"]: make_note(worker, p, skills, run_id, source) for p in postings}
    version, data = read_as if read_as is not None else store.read()
    rejected = 0
    while True:
        try:
            v = store.write(_apply(data, worker, mine, run_id), expected_version=version,
                            writer=f"worker-{worker}", note=f"{run_id} worker {worker}")
            return {"version": v, "rejected": rejected, "count": len(mine)}
        except StaleWrite:
            rejected += 1
            if rejected > max_rebase:
                raise
            version, data = store.read()      # new base; rebuild only my entries on it


def render_quote(s: str) -> str:
    """Posting text for a Markdown page: one line, Markdown characters escaped."""
    s = " ".join(str(s).split())
    out = []
    for ch in s:
        out.append("\\" + ch if ch in "\\`*_#[]<>|!" else ch)
    return "".join(out)
