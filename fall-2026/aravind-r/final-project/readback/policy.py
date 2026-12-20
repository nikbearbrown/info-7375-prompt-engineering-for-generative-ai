"""Enforced permissions (CONTRACT.md §4).

GuardedReader is the only way judge context is read. It grants a source to a clause for one
item according to policy.json, and denies unauthorized sources, cross-item reads and path
escapes (including symlinks) with PolicyDenied plus a `policy.deny` event. A deny event logs
the request and the reason, never the denied content.

GuardedWriter confines writes to one output root and reserves rubric version files
(rubric-vN.md) for the gate.

`record` is a callable that receives {"type": ..., "payload": {...}}; the loop binds it to
the ledger.
"""
import json
import os
import re
import tempfile
from pathlib import Path

from .inputs import load_items, load_policy

VERSION_FILE = re.compile(r"^rubric-v\d+\.md$")


class PolicyDenied(Exception):
    def __init__(self, reason, **request):
        self.reason = reason
        self.request = request
        detail = ", ".join("%s=%s" % (k, request[k]) for k in sorted(request))
        Exception.__init__(self, "%s (%s)" % (reason, detail))


def _inside(path, root):
    return path == root or root in path.parents


class GuardedReader(object):
    def __init__(self, data_root, record=None, items=None, policy=None):
        self.root = Path(data_root).resolve()
        self.record = record or (lambda event: None)
        self.policy = policy if policy is not None else load_policy(self.root / "policy.json")
        items = items if items is not None else load_items(self.root / "items.jsonl")
        self.items = {i["id"]: i for i in items}

    def allowed(self, clause):
        return list(self.policy.get("clauses", {}).get(clause, self.policy["default"]))

    def _deny(self, reason, clause, item, source, judge=None):
        payload = {"op": "read", "clause": clause, "item": item, "source": source, "reason": reason}
        if judge is not None:
            payload["judge"] = judge
        self.record({"type": "policy.deny", "payload": payload})
        raise PolicyDenied(reason, clause=clause, item=item, source=source)

    def _owner_paths(self, exclude):
        owned = set()
        for iid, it in self.items.items():
            if iid == exclude:
                continue
            for rel in it.get("context", {}).values():
                p = (self.root / rel)
                try:
                    owned.add(p.resolve())
                except (OSError, RuntimeError):
                    pass
        return owned

    def read(self, clause, item, source, judge=None):
        if source not in self.allowed(clause):
            self._deny("source_not_allowed", clause, item, source, judge)
        it = self.items.get(item)
        if it is None:
            self._deny("unknown_item", clause, item, source, judge)
        if source == "output":
            return it["output"]
        rel = it.get("context", {}).get(source)
        if rel is None:
            self._deny("no_such_context", clause, item, source, judge)
        if os.path.isabs(rel):
            self._deny("absolute_path", clause, item, source, judge)
        try:
            path = (self.root / rel).resolve()
        except (OSError, RuntimeError):
            self._deny("unresolvable_path", clause, item, source, judge)
        if not _inside(path, self.root):
            self._deny("path_escape", clause, item, source, judge)
        if path in self._owner_paths(exclude=item):
            self._deny("cross_item", clause, item, source, judge)
        return path.read_text(encoding="utf-8")


class GuardedWriter(object):
    def __init__(self, out_root, record=None):
        root = Path(out_root)
        root.mkdir(parents=True, exist_ok=True)
        self.root = root.resolve()
        self.record = record or (lambda event: None)

    def _deny(self, reason, path):
        self.record({"type": "policy.deny", "payload": {"op": "write", "path": str(path), "reason": reason}})
        raise PolicyDenied(reason, op="write", path=str(path))

    def path(self, rel, version=False):
        """Return the resolved target inside the root, or raise PolicyDenied."""
        rel = Path(rel)
        target = rel if rel.is_absolute() else self.root / rel
        try:
            resolved = target.resolve()
        except (OSError, RuntimeError):
            self._deny("unresolvable_path", rel)
        if resolved == self.root or not _inside(resolved, self.root):
            self._deny("path_escape", rel)
        if VERSION_FILE.match(resolved.name) and not version:
            self._deny("reserved_for_gate", rel)
        return resolved

    def write(self, rel, data, version=False):
        if isinstance(data, str):
            data = data.encode("utf-8")
        target = self.path(rel, version=version)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Re-check after creating parents: a parent created through a symlink could escape.
        target = self.path(target, version=version)
        fd, tmp = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, str(target))
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise
        return target

    def write_json(self, rel, obj):
        return self.write(rel, (json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n"))
