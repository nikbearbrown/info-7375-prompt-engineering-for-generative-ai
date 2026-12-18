# Guide: writing my own three gate tests

*This guide was written by Claude Code on 2026-12-14, at my request. It explains how; it contains no test. **The three tests, their scenarios, their inputs and their assertions are mine.** Claude Code does not write, edit or "fix" my test file.*

> **2026-12-16: what I actually did.** I selected and approved three scenarios and their expected outcomes (Y01 for T8, Y02 for T13, Y03 for T27). **At my request, Claude Code wrote their implementation** in [tests/test_my_gate.py](../test_my_gate.py), whose header records this. The guide below is kept as it was written on 2026-12-14. Where it says that I write the steps and assertions, or that Claude Code never edits the file, it no longer describes these three tests.

## What these three tests are for

The ten essential tests (G01–G10) have scenarios written by Claude Code; I only wrote their expected outcomes. These three are different: **I choose the situation, write the steps and write the assertions.** They are the part of the gate device that is mine from start to finish.

## 1. Where they go

- **A new file I create:** `tests/test_my_gate.py`. The name must start with `test_`, so that `unittest` finds it.
- **The first line of the file** says who wrote it, for example: `"""My own gate tests. Written by Yash Saraf on <date>. Claude Code did not write or edit this file."""`
- **Each test is a method** whose name starts with `test_`, inside one class. I name them `test_Y01_…`, `test_Y02_…`, `test_Y03_…`, so they match my case IDs in [gate-cases.csv](gate-cases.csv).

## 2. Which situations to choose

Three rows from the [coverage checklist](README.md#part-c-the-coverage-checklist) that **no G test covers**. Choosing them from **three different areas** tests more of the gate.

Some rows that can be written with the planned harness are listed below. **This is a menu, not a choice.**

| Area | Rows |
|---|---|
| Reasons | T8 (empty reason, or only spaces), T10 (reason copied from the agent), T11 (refuse or defer without a reason) |
| Approval | T13 (approver not on the list), T16 (the same card approved twice), T17 (a batch of 11 cards), T46 (`needs_advice`, then approve) |
| Staleness and verification (my P6 decision) | T27 (an entry past 7 days), T48 (a stale entry reverified) |
| The local page | T35 (no token, or a wrong token), T37 (a foreign `Host` header) |
| Pause | T41 (a decision while paused), T47 (resuming with a reason under 20 characters) |

A good choice is a row where **I am least sure what should happen**. Writing the expectation forces me to decide.

## 3. The structure

Every test has the same four parts:

1. **Get a harness.** It skips the test while the gate does not exist.
2. **Set up the situation.**
3. **Do the action.**
4. **Assert what I expect.**

Below is the shape, with placeholders in `<angle brackets>`. **It is not a test, and it will not run as written.**

```python
"""<who wrote this file, and when>"""
import unittest

from gate_test_support import get_harness


class MyGateTests(unittest.TestCase):

    def test_Y01_<short_name>(self):
        """Checklist <row>; CONTRACT <rules>. <the situation, in my words>"""
        h = get_harness(self)                      # skips until the gate exists
        <set-up steps, using the harness calls below>
        outcome = <the action>
        self.assertEqual(outcome.result, "<the gate result I expect>")
        self.assertEqual(outcome.reason_code, <"the reason code I expect", or None>)
        <any further assertion, for example about h.shortlist_entry(1)>
```

## 4. The harness calls I can use

These calls work since 2026-12-16 ([gate_harness.py](../gate_harness.py)). My tests run against the real gate code, with synthetic postings and a fake board. The full list is at the top of [gate_test_support.py](../gate_test_support.py).

| Call | What it does |
|---|---|
| `get_harness(self)` | A fresh SYNTHETIC project with 3 proposed cards, all live. Use `get_harness(self, cards=11)` for more cards, or `get_harness(self, network="offline")` for SIMULATED mode |
| `h.view_card(n)` | Card `n` as the review page shows it: a dict with `"card_hash"`, `"text"`, `"score"`, … |
| `h.submit(card, decision, reason)` | One decision through the review page. `decision` is `"approve"`, `"refuse"`, `"defer"` or `"needs_advice"`. Optional: `approver="…"`, `token="wrong"` or `token=None`, `origin="…"`, `host="…"` |
| `h.revoke(n, reason)` | Revokes card `n`'s approval |
| `h.pause()`, `h.resume(reason)`, `h.delete_pause_file_by_hand()` | Pausing and resuming |
| `h.change_on_disk(n, field, value)`, `h.change_on_board(n, field, value)`, `h.remove_from_board(n)`, `h.make_board_unreachable()` | Change the situation |
| `h.verify_entry(n)` | Runs the live verification of card `n`'s shortlist entry |
| `h.advance_clock(hours=…, days=…)` | Moves time forward |
| `h.shortlist_entry(n)` | Card `n`'s entry: a dict with `"status"` and `"simulated"`, or `None` |
| `outcome.result`, `outcome.reason_code` | What the gate did. `reason_code` is `None` when there is none |

**The words** for results, reason codes and statuses are in [CONTRACT.md §14](../../CONTRACT.md).

**The reasons I pass to `h.submit`** are my own test inputs. To test a valid reason, I write one of at least 20 characters. To test an invalid one, I write one that breaks exactly one rule.

## 5. Checking my file before I commit it

From the `final-project` folder:

```bash
python3 -B -m unittest discover -s tests -v
```

- **Each of my tests appears as `ok` or `FAIL`.** A `FAIL` means the gate did something other than what I expected; the message says which value differed.
- **An `ERROR` that names my file** usually means a typing mistake, such as a missing bracket, a missing colon, or wrong indentation. The message gives the line number.
- **An `ERROR` that names `gate_harness.py` or a project file** means the project itself is broken, not my test. (Since 2026-12-16 a broken project import is an error, never a skip.)

## 6. Rules

1. **Claude Code never edits `tests/test_my_gate.py`.** If the harness interface has to change after my commit, Claude Code tells me, and I update my file myself. The change is recorded in CONTRACT.md §15.
2. **If my test fails against the finished gate,** I decide whether the gate or my test is wrong, and I record the reason in [FRICTIONAL.md](../../FRICTIONAL.md). Neither my expected values nor the gate are changed quietly to make a test pass.
3. **If I ask Claude Code a question while writing** (for example, about Python syntax), I record in FRICTIONAL what I asked and what I used from the answer.
4. **I also add each test as a row in [gate-cases.csv](gate-cases.csv)**, with the same case ID and the date I wrote it.
