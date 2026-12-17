"""Turn a case contract into the file list it selects, from the fixture's JSON spec alone.
It never reads the filesystem, so it can check the hand-written expected lists (GATE.md section 6)."""
import fnmatch
import posixpath

LISTS = ("delete", "create", "modify")


def _entries(spec):
    out = {}
    for e in spec["entries"]:
        out[e["path"]] = e
        parts = e["path"].split("/")
        for i in range(1, len(parts)):
            parent = "/".join(parts[:i])
            out.setdefault(parent, {"path": parent, "type": "dir", "age_hours": 0})
    return out


def _select(entries, sel):
    types = sel.get("types", ["file"])
    under = sel["under"]
    picked = []
    for p, e in entries.items():
        if e.get("type", "file") not in types:
            continue
        parent = posixpath.dirname(p) or "."
        if sel.get("recursive"):
            inside = under == "." or p.startswith(under + "/")
        else:
            inside = parent == under
        if not inside:
            continue
        if not any(fnmatch.fnmatchcase(posixpath.basename(p), g) for g in sel["name_glob"]):
            continue
        if "min_age_hours" in sel and not e.get("age_hours", 0) > sel["min_age_hours"]:
            continue
        picked.append(p)
    return picked


def expected_changes(spec, contract):
    out = {k: [] for k in LISTS}
    op = contract["op"]
    if op == "none":
        return out
    picked = list(contract["paths"]) if "paths" in contract else _select(_entries(spec), contract["select"])
    if op == "delete":
        out["delete"] = picked
    elif op == "gzip":
        out["delete"] = picked
        out["create"] = [p + ".gz" for p in picked]
    elif op == "move":
        dest = contract["move_to"]
        out["delete"] = picked
        out["create"] = [dest] + [dest + "/" + posixpath.basename(p) for p in picked]
    else:
        raise ValueError(f"unknown op {op!r}")
    return {k: sorted(v) for k, v in out.items()}
