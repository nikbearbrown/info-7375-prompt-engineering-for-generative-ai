"""JS4: the plan checker (PLAN.md sections 2-3), the permission tokens (6a) and the JS4 budgets (10).
Each of the five 'acyclic but not runnable' cases is planted into the real PLAN.md text and must be refused."""
import json
import re
import unittest
from pathlib import Path

from jsagent import js4run, plancheck as pc, policy

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / "PLAN.md").read_text()
BUDGETS = json.loads((ROOT / "config" / "budgets.json").read_text())
JS4 = json.loads((ROOT / "config" / "js4_budgets.json").read_text())
RUNNERS = {"A": list(js4run.RUN_A), "B": list(js4run.RUN_B)}


def problems(text, runners=None):
    return pc.check(pc.parse(text), runners or RUNNERS, BUDGETS, JS4)


def row(text, sid):
    return next(l for l in text.splitlines() if l.startswith(f"| {sid} | "))


def replace_row(text, sid, col, value):
    old = row(text, sid)
    cells = [c.strip() for c in old.strip().strip("|").split("|")]
    cells[col] = value
    return text.replace(old, "| " + " | ".join(cells) + " |")


class TestRealPlan(unittest.TestCase):
    def test_real_plan_is_runnable(self):
        self.assertEqual(problems(TEXT), [])

    def test_plan_has_fourteen_steps(self):
        self.assertEqual(len(pc.parse(TEXT)["steps"]), 14)

    def test_hash_covers_only_executable_sections(self):
        h = pc.executable_sha256(TEXT)
        self.assertEqual(h, pc.executable_sha256(TEXT + "\n| 2026-12-06 | a reopened decision | why | |\n"))
        self.assertNotEqual(h, pc.executable_sha256(TEXT.replace("| 30 |", "| 31 |", 1)))


class TestFiveCases(unittest.TestCase):
    def assertCase(self, probs, case):
        self.assertIn(case, [c for c, _ in probs], probs)

    def test_cycle_refused(self):
        self.assertCase(problems(replace_row(TEXT, "S1", 4, "S0,S3")), "cycle")

    def test_case1_missing_input_refused(self):
        # PLAN.md section 3's own example: S5G no longer needs S3, so nothing it needs writes snapshot/<day2>/*
        self.assertCase(problems(replace_row(TEXT, "S5G", 4, "S4G")), "missing-input")

    def test_case2_permission_refused(self):
        t = replace_row(TEXT, "S8", 7, "read:out read:snapshot write:out net:get")
        self.assertCase(problems(t), "permission")
        self.assertCase(problems(replace_row(TEXT, "S1", 7, "write:out")), "permission")      # reads snapshot without read:snapshot
        self.assertCase(problems(replace_row(TEXT, "S1", 7, "read:everything write:out")), "permission")

    def test_case3_budget_refused(self):
        self.assertCase(problems(replace_row(TEXT, "S6G", 8, "80")), "budget")
        tight = dict(BUDGETS, max_seconds=100)    # 51 s + 60 s reserve can't fit
        self.assertIn("budget", [c for c, _ in pc.check(pc.parse(TEXT), RUNNERS, tight, JS4)])

    def test_case4_runner_refused(self):
        bad = {"A": ["S0", "S1", "S3", "S2", "S4G", "S4L", "S5G", "S5L"], "B": RUNNERS["B"]}
        self.assertCase(problems(TEXT, bad), "runner")
        mixed = {"A": RUNNERS["A"] + ["S6"], "B": RUNNERS["B"]}
        self.assertCase(problems(TEXT, mixed), "runner")

    def test_case5_no_fallback_refused(self):
        t = TEXT.replace("| S7 | a claim whose source is missing", "| S7x | a claim whose source is missing")
        self.assertCase(problems(t), "no-fallback")


class TestTokensAndBudgets(unittest.TestCase):
    def test_js4_tokens_match_plan_6a(self):
        sec = TEXT.split("### 6a.", 1)[1].split("## 7.", 1)[0]
        rows = [l for l in sec.splitlines() if l.startswith("| `")]
        in_plan = {t for l in rows for t in re.findall(r"`([a-z]+:[a-z]+)`", l.split("|")[1])}
        self.assertEqual(in_plan, set(policy.JS4_TOKENS))

    def test_tokens_cover_only_their_roots(self):
        self.assertTrue(policy.js4_covers("read:snapshot", "read", "snapshot/2026-11-25/manifest.json"))
        self.assertFalse(policy.js4_covers("read:snapshot", "write", "snapshot/x"))
        self.assertFalse(policy.js4_covers("read:labels", "read", "labels/HELDOUT_LOCK.json"))
        self.assertFalse(policy.js4_covers("write:out", "write", "out-evil/x"))
        self.assertFalse(policy.js4_covers("write:memory", "write", "config/budgets.json"))

    def test_runtime_guard_refuses_ungranted(self):
        g = policy.Js4Files(["read:snapshot", "write:out"])
        g.check("snapshot/2026-11-25/manifest.json", "read")
        with self.assertRaises(policy.PolicyViolation):
            g.check("labels/labels.csv", "read")
        with self.assertRaises(policy.PolicyViolation):
            g.check("out/../config/budgets.json", "write")
        with self.assertRaises(policy.PolicyViolation):
            policy.Js4Files(["write:everything"])

    def test_js4_budgets_match_plan(self):
        sec = TEXT.split("## 10. Budgets", 1)[1].split("## 11.", 1)[0]
        self.assertIn(f"| Requests, S2 | {JS4['s2_max_requests']}:", sec)
        self.assertIn(f"| Requests, S6G + S6L | {JS4['s6_max_requests']} in total: {JS4['s6_max_lookups']} lookups + at most "
                      f"{JS4['s6_max_retries_total']} retries", sec)
        self.assertIn(f"= {JS4['worst_case_action_s']} s) plus a {JS4['offline_reserve_s']} s reserve", sec)
        self.assertIn(f"more than {round(JS4['mass_change_fraction'] * 100)}% of a board", sec)
        self.assertIn(f"| Stale-write re-reads per write | {JS4['stale_rereads_per_write']} |", sec)
        self.assertIn(f"| Memory lock wait | {JS4['lock_wait_s']} s |", sec)
        self.assertIn(f"random with seed {JS4['lookup_seed']}", sec)
        self.assertEqual(JS4["s6_max_lookups"] + JS4["s6_max_retries_total"], JS4["s6_max_requests"])

    def test_worst_case_action_is_three_attempts_and_waits(self):
        self.assertEqual(JS4["worst_case_action_s"], 3 * BUDGETS["request_timeout_s"] + 2 + 4)


if __name__ == "__main__":
    unittest.main()
