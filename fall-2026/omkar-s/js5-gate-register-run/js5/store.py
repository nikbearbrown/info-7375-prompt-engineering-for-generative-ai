"""JS5's write boundary, in the style of js4/store.py.

The gate writes only: proposals/ (built shortlists), approvals/ (decisions, via `decide` at a terminal),
approved/ (the reading list, via `release` when the verdict is APPROVED), gate-log/ (every check), and
evalset/results/. A path that already exists is never overwritten, except approvals/decisions.jsonl, which
is append-only. config/ and everything else is refused: a person changes those by hand.
"""
import json
import os

from js3.js2.policy import _inside

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WRITABLE = ("proposals", "approvals", "approved", "gate-log", os.path.join("evalset", "results"))
APPEND_ONLY = (os.path.join("approvals", "decisions.jsonl"),)


class WriteRefused(Exception):
    pass


def check(path, base=BASE, append=False):
    full = os.path.realpath(os.path.join(base, path))
    root = os.path.realpath(base)
    if not _inside(full, root):
        raise WriteRefused(f"{path}: outside the JS5 folder")
    rel = os.path.relpath(full, root)
    if not any(rel == w or rel.startswith(w + os.sep) for w in WRITABLE):
        raise WriteRefused(f"{rel}: not writable by the gate (writable: {', '.join(WRITABLE)})")
    if os.path.exists(full) and not (append and rel in APPEND_ONLY):
        raise WriteRefused(f"{rel}: exists; the gate never overwrites a file")
    return full


def write_json(path, obj, base=BASE):
    full = check(path, base)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "x", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    return full


def write_text(path, text, base=BASE):
    full = check(path, base)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "x", encoding="utf-8") as f:
        f.write(text)
    return full


def append_jsonl(path, obj, base=BASE):
    full = check(path, base, append=True)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, sort_keys=True, ensure_ascii=False) + "\n")
    return full


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]
