# Sign-off — Final project

*Drafted by Claude Code on 2026-12-19 from the records, corrected the same day after the independent audit (findings F2, F4–F7 and F10, [audit-note.md](packet/audit-note.md)), and updated after the saved re-runs against commit `3cd00945` ([evidence.md §6](packet/evidence.md#6-saved-re-runs-after-the-audit-corrections)) and after the stranger-run preflight and its fix ([§7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)), and after the push ([§8](packet/evidence.md#8-after-the-push-checks-of-the-published-commit)). The driver's seat is now in [DRIVERS-SEAT.md](DRIVERS-SEAT.md). **Signed for NARROW use on 2026-12-19.** I correct it, decide, and sign or withhold. The signature and the decision are mine alone.*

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

**Most tests were written by Claude Code, not by me** ([SOURCES.md](SOURCES.md)). Mine are the 40 expected values of G01–G10 and the scenarios and expected outcomes of Y01–Y03. All 218 tests pass on Python 3.9.6 and 3.13.5 with the network blocked, and 210 pass with 8 skipped in a copy of this folder alone (saved runs of 2026-12-19, after the preflight fix, [evidence.md §7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs); against `3cd00945`, 217, [§6](packet/evidence.md#6-saved-re-runs-after-the-audit-corrections)).

| Property | Checked by | How |
|---|---|---|
| A decision counts only for the exact card I saw | G01–G10 (my expected values, [g-expectations.csv](tests/my-cases/g-expectations.csv)), Y01–Y03, and the T4 regressions | By tests whose expected values I wrote before the gate code existed (`7c1e2cd2` before `6255d355`); the code and the other tests are Claude's |
| A card changed after I saw it is refused | The controlled failure ([pre-mortem.md, Results](packet/pre-mortem.md#results)) | Run by Claude Code at my instruction, SIMULATED. The refusal is in the page's answer and the gate's own log. `independent_check.py` imports none of the gate's code; it confirmed independently only that the raw file changed (exit 1) and was restored (exit 0), not the refusal itself (audit F4) |
| The tests catch wrong code | `wrong_versions.py`: 107 of 107 caught on 2026-12-18 and again after the tuning. After the audit, GAP15 became WV108, caught by a new test that simulates a delayed add. The saved full run against `3cd00945`: 108 of 108 caught, WV108 included; 0 known gaps open; no network attempt ([evidence.md §6](packet/evidence.md#6-saved-re-runs-after-the-audit-corrections)). After the preflight fix, WV109 was added; the saved full run: 109 of 109 caught, 0 known gaps, no network attempt ([§7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)) | Written and run by Claude Code |
| The held-out labels and variants did not change before the evaluation, and the tuning came first | `seal.py check`, `rewording.py check`, git order: tuning `04610dd0`, unsealing `113243cf` | By recomputing the SHA-256 values; the order is in git |
| The agent's outcomes against my labels | `evaluate.py`: development 10 of 10, JS5 53 of 53, held-out 21 of 30 once (misses not measurable: no keep labels; wrong keeps 2 of 8 proposed); rewording 10 of 10 development, 3 of 10 held-out. JS5's 1,090 removed postings: the same outcome for all 1,090 (saved run) | Computed by the script; the labels and expected values are mine. The held-out file's own miss bounds mislead. The saved re-read uses the corrected denominators, reading the file only; its SHA-256 is unchanged (audit F9) |
| The deliberate failure cases with the current code | `failure_cases.py`, saved run against `3cd00945` with the tuned `proposal.py`: D1–D4 met their saved checks; D5 left to my judgment, which is "not fully met" (`a38cb4d5`, [evidence.md §4](packet/evidence.md#4-human-observation)) | Computed by the script; the expected outcomes and the D5 judgment are mine |
| Reused code equals its source | `check_reuse.py --strict`: 44 of 44 (saved runs, before and after the preflight fix) | By recomputing each SHA-256 and diff |
| The README's steps work from a clone | Claude Code's preflight ([§7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)): a partial, sparse clone of my own repository (not GitHub), an empty environment, Python 3.9.6. It found two problems: `wrong_versions.py` cannot run in a sparse clone (the README was wrong) and `check_reuse.py` failed in a partial clone (a bug, fixed). After the fix, every command of the proposed README's quick path and full run ran in that clone: the tests (217, and with the JS2–JS5 folders 217 with nothing skipped), `check_reuse.py` (27 passed, 17 skipped, with the fixed file copied in), the agent, the page (fetched with curl), `wrong_versions.py` (108 of 108 on `3cd00945`), the failure cases and the re-read | Run by Claude Code; not the stranger run ([STRANGER-RUN.md](STRANGER-RUN.md)). After the push, my own clean-clone test from GitHub at `a0ceb5c2`: 218 tests, OK (skipped=8); `check_reuse.py` 27 passed, 0 failed, 17 skipped (the skipped checks did not run). Claude Code ran the rest of the quick path and the full run's setup from GitHub ([§8](packet/evidence.md#8-after-the-push-checks-of-the-published-commit)) |
| The demo works as scripted | `verification/scripts/demo_rehearsal.py`: DEMO-SCRIPT.md's commands, with headless Chrome 159 submitting the forms in a scratch copy: 18 of 18 expected results, including the approval and the `card_changed` refusal ([§7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)); on the pushed commit, 18 of 18 again, and 20 of 20 once the script had its recovery step (`needs_advice` recorded, nothing added; [§8](packet/evidence.md#8-after-the-push-checks-of-the-published-commit)) | Run by Claude Code |
| No real personal data in the folder | A grep for my e-mail address, home-folder path and user name. The files git commits: 0 matching lines in 161 files (2026-12-19, 10:38 UTC), and in 167 files after the push ([§8](packet/evidence.md#8-after-the-push-checks-of-the-published-commit)). The whole working folder (§6): 1 line, my home-folder path in the git-ignored raw stream of the review (`review/local-only/`), which is not published | Run by Claude Code; saved with the search terms withheld ([§6](packet/evidence.md#6-saved-re-runs-after-the-audit-corrections), [§7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)) |
| The documents' links hold | `verification/check_links.py`: every relative link and anchor in the Markdown files git commits here. 26 files, 609 links, 0 broken, and 631 after the push ([§8](packet/evidence.md#8-after-the-push-checks-of-the-published-commit)) (saved runs, [§7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)). The script checks that each target exists, not what it says; see Not checked, item 13 | Run by Claude Code. It also compared the 18 distinct links to a section with that section's heading: all match |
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
| G8 The sign-off | Me | SIGNOFF.md, signed for NARROW use on 2026-12-19 |
| The stranger run | No independent stranger run. My own clean-clone test from GitHub (2026-12-19, `a0ceb5c2`), which is not one | [STRANGER-RUN.md](STRANGER-RUN.md) |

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
11. **The real-browser form checks of 2026-12-18** (every form, before and after the Referrer-Policy fix, and the refusals from another origin) were one-off runs of a scratch script and were printed, not saved; the scripts are kept as they ran ([verification/scripts/](verification/scripts/)). Only the demo rehearsal of 2026-12-19 (an approval and a `card_changed` refusal in headless Chrome) was saved.
12. **The stranger run.** Nobody who did not help build the project has run the README. I ran my own clean-clone test from GitHub (the tests and the reuse check only), and Claude Code ran its checks on my machine; neither is a stranger reading the README on another machine ([STRANGER-RUN.md](STRANGER-RUN.md)). I update this item if a stranger runs it.
13. **Whether every link's target says what the link claims.** `check_links.py` proves only that each target and anchor exists. The 18 distinct links to a section were compared with their headings; the other links were not read one by one against their targets.

## Not claiming

- **That Priya Nair is eligible for any role**, or any legal answer about sponsorship, citizenship, clearance or export control.
- **That the evaluation describes the job boards.** The held-out sample is enriched; its counts describe this sample.
- **That the authorization screen handles a meaning however it is worded.** The held-out variants show it does not.
- **That a proposal is suitable without my review.** On the held-out set the agent proposed all 8 S1 postings, and I labeled none of them keep.
- **That the controlled failure shows behavior under a real employer's change.** It was a one-byte change made on purpose to SIMULATED files.
- **That the agent may apply, e-mail, message, log in or contact anyone.** It cannot, and nothing here permits it.

## The driver's seat

What Claude Code did, what I did, and why that part stays mine: [DRIVERS-SEAT.md](DRIVERS-SEAT.md).

## My decision

Ship, narrow, defer or stop, with my reasons: in the [transfer reflection](packet/transfer-reflection.md#my-decision-ship-narrow-defer-or-stop).

**Decision: NARROW — supervised, offline demonstration and human-reviewed evaluation only.**

I am signing off on this project for its limited educational purpose. I am not approving it for autonomous job recommendations, real-world job-search decisions or use without human supervision.

The technical safeguards performed well in the tested scenarios. All 218 automated tests passed, all 109 planted wrong versions were caught, and the gate refused an approval when the underlying posting changed after the review card was displayed.

However, the evaluation revealed important limitations. The held-out agreement was 21 out of 30, the agent proposed all eight cases in group S1 even though none received a keep label, and seven out of ten held-out authorization rewordings were handled incorrectly. The project also has no live-run validation, no authenticated approver identity and no runtime enforcement of the contract's file-access limits.

These limitations mean I cannot justify broader deployment. I would keep the system restricted to the offline, simulated environment while requiring further validation and improvements before considering real-world use.

## Signed or withheld

Signed or withheld: Signed for NARROW use only. Broader deployment is withheld.
Signed by: Yash Saraf
Date: 2026-12-19
