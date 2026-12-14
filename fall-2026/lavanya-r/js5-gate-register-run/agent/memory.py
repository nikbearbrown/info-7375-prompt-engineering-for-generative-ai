"""PLAN.md §7: the seen-postings memory and the shared notes file, each
versioned, with a revision rule.

    apply_observation(state, obs) -> (new_state, diff)   pure
    Store(path, versions_dir).read() / .write(state, base_version)
    add_note(notes_state, note, known_keys) -> new notes state   pure

The revision rule: a write names the version it was computed from. If that
is not the version on disk, the write is rejected (StaleWrite) and nothing
changes. A memory observation that is older than a board's last observation
is also rejected, even when its version is right: re-reading the current
version does not make old data fresh.

Every remembered fact carries where it came from: the run folder, whether
that run was live or seeded, when the board was observed, and the sha256 of
the raw response it was read from.
"""

import copy
import datetime
import fcntl
import json
import os
import pathlib


class StaleWrite(Exception):
    """A write computed from an old version or an older observation."""


# ---------------- the seen-postings memory ----------------

def empty_state():
    return {"version": 0, "updated_at": None, "boards": {}, "postings": {}}


def _t(iso):
    return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))


def apply_observation(state, obs):
    """One run's observation applied to memory. Pure: returns a new state and
    the diff; `state` is not changed.

    obs = {"run", "kind": "live"|"seeded", "observed_at": ISO UTC,
           "boards": {board_key: {"status", "raw_sha256",
                                  "postings": [{"key", "title"}]}}}
    """
    if obs["kind"] not in ("live", "seeded"):
        raise ValueError(f"kind must be live or seeded, not {obs['kind']!r}")
    new = copy.deepcopy(state)
    # A board memory has never observed is a baseline: its postings are
    # recorded, but none is reported as new.
    baseline = not state["boards"]
    diff = {"run": obs["run"], "kind": obs["kind"],
            "observed_at": obs["observed_at"], "baseline": baseline,
            "base_version": state["version"], "boards": {}}

    for bkey, b in sorted(obs["boards"].items()):
        last = state["boards"].get(bkey)
        if last and _t(obs["observed_at"]) <= _t(last["last_observed_at"]):
            raise StaleWrite(
                f"{bkey}: observation at {obs['observed_at']} is not newer "
                f"than memory's last observation {last['last_observed_at']}")
        seen = {"run": obs["run"], "kind": obs["kind"],
                "observed_at": obs["observed_at"],
                "raw_sha256": b.get("raw_sha256")}
        mine = {k: p for k, p in state["postings"].items()
                if p["board"] == bkey}
        d = {"status": b["status"], "baseline": last is None,
             "live_before": sum(1 for p in mine.values()
                                if p["status"] == "live"),
             "new": [], "baseline_recorded": [], "gone_from_live": [], "gone_from_unknown": [],
             "to_unknown": [], "from_unknown": [], "reappeared": [],
             "still_live": 0}
        new["boards"][bkey] = {"last_observed_at": obs["observed_at"],
                               "last_status": b["status"],
                               "last_run": obs["run"]}
        if b["status"] != "ok":
            # A failed or empty board tells us nothing about its postings:
            # live ones become unknown, never gone (PLAN §5).
            for k in sorted(k for k, p in mine.items()
                            if p["status"] == "live"):
                new["postings"][k]["status"] = "unknown"
                new["postings"][k]["unknown_since"] = seen
                d["to_unknown"].append(k)
        else:
            today = {p["key"]: p for p in b["postings"]}
            for k, p in sorted(today.items()):
                old = new["postings"].get(k)
                if old is None:
                    new["postings"][k] = {
                        "board": bkey, "title": p["title"], "status": "live",
                        "first_seen": seen, "last_seen": seen,
                        "gone_since": None}
                    (d["new"] if last is not None
                     else d["baseline_recorded"]).append(k)
                    continue
                {"gone": d["reappeared"], "unknown": d["from_unknown"]}.get(
                    old["status"], []).append(k)
                if old["status"] == "live":
                    d["still_live"] += 1
                old.update(status="live", last_seen=seen, gone_since=None,
                           title=p["title"])
                old.pop("unknown_since", None)
            for k, p in sorted(mine.items()):
                if k not in today and p["status"] in ("live", "unknown"):
                    d["gone_from_" + p["status"]].append(k)
                    new["postings"][k]["status"] = "gone"
                    new["postings"][k]["gone_since"] = seen
                    new["postings"][k].pop("unknown_since", None)
        d["gone"] = d["gone_from_live"] + d["gone_from_unknown"]
        d["unknown"] = sorted(k for k, p in new["postings"].items()
                              if p["board"] == bkey
                              and p["status"] == "unknown")
        d["live_after"] = sum(1 for p in new["postings"].values()
                              if p["board"] == bkey and p["status"] == "live")
        diff["boards"][bkey] = d

    new["updated_at"] = obs["observed_at"]
    return new, diff


def equation_problems(diff):
    """PLAN v1 §4, S3 edge: per board, live_after = live_before
    - gone_from_live - to_unknown + new + reappeared + from_unknown
    + baseline_recorded (added 2026-12-06 after logs/js4-01)."""
    bad = []
    for bkey, d in diff["boards"].items():
        want = (d["live_before"] - len(d["gone_from_live"])
                - len(d["to_unknown"]) + len(d["new"])
                + len(d["reappeared"]) + len(d["from_unknown"])
                + len(d.get("baseline_recorded", [])))
        if want != d["live_after"]:
            bad.append(f"{bkey}: equation gives {want}, diff says "
                       f"live_after {d['live_after']}")
    return bad


# ---------------- the shared notes file ----------------

NOTE_KEYS = {"key", "worker", "run", "memory_version", "filter_or_prompt",
             "verdict", "reason", "quote", "source"}
B_ONLY = {"sampled_from_notes_version"}
VERDICTS = {"A": {"keep", "reject", "cannot_tell"},
            "B": {"yes", "no", "cannot_tell", "INVALID"}}


def empty_notes():
    return {"version": 0, "notes": {}}


def add_note(notes_state, note, known_keys):
    """A worker's note for one posting. The schema is closed: a note cannot
    carry any other field (so it cannot set a posting's status), cannot be
    about a posting memory doesn't know, and its verdict must be one of its
    worker's verdicts. Append-only: one note per worker, key and run. `reason` and `quote` are stored as given: data."""
    allowed = NOTE_KEYS | (B_ONLY if note.get("worker") == "B" else set())
    extra = set(note) - allowed
    if extra:
        raise ValueError(f"note has fields outside the schema: {sorted(extra)}")
    missing = allowed - set(note)
    if missing:
        raise ValueError(f"note is missing {sorted(missing)}")
    if note["worker"] not in VERDICTS:
        raise ValueError(f"unknown worker {note['worker']!r}")
    if note["verdict"] not in VERDICTS[note["worker"]]:
        raise ValueError(f"verdict {note['verdict']!r} is not one of worker "
                         f"{note['worker']}'s")
    if note["key"] not in known_keys:
        raise ValueError(f"{note['key']!r} is not a posting in memory")
    for f in ("reason", "quote"):
        if not isinstance(note[f], str):
            raise ValueError(f"{f} must be a string")
    new = copy.deepcopy(notes_state)
    mine = new["notes"].setdefault(note["key"], {}).setdefault(
        note["worker"], [])
    if any(n["run"] == note["run"] for n in mine):
        raise ValueError(f"worker {note['worker']} already has a note for "
                         f"{note['key']} in run {note['run']} (append-only)")
    mine.append(dict(note))
    return new


def md_quote(s, limit=200):
    """Posting text for a Markdown report: one line, inside a code span, so
    it shows as text and cannot start a heading, a table row or a link."""
    s = " ".join(str(s).split())[:limit].replace("|", "\\|")
    return "`` " + s.replace("``", "` `") + " ``"


# ---------------- the versioned file ----------------

class Store:
    """A JSON file with a version number. write() is compare-and-swap under
    an exclusive file lock, so two writers that read the same version cannot
    both succeed. Every accepted version is also kept as versions/vN.json."""

    def __init__(self, path, versions_dir, empty=empty_state):
        self.path = pathlib.Path(path)
        self.versions = pathlib.Path(versions_dir)
        self.empty = empty
        self.lock_path = self.path.with_name(self.path.name + ".lock")

    def read(self):
        if not self.path.exists():
            return self.empty()
        return json.loads(self.path.read_text(encoding="utf-8"))

    def write(self, state, base_version):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.versions.mkdir(parents=True, exist_ok=True)
        with open(self.lock_path, "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            current = self.read()["version"]
            if current != base_version:
                raise StaleWrite(
                    f"{self.path.name}: write computed from base version "
                    f"{base_version}, but the file is at version {current}")
            out = dict(state, version=current + 1)
            data = json.dumps(out, indent=1, ensure_ascii=False) + "\n"
            (self.versions / f"v{out['version']}.json").write_text(
                data, encoding="utf-8")
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(data, encoding="utf-8")
            os.replace(tmp, self.path)
            return out["version"]
