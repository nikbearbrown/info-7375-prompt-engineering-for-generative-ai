"""Fair Rate: checks one Massachusetts electric bill against the utility's basic service price.

Claude proposes (reads the bill into a fixed form, words the answer); Python constrains
(checks, prices, math, gates, budgets, policy). See packet/plan.md for one run, step by step.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
