"""Step 4 (PLAN.md): two workers write notes about the live postings.

worker_a  scores each live posting with JS3's own scorer (inputs/js3/scorer.py, a
          byte-for-byte copy of eng_job_3/js3/scorer.py; weights title_match=60,
          topic_bonus=20, description=20). The file is loaded as is, not re-implemented.
worker_b  flags live postings whose title has no seniority word as
          entry_level_candidate.

"Live" comes from memory.json (Step 3), never from the postings themselves.

Posting text is data. Titles and other fields are only compared, lower-cased and
copied into notes. Nothing here passes posting text to eval, exec, compile, a shell,
a template engine or an LLM, so an instruction written in a title is just a string.

Outputs (PLAN.md Step 4): output/notes.json, output/summary.json, output/trace.jsonl.
If notes.json already holds notes, run_workers stops with notes_conflict unless
overwrite=True (PLAN.md Section 4).
"""
from __future__ import annotations

import fcntl
import hashlib
import importlib.util
import json
import os
import re
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from js4.load_postings import FILTER_RESULTS, INPUTS

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "output"
NOTES = OUT / "notes.json"
SUMMARY = OUT / "summary.json"
TRACE = OUT / "trace.jsonl"
LIVENESS = OUT / "liveness_results.json"
MEMORY = OUT / "memory.json"

JS3_SCORER = INPUTS / "js3" / "scorer.py"   # byte-for-byte copy of eng_job_3/js3/scorer.py
SENIORITY_WORDS = ("senior", "staff", "principal", "lead", "head", "director", "manager")
_SENIORITY = re.compile(r"\b(" + "|".join(SENIORITY_WORDS) + r")\b", re.IGNORECASE)


class NotesConflict(Exception):
    """notes.json already has notes from an earlier run (PLAN.md Section 4: notes_conflict)."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------- JS3 scorer, loaded read-only ----------

_scorer_cache: dict = {}


def js3_scorer(path: Path = JS3_SCORER):
    """Load the JS3 scorer file as a module without adding it to sys.path."""
    path = Path(path)
    if path not in _scorer_cache:
        if not path.exists():
            raise FileNotFoundError(f"missing_input: JS3 scorer not found at {path}")
        spec = importlib.util.spec_from_file_location("js3_scorer_readonly", path)
        module = importlib.util.module_from_spec(spec)
        # Do not write a __pycache__ folder next to the scorer (originally: into eng_job_3).
        previous = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            spec.loader.exec_module(module)
        finally:
            sys.dont_write_bytecode = previous
        _scorer_cache[path] = (module, hashlib.sha256(path.read_bytes()).hexdigest())
    return _scorer_cache[path]


# ---------- helpers ----------

def _key(p) -> tuple[str, str]:
    return (str(p["board"]), str(p["id"]))


def _status_index(memory: dict) -> dict[tuple[str, str], str]:
    return {_key(p): p["status"] for p in memory["postings"]}


def _note(p, worker, note_type, value, source, now) -> dict:
    return {"id": str(p["id"]), "board": str(p["board"]), "title": p["title"], "worker": worker,
            "note_type": note_type, "value": value, "source": source, "generated_at": now()}


def postings_from_filter_results(path: Path = FILTER_RESULTS) -> list[dict]:
    """The passed postings from JS3, with the fields the scorer needs, keyed by board."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for board, rows in data.items():
        for r in rows:
            if r.get("passed") is True:
                out.append({"board": board, "id": str(r["id"]), "title": r["title"],
                            "passed": True, "reason": r.get("reason"),
                            "description_available": r.get("description_available")})
    return out


def _live(postings, memory, worker, actions, now):
    status = _status_index(memory)
    live = []
    for p in postings:
        s = status.get(_key(p))
        if s == "live":
            live.append(p)
        else:
            actions.append({"at": now(), "step": 4, "actor": worker, "action": "skip_posting",
                            "board": str(p["board"]), "id": str(p["id"]),
                            "reason": "not_in_memory" if s is None else f"status_{s}"})
    return live


# ---------- workers ----------

def worker_a(postings, memory, *, now=_utc_now, actions=None) -> list[dict]:
    """Score each live posting with JS3's scorer. One 'score' note per live posting."""
    actions = [] if actions is None else actions
    scorer, digest = js3_scorer()
    source = {"name": "js3_scorer", "file": str(JS3_SCORER), "sha256": digest,
              "weights": dict(scorer.DEFAULT_WEIGHTS)}
    notes = []
    for p in _live(postings, memory, "worker_a", actions, now):
        scored = scorer.score_posting({"passed": p.get("passed", True), "reason": p.get("reason"),
                                       "description_available": p.get("description_available")})
        notes.append(_note(p, "worker_a", "score",
                           {"score": scored["score"], "breakdown": scored["breakdown"]}, source, now))
    actions.append({"at": now(), "step": 4, "actor": "worker_a", "action": "scored", "count": len(notes)})
    return notes


def seniority_words(title) -> list[str]:
    return sorted({m.lower() for m in _SENIORITY.findall(title if isinstance(title, str) else "")})


def worker_b(postings, memory, *, now=_utc_now, actions=None) -> list[dict]:
    """One note per live posting: entry_level_candidate if no seniority word, else seniority_words."""
    actions = [] if actions is None else actions
    source = {"name": "seniority_checker", "words": list(SENIORITY_WORDS), "match": "whole word, any case"}
    notes = []
    for p in _live(postings, memory, "worker_b", actions, now):
        found = seniority_words(p["title"])
        if found:
            notes.append(_note(p, "worker_b", "seniority_words", found, source, now))
        else:
            notes.append(_note(p, "worker_b", "entry_level_candidate", True, source, now))
    flagged = sum(n["note_type"] == "entry_level_candidate" for n in notes)
    actions.append({"at": now(), "step": 4, "actor": "worker_b", "action": "checked_seniority",
                    "count": len(notes), "entry_level_candidates": flagged})
    return notes


# ---------- outputs ----------

def _write_json(path: Path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _has_notes(path: Path) -> bool:
    try:
        text = Path(path).read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return False
    if not text:
        return False
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return True  # something is there; do not silently overwrite it
    return bool(data.get("notes") if isinstance(data, dict) else data)


@contextmanager
def notes_lock(notes_path: Path):
    """Exclusive lock on notes.json.lock. One writer at a time; others wait."""
    notes_path = Path(notes_path)
    notes_path.parent.mkdir(parents=True, exist_ok=True)
    with open(notes_path.with_name(notes_path.name + ".lock"), "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def append_notes(notes_path: Path, new_notes: list[dict], *, _after_read=None) -> None:
    """Add one worker's notes to notes.json.

    Read, add and write all happen while holding notes_lock, so a second writer waits
    and then appends after the first has finished, instead of overwriting it.
    _after_read is a hook for js4/trigger_premortem.py to widen the race window.
    """
    notes_path = Path(notes_path)
    with notes_lock(notes_path):
        data = json.loads(notes_path.read_text(encoding="utf-8"))
        if _after_read is not None:
            _after_read()
        data["notes"].extend(new_notes)
        _write_json(notes_path, data)


def run_workers(postings, memory, notes_path: Path = NOTES, *, overwrite=False, now=_utc_now,
                actions=None) -> list[dict]:
    """Run both workers; each appends its notes to notes.json under the lock. Returns the notes."""
    actions = [] if actions is None else actions
    notes_path = Path(notes_path)
    with notes_lock(notes_path):
        if _has_notes(notes_path) and not overwrite:
            actions.append({"at": now(), "step": 4, "actor": "run_workers", "action": "stop",
                            "reason": "notes_conflict", "path": str(notes_path)})
            raise NotesConflict(f"notes_conflict: {notes_path} already has notes; pass overwrite=True to replace")
        _write_json(notes_path, {"generated_at": now(), "memory_version": memory.get("version"),
                                 "run_label": memory.get("run_label"), "notes": []})
    actions.append({"at": now(), "step": 4, "actor": "run_workers", "action": "start",
                    "postings_in": len(postings), "memory_version": memory.get("version")})
    notes = []
    for name, worker in (("worker_a", worker_a), ("worker_b", worker_b)):
        produced = worker(postings, memory, now=now, actions=actions)
        append_notes(notes_path, produced)
        actions.append({"at": now(), "step": 4, "actor": name, "action": "append_notes",
                        "path": str(notes_path), "notes": len(produced)})
        notes += produced
    actions.append({"at": now(), "step": 4, "actor": "run_workers", "action": "write_notes",
                    "path": str(notes_path), "notes": len(notes)})
    return notes


def write_summary(notes, liveness_results, run_label, output_path: Path = SUMMARY, *, now=_utc_now,
                  actions=None) -> dict:
    """The agent's claims about the run. Step 5 checks these against the source files."""
    results = liveness_results["results"]
    scores = [n for n in notes if n["worker"] == "worker_a" and n["note_type"] == "score"]
    ranked = sorted(scores, key=lambda n: n["value"]["score"], reverse=True)  # stable: ties keep note order
    top = ranked[:5]
    cutoff = top[-1]["value"]["score"] if top else None
    flags = [n for n in notes if n["worker"] == "worker_b" and n["note_type"] == "entry_level_candidate"]
    distribution: dict[str, int] = {}
    for n in scores:
        distribution[str(n["value"]["score"])] = distribution.get(str(n["value"]["score"]), 0) + 1
    summary = {
        "run_label": run_label,
        "total_postings": len(results),
        "live_count": sum(r["status"] == "live" for r in results),
        "gone_count": sum(r["status"] == "gone" for r in results),
        "top_5_by_score": [{"board": n["board"], "id": n["id"], "title": n["title"],
                            "score": n["value"]["score"]} for n in top],
        "top_5_tie_note": {
            "score_distribution": distribution,
            "postings_at_cutoff_score": sum(n["value"]["score"] == cutoff for n in scores) if top else 0,
            "tie_break": "notes order (filter_results.json order: databricks, stripe, spotify, then file order)",
        },
        "seniority_flags": {
            "entry_level_candidate": [{"board": n["board"], "id": n["id"], "title": n["title"]} for n in flags],
            "count": len(flags),
            "checked": sum(n["worker"] == "worker_b" for n in notes),
        },
        "generated_at": now(),
    }
    _write_json(Path(output_path), summary)
    if actions is not None:
        actions.append({"at": now(), "step": 4, "actor": "write_summary", "action": "write_summary",
                        "path": str(output_path), "run_label": run_label})
    return summary


def write_trace(actions, output_path: Path = TRACE) -> None:
    """One JSON object per line, one line per action, in the order they happened."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("".join(json.dumps(a, ensure_ascii=False) + "\n" for a in actions), encoding="utf-8")
    os.replace(tmp, path)


def main() -> int:
    from js4.memory import read_memory
    memory = read_memory(MEMORY)
    liveness = json.loads(LIVENESS.read_text(encoding="utf-8"))
    status = _status_index(memory)
    postings = [p for p in postings_from_filter_results() if status.get(_key(p)) == "live"]
    actions = [{"at": _utc_now(), "step": 4, "actor": "main", "action": "load",
                "live_postings": len(postings), "memory_version": memory["version"]}]
    try:
        notes = run_workers(postings, memory, NOTES, actions=actions)
    except NotesConflict as exc:
        write_trace(actions, TRACE)
        print(json.dumps({"status": "stopped", "code": "notes_conflict", "detail": str(exc)}, indent=2))
        return 1
    summary = write_summary(notes, liveness, memory["run_label"], SUMMARY, actions=actions)
    write_trace(actions, TRACE)
    print(json.dumps({"status": "ok", "notes": len(notes), "summary": str(SUMMARY),
                      "live_count": summary["live_count"], "gone_count": summary["gone_count"],
                      "top_5": summary["top_5_by_score"],
                      "entry_level_candidates": summary["seniority_flags"]["count"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
