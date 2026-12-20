"""Can the evaluation say no? Run it against deliberately wrong checkers.

Each wrong version changes one thing a naive checker would get wrong. If the
evaluation passes a wrong version, the cases are too easy to show anything.

    python3 eval/wrong_versions.py

Writes eval/results/wrong-versions.json. Uses all 37 cases (dev + held-out); the real
checker is not changed by this script, so this does not tune it on held-out.
"""

from __future__ import annotations

import json
import re
import sys
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import run_eval  # noqa: E402
from stringwatch import index, loop, scan, suggest  # noqa: E402


def _closest_always(kind, name, idx):
    """W3: always suggest the nearest name, even on a tie or when nothing is close."""
    return min(idx.names[kind], key=lambda c: (suggest.distance(name, c), c), default=None)


def _no_comment_stripping(src: str) -> str:
    return src


def _case_insensitive_defines(self, kind, name):
    return name.casefold() in {n.casefold() for n in self.names[kind]}


def _verifier_off(kind, fix, idx):
    return fix, None


_REAL_RULE = suggest.suggest_rule


def _invents_when_unsure(kind, name, idx):
    """A suggester that never says 'no single answer': it makes up a plausible name."""
    return _REAL_RULE(kind, name, idx) or name.rstrip("s") + "ing"


def _first_string_is_the_name(kind, arg, line, snippet, consts=None):
    """W5: a concatenation is read as if its first string were the whole name."""
    m = re.search(r'"((?:[^"\\]|\\.)*)"', arg)
    return scan.Reference(kind, m.group(1), True, line, snippet) if m else None


WRONG = {
    "W1 comments are scanned as code": ("stringwatch.scan.strip_comments", _no_comment_stripping),
    "W2 no Unity built-in tags": ("stringwatch.index.BUILTIN_TAGS", frozenset()),
    "W3 always suggests the closest name": ("stringwatch.loop.suggest_rule", _closest_always),
    "W4 names compared without case": ("stringwatch.index.Index.defines",
                                       _case_insensitive_defines),
    "W5 a concatenation read as its first string":
        ("stringwatch.scan._classify", _first_string_is_the_name),
}


@contextmanager
def wrong(target, value):
    with mock.patch(target, value):
        yield


def score(cases, suggester="rule", replay=None):
    results = [run_eval.run_case(c, suggester, replay) for c in cases]
    return sum(r["passed"] for r in results), [r["id"] for r in results if not r["passed"]]


def main() -> int:
    cases = json.loads((HERE / "cases" / "all_cases.json").read_text())
    rows = {"real checker": score(cases)}
    for label, (target, value) in WRONG.items():
        with wrong(target, value):
            rows[label] = score(cases)
    # W6: the verifier is switched off and a suggester invents a name.
    with wrong("stringwatch.loop.verify_fix", _verifier_off), \
            wrong("stringwatch.loop.suggest_rule", _invents_when_unsure):
        rows["W6 verifier off, suggester invents names when unsure"] = score(cases)
    # Control for W6: same inventing suggester, verifier on. Should pass everything.
    with wrong("stringwatch.loop.suggest_rule", _invents_when_unsure):
        rows["control: suggester invents names, verifier on"] = score(cases)
    out = {k: {"passed": p, "of": len(cases), "failed": f} for k, (p, f) in rows.items()}
    (HERE / "results" / "wrong-versions.json").write_text(json.dumps(out, indent=2) + "\n")
    for k, v in out.items():
        print(f"{v['passed']:>3}/{v['of']}  {k}   failed: {', '.join(v['failed']) or '-'}")
    return 0


if __name__ == "__main__":
    _ = (index, loop, scan)
    sys.exit(main())
