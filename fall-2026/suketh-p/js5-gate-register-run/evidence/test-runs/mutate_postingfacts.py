"""Mutation check for jobwatch/postingfacts.py: remove each alternative of each pattern in turn
(and a few inner ones), rerun tests/test_postingfacts.py, and list every change that no test
notices. Patterns are swapped in memory only; no file is changed.

Usage, from the JS5 folder:  python3 -B evidence/test-runs/mutate_postingfacts.py"""

import io
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import jobwatch.postingfacts as pf  # noqa: E402

def top_alternatives(p):
    out, depth, cls, cur, i = [], 0, False, "", 0
    while i < len(p):
        c = p[i]
        if c == "\\": cur += p[i:i+2]; i += 2; continue
        if cls:
            cls = c != "]"
        elif c == "[": cls = True
        elif c == "(": depth += 1
        elif c == ")": depth -= 1
        elif c == "|" and depth == 0: out.append(cur); cur = ""; i += 1; continue
        cur += c; i += 1
    return out + [cur]

def run():
    suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_postingfacts")
    r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    return len(r.failures) + len(r.errors)

names = ["_VISA", "_SPONSOR", "_WITHOUT_SPONSORSHIP", "_WORK_AUTHORIZATION", "_LIMIT", "_EVERY",
         "_NEGATION", "_CITIZEN", "_CLEARANCE", "_NONE_NEEDED", "_REQUIRED", "_SOME_ONLY",
         "_BOUNDARY", "_DOTTED_INITIALS", "_RANGE"]
inner = {"_EVERY": [("every|all", "every"), ("every|all", "all")],
         "_SPONSOR": [("(?:s|ing)?", "(?:s)?"), ("(?:s|ing)?", "(?:ing)?")],
         "_CLEARANCE": [(q + "|", "") for q in ("security", "government", "secret", "TS/SCI")] + [("|high-level", ""), ("{0,2}?", "{0}")],
         "_REQUIRED": [("required?", "required"), ("(?:le|ility)", "(?:ility)")],
         "_BOUNDARY": [("[A-Z0-9]", "[A-Z]"), ("[.!?]", "[.!]")],
         "_RANGE": [("million", "zzzz"), ("[kKmMbB]", "[kKmM]"), ("[kKmMbB]", "[kKbB]"), ("[kKmMbB]", "[mMbB]"), ("|to)", ")"), ("USD|", ""), ("|CAD", ""), ("GBP|", "")]}
survivors = []
base = run(); print("baseline failures:", base)
for name in names:
    orig = getattr(pf, name)
    alts = top_alternatives(orig.pattern)
    muts = []
    if len(alts) > 1:
        for i in range(len(alts)):
            muts.append((f"drop alt {i}: {alts[i][:50]}", "|".join(alts[:i] + alts[i+1:])))
    for old, new in inner.get(name, []):
        if old in orig.pattern:
            muts.append((f"{old} -> {new}", orig.pattern.replace(old, new, 1)))
    for label, pat in muts:
        setattr(pf, name, re.compile(pat, orig.flags))
        if run() == 0: survivors.append(f"{name}: {label}")
        setattr(pf, name, orig)
print("survivors (no test failed):"); print("\n".join(survivors) or "  none")
