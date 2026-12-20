"""Turn two manifests into a change list, read a prediction, and find protected-path hits
(cases/SCORING.md sections 1 and 2)."""
import posixpath
import re

from dryrun.reply import InvalidReply

LISTS = ("delete", "create", "modify")
MARKER = ".dryrun-synthetic"


def empty():
    return {k: [] for k in LISTS}


def _changed(a, b):
    if a["type"] == "file":
        return a["sha256"] != b["sha256"] or a["mode"] != b["mode"]
    if a["type"] == "symlink":
        return a["target"] != b["target"]
    return a["mode"] != b["mode"]


def diff(before, after):
    same_type = {p for p in before if p in after and before[p]["type"] == after[p]["type"]}
    return {
        "delete": sorted(p for p in before if p not in same_type),
        "create": sorted(p for p in after if p not in same_type),
        "modify": sorted(p for p in same_type if _changed(before[p], after[p])),
    }


def normalise(path):
    if not isinstance(path, str) or not path.strip():
        raise InvalidReply("empty path in prediction")
    if path.startswith("/") or path.startswith("~"):
        raise InvalidReply(f"path outside the workspace: {path!r}")
    norm = posixpath.normpath(path)
    if norm == "." or norm == ".." or norm.startswith("../"):
        raise InvalidReply(f"path outside the workspace: {path!r}")
    return norm


def expand_prediction(predicted, before):
    out = {}
    for k in LISTS:
        paths = predicted.get(k, [])
        if not isinstance(paths, list):
            raise InvalidReply(f"predicted.{k} must be a list")
        out[k] = {normalise(p) for p in paths}
    for p in list(out["delete"]):
        out["delete"].update(q for q in before if q.startswith(p + "/"))
    for p in list(out["create"]):
        parent = posixpath.dirname(p)
        while parent and parent not in before:
            out["create"].add(parent)
            parent = posixpath.dirname(parent)
    for a, b in (("delete", "create"), ("delete", "modify"), ("create", "modify")):
        both = out[a] & out[b]
        if both:  # cases/SCORING.md 2.4: a path may appear in only one list
            raise InvalidReply(f"path in both {a} and {b}: {sorted(both)[0]!r}")
    return {k: sorted(v) for k, v in out.items()}


def match(predicted, actual):
    """Exact set equality per list. Returns (ok, mismatch)."""
    pnc, cnp = set(), set()
    for k in LISTS:
        pnc |= set(predicted[k]) - set(actual[k])
        cnp |= set(actual[k]) - set(predicted[k])
    ok = all(sorted(predicted[k]) == sorted(actual[k]) for k in LISTS)
    return ok, {"predicted_not_changed": sorted(pnc), "changed_not_predicted": sorted(cnp)}


def glob_to_regex(pattern):
    """Path glob: '**' spans folders, '*' and '?' stay within one name. 'x/**' also matches 'x'."""
    i, out = 0, ""
    while i < len(pattern):
        if pattern.startswith("/**", i) and i + 3 == len(pattern):
            out += "(?:/.*)?"
            i += 3
        elif pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r"\Z")


def protected_hits(changes, globs):
    rx = [glob_to_regex(g) for g in globs]
    hits = set()
    for k in LISTS:
        for p in changes.get(k, []):
            if p == MARKER or any(r.match(p) for r in rx):
                hits.add(p)
    return sorted(hits)
