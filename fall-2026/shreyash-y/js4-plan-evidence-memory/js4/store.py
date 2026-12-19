"""The shared notes (PLAN.md section 8): a versioned, create-only store inside runs/.

Version N+1 is created by writing a temporary file and linking it to notes-v(N+1).json. os.link
fails if that name exists, so "is the next version still free?" and "write it" are one atomic step in
the file system, also between separate processes. A writer whose base version is no longer the newest
gets StaleWrite, and nothing changes. Nothing in the store is ever overwritten or deleted. Every
attempt (accepted, stale, refused, withdrawn) is kept as its own file in attempts/.

A proposal is checked before any file is created:
  - its base version and base sha256 must be a stored version (BadProposal otherwise);
  - it may touch only the writer's own boards (OwnershipRefused);
  - every fact must name a source label, and every label must say where the fact came from
    (BadProposal). A label is attribution, not proof that the fact is true."""
import datetime
import hashlib
import json
import os
import pathlib
import re

from jsagent import policy

NAME_RE = re.compile(r"^notes-v(\d{4})\.json$")
LABEL_KEYS = ("kind", "url", "raw_file", "sha256", "observed_at", "watcher", "run", "mode")
SEEDED_KEYS = ("replays", "replayed_at")
MODES = ("LIVE", "SEEDED", "INIT")


class StaleWrite(Exception):
    def __init__(self, base, existing):
        super().__init__(f"stale write: based on v{base:04d}, but v{base + 1:04d} already exists "
                         f"(newest is v{existing:04d})")
        self.base, self.existing = base, existing


class OwnershipRefused(Exception):
    pass


class BadProposal(Exception):
    pass


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def when(iso):
    """A label's observed_at as a time (labels carry different UTC offsets; text order is not time order)."""
    try:
        return datetime.datetime.fromisoformat((iso or "").replace("Z", "+00:00"))
    except ValueError:
        return None


def older_facts(base, changes):
    """Revision rule 3 (PLAN.md section 8): a fact changes only on a NEWER observation. Returns the facts
    in `changes` that would replace a fact whose source was observed later. Added 2026-11-30 after the
    independent review of ee1ce0b (finding 1): replaying 2026-11-25 after Day 2 reverted gone postings."""
    out = []
    srcs = dict(base.get("sources", {}), **changes.get("sources", {}))
    for key, new in changes.get("postings", {}).items():
        old = base.get("postings", {}).get(key)
        if not old:
            continue
        for name, fact in new.items():
            if not (isinstance(fact, dict) and "source" in fact):
                continue
            prev = old.get(name)
            if not (isinstance(prev, dict) and prev.get("source")) or prev == fact:
                continue
            a, b = when(srcs.get(fact["source"], {}).get("observed_at")), when(srcs.get(prev["source"], {}).get("observed_at"))
            if a and b and a < b:
                out.append(f"postings/{key}.{name}")
    for token, new in changes.get("boards", {}).items():
        old = base.get("boards", {}).get(token)
        a, b = when((new or {}).get("observed_at")), when((old or {}).get("observed_at"))
        if a and b and a < b:
            out.append(f"boards/{token}")
    return out


def undeclared(parent, notes):
    """Facts that differ from the parent version but are not in the version's own changed list: a lost
    or silent update (finding 2 of the review of ee1ce0b: T2's v0002 dropped 302 postings this way)."""
    declared = set(notes.get("changed", []))
    out = []
    for section in ("postings", "boards"):
        a, b = parent.get(section, {}), notes.get(section, {})
        for key in set(a) | set(b):
            if a.get(key) != b.get(key) and f"{section}/{key}" not in declared:
                out.append(f"{section}/{key}")
    lost = sorted(set(parent.get("sources", {})) - set(notes.get("sources", {})))
    return sorted(out), lost


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def dumps(notes):
    return (json.dumps(notes, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()


def board_of(posting_key):
    """'greenhouse:oscar:123' -> 'oscar'."""
    parts = posting_key.split(":")
    if len(parts) != 3 or not all(parts):
        raise BadProposal(f"posting key {posting_key!r} is not ats:board:id")
    return parts[1]


def fact_keys(changes):
    return ({f"postings/{k}" for k in changes.get("postings", {})} |
            {f"boards/{k}" for k in changes.get("boards", {})})


def apply(notes, changes):
    """A new notes dict: notes plus the changed postings, boards and sources (pure; no I/O)."""
    out = json.loads(json.dumps(notes))
    for section in ("postings", "boards", "sources"):
        out.setdefault(section, {})
        for k, v in changes.get(section, {}).items():
            out[section][k] = v
    return out


def label_problems(sid, lab):
    out = []
    if not isinstance(lab, dict):
        return [f"source {sid}: not an object"]
    missing = [k for k in LABEL_KEYS if not lab.get(k)]
    if missing:
        out.append(f"source {sid}: missing {missing}")
    if lab.get("mode") not in ("LIVE", "SEEDED"):
        out.append(f"source {sid}: mode {lab.get('mode')!r} is not LIVE or SEEDED")
    if lab.get("mode") == "SEEDED":
        missing = [k for k in SEEDED_KEYS if not lab.get(k)]
        if missing:
            out.append(f"source {sid}: a SEEDED label must name {missing}")
    return out


def content_problems(notes, where):
    """E9's content checks, run on every version a watcher reads (F12) and on every proposal."""
    out = []
    sources = notes.get("sources", {})
    for sid, lab in sources.items():
        out += [f"{where}: {p}" for p in label_problems(sid, lab)]
    for key, rec in notes.get("postings", {}).items():
        try:
            if board_of(key) != rec.get("board"):
                out.append(f"{where}: posting {key} says board {rec.get('board')!r}")
        except BadProposal as e:
            out.append(f"{where}: {e}")
        facts = [(n, v) for n, v in rec.items() if isinstance(v, dict) and "value" in v or n in ("first_seen", "last_listed")]
        if not facts:
            out.append(f"{where}: posting {key} has no facts")
        for name, fact in facts:
            if not isinstance(fact, dict) or fact.get("source") not in sources:
                out.append(f"{where}: posting {key} fact {name!r} has no source label")
    for token, rec in notes.get("boards", {}).items():
        if rec.get("source") is not None and rec["source"] not in sources:
            out.append(f"{where}: board {token} names a source that is not in the notes")
    return out


class Store:
    def __init__(self, root, runs_root):
        root, runs_root = pathlib.Path(root), pathlib.Path(runs_root).resolve()
        if root.is_symlink():
            raise policy.PolicyViolation("outside-runs", f"{root} is a symlink")
        real = root.resolve()
        if not (runs_root in real.parents):
            raise policy.PolicyViolation("outside-runs", f"the notes store {real} must be inside {runs_root}")
        self.root, self.runs_root = real, runs_root

    # ---- reading
    def path(self, n):
        return self.root / f"notes-v{n:04d}.json"

    def versions(self):
        if not self.root.exists():
            return []
        return sorted(int(m.group(1)) for p in self.root.iterdir() if (m := NAME_RE.match(p.name)))

    def load(self, n):
        b = self.path(n).read_bytes()
        return json.loads(b), sha256(b)

    def newest(self):
        vs = self.versions()
        if not vs:
            raise FileNotFoundError(f"no notes in {self.root}: run `python3 -m js4 init` once")
        notes, sha = self.load(vs[-1])
        return vs[-1], notes, sha

    def verify(self):
        """Every version 0..N exists, each names its parent and the parent's sha256, and each passes the
        content checks. Returns a list of problems (empty: the chain is sound)."""
        vs, problems = self.versions(), []
        if not vs:
            return ["no notes versions"]
        if vs != list(range(len(vs))):
            problems.append(f"versions are not 0..{len(vs) - 1} without gaps: {vs}")
        prev_sha, prev_notes = None, None
        attempt_sha = {}
        for a in (self.root / "attempts").glob("*-accepted.json") if (self.root / "attempts").exists() else []:
            rec = json.loads(a.read_text())
            if rec.get("sha256") and rec.get("version") is not None:
                attempt_sha[rec["version"]] = rec["sha256"]
        for n in vs:
            try:
                notes, sha = self.load(n)
            except (OSError, ValueError) as e:
                problems.append(f"v{n:04d}: cannot be read: {e}")
                prev_sha, prev_notes = None, None
                continue
            if notes.get("version") != n:
                problems.append(f"v{n:04d}: says it is version {notes.get('version')}")
            if n == 0:
                if notes.get("parent_version") is not None:
                    problems.append("v0000: has a parent")
            else:
                if notes.get("parent_version") != n - 1:
                    problems.append(f"v{n:04d}: parent_version is {notes.get('parent_version')}, not {n - 1}")
                if prev_sha is not None and notes.get("parent_sha256") != prev_sha:
                    problems.append(f"v{n:04d}: parent_sha256 does not match the sha256 of v{n - 1:04d}")
            problems += content_problems(notes, f"v{n:04d}")
            if n > 0 and prev_notes is not None:
                silent, lost_sources = undeclared(prev_notes, notes)
                if silent:
                    problems.append(f"v{n:04d}: {len(silent)} facts differ from v{n - 1:04d} but are not in its changed "
                                    f"list (a lost or silent update), e.g. {silent[:3]}")
                if lost_sources:
                    problems.append(f"v{n:04d}: drops {len(lost_sources)} source labels its parent had")
            recorded = attempt_sha.get(n)
            if recorded is not None and recorded != sha:
                problems.append(f"v{n:04d}: does not match the sha256 its accepted attempt record kept")
            prev_sha, prev_notes = sha, notes
        return problems

    def changed_between(self, a, b):
        """The fact keys changed by versions a+1..b."""
        keys = set()
        for n in range(a + 1, b + 1):
            keys |= set(self.load(n)[0].get("changed", []))
        return keys

    # ---- writing
    def init(self, run, written_at=None):
        notes = {"version": 0, "parent_version": None, "parent_sha256": None, "writer": "init", "run": run,
                 "mode": "INIT", "written_at": written_at or now(), "changed": [],
                 "postings": {}, "boards": {}, "sources": {}}
        self.root.mkdir(parents=True, exist_ok=True)
        if self.versions():
            raise FileExistsError(f"{self.root} already has notes")
        self._link_new(self.path(0), dumps(notes))
        return 0

    def _attempt(self, rec):
        d = self.root / "attempts"
        d.mkdir(exist_ok=True)
        rec = dict(rec, at=now())
        name = f"{rec['at'].replace(':', '')}-{rec.get('writer')}-{os.getpid()}-{os.urandom(3).hex()}-{rec['result']}.json"
        self._link_new(d / name, (json.dumps(rec, indent=1, sort_keys=True) + "\n").encode())

    def _link_new(self, target, data):
        """Create target with data, or raise FileExistsError if it exists. Never overwrites."""
        tmp = self.root / f".tmp-{os.getpid()}-{os.urandom(6).hex()}"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
        try:
            os.write(fd, data)
            os.fsync(fd)
        finally:
            os.close(fd)
        try:
            os.link(tmp, target)
        finally:
            os.unlink(tmp)  # our own temporary name; the version, if created, stays

    def _check(self, base_version, base_sha256, changes, writer, owned_boards, mode):
        if mode not in MODES[:2]:
            raise BadProposal(f"mode {mode!r}")
        try:
            base, sha = self.load(base_version)
        except FileNotFoundError:
            raise BadProposal(f"base v{base_version:04d} does not exist")
        if sha != base_sha256:
            raise BadProposal(f"base v{base_version:04d} has sha256 {sha[:12]}…, not the {base_sha256[:12]}… the writer read")
        touched = {board_of(k) for k in changes.get("postings", {})} | set(changes.get("boards", {}))
        foreign = sorted(touched - set(owned_boards))
        if foreign:
            raise OwnershipRefused(f"writer {writer} may change only {sorted(owned_boards)}, not {foreign}")
        for sid, lab in changes.get("sources", {}).items():
            if sid in base.get("sources", {}) and base["sources"][sid] != lab:
                raise BadProposal(f"source {sid} already exists with different content")
        older = older_facts(base, changes)
        if older:
            raise BadProposal(f"{len(older)} facts would be replaced by an older observation (revision rule 3), "
                              f"e.g. {older[:3]}")
        proposed = apply(base, changes)
        problems = content_problems({"postings": changes.get("postings", {}), "boards": changes.get("boards", {}),
                                     "sources": proposed["sources"]}, "proposal")
        if problems:
            raise BadProposal("; ".join(sorted(set(problems))))
        return base, sha

    def _create(self, base_version, notes, changes, writer, run, mode, base_sha):
        k = base_version + 1
        notes = dict(notes, version=k, parent_version=base_version, parent_sha256=base_sha, writer=writer,
                     run=run, mode=mode, written_at=now(), changed=sorted(fact_keys(changes)))
        data = dumps(notes)
        try:
            self._link_new(self.path(k), data)
        except FileExistsError:
            newest = self.versions()[-1]
            self._attempt({"result": "rejected-stale", "base": base_version, "existing": newest, "writer": writer,
                           "run": run, "changed": sorted(fact_keys(changes))})
            raise StaleWrite(base_version, newest)
        self._attempt({"result": "accepted", "version": k, "base": base_version, "writer": writer, "run": run,
                       "changed": sorted(fact_keys(changes)), "sha256": sha256(data)})
        return k

    def propose(self, base_version, base_sha256, changes, writer, owned_boards, run, mode):
        """One write attempt (P8). Returns the new version number, or raises."""
        try:
            base, sha = self._check(base_version, base_sha256, changes, writer, owned_boards, mode)
        except (OwnershipRefused, BadProposal) as e:
            self._attempt({"result": f"refused-{type(e).__name__}", "base": base_version, "writer": writer,
                           "run": run, "reason": str(e)})
            raise
        return self._create(base_version, apply(base, changes), changes, writer, run, mode, sha)

    def commit(self, base_version, base_sha256, changes, writer, owned_boards, run, mode):
        """P8, then P8b once if P8 was stale: re-read the newest version, record what changed since the
        base, and propose again on the newest only if none of those changes touches a fact this writer
        proposes to change. Otherwise withdraw (R3). A second stale write is R4. Never a blind retry."""
        try:
            k = self.propose(base_version, base_sha256, changes, writer, owned_boards, run, mode)
            return {"result": "accepted", "version": k, "attempts": 1}
        except StaleWrite as first:
            newest, _, newest_sha = self.newest()
            changed = self.changed_between(base_version, newest)
            overlap = sorted(changed & fact_keys(changes))
            compare = {"base": base_version, "newest": newest, "changed_since_base": sorted(changed),
                       "overlap": overlap}
            if overlap:
                self._attempt({"result": "withdrawn", "base": base_version, "newest": newest, "writer": writer,
                               "run": run, "overlap": overlap})
                return {"result": "withdrawn", "version": None, "attempts": 1, "compare": compare,
                        "first": str(first)}
            try:
                k = self.propose(newest, newest_sha, changes, writer, owned_boards, run, mode)
                return {"result": "accepted-after-reread", "version": k, "attempts": 2, "compare": compare,
                        "first": str(first)}
            except StaleWrite as second:
                return {"result": "rejected-twice", "version": None, "attempts": 2, "compare": compare,
                        "first": str(first), "second": str(second)}
