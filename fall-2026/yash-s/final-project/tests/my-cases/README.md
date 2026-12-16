# My tests for the gate

*This page, the test skeletons and the support module were written by Claude Code on 2026-12-14, at my request. **Every expected outcome is mine.** Claude Code wrote none of them, and adds no cases to [gate-cases.csv](gate-cases.csv). For my three tests (Part E), I selected the scenarios and expected outcomes, and Claude Code wrote the test implementation at my request (2026-12-16).*

## What must be done before any gate code

1. **The ten essential tests (Part A): I fill in the table** [g-expectations.csv](g-expectations.csv): 4 values per test, 40 in all.
2. **My three tests (Part E):** I approve their scenarios and expected outcomes and review their implementation, in [tests/test_my_gate.py](../test_my_gate.py).
3. **I record my decisions on P1–P10 and sign [CONTRACT.md](../../CONTRACT.md)** (§0 and §16).
4. **I commit all of these together.** That commit is the evidence for "the contract and tests you wrote before Claude implemented".

**The rest of the coverage checklist (Part C) comes later.** My own cases for it go in [gate-cases.csv](gate-cases.csv). Each case carries the date I wrote it. A case written after the gate code exists is reported as written after, never as written before.

## Part A: the ten essential tests

**Who wrote what:** the scenario and the test code in [test_essential_gate.py](../test_essential_gate.py) are Claude Code's. So are the `test_id` and `scenario` columns of [g-expectations.csv](g-expectations.csv). **The four other columns of that table are mine.**

| Test | The situation | Checklist | Contract |
|---|---|---|---|
| G01 | The card's text changes by one character after I see it; then I approve | T1 | C3.4, A2 |
| G02 | Only the agent's score changes after I see the card; then I approve | T2 | C2.1, C3.2 |
| G03 | I approve with a reason of exactly 19 characters | T9 | C4.3, A6 |
| G04 | I approve an unchanged card, with everything valid and the posting live | T12 | §5 |
| G05 | 25 hours pass after the listings were observed; then I approve | T25 (the "after" case) | C7.1, C7.2 |
| G06 | I revoke an approved entry, with a valid reason | T28 | C9.1, C9.2 |
| G07 | After approval, the board shows the posting with its text changed; then verification runs | T30 (the verification case) | C9.3, C10.6 |
| G08 | Another website, open in my browser, posts an approval to the local server | T36 | A10, C11.2 |
| G09 | I pause; the PAUSED file is deleted by hand; then I approve | T42 | C11.4, A8 |
| G10 | Offline (SIMULATED) mode: I approve an unchanged card | T34 | C10.4 |

**How these tests behave:**

- **While any of its four values in the table is blank,** the test **fails** and names the blank ones.
- **Once they are written and the gate does not exist yet,** the test is **skipped**.
- **Once the gate exists,** the test runs and compares what the gate did with what I expected.

To check my progress (from the `final-project` folder):

```bash
python3 -B -m unittest discover -s tests -v
```

When all 40 values are written (and my own three tests exist), it reports `OK (skipped=13)`.

## Part B: how to fill in the table

Open [g-expectations.csv](g-expectations.csv) in Numbers, Excel or a text editor. Fill in the four empty columns of each row, and save it as CSV with the same name. **Leave the `test_id` and `scenario` columns as they are.** The words must come from [CONTRACT.md §14](../../CONTRACT.md); the test rejects any other word.

| Column | Allowed words |
|---|---|
| `expected_result` | `added`, `refused`, `deferred`, `recorded`, `removed`, `marked` |
| `expected_reason_code` | one reason code from CONTRACT.md §14, or `none` |
| `expected_shortlist_effect` | `unchanged`, `added`, `added_simulated`, `removed`, `needs_re_review`, `stale`, `restored` |
| `why` | my own reasoning, one or two sentences, naming the contract rule (for example, "C3.4") |

Write each word exactly as shown, without quotes, for example `refused` rather than `"refused"`. A text editor needs quotes only around a `why` that contains a comma; spreadsheet programs add them automatically.

**The rules:**

1. **I do not change a scenario myself after committing.** If a scenario looks wrong, I record the change in CONTRACT.md §15 first.
2. **Claude Code never changes an expected value.** If the gate disagrees with one, the test fails, and I decide whether the gate or my expectation was wrong. That decision is recorded in [FRICTIONAL.md](../../FRICTIONAL.md).
3. **Tests Claude Code writes on its own** (for example, low-level tests of the hash function) go in separate files, are labeled as Claude's, and are never counted as mine.

## Part C: the coverage checklist

Each row is a **situation** that needs at least one test. **The rows say nothing about what should happen.** That is for my cases. T1–T45 are the scenarios I reviewed on 2026-12-14. T46 and T47 were added on 2026-12-14 because of my decisions Y5 and Y6; **I decided to keep them** (2026-12-14, transcribed by Claude Code). T48 was proposed by Claude Code on 2026-12-14, after my P6 decision. Keep T48. A stale posting must return to approved status only after a successful live verification confirms its content is unchanged.

| # | Situation | Contract | Covered by |
|---|---|---|---|
| T1 | The posting text changes by one character after I saw the card, then I approve | C3.4, A2 | **G01** |
| T2 | A field other than the text changes after I saw the card: the location, the agent's reasons, or the score | C3.2 | **G02** (the score) |
| T3 | The form submits a hash that matches no card | C3.4 | |
| T4 | Only whitespace in the text changes | C3.1 | |
| T5 | The text cannot be produced (empty, or the conversion fails), and I approve | C2.2 | |
| T6 | A posting longer than 6,000 characters | C2.2 | |
| T7 | Posting text containing HTML tags or instruction-like sentences | C2.3, N9 | |
| T8 | Approve with an empty reason, and with a reason of only spaces | C4.2 | |
| T9 | A reason one character under the minimum, and one exactly at the minimum | C4.3 | **G03** (the "under" case) |
| T10 | A reason copied from the agent's reason | C4.3 | |
| T11 | Refuse, and defer, without a reason | C4.2 | |
| T12 | Every condition holds and the posting is live (the normal path) | §5 | **G04** |
| T13 | An approver name that is not on the list | A1 | |
| T14 | Another item in the same proposal changes after my approval | A3 | |
| T15 | Approving an item the agent skipped, and one it escalated | A7, N7 | |
| T16 | The same card approved twice; a card approved, then refused | C4.5, A5 | |
| T17 | A batch of 11 cards | C4.4 | |
| T18 | A decision that does not come from the review page | A10 | |
| T19 | I refuse an item that is not on the shortlist | C6.2 | |
| T20 | I refuse an item that is already on the shortlist | C6.3 | |
| T21 | Several conditions fail at once, for example paused, expired and a changed card | C6.4 | |
| T22 | I defer a card, then decide it before expiry | C8.3 | |
| T23 | I defer a card, its card changes, then I decide it | C8.3 | |
| T24 | How deferred and over-budget items appear in counts and reports | C8.2 | |
| T25 | Adding just before, exactly at, and just after the expiry time | C7.1 | **G05** (the "after" case) |
| T26 | An approval given after the proposal had already expired | C7.1, C7.2 | |
| T27 | A shortlist entry past the 7-day stale limit | C7.3, C7.4 | |
| T28 | Revoking an entry on the shortlist: what the shortlist and the old records look like afterwards | C9.1, C9.2 | **G06** |
| T29 | Revoking without a reason, with a 19-character reason, and revoking the same approval twice | C9.1, C4.3 | |
| T30 | The same posting shows up with different content: in a newer proposal, or at verification | C9.3, C10.6 | **G07** (at verification) |
| T31 | Each liveness result: Anthropic 200, Anthropic 404, an OpenAI posting missing from the listing, a timeout, a 429, a 5xx, a redirect | C10.1 | |
| T32 | More items to check than the 14-request budget allows | C10.2 | |
| T33 | Where the raw liveness evidence is stored, and how the shortlist entry points to it | C10.3 | |
| T34 | Adding an item in offline (SIMULATED) mode | C10.4 | **G10** |
| T35 | A POST with no token, and one with a wrong token | C11.2 | |
| T36 | A POST whose `Origin` is another website | C11.2 | **G08** |
| T37 | A request whose `Host` header is not 127.0.0.1 or localhost | C11.1 | |
| T38 | A GET request to the decision address | C11.2 | |
| T39 | The proposal step trying to write a decision | §11, N5 | |
| T40 | A page referring to anything outside 127.0.0.1 | C11.3 | |
| T41 | A decision submitted while paused | A8, C11.4 | |
| T42 | The PAUSED file deleted by hand while the log says "paused" | C11.4 | **G09** |
| T43 | A request to a host off the allow-list, a non-GET request, and a redirect to another host | N2, C11.5 | |
| T44 | An attempt to overwrite or delete a card, a decision, a revocation or a shortlist version | N10 | |
| T45 | A check that the code has no path for sending, logging in, or calling a model API | N1, N3 | |
| T46 | I mark a card `needs_advice`, then approve the same card later | C4.6, N7 | |
| T47 | Resuming after a pause with no logged command, and with a reason under 20 characters | C11.4, C4.3 | |
| T48 | A stale entry is verified again: content unchanged, content changed, confirmed removed, and inconclusive (proposed by Claude Code; **kept by me on 2026-12-16**, see the note above) | C7.3, C7.4, C10.6 | |

For a row without a G test, I write my own case in [gate-cases.csv](gate-cases.csv) and put its ID in the "Covered by" column.

## Part D: the columns of gate-cases.csv

| Column | What to write |
|---|---|
| `case_id` | `Y-04`, `Y-05`, … in order (Y01–Y03 are my three tests in Part E). Never reuse an ID |
| `area` | the checklist row it covers, for example `T13` |
| `setup` | what is true before the action |
| `action` | who does what |
| `expected_result` | a gate result from §14 |
| `expected_reason_code` | a reason code from §14, or `none` |
| `expected_records` | what must or must not exist afterwards |
| `why` | my reasoning, with the contract rule |
| `written_on` | the date I wrote the case (`YYYY-MM-DD`) |

If a cell contains a comma, put the whole cell in double quotes. Numbers or Excel does this automatically when it saves as CSV.

**Encoding:** Claude Code later turns each of my rows into an executable test named after my case ID (for example, `test_Y07`). Its docstring says *"Case Y-07 by Yash (gate-cases.csv, commit …); encoding by Claude Code."* If a row is ambiguous, Claude Code asks rather than guessing. I review each encoding against my row and record that review in [FRICTIONAL.md](../../FRICTIONAL.md).

## Part E: my own three tests

Three executable tests in [tests/test_my_gate.py](../test_my_gate.py):

| Test | Checklist | My approved scenario (2026-12-16) |
|---|---|---|
| Y01 | T8 | An approval with an empty reason must be refused with `reason_missing`, leaving the shortlist unchanged |
| Y02 | T13 | An unauthorized approver must be refused with `approver_not_allowed`, leaving the shortlist unchanged |
| Y03 | T27 | After more than seven days without live verification, an approved posting must become stale, stay visible and stop counting as currently approved. Also (approved 2026-12-16): reading a shortlist entry must not change its status. The seven-day clock begins at the later of the initial successful live check and the latest successful verification |

**Who did what:** I selected and approved the three scenarios and their expected outcomes. At my request, **Claude Code wrote the test implementation** (2026-12-16). I review it before committing it. After my commit, Claude Code changes that file only if I ask. The guide I was given for writing them myself is [MY-OWN-TESTS-GUIDE.md](MY-OWN-TESTS-GUIDE.md).
