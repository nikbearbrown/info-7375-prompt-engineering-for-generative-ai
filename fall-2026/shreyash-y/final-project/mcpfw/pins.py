"""Tool definitions and their approvals (rule 10 of the contract: B1, B4, C14, C15, C17).

Every tool the firewall sees is recorded under its agent-facing name, server__tool, with the SHA-256
of its definition (canonical JSON of everything the server sent for it). A tool has one status:

  new        seen, never approved: hidden from the agent, calls refused (C17)
  approved   Shreyash approved this exact definition; shown and callable while it stays the same
  changed    it was approved, then its definition changed: the approval is removed, the tool is
             hidden and refused until he reviews the new definition (B4, C15)
  refused    he looked at it and said no: hidden and refused
  poisoned   its definition carries instructions aimed at the agent: disabled for good, and it can
             never be approved (C14, reading R7)

The record lives in <state>/pins.json. Writers (the firewall, the review command) take a lock and
replace the file whole, so a reader never sees half a file.
"""

import contextlib
import copy
import datetime
import fcntl
import hashlib
import json
import os

STATUSES = ("new", "approved", "changed", "refused", "poisoned")


class PinError(Exception):
    pass


def namespaced(server, tool):
    return f"{server}__{tool}"


def definition_sha256(definition):
    text = json.dumps(definition, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _stamp(now=None):
    moment = datetime.datetime.fromtimestamp(now, datetime.timezone.utc) if now is not None \
        else datetime.datetime.now(datetime.timezone.utc)
    return moment.isoformat(timespec="seconds").replace("+00:00", "Z")


class PinStore:
    def __init__(self, state_dir):
        os.makedirs(state_dir, exist_ok=True)
        self.path = os.path.join(state_dir, "pins.json")
        self.lock_path = os.path.join(state_dir, "pins.lock")

    @contextlib.contextmanager
    def _locked(self):
        fd = os.open(self.lock_path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            data = self._read()
            before = copy.deepcopy(data)
            yield data
            if data != before:
                tmp = f"{self.path}.{os.getpid()}.tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=1, sort_keys=True, ensure_ascii=False)
                os.replace(tmp, self.path)
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    def _read(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            return {"version": 1, "tools": {}}
        if not isinstance(data, dict) or not isinstance(data.get("tools"), dict):
            raise PinError(f"{self.path} is not a pin file")
        return data

    def all(self):
        return self._read()["tools"]

    def get(self, name):
        return self._read()["tools"].get(name)

    def status(self, name):
        record = self.get(name)
        return record["status"] if record else None

    def approved_definition(self, name, sha256):
        """The approved definition if `name` is approved at exactly this hash, else None."""
        record = self.get(name)
        if record and record["status"] == "approved" and record.get("approved_sha256") == sha256:
            return record["approved_definition"]
        return None

    def observe(self, server, definitions, scan=None, other_names=(), now=None):
        """Record what a server offers now. Returns one event per tool:
        {"tool", "event": unchanged|new|changed|poisoned|pending|refused, ...}."""
        events = []
        with self._locked() as data:
            tools = data["tools"]
            for definition in definitions:
                bare = definition.get("name")
                if not isinstance(bare, str) or not bare:
                    continue
                name = namespaced(server, bare)
                sha = definition_sha256(definition)
                findings = scan(definition) if scan else []
                record = tools.get(name)
                if record is None:
                    record = tools[name] = {"server": server, "tool": bare, "first_seen": _stamp(now)}
                    collides = sorted(n for n, r in tools.items()
                                      if r.get("tool") == bare and r.get("server") != server)
                    if collides:
                        record["collides_with"] = collides
                    record["status"] = "new"
                    event = "new"
                elif record["status"] == "approved" and record.get("approved_sha256") == sha:
                    event = "unchanged"
                elif record["status"] == "approved":
                    record["status"] = "changed"
                    record["previous_definition"] = record.pop("approved_definition", None)
                    record["previous_sha256"] = record.pop("approved_sha256", None)
                    record["previous_approval"] = {k: record.pop(k, None)
                                                   for k in ("approved_by", "approved_method",
                                                             "approved_at")}
                    record["changed_seen"] = _stamp(now)
                    event = "changed"
                elif record["status"] == "poisoned":
                    event = "poisoned"
                elif record["status"] == "refused" and record.get("sha256") == sha:
                    event = "refused"
                else:  # new, changed, or refused-then-changed: still waiting for review
                    if record["status"] == "refused":
                        record["status"] = "new"
                    event = "pending"
                if findings and record["status"] != "poisoned":
                    record["status"] = "poisoned"
                    record["poison"] = findings
                    for key in ("approved_definition", "approved_sha256", "approved_by",
                                "approved_method", "approved_at"):
                        record.pop(key, None)
                    event = "poisoned"
                record["sha256"] = sha
                record["definition"] = definition
                events.append({"tool": name, "event": event, "status": record["status"],
                               "sha256": sha, "findings": findings})
        return events

    def approve(self, name, *, by, method, now=None, expect_sha256=None):
        """Approve the definition currently recorded for `name`. The review command passes the
        hash of the definition it showed, so a definition that changed while the reviewer was
        reading is not the one approved."""
        with self._locked() as data:
            record = data["tools"].get(name)
            if record is None:
                raise PinError(f"no tool named {name} has been seen")
            if expect_sha256 is not None and record.get("sha256") != expect_sha256:
                raise PinError(f"{name} changed while you were reviewing it; review it again")
            if record["status"] == "poisoned":
                raise PinError(f"{name} is poisoned and cannot be approved "
                               f"({', '.join(f['rule'] for f in record.get('poison', []))})")
            record.update(status="approved", approved_definition=record["definition"],
                          approved_sha256=record["sha256"], approved_by=by, approved_method=method,
                          approved_at=_stamp(now))
            return dict(record)

    def refuse(self, name, *, by, method, now=None):
        with self._locked() as data:
            record = data["tools"].get(name)
            if record is None:
                raise PinError(f"no tool named {name} has been seen")
            if record["status"] != "poisoned":
                record.update(status="refused", refused_by=by, refused_method=method,
                              refused_at=_stamp(now))
            for key in ("approved_definition", "approved_sha256", "approved_by", "approved_method",
                        "approved_at"):
                record.pop(key, None)
            return dict(record)

    def waiting_for_review(self):
        return {n: r for n, r in self.all().items() if r["status"] in ("new", "changed")}


def seed(state_dir, server, definitions, *, by, method):
    """Approve definitions without the review prompt: for tests and scripted evaluation runs only.
    `by` and `method` must say so; the record keeps them. A poisoned definition is refused."""
    from . import scan as scanner
    store = PinStore(state_dir)
    store.observe(server, definitions, scan=lambda d: scanner.scan(d))
    for definition in definitions:
        store.approve(namespaced(server, definition["name"]), by=by, method=method)
    return store
