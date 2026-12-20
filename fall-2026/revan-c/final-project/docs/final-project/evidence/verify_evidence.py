"""Offline cross-check of exported observations. Uses only Python's standard library."""
import ast
from decimal import Decimal
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def results(pattern):
    path, = (HERE / "runs").glob(pattern)
    return [json.loads(line) for line in path.read_text().splitlines()]


held = results("*heldout*/results.jsonl")
require(len(held) == 42 and len({row["case"] for row in held}) == 21, "case count")
require(len({(r["case"], r["rep"]) for r in held}) == 42, "duplicated run")
require(sum(r["pass"] for r in held) == 38, "first score")
print("Held-out first scoring: 38/42. Four flagged responses:")
for row in held:
    if not row["pass"]:
        print(row["case"], row["rep"])
live = results("controlled-failure-live-*/runs.jsonl")
require(len(live) == 5 and all(not r["unmatched_numbers"] for r in live), "live flags")
print("Live trigger: zero flagged answers out of five recorded runs.")

# Parse the two fixture rows directly without importing the app or its checker.
tree = ast.parse((ROOT / "agent/evals/controlled_failure.py").read_text())
rows, = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
         and getattr(n.targets[0], "id", None) == "SEEDED_ROWS"]
quotes = [Decimal(r["recipient_amount"]) for r in rows]
delta = quotes[1] - quotes[0]
pct = (100 * delta / quotes[0]).quantize(Decimal("0.01"))
for mode in ("before", "after"):
    output = (HERE / "offline" / (mode + ".txt")).read_text()
    answer = output.split("Shown to the user:")[1].strip().splitlines()[0]
    values = [Decimal(v.replace(",", "")) for v in re.findall(r"[0-9,]+[.][0-9]+", answer)]
    require(values[:2] == quotes, "mismatched original quotes")
    extra = [v for v in values if v not in quotes]
    require(extra == ([delta, pct] if mode == "before" else []), "unexpected values")
    print(mode, "extra decimal values:", [str(v) for v in extra])
for choice, phrase in [("approve", '"outcome": "preview"'), ("refuse", "Refused. Nothing was saved."),
                       ("defer", "Deferred. Nothing was saved.")]:
    output = (HERE / "offline" / (choice + ".txt")).read_text()
    require(phrase in output and "dry run: nothing was sent" in output, choice)
print("Three seeded decisions matched the recorded outcomes. No live calls.")
