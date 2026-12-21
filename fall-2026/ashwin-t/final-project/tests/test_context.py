"""Tests for the prompt budget, deduplication and repeat suppression (C-009).

These exist because of a specific, preserved failure. The run at
evidence/runs/dev-stale-cache-01-live-02/ collected 116 evidence records, 59 of
them byte-identical duplicates produced by calling read_deploys four times, and
built a prompt roughly five times past the number of input tokens the model
would actually read. Ollama capped it without a word. The instruction block and
the journal fell off the end, so the agent stopped acting and started repeating
itself, and from the outside both looked like the model being bad at its job.

Several tests below run against THAT RUN'S REAL EVIDENCE rather than a fixture,
because a budget that holds on a tidy three-record example and bursts on real
data is not a budget. If the preserved run is ever removed these tests skip
loudly rather than passing on nothing.
"""

from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import context as context_module  # noqa: E402
from agent import loop as loop_module  # noqa: E402
from agent import model as model_module  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
PRESERVED = os.path.join(
    PROJECT_ROOT, "evidence", "runs", "dev-stale-cache-01-live-02", "evidence.json"
)


def preserved_evidence():
    if not os.path.exists(PRESERVED):
        raise unittest.SkipTest(
            "the preserved overflow run is missing: %s. These tests are about "
            "real data and must not quietly pass without it." % PRESERVED
        )
    with open(PRESERVED) as handle:
        return json.load(handle)


INVENTORY = {
    "services": ["api", "worker"],
    "trace_ids": ["531f17a640ff5bbe"],
    "deploy_count": 3,
}
JOURNAL = [
    "step 1 read_deploys returned 3 records",
    "step 5 query_traces returned 4 records",
    "step 6 read_logs returned 50 records",
]


# ---------------------------------------------------------------------------
# the overflow itself
# ---------------------------------------------------------------------------

class TestTheOverflowIsRealAndIsFixed(unittest.TestCase):
    def test_the_old_renderer_really_does_blow_the_budget(self):
        """The regression this guards against, demonstrated on its own data.

        If this ever stops failing to fit, the budget has been raised past the
        point where the fix is doing anything.
        """
        evidence = preserved_evidence()
        self.assertEqual(len(evidence), 116)
        budget = model_module.prompt_char_budget({"num_ctx": 8192})
        legacy = loop_module.build_prompt(
            evidence, JOURNAL, 8, 12, inventory=INVENTORY, char_budget=None
        )
        self.assertGreater(
            len(legacy),
            budget * 2,
            "the preserved overflow should be several times the budget",
        )
        # And over the real cliff: at 2.26 chars/token this is well past the
        # 8,192-token point where the head is discarded.
        implied = len(legacy) / model_module.MEASURED_CHARS_PER_TOKEN
        self.assertGreater(implied, 8192)

    def test_the_budgeted_renderer_fits(self):
        evidence = preserved_evidence()
        budget = model_module.prompt_char_budget({"num_ctx": 8192})
        text, _plan = loop_module.build_prompt_planned(
            evidence, JOURNAL, 8, 8, inventory=INVENTORY, char_budget=budget
        )
        self.assertLessEqual(len(text), budget)

    def test_it_fits_at_every_context_size_we_actually_run(self):
        evidence = preserved_evidence()
        for num_ctx in (4096, 8192, 16384, 32768):
            budget = model_module.prompt_char_budget({"num_ctx": num_ctx})
            text, plan = loop_module.build_prompt_planned(
                evidence, JOURNAL, 3, 8, inventory=INVENTORY, char_budget=budget
            )
            self.assertLessEqual(len(text), budget, "num_ctx=%d" % num_ctx)
            self.assertFalse(plan["over_budget"], "num_ctx=%d" % num_ctx)

    def test_a_budget_too_small_for_the_instructions_says_so(self):
        """The instructions, the tool list and the journal are not droppable.

        Below roughly 2300 characters there is no honest way to build this
        prompt at all. It is therefore built over budget AND FLAGGED over
        budget, rather than being quietly cut -- quiet cutting is the entire
        failure this module was written to end, and reproducing it in our own
        code while fixing it in the model's would be absurd.
        """
        evidence = preserved_evidence()
        text, plan = loop_module.build_prompt_planned(
            evidence, JOURNAL, 3, 8, inventory=INVENTORY, char_budget=500
        )
        self.assertGreater(len(text), 500)
        self.assertTrue(plan["over_budget"])
        self.assertGreater(plan["fixed_chars"], 500)

    def test_a_bigger_window_buys_more_quoted_evidence(self):
        """The budget has to actually be doing something at each size."""
        evidence = preserved_evidence()
        counts = []
        for num_ctx in (4096, 8192, 16384, 32768):
            _text, plan = loop_module.build_prompt_planned(
                evidence, JOURNAL, 3, 8, inventory=INVENTORY,
                char_budget=model_module.prompt_char_budget({"num_ctx": num_ctx}),
            )
            counts.append(len(plan["included_full"]))
        self.assertEqual(counts, sorted(counts))
        self.assertLess(counts[0], counts[-1])


# ---------------------------------------------------------------------------
# what must never be dropped
# ---------------------------------------------------------------------------

class TestTheNonNegotiablePartsSurvive(unittest.TestCase):
    def _squeezed(self):
        evidence = preserved_evidence()
        # A budget far below what the fixed sections alone need. The prompt
        # must still be a usable brief.
        return loop_module.build_prompt_planned(
            evidence, JOURNAL, 4, 8, inventory=INVENTORY, char_budget=500
        )[0]

    def test_the_instructions_survive_an_absurd_squeeze(self):
        text = self._squeezed()
        self.assertIn("You are TraceCase", text)
        self.assertIn("Reply with ONE JSON object", text)

    def test_the_tool_list_survives(self):
        text = self._squeezed()
        for name in ("read_logs", "query_traces", "read_deploys"):
            self.assertIn(name, text)

    def test_the_journal_survives(self):
        """The journal is what stops the agent repeating itself.

        Losing it is the direct cause of the four identical read_deploys calls
        in the preserved run, so it is the last thing that may be dropped, not
        the first.
        """
        text = self._squeezed()
        self.assertIn("Journal:", text)
        self.assertIn("step 6 read_logs returned 50 records", text)

    def test_the_inventory_survives(self):
        text = self._squeezed()
        self.assertIn("api", text)
        self.assertIn("531f17a640ff5bbe", text)

    def test_an_empty_journal_says_so_rather_than_vanishing(self):
        text, _ = loop_module.build_prompt_planned(
            [], [], 1, 8, inventory=INVENTORY, char_budget=4000
        )
        self.assertIn("Journal:", text)
        self.assertIn("(nothing yet)", text)


# ---------------------------------------------------------------------------
# deduplication
# ---------------------------------------------------------------------------

class TestDeduplication(unittest.TestCase):
    def test_the_preserved_run_really_is_half_duplicates(self):
        evidence = preserved_evidence()
        unique, duplicates = context_module.dedupe(evidence)
        self.assertEqual(len(unique), 57)
        self.assertEqual(len(duplicates), 59)
        self.assertEqual(len(unique) + len(duplicates), len(evidence))

    def test_the_first_occurrence_is_the_one_kept(self):
        records = [
            {"evidence_id": "ev-0001", "kind": "log_line", "content": "a",
             "locator": {}, "sha256": "aa"},
            {"evidence_id": "ev-0002", "kind": "log_line", "content": "a",
             "locator": {}, "sha256": "aa"},
        ]
        unique, duplicates = context_module.dedupe(records)
        self.assertEqual([r["evidence_id"] for r in unique], ["ev-0001"])
        self.assertEqual(duplicates, [{"evidence_id": "ev-0002",
                                       "same_as": "ev-0001"}])

    def test_identical_text_under_different_kinds_is_not_a_duplicate(self):
        records = [
            {"evidence_id": "ev-0001", "kind": "log_line", "content": "x",
             "locator": {}},
            {"evidence_id": "ev-0002", "kind": "deploy_event", "content": "x",
             "locator": {}},
        ]
        unique, duplicates = context_module.dedupe(records)
        self.assertEqual(len(unique), 2)
        self.assertEqual(duplicates, [])


# ---------------------------------------------------------------------------
# nothing is lost, only unquoted
# ---------------------------------------------------------------------------

class TestEveryRecordIsAccountedFor(unittest.TestCase):
    def test_the_plan_accounts_for_every_single_record(self):
        """full + referenced + omitted + duplicates == what came in.

        A record that fell out of the accounting is a record nobody can find
        again, which is the thing the user asked be made impossible.
        """
        evidence = preserved_evidence()
        for budget in (600, 2000, 6000, 20000, 200000):
            plan = context_module.plan(evidence, budget)
            total = (
                len(plan["included_full"])
                + len(plan["included_ref"])
                + len(plan["omitted"])
                + len(plan["duplicates_dropped"])
            )
            self.assertEqual(total, len(evidence), "budget=%d" % budget)

    def test_no_record_is_in_two_places_at_once(self):
        evidence = preserved_evidence()
        plan = context_module.plan(evidence, 4000)
        buckets = (
            plan["included_full"] + plan["included_ref"]
            + plan["omitted"] + plan["duplicates_dropped"]
        )
        self.assertEqual(len(buckets), len(set(buckets)))

    def test_everything_omitted_is_still_on_disk_at_full_length(self):
        """The prompt is a view. evidence.json is the record."""
        evidence = preserved_evidence()
        on_disk = {r["evidence_id"]: r for r in evidence}
        plan = context_module.plan(evidence, 3000)
        self.assertTrue(plan["omitted"], "expected some omissions at 3000 chars")
        for evidence_id in plan["omitted"]:
            self.assertIn(evidence_id, on_disk)
            self.assertTrue(on_disk[evidence_id]["content"])

    def test_the_prompt_says_how_many_it_left_out(self):
        evidence = preserved_evidence()
        text, plan = loop_module.build_prompt_planned(
            evidence, JOURNAL, 4, 8, inventory=INVENTORY, char_budget=3000
        )
        self.assertTrue(plan["omitted"])
        self.assertIn("%d more records" % len(plan["omitted"]), text)
        self.assertIn("on disk", text)

    def test_the_model_is_told_not_to_cite_what_it_has_not_read(self):
        evidence = preserved_evidence()
        text, _ = loop_module.build_prompt_planned(
            evidence, JOURNAL, 4, 8, inventory=INVENTORY, char_budget=3000
        )
        self.assertIn("do not cite a record you have not read", text)


# ---------------------------------------------------------------------------
# the ranking rule
# ---------------------------------------------------------------------------

class TestPriorityRule(unittest.TestCase):
    def _log(self, evidence_id, level, position=0):
        return {
            "evidence_id": evidence_id,
            "kind": "log_line",
            "locator": {},
            "content": json.dumps({"level": level, "msg": "m"}),
        }

    def test_an_error_line_outranks_an_info_line(self):
        error = self._log("ev-0002", "error")
        info = self._log("ev-0001", "info")
        self.assertGreater(
            context_module.priority(error, 1, 2),
            context_module.priority(info, 0, 2),
        )

    def test_recency_breaks_ties_but_does_not_beat_severity(self):
        """An old error still outranks a brand-new info line."""
        old_error = self._log("ev-0001", "error")
        new_info = self._log("ev-0099", "info")
        self.assertGreater(
            context_module.priority(old_error, 0, 100),
            context_module.priority(new_info, 99, 100),
        )

    def test_the_word_error_inside_a_message_does_not_promote_a_line(self):
        """Substring matching would make 'retrying after error' urgent."""
        quiet = {
            "evidence_id": "ev-0001", "kind": "log_line", "locator": {},
            "content": json.dumps({"level": "info", "msg": "retrying after error"}),
        }
        self.assertEqual(context_module._level_of(quiet), 0)

    def test_ranking_is_deterministic(self):
        evidence = preserved_evidence()
        first = context_module.plan(evidence, 5000)
        second = context_module.plan(evidence, 5000)
        self.assertEqual(first["included_full"], second["included_full"])
        self.assertEqual(first["omitted"], second["omitted"])

    def test_deploy_events_are_not_crowded_out_by_log_lines(self):
        """Deploys are the only grounded vocabulary an action has (C-004, C-008).

        A budget that drops every deploy event leaves the agent able to
        describe a fault and unable to name anything to do about it.
        """
        evidence = preserved_evidence()
        plan = context_module.plan(evidence, 2500)
        by_id = {r["evidence_id"]: r for r in evidence}
        kept = plan["included_full"] + plan["included_ref"]
        deploys = [i for i in kept if by_id[i]["kind"] == "deploy_event"]
        self.assertTrue(deploys, "every deploy event was dropped")

    def test_quoted_evidence_is_rendered_in_collection_order(self):
        """Rank decides what survives; it must not reorder what the model reads."""
        evidence = preserved_evidence()
        plan = context_module.plan(evidence, 6000)
        order = {r["evidence_id"]: i for i, r in enumerate(evidence)}
        positions = [order[i] for i in plan["included_full"]]
        self.assertEqual(positions, sorted(positions))


# ---------------------------------------------------------------------------
# the ceiling and the budget are one definition, shared
# ---------------------------------------------------------------------------

class TestTheCeilingIsOneDefinition(unittest.TestCase):
    def test_the_ceiling_is_the_window_less_the_reply(self):
        """MEASURED 2026-12-17, correcting an earlier wrong model.

        At num_ctx 8192 a prompt of 8,188 tokens is read whole with its first
        line intact; 8,189 collapses to 4,098 with the head gone. So the
        ceiling is num_ctx, less the room the reply needs -- not num_ctx/2,
        which is what a prompt collapses TO once it goes over.
        """
        self.assertEqual(
            model_module.input_token_ceiling({"num_ctx": 8192, "num_predict": 1024}),
            7168,
        )

    def test_half_the_window_is_the_collapse_size_not_the_ceiling(self):
        config = {"num_ctx": 8192, "num_predict": 1024}
        self.assertEqual(model_module.collapse_token_count(config), 4096)
        self.assertLess(
            model_module.collapse_token_count(config),
            model_module.input_token_ceiling(config),
        )

    def test_the_reply_always_gets_room(self):
        """A prompt filling the whole window leaves nothing to answer with."""
        for num_predict in (256, 1024, 2048):
            config = {"num_ctx": 8192, "num_predict": num_predict}
            self.assertLessEqual(
                model_module.input_token_ceiling(config), 8192 - num_predict
            )

    def test_the_budget_is_below_the_ceiling_with_room(self):
        for num_ctx in (4096, 8192, 32768):
            ceiling = model_module.input_token_ceiling({"num_ctx": num_ctx})
            budget = model_module.prompt_char_budget({"num_ctx": num_ctx})
            # Even at the densest rate this project has measured, the budget
            # must leave the prompt under the ceiling.
            worst_case_tokens = budget / model_module.MEASURED_CHARS_PER_TOKEN
            self.assertLess(worst_case_tokens, ceiling, "num_ctx=%d" % num_ctx)

    def test_the_budget_assumes_a_denser_prompt_than_was_measured(self):
        """Budgeting at the measured mean means half of all prompts overrun."""
        self.assertLess(
            model_module.BUDGET_CHARS_PER_TOKEN,
            model_module.MEASURED_CHARS_PER_TOKEN,
        )

    def test_truncation_is_three_valued(self):
        """None means nobody counted, and must never read as False."""
        config = {"num_ctx": 8192, "num_predict": 1024}
        self.assertIsNone(model_module.was_truncated(None, config, 50000))
        self.assertFalse(model_module.was_truncated(10, config, 100))

    def test_a_collapsed_prompt_is_caught_even_though_its_count_is_low(self):
        """The whole point, and the obvious detector gets it backwards.

        Measured: 19,640 characters came back as prompt_eval_count 4,098 --
        well UNDER any ceiling. A check for "did the count reach the limit"
        calls that clean. It is the worst case there is: the head, and with
        it the entire instruction block, was thrown away.
        """
        config = {"num_ctx": 8192, "num_predict": 1024}
        self.assertTrue(model_module.was_truncated(4098, config, 19640))
        self.assertLess(4098, model_module.input_token_ceiling(config))

    def test_a_prompt_read_whole_just_under_the_cliff_is_clean(self):
        """8,188 tokens from 18,640 characters, head visible. Measured."""
        config = {"num_ctx": 8192, "num_predict": 1024}
        self.assertFalse(model_module.was_truncated(8188, config, 18640))

    def test_a_genuinely_short_prompt_is_not_a_collapse(self):
        """Both halves of the signature are needed. A short prompt that
        happens to tokenise near num_ctx/2 has not been cut."""
        config = {"num_ctx": 8192, "num_predict": 1024}
        self.assertFalse(model_module.was_truncated(4098, config, 9000))

    def test_moving_the_ceiling_moves_the_budget(self):
        budgets = [
            model_module.prompt_char_budget({"num_ctx": n, "num_predict": 1024})
            for n in (8192, 16384, 32768)
        ]
        self.assertEqual(budgets, sorted(budgets))
        self.assertLess(budgets[0], budgets[-1])
        # Not proportional any more: the reply's reserve is a fixed cost, so
        # a small window loses a larger share of itself to it.
        self.assertGreater(budgets[-1] / float(budgets[0]), 3.0)


if __name__ == "__main__":
    unittest.main()
