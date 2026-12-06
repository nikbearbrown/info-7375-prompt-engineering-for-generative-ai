"""Versioned shared memory with a revision rule, and the event vocabulary (PLAN §6; Δ1 as Aditya modified it).

Store
- Version n is memory/versions/seen.vNNNN.json. It is written to a temporary file in the same directory and
  then hard-linked to its final name. os.link fails if the name exists, so creating v(n+1) is the
  compare-and-swap, and a half-written version never appears under a final name.
- A writer that read version n and finds v(n+1) already present has made a stale write. Its write is rejected,
  appended to rejections.jsonl, and the existing file is untouched.
- parent_sha256 chains every version to the bytes of the one before. A gap, a tampered version, or malformed
  JSON is an error, never a reset.
- NOTES.jsonl is shared by every watcher. A note becomes memory only when a version lists it in accepted_notes.

Observations (what memory stores)
  present         the id is in this capture's jobs array
  absent_verified the id is not in a capture whose completeness is "verified"
  not_observed    the id is not in a capture whose completeness is "unverifiable" ("not observed in this response")
  endpoint        a per-job GET at T returned status S (body saved, sha256 recorded): about that endpoint at T

Events (derived; never "closed", "reopened", "newly posted")
  first_observed_by_watch              first `present` with no earlier positive observation
  absent_from_verified_complete_board  absent_verified right after present
  not_observed_in_response             not_observed right after present
  relisted_on_board                    present after an absent_verified that followed a present
  endpoint_status                      every endpoint observation
"""
import copy
import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from js4 import observe

SCHEMA = "js4-memory/1"
BOARD_KINDS = ("present", "absent_verified", "not_observed")
VERSION_RE = re.compile(r"^seen\.v(\d{4})\.json$")
POSITIVE_COMPLETENESS = ("verified", "unverifiable", "inconsistent", "suspect_incomplete")


class StaleWrite(Exception):
    def __init__(self, based_on, current, writer):
        super().__init__(f"stale write by {writer}: based on v{based_on}, head is v{current}")
        self.based_on, self.current, self.writer = based_on, current, writer


class MemoryCorrupt(Exception):
    pass


class IngestRefused(Exception):
    pass


class FactWithoutSource(ValueError):
    pass


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def empty_state():
    return {"schema": SCHEMA, "captures": {}, "endpoints": {}, "boards": {}, "postings": {}}


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


# ------------------------------------------------------------------ facts and observations

def put_fact(posting, name, fact):
    """Seam for M6. A remembered fact must name its source: [64-hex capture/body sha256, JSON pointer]."""
    src = fact.get("src") if isinstance(fact, dict) else None
    if not (isinstance(src, list) and len(src) == 2 and isinstance(src[0], str)
            and re.fullmatch(r"[0-9a-f]{64}", src[0]) and isinstance(src[1], str) and src[1].startswith("/")):
        raise FactWithoutSource(f"fact {name!r} has no valid source: {src!r}")
    posting["facts"][name] = {"v": fact["v"], "src": list(src)}


def negative_kind(completeness):
    """Seam for M2. Which negative observation a capture of this completeness may support."""
    return {"verified": "absent_verified", "unverifiable": "not_observed"}.get(completeness)


def board_obs(p):
    return [o for o in p["obs"] if o[0] in BOARD_KINDS]


def present_event(p_obs, board_first):
    """Seam for M3/M4/M8. The event (if any) a new `present` observation creates, given earlier observations."""
    bo = [o for o in p_obs if o[0] in BOARD_KINDS]
    if not any(o[0] == "present" for o in bo):
        return {"e": "first_observed_by_watch", "board_first_capture": board_first}
    if bo[-1][0] == "absent_verified":
        absent_i = len(bo) - 1
        while absent_i > 0 and bo[absent_i - 1][0] == "absent_verified":
            absent_i -= 1
        prior_present = [o for o in bo[:absent_i] if o[0] == "present"]
        if prior_present:
            return {"e": "relisted_on_board", "sequence": [prior_present[-1][1], bo[absent_i][1]]}
    return None


def ingest_board(state, obs, cap, *, ingest_mode, ingested_utc):
    """Apply one board observation to `state` (in place). Returns the events it created."""
    m, sha, board = cap["meta"], cap["capture_id"], obs["board"]
    if sha in state["captures"]:
        raise IngestRefused(f"{cap['rel']}: this capture was already ingested")
    b = state["boards"].setdefault(board, {"captures": []})
    if b["captures"]:
        last = state["captures"][b["captures"][-1]]
        if m["observed_utc"] <= last["observed_utc"]:
            raise IngestRefused(f"{cap['rel']}: observed {m['observed_utc']}, not after the last ingested "
                                f"{board} capture ({last['observed_utc']}, {last['file']})")
    board_first = not any(state["captures"][c]["n_present"] for c in b["captures"])
    T = m["observed_utc"]
    state["captures"][sha] = {
        "file": cap["rel"], "body_sha256": cap["sha256"], "provider": obs["provider"], "board": board,
        "observed_utc": T, "origin": m["origin"],
        "status": m["status"], "n_jobs": obs["n_jobs"], "n_present": len(obs["jobs"]),
        "completeness": obs["completeness"], "completeness_basis": obs["basis"],
        "ingest_mode": ingest_mode, "ingested_utc": ingested_utc}
    b["captures"].append(sha)
    events = []
    for jid, (idx, job) in obs["jobs"].items():
        key = f"{board}:{jid}"
        p = state["postings"].setdefault(key, {"board": board, "obs": [], "facts": {}, "events": []})
        ev = present_event(p["obs"], board_first)
        if ev and ev["e"] == "relisted_on_board":
            ev["sequence"].append(sha)
        p["obs"].append(["present", sha])
        for name, fact in observe.facts_for(obs["provider"], job, idx, sha).items():
            put_fact(p, name, fact)
        if ev:
            ev.update(posting=key, at=T, cap=sha)
            p["events"].append(ev)
            events.append(ev)
    neg = negative_kind(obs["completeness"])
    if neg:
        for key in sorted(k for k, p in state["postings"].items() if p["board"] == board and
                          k.rsplit(":", 1)[1] not in obs["jobs"]):
            p = state["postings"][key]
            bo = board_obs(p)
            if not bo:
                continue
            p["obs"].append([neg, sha])
            if bo[-1][0] == "present":
                ev = {"e": "absent_from_verified_complete_board" if neg == "absent_verified"
                      else "not_observed_in_response", "posting": key, "at": T, "cap": sha}
                p["events"].append(ev)
                events.append(ev)
    return events


def ingest_endpoint(state, key, ep):
    """Record a per-job GET as an observation of that endpoint at that time (Δ1). Body must be saved and hashed."""
    if not (ep.get("file") and isinstance(ep.get("body_sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", ep["body_sha256"])):
        raise FactWithoutSource(f"endpoint observation for {key} has no saved, hashed body")
    if key not in state["postings"]:
        raise IngestRefused(f"{key}: no board observation; an endpoint check is only made for remembered postings")
    if ep["file"] in state["endpoints"]:
        raise IngestRefused(f"{ep['file']}: already ingested")
    state["endpoints"][ep["file"]] = {k: ep.get(k) for k in ("url", "status", "observed_utc", "body_sha256",
                                                              "file", "origin")} | {"posting": key}
    p = state["postings"][key]
    p["obs"].append(["endpoint", ep["file"], ep["status"]])
    ev = {"e": "endpoint_status", "status": ep["status"], "posting": key, "at": ep["observed_utc"], "file": ep["file"]}
    p["events"].append(ev)
    return [ev]


def latest_board_observation(state, key):
    bo = board_obs(state["postings"][key])
    if not bo:
        return None
    kind, sha = bo[-1][0], bo[-1][1]
    c = state["captures"][sha]
    return {"kind": kind, "cap": sha, "file": c["file"], "observed_utc": c["observed_utc"],
            "completeness": c["completeness"], "board": c["board"]}


def describe_kind(kind):
    return {"present": "observed present", "absent_verified": "absent from a verified-complete board",
            "not_observed": "not observed in this response"}[kind]


def describe_observation(state, key):
    o = latest_board_observation(state, key)
    return f"{describe_kind(o['kind'])} ({o['board']} response of {o['observed_utc']}, completeness {o['completeness']})"


# ------------------------------------------------------------------ the store

def _link_exclusive(tmp, target):
    """Seam for M1. Atomic create-if-absent: fails with FileExistsError when the version already exists."""
    os.link(tmp, target)


class VersionedStore:
    def __init__(self, path):
        self.dir = Path(path)
        self.versions = self.dir / "versions"
        self.notes_path = self.dir / "NOTES.jsonl"
        self.rejections_path = self.dir / "rejections.jsonl"

    def _numbers(self):
        if not self.versions.exists():
            return []
        return sorted(int(m.group(1)) for f in self.versions.iterdir() if (m := VERSION_RE.match(f.name)))

    def path(self, n):
        return self.versions / f"seen.v{n:04d}.json"

    def head(self):
        nums = self._numbers()
        if not nums:
            return 0, None
        if nums != list(range(1, len(nums) + 1)):
            raise MemoryCorrupt(f"version numbers {nums} have a gap; refusing to start over")
        prev, obj = None, None
        for n in nums:
            raw = self.path(n).read_bytes()
            try:
                obj = json.loads(raw)
            except json.JSONDecodeError as e:
                raise MemoryCorrupt(f"{self.path(n).name} is not valid JSON ({e.msg}); refusing to start over") from None
            if obj.get("schema") != SCHEMA or obj.get("version") != n or obj.get("parent_sha256") != prev:
                raise MemoryCorrupt(f"{self.path(n).name}: version/parent chain broken")
            prev = hashlib.sha256(raw).hexdigest()
        return nums[-1], obj

    def read(self, n):
        return json.loads(self.path(n).read_bytes())

    def write(self, state, *, based_on, writer, label, accepted_notes=(), changes=()):
        self.versions.mkdir(parents=True, exist_ok=True)
        n = based_on + 1
        parent = hashlib.sha256(self.path(based_on).read_bytes()).hexdigest() if based_on else None
        obj = copy.deepcopy(state)
        obj.update(schema=SCHEMA, version=n, based_on_version=based_on, parent_sha256=parent, writer=writer,
                   label=label, written_utc=utc_now(), accepted_notes=list(accepted_notes), changes=list(changes))
        tmp = self.versions / f".tmp-{writer}-{os.getpid()}-{uuid.uuid4().hex}"
        with open(tmp, "wb") as f:
            f.write(canonical(obj))
            f.flush()
            os.fsync(f.fileno())
        try:
            _link_exclusive(tmp, self.path(n))
        except FileExistsError:
            current = self._numbers()[-1]
            self._append(self.rejections_path, {"writer": writer, "based_on": based_on, "current": current,
                                                "target": self.path(n).name, "utc": utc_now()})
            raise StaleWrite(based_on, current, writer) from None
        finally:
            tmp.unlink(missing_ok=True)
        return n

    def _append(self, path, record):
        self.dir.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            os.write(fd, line.encode("utf-8"))  # one write per line on an O_APPEND descriptor
        finally:
            os.close(fd)

    def append_note(self, note):
        body = {k: v for k, v in note.items() if k not in ("note_id", "written_utc")}
        note_id = "N-" + hashlib.sha256(canonical(body)).hexdigest()[:16]
        self._append(self.notes_path, {**body, "note_id": note_id, "written_utc": utc_now()})
        return note_id

    def _read_jsonl(self, path):
        if not path.exists():
            return []
        return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]

    def notes(self):
        return self._read_jsonl(self.notes_path)

    def rejections(self):
        return self._read_jsonl(self.rejections_path)
