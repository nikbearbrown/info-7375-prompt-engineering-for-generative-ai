"""JS4's write boundary (PLAN.md §1 Scope). Every file the agent writes goes through check().

Allowed: state/ (only js4.memory writes there) and runs/ (new files; a run folder is never reused).
Refused: anything outside this folder, and config/ filter/ persona/ plan/ seed/ evidence/ review/ js3/ js4/ tests/
(budgets, the filter, the plan and the frozen evidence are changed by a person, by hand).
"""
import os

from js3.js2.policy import _inside

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WRITABLE = ("state", "runs")
PROTECTED = ("config", "filter", "persona", "plan", "seed", "evidence", "review", "js3", "js4", "tests")


class WriteRefused(Exception):
    pass


def check(path, base=BASE):
    p = path if os.path.isabs(path) else os.path.join(base, path)
    if not _inside(p, base):
        raise WriteRefused(f"{path}: outside the assignment folder")
    for d in PROTECTED:
        if _inside(p, os.path.join(base, d)):
            raise WriteRefused(f"{path}: {d}/ is protected (changed by a person, by hand)")
    if not any(_inside(p, os.path.join(base, d)) for d in WRITABLE):
        raise WriteRefused(f"{path}: the agent writes only under state/ and runs/")
    return p


def write_text(path, text, base=BASE):
    p = check(path, base)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def write_json(path, obj, base=BASE):
    import json
    return write_text(path, json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True) + "\n", base)


def append_jsonl(path, obj, base=BASE):
    import json
    p = check(path, base)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, sort_keys=True) + "\n")
    return p
