# Sign-off and driver's seat — Final project

*Drafted by Claude Code on 2026-12-19 from the records, and corrected the same day after the independent audit (findings F2, F4–F7 and F10, [audit-note.md](packet/audit-note.md)). **Not signed yet.** I correct it, write "Why this part stays mine", and sign or withhold. The signature is mine alone.*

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

**Most tests were written by Claude Code, not by me** ([SOURCES.md](SOURCES.md)). Mine are the 40 expected values of G01–G10 and the scenarios and expected outcomes of Y01–Y03. All 217 tests pass on Python 3.9.6 and 3.13.5 with the network blocked (2026-12-19, after the corrections; [evidence.md §2](packet/evidence.md#2-fixture-output-synthetic-historical-or-simulated-data-no-network)).

| Property | Checked by | How |
|---|---|---|
| A decision counts only for the exact card I saw | G01–G10 (my expected values, [g-expectations.csv](tests/my-cases/g-expectations.csv)), Y01–Y03, and the T4 regressions | By tests whose expected values I wrote before the gate code existed (`7c1e2cd2` before `6255d355`); the code and the other tests are Claude's |
| A card changed after I saw it is refused | The controlled failure ([pre-mortem.md, Results](packet/pre-mortem.md#results)) | Run by Claude Code at my instruction, SIMULATED. The refusal is in the page's answer and the gate's own log. `independent_check.py` imports none of the gate's code; it confirmed independently only that the raw file changed (exit 1) and was restored (exit 0), not the refusal itself (audit F4) |
| The tests catch wrong code | `wrong_versions.py`: 107 of 107 caught on 2026-12-18 and again after the tuning. After the card-page fix, only its 8 `pages.py` versions were rerun. After the audit, GAP15 became WV108, caught by a new test that simulates a delayed add; the saved full run is in [evidence.md §6](packet/evidence.md) | Written and run by Claude Code |
| The held-out labels and variants did not change before the evaluation, and the tuning came first | `seal.py check`, `rewording.py check`, git order: tuning `04610dd0`, unsealing `113243cf` | By recomputing the SHA-256 values; the order is in git |
| The agent's outcomes against my labels | `evaluate.py`: development 10 of 10, JS5 53 of 53, held-out 21 of 30 once (misses not measurable: no keep labels; wrong keeps 2 of 8 proposed); rewording 10 of 10 development, 3 of 10 held-out | Computed by the script; the labels and expected values are mine. The held-out file's own miss bounds mislead; they are re-read with corrected denominators, and the file is unchanged (audit F9) |
| Reused code equals its source | `check_reuse.py --strict`: 44 of 44 | By recomputing each SHA-256 and diff |
| No real personal data in the folder | A grep for my e-mail address, home-folder path and user name: 0 matches | By hand, with Claude's help |
| The network limits hold at run time | `policy.check_request` before every request (agent and liveness); redirects refused; the server on 127.0.0.1 with Host, Origin and token checks | By reading the code with Claude's help, and by the tests (audit F7). The file limits are not checked at run time: see Not checked |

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
| Audit predictions before the review | Me | `2ca10c63`; the review ran once afterwards, on 2026-12-19 ([audit-note.md](packet/audit-note.md)) |
| My verdict on each review finding | Me | `fb2105a2` |
| G8 The sign-off | Me | This file, not yet signed |

## Not checked

1. **A live run.** In this project the agent has never requested the boards. Every posting comes from JS5's live run of 2026-12-12 or is SIMULATED.
2. **Misses on new postings.** No held-out or new development posting is labeled keep, so misses were measured only on JS5's 53 cases.
3. **Authorization wording beyond the 20 variants.** 7 of my 10 held-out variants are still handled wrongly. Two wordings no development variant tests were left unchanged ([plan.md §3](packet/plan.md)).
4. **Who submits a decision.** The approver is a typed name that is checked against [config/approvers.json](config/approvers.json); nothing authenticates the person. The Host, Origin and token checks stop requests forged by other websites, not a local program. The controlled-failure approval was submitted by Claude Code under my name; its reason said so, but a refusal's log line does not store the reason, and every decision record says `via: review_page` whoever sent it. This is a local human-review workflow, not identity authentication (audit F5).
5. **The add-time check under a real delay.** The real code checks every condition again at the moment of adding (`gate.py`, `_add`). In the real flow, adding runs in the same request right after the first check, so there is no real delay to test. A version that skips the second check (formerly GAP15, now WV108) is caught only by a test that simulates a 25-hour delay (audit F10).
6. **Browsers and systems other than headless Chrome 159 on macOS,** and Python versions other than 3.9.6 and 3.13.5.
7. **Whether the labels are independent of AI assistance.** Their initial preparation involved AI suggestions; I reviewed and finalized all 40.
8. **What Anthropic keeps** of the review copy (the review ran on 2026-12-19).
9. **The file limits at run time.** The read and write columns of [CONTRACT.md §11](CONTRACT.md) are not enforced when the code runs: the `Policy` class copied from JS2 is not used. Create-only opens and static tests of the source stand in for it (audit F7).
10. **Personal names inside posting text** ([data boundary](packet/data-boundary.md)).
11. **The real-browser form checks** were one-off runs of a scratch script and were printed, not saved; the scripts are kept as they ran ([verification/scripts/](verification/scripts/)).

## Not claiming

- **That Priya Nair is eligible for any role**, or any legal answer about sponsorship, citizenship, clearance or export control.
- **That the evaluation describes the job boards.** The held-out sample is enriched; its counts describe this sample.
- **That the authorization screen handles a meaning however it is worded.** The held-out variants show it does not.
- **That a proposal is suitable without my review.** On the held-out set the agent proposed all 8 S1 postings, and I labeled none of them keep.
- **That the controlled failure shows behavior under a real employer's change.** It was a one-byte change made on purpose to SIMULATED files.
- **That the agent may apply, e-mail, message, log in or contact anyone.** It cannot, and nothing here permits it.

## The driver's seat

**What Claude Code did** ([SOURCES.md](SOURCES.md)): wrote the code and 204 of the 217 tests, the development rewording sentences and the drafts of the documents; ran the tests, the checks, the evaluations, the controlled failure and, with my authorization, the independent review (once, 2026-12-19); made the corrections after the audit that follow my verdicts. It ran no git command that changes the repository.

**What I did:** the contract and its amendments; the expected values of G01–G10 and the scenarios of Y01–Y03; the split sizes and the seed; the draw, the labeling and the seals, and the review and finalization of all 40 labels; the expected outcomes of RD01–RD10; my 10 held-out variants; every commit; the D5 judgment, my recovery decision, my verdict on each review finding and my decision.

**Why this part stays mine:**

## Signed or withheld

Signed or withheld:
Signed by:
Date:
