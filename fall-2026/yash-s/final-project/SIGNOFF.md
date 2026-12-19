# Sign-off and driver's seat — Final project

*Drafted by Claude Code on 2026-12-19 from the records. **Not signed yet.** I complete it after the audit: I correct it, write "Why this part stays mine", and sign or withhold. The signature is mine alone.*

```text
Sign-off — Final project
Checked:      which properties, by which tests (name them)
How:          by hand / by a test I wrote before reading Claude's code /
              by recomputation / with Claude's help (say which parts)
Cleared by:   who cleared which gate
Not checked:  real items
Not claiming: what this project does not show
Signed or withheld: ____________ (name, date)
```

## Checked

**Most tests were written by Claude Code, not by me** ([SOURCES.md](SOURCES.md)). Mine are the 40 expected values of G01–G10 and the scenarios and expected outcomes of Y01–Y03. All 213 tests pass on Python 3.9.6 and 3.13.5 with the network blocked ([evidence.md §2](packet/evidence.md#2-fixture-output-synthetic-historical-or-simulated-data-no-network)).

| Property | Checked by | How |
|---|---|---|
| A decision counts only for the exact card I saw | G01–G10 (my expected values, [g-expectations.csv](tests/my-cases/g-expectations.csv)), Y01–Y03, and the T4 regressions | By tests whose expected values I wrote before the gate code existed (`7c1e2cd2` before `6255d355`); the code and the other tests are Claude's |
| A card changed after I saw it is refused, and a separate check confirms it | The controlled failure ([pre-mortem.md, Results](packet/pre-mortem.md#results)) | Run by Claude Code at my instruction, SIMULATED; `independent_check.py` imports none of the gate's code and recomputes the hashes itself |
| The tests catch wrong code | `wrong_versions.py`: 107 of 107 planted wrong versions caught; GAP15 still open | Written and run by Claude Code; rerun after the tuning |
| The held-out labels and variants did not change before the evaluation, and the tuning came first | `seal.py check`, `rewording.py check`, git order: tuning `04610dd0`, unsealing `113243cf` | By recomputing the SHA-256 values; the order is in git |
| The agent's outcomes against my labels | `evaluate.py`: development 10 of 10, JS5 53 of 53, held-out 21 of 30 once; rewording 10 of 10 development, 3 of 10 held-out | Computed by the script; the labels and expected values are mine |
| Reused code equals its source | `check_reuse.py --strict`: 44 of 44 | By recomputing each SHA-256 and diff |
| No real personal data in the folder | A grep for my e-mail address, home-folder path and user name: 0 matches | By hand, with Claude's help |

## Cleared by

| Gate ([packet/gates.md](packet/gates.md)) | Cleared by | Record |
|---|---|---|
| G1 The contract and my tests, before any gate code | Me | `7c1e2cd2` before `6255d355` |
| G2 A decision on one card | No real (LIVE) decision yet. In the SIMULATED controlled failure: an approval submitted by Claude Code at my instruction was refused (`card_changed`); then I recorded my recovery decision, `needs_advice`, on the review page | [gate-log.jsonl](simulated/logs/gate-log.jsonl), [decisions/prop-cf-1/1.json](simulated/decisions/prop-cf-1/1.json) |
| G3 Revoking, G4 Resuming after a pause | Never used | — |
| G5 A supervised live run | Not used | — |
| G6 Each tuning change | Me (I committed it) | `04610dd0`, naming RD01–RD05, RD08 and RD09 |
| G7 Unsealing and the held-out evaluation | Me (I unsealed and committed); Claude Code ran each evaluation once | `113243cf`; [heldout.json](evaluation/results/heldout.json), [rewording-heldout.json](evaluation/results/rewording-heldout.json) |
| The pre-mortem before the trigger | Me | `735ea502`, before the trigger on 2026-12-19 |
| Audit predictions before the review | Me | Not yet ([audit-note.md](packet/audit-note.md)) |
| G8 The sign-off | Me | This file, not yet signed |

## Not checked

1. **A live run.** In this project the agent has never requested the boards. Every posting comes from JS5's live run of 2026-12-12 or is SIMULATED.
2. **Misses on new postings.** No held-out or new development posting is labeled keep, so misses were measured only on JS5's 53 cases.
3. **Authorization wording beyond the 20 variants.** 7 of my 10 held-out variants are still handled wrongly. Two wordings no development variant tests were left unchanged ([plan.md §3](packet/plan.md)).
4. **Who submits a decision.** The approver is a typed name that is checked against [config/approvers.json](config/approvers.json); nothing authenticates the person. The controlled-failure approval was submitted by Claude Code under my name, with a reason that says so.
5. **GAP15:** the second check of every condition at the moment of adding is skipped, and no test can see it today.
6. **Browsers and systems other than headless Chrome 159 on macOS,** and Python versions other than 3.9.6 and 3.13.5.
7. **Whether the labels are independent of AI assistance.** Their initial preparation involved AI suggestions; I reviewed and finalized all 40.
8. **What Anthropic keeps** of the review copy, if the review runs.

## Not claiming

- **That Priya Nair is eligible for any role**, or any legal answer about sponsorship, citizenship, clearance or export control.
- **That the evaluation describes the job boards.** The held-out sample is enriched; its counts describe this sample.
- **That the authorization screen handles a meaning however it is worded.** The held-out variants show it does not.
- **That a proposal is suitable without my review.** On the held-out set the agent proposed all 8 S1 postings, and I labeled none of them keep.
- **That the controlled failure shows behavior under a real employer's change.** It was a one-byte change made on purpose to SIMULATED files.
- **That the agent may apply, e-mail, message, log in or contact anyone.** It cannot, and nothing here permits it.

## The driver's seat

**What Claude Code did** ([SOURCES.md](SOURCES.md)): wrote the code and 200 of the 213 tests, the development rewording sentences and the drafts of the documents; ran the tests, the checks, the evaluations, the controlled failure and, if I approve it, the review. It ran no git command that changes the repository.

**What I did:** the contract and its amendments; the expected values of G01–G10 and the scenarios of Y01–Y03; the split sizes and the seed; the draw, the labeling and the seals, and the review and finalization of all 40 labels; the expected outcomes of RD01–RD10; my 10 held-out variants; every commit; the D5 judgment, my recovery decision, my verdict on each review finding and my decision.

**Why this part stays mine:**

## Signed or withheld

Signed or withheld:
Signed by:
Date:
