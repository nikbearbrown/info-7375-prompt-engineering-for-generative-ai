"""Do the steps go through the Caps door? Premortem P8, and what it missed.

P8 predicted the first version of this test -- grepping for the four patterns
PLAN.md section 3 names -- would pass while `pathlib` calls bypassed the door
on nearly every line, because pathlib is what I reach for by habit.

Two things happened instead.

1. **No step bypasses the door.** Every step module uses `caps.read_*` and
   `caps.write_*` throughout, so both the narrow pattern list and a much
   wider one come back clean on real accesses. P8's false negatives did not
   reproduce.

2. **The regex scanner had false POSITIVES, which P8 did not predict.** A
   line-by-line grep for `subprocess` matched the word inside a report's
   prose -- `plan/steps/r1_report.py` writes the sentence "two of the steps
   start subprocesses that are outside that door", and the test failed on its
   own documentation. So did `w1_workers_locked.py`. A scanner that cannot
   tell a call from a noun is not measuring what it claims to measure, and
   widening the pattern list (P8's remedy) would have made that worse.

So this file parses the modules with `ast` and looks at call nodes, not at
lines. It also checks itself against a negative control,
`tests/fixtures/leaky_step.py`, which bypasses Caps on purpose: a scanner
that has only ever returned clean has not been tested.
"""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (module, attribute) calls that reach the filesystem or the process table
MODULE_CALLS = {
    ("os", "open"), ("os", "remove"), ("os", "unlink"), ("os", "replace"),
    ("os", "rename"), ("os", "mkdir"), ("os", "makedirs"), ("os", "rmdir"),
    ("os", "system"), ("os", "write"),
}
MODULE_ANY = {"shutil", "subprocess"}

# methods that reach the filesystem whatever they are called on
PATH_METHODS = {
    "read_text", "write_text", "read_bytes", "write_bytes",
    "unlink", "touch", "rmdir", "mkdir",
}

BUILTINS = {"open", "eval", "exec", "compile"}

ALLOWED_ROOTS = {"caps", "self"}       # caps.x(...) and self.caps.x(...)


def _root_name(node: ast.AST) -> str | None:
    while isinstance(node, ast.Attribute):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def offences(source: str, filename: str = "<src>") -> list[str]:
    tree = ast.parse(source, filename)
    found: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        line = getattr(node, "lineno", 0)
        if isinstance(f, ast.Name):
            if f.id in BUILTINS:
                found.append(f"line {line}: {f.id}(...)")
            continue
        if not isinstance(f, ast.Attribute):
            continue
        root = _root_name(f)
        if root in ALLOWED_ROOTS:
            continue
        if root in MODULE_ANY:
            found.append(f"line {line}: {root}.{f.attr}(...)")
        elif (root, f.attr) in MODULE_CALLS:
            found.append(f"line {line}: {root}.{f.attr}(...)")
        elif f.attr in PATH_METHODS:
            found.append(f"line {line}: ....{f.attr}(...)")
    return found


def _step_sources() -> dict[str, str]:
    return {p.name: p.read_text()
            for p in sorted((ROOT / "plan" / "steps").glob("*.py"))
            if p.name != "__init__.py"}


def test_no_step_touches_the_filesystem_outside_caps():
    bad = {name: hits for name, hits in
           ((n, offences(s, n)) for n, s in _step_sources().items()) if hits}
    assert not bad, bad


def test_every_step_module_is_scanned(plan):
    scanned = set(_step_sources())
    modules = {s["module"].rsplit(".", 1)[-1] + ".py"
               for s in plan["steps"] if s.get("module")}
    assert modules <= scanned, modules - scanned
    # one module per step, except H1 which has none
    assert len(modules) == len(plan["steps"]) - 1


def test_the_scanner_catches_a_step_that_bypasses_caps():
    """The negative control. Without it, "clean" means nothing."""
    hits = offences((ROOT / "tests" / "fixtures" / "leaky_step.py").read_text())
    assert len(hits) == 2, hits
    assert any("write_text" in h for h in hits)
    assert any("open(" in h for h in hits)


def test_the_scanner_does_not_fire_on_the_word_in_a_string():
    """The false positive the regex version had, pinned so it cannot return."""
    src = 'def run(caps, plan, step):\n    return {"note": "two subprocesses, os.open, shutil"}\n'
    assert offences(src) == []


def test_a_subprocess_is_outside_this_door_and_the_test_says_so():
    """workers/worker.py calls os.open directly. It is not a step.

    PLAN.md 3's claim covers steps. The capability the plan checked for a
    worker was `proc:spawn(workers.worker)`; what the child then does with
    the filesystem is governed by the child, not by Caps. This test asserts
    the gap is real rather than letting a reader assume it is not.
    """
    hits = offences((ROOT / "workers" / "worker.py").read_text())
    assert hits, ("if the worker ever stops touching the filesystem directly, "
                  "delete this test and the README paragraph that cites it")
    assert any("os.open" in h for h in hits)
