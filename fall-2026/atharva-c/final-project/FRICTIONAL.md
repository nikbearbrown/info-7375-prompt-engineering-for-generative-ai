# FRICTIONAL: honest log

*The first section is Claude's factual record of this build session, with commits, written so Atharva can check it against `git log`. **The friction log the rubric grades is Atharva's own account. Write it in the second section.** Do not adopt Claude's entries as your experience.*

## Build session record (Claude, 2026-12-13/14)

| When (UTC) | What was tried | What happened | What changed | Trace |
| :--- | :--- | :--- | :--- | :--- |
| Dec 13 | Claude started the final on the JS5 job-search agent (not asked to) | Atharva corrected it: the final is Seeded Faults | JS5 work moved to branch `final-project-js5-attempt`; fresh `final-project` branch | branch names |
| Dec 13 | Use the `claude` CLI as the model proposer | `Failed to authenticate: OAuth session expired` | built `heuristic` and `replay` proposers; no model output claimed | README "What did not run" |
| Dec 13 | First two-way data split (Jan 1–15 / 16–31) and a profile | profile showed month-half drift (e.g. `extra` values) | changed to three slices so a reserve stays unseen after recovery; the profile look is disclosed in PREMORTEM | `1cb811f` |
| Dec 13 | Contract allowed `date_diff` in expressions | it needs a quoted unit, which the allow-list forbids | removed; durations use `epoch(a) - epoch(b)` (contract edited after commit) | `f8b6d76` message |
| Dec 13 | First test run of `sf/` | `unique_rows` reported 4,999 duplicates on clean data (grouped by nothing); loop required `uses_model` | SQL rewritten as count − count distinct; `getattr` default | `f8b6d76` |
| Dec 13 | Two test expectations | a range test had min/max inverted; the GOOD suite keeps 7 tests, not 8 (one is redundant) | tests corrected, code unchanged | `f8b6d76` |
| Dec 13 | Failure cases | FC10 predicted "missed", actually caught: the heuristic copies observed codes (0–4), not the dictionary (0–6) | kept as a wrong prediction | `fc09f0c` |
| Dec 13 | First real heuristic run | 2/8 dev faults: 30 proposals truncated to 12, never re-offered | heuristic hands tests over in batches; v0 run kept | `853e38b` |
| Dec 14 | Evaluate on held-out (the trigger) | 1/8 held-out; 3 noisy; the main cause was the loop pruning column tests as "redundant", which the premortem did not predict | recorded; recovery left to Atharva | `747001c` |
| Dec 14 | Independent reviewer subagent on `8957e8a` | 8 findings, including a high one: rationale text could inject SQL into exported dbt tests; also, FC08 had read the reserve slice | 9 regression tests committed failing, then fixes for 1–6 and the FC08/evaluate parts of 7–8; fingerprint v2 made the old proposal stale, so a fresh run was made (`run-20261214-heuristic-v2`) | `905392b`, `c7a14d2`, next commit |
| Dec 14 | Act on the film feedback (worked example, detectability, seeds, false-alarm denominator, targets) | the new tests caught a bug in `detectable()` (it reused an existing table); after the fix, 16/16 faults detectable; the seed spread was flat; the targets were not met | `--seeds`, `--baseline`, `sf.explain`, oracles | `29efd5a`, `7e84694` |
| Dec 13 | Audit round 2 on the film-feedback code, after Atharva's predictions | 11 findings, 1 high (an invalid baseline could burn the only reserve run); P4 hit; 16 failing tests, then fixes | `sf/evaluate.py`, `sf/explain.py` | `865d432`, `551fa70`, `87f3d85`, `259a51a` |

**Unresolved:**

- No model run.
- No human approval.
- The `redundant` rule is a design question, not fixed.
- FC09-type faults are invisible to per-column tests.

## Build session record (Claude, 2026-12-15/17)

| When | What was tried | What happened | What changed | Trace |
| :--- | :--- | :--- | :--- | :--- |
| Dec 15 | README from a fresh clone | one unit test failed: it read the live `budget.json`, broken since `keep_redundant` was set; the README did not explain the loop's exit code 1 | test fixed, README line added | `4632098`, `out/evidence/dryrun-20261215.txt` |
| Dec 15 | First push to GitHub | refused: the scratch copy committed with Atharva's private university email | redone with the GitHub noreply address | branch `atharva-final-project` |
| Dec 17 | MCP server (Atharva chose to add it to the submission; Claude had advised waiting) | SDK 2.3.0 renamed `FastMCP` to `MCPServer`, found by reading the installed package; first client script used a v1 attribute name | 4 dev-only tools; contract and 13 tests first | `6bd8c0b`, `1b2177d`, `out/evidence/mcp-e2e-20261217.txt` |

## My log (Atharva)

### 2026-12-13 — Redirecting the final project to Seeded Faults and verifying the baseline

* **What I tried and what happened:** Claude initially started building the final project on top of my JS5 job-search agent (`final-project-js5-attempt`). I stopped that direction and redirected the build to my October Seeded Faults pitch on a fresh `final-project` branch. Today I activated the October sandbox venv (`seeded-faults-sandbox/.venv`) and ran the full test suite (`python -m unittest discover -s tests -t .`), which passed all 44 tests (`OK`).
* **What I accepted, modified, or rejected from Claude:**
  * **Accepted:** Splitting January 2024 TLC data into three slices (`dev` Jan 1–10, `held-out` Jan 11–20, and an untouched `reserve` Jan 21–31), plus adding the `sf.explain`, `--seeds 10`, and oracle detectability checks (`29efd5a`, `7e84694`) to address my film-pitch feedback.
  * **Rejected / left open:** Rejected adopting Claude's build-session table as my own Frictional log. I also have not approved `out/run-20261214-heuristic-v2` yet because the loop's redundancy pruning stripped out column-level tests and dropped held-out catch rate to 1/8 (with 3/7 noisy tests).
* **Unresolved / next:** The `claude` CLI OAuth session is expired, so all runs so far use the heuristic proposer. Next, I am committing my pre-audit predictions (`review/PREDICTIONS.md`) before opening `review/findings.md`, then writing my own 5–8 test baseline (`suites/atharva.json`) and custom reserve faults before approving or revising the v2 proposal.

### 2026-12-13 — Round 2 audit predictions vs. findings

* What I tried and what happened: I committed four round-2 audit predictions (`review/round2/PREDICTIONS.md`) before the reviewer ran on the film-feedback additions (`sf.explain`, `faults/oracles.json`, `--seeds 10`, `--baseline`). When `review/round2/findings.md` came back with 11 findings, my P4 prediction—that `--baseline` skips the contract/allow-list checks applied to generated suites—turned out to be the single High finding. My other three predictions (P1 on oracle isolation, P2 on Markdown escaping in `sf.explain`, and P3 on table reuse across `--seeds 10`) missed.
* What I make of that: It makes sense why P4 hit: `--baseline` was built as a fast path for a human-authored JSON file (`suites/atharva.json`), so it bypassed the guardrails written for untrusted model proposals. Meanwhile, P1–P3 targeted internal execution plumbing where the code already isolated imports or replaced tables cleanly, while missing the actual edge cases the reviewer found around evaluation/reporting mechanics.
* Next: Review all 8 round-1 findings and 11 round-2 findings in `AUDIT_NOTE.md` (§2 and §2b), enter my genuine vs. false-positive rulings with one reason each, and commit the updated `AUDIT_NOTE.md` and `FRICTIONAL.md`.

### 2026-12-13 — Baseline suite (`suites/atharva.json`), fare-sum tolerance fix, and held-out comparison

* **What I tried and what happened:** I wrote 8 domain tests in `suites/atharva.json` (initial SHA-256 `7828257a3071`) before reading `H01–H08` or any held-out evaluation outputs. On clean `dev` data, 7 tests passed cleanly, while `fare_and_total_consistency` triggered 1,212 false alarms out of 5,000 rows. Investigating the failures showed that VendorID 1 records double-count `congestion_surcharge` / `Airport_fee` inside `extra` as well as in their standalone columns, breaking the `<= 1.0` tolerance.
* **What I decided and why:** I chose Option B—keeping all 8 tests in `suites/atharva.json` and widening the `fare_and_total_consistency` tolerance on `dev` to `<= 4.5` (updated SHA-256 `6d2af6c56f12`, committed in `2aeb77b`) rather than dropping the cross-column check. Running `python -m sf.evaluate out/run-20261214-heuristic-v2 --seeds 10 --baseline suites/atharva.json` showed my suite caught **4/8** held-out faults with **0** false alarms—including `H08`, which was caught specifically by the kept `fare_and_total_consistency` test—compared to **1/8** caught and **3** noisy tests for the heuristic-generated suite.
* **Open check on H02:** Comparing the fault-by-fault results showed `H02` injects `VendorID = 7` as an invalid value. Under the NYC TLC Yellow Taxi Trip Records data dictionary (`1 = Creative Mobile Technologies, LLC`, `2 = Curb Mobility, LLC`, `6 = Myle Technologies Inc`, `7 = Helix`), `VendorID 7` is an active valid code in 2024 TLC data, meaning `H02` itself is a flawed fault definition rather than a defect.

### 2026-12-13 — Rejecting v2, choosing recovery parameters, and running `--reserve` early

* **What I tried and what happened:** After reviewing all 7 tests in `out/run-20261214-heuristic-v2`, I rejected the proposal (`91c1a3372056`, committed in `7e1fba3`) because its pickup range was pinned to Jan 1–10 dev dates and held-out evaluation showed 3 noisy tests with only 1/8 faults caught, and I verified `sf.export` refused with `E1`. For recovery (`keep_redundant` + `sf.revise`), I dropped the pinned datetime and fee/tip/total min/max checks and replaced the remaining limits with TLC dictionary domains (`PULocationID` `1–265`, `fare_amount` `-100` to `1000`, `passenger_count` `0–9`, `VendorID` `[1, 2, 6, 7]`, and full `RatecodeID` and `payment_type` sets), then approved and exported the 29-test recovered suite (`c9f2b0532e8a`).
* **Process mistake to disclose:** I ran `python -m sf.evaluate out/run-20261214-recovery-keep-r1 --reserve` before committing a written prediction for the reserve slice, which weakens the pre-commitment ordering for that final check (latest commit `b1da4a8`).
* **Next:** Message a classmate/friend tomorrow for the Stranger Run, push `final-project` to GitHub as a remote backup, and finish `AUDIT_NOTE.md` Gap Account, `packet/10-transfer-reflection.md`, `DRIVERS_SEAT.md`, `SIGNOFF.md`, and the demo recording before Dec 20.

### 2026-12-15

2026-12-15: Today I finished writing the human sections across the project packet—my recovery narrative in CONTROLLED_FAILURE.md, the two gate sessions in packet/07-evidence.md, the narrow transfer decision in packet/10-transfer-reflection.md, my column in DRIVERS_SEAT.md, the Gap Account in AUDIT_NOTE.md, and my contributor boundaries in SOURCES.md. While checking everything against git history, Claude's fact-check flagged a few spots where my first drafts overstated the record (such as calling 6 drops "limit revisions" or crediting --seeds 10 instead of the unit tests for catching the detectable() table-reuse bug), and I tightened them to match the commits. I also decided to explicitly disclose Google Gemini alongside Claude in SOURCES.md for helping refine my narrative and reflection drafts from my notes. Claude also flagged that DEMO.md was stale and would have polluted the real approvals.jsonl during recording, so we switched the demo to a throwaway clone on Desktop (~/Desktop/sf-demo) using defer for live gate prompts. Next up: recording the 5-minute demo, running the Stranger Run, and signing SIGNOFF.md.

### 2026-12-17

2026-12-17: Today I decided to add MCP support to Seeded Faults even though Claude advised waiting until after the Dec 20 submission so the graded evidence wouldn't change. I wanted it in the portfolio version for my résumé, with the four dev-only tools exposed through MCP and the approval gate kept human-only (so approve and export calls are refused as "Unknown tool"). It integrated cleanly alongside the existing repo, though it added one more piece to document in SOURCES.md and README.md (step 9) and still needs to be tested live from Claude Code. Next up: recording the 5-minute demo in ~/Desktop/sf-demo today so tomorrow is free for my friend's Stranger Run.

### 2026-12-18 to 2026-12-19

**Dec 18 — AI check vs. real stranger run, README drift, and demo recording**

Jayant gave my README.md to an AI assistant instead of running it himself (it ran in a Linux sandbox, Python 3.12.3). I decided that doesn't count as the stranger run and asked him to run it by hand. Still, its main finding was real: with my Dec 13 keep_redundant: true edit active, a fresh run builds 35 tests, catches 7/8 on held-out data with 6/35 noisy, and reports "baseline met"—unlike the v2 run (1/8) documented in the README, which used keep_redundant: false. Claude reproduced it (out/evidence/fresh-run-20261218-heldout.md), saved the AI report verbatim (out/evidence/ai-check-20261218.md), and pushed the README fixes I asked for first (13836e3: clone command, Python 3.10+ requirement, fresh-clone warning, and why a fresh run differs from v2).

That evening I recorded the demo. The first takes ran ~7 minutes, so Claude trimmed the script and then added the budget and live gate back after a shorter take landed at ~3:50–4:00. One take broke when I typed accept instead of defer (the gate returned "Unknown decision. Nothing recorded"), and an earlier reset failed because my terminal was still inside the folder being deleted (cd ~ fixed it). The final take came in at 4:43 (Dec 18, 9:24 pm) with audible narration and readable text; typing yy on test 2 made the gate record "6/7 reviewed". The narration script stayed private (drafted by Claude, reworded by me, not committed).

**Dec 19 — Second AI check and Ethan's stranger run**

A second AI agent (Claude Code in an Ubuntu container, Python 3.13.18) followed the updated README and matched every step, flagging noisy test output before OK, owners.json appearing after step 9, 35 gate prompts with a raw traceback on Ctrl-D, "baseline met" quoted without --baseline, and a large clone. I decided to fix the README and document the owners check and traceback instead of changing code (8c25e65).

With Jayant unavailable, Ethan G. ran the real stranger run on his own Mac (macOS 27.2.1), using Claude Code only to type commands under his rules while he ran and approved the gate himself. Once past his blocking issue—default python3 was 3.9.6 without instructions on picking 3.10+—every step matched. He also caught five smaller issues (owners.json wording, matching --approver to the name, confusing "never approved" text in step 6, an unconfirmed Ctrl-C instruction, and "Unknown tool: approve" looking like a failure). While verifying, Claude discovered Ctrl-C doesn't stop the MCP server at all—Ctrl-D does—so the README had been wrong since Dec 17. All six fixes went into 62ef6a5, Ethan's report was saved as out/evidence/stranger-run-20261219.pdf, I recorded his name with permission and noted he didn't help build it (bd78ada), and packet 07 and 10 were updated (8049389).

Reflection: An AI run alone wasn't enough to count as a stranger run because Ethan actually made the decisions and hit real human friction—like the macOS 3.9.6 default and confusing "Unknown tool" output—while each check still uncovered things our dry runs missed. Cutting the demo from 7 minutes to 4:43 meant dropping extra walkthrough padding while keeping the budget and live gate intact. Next: push 62ef6a5, bd78ada, and 8049389, re-run the test suite, and sign SIGNOFF.md.
