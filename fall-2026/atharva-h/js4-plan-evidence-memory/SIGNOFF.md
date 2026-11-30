# Sign-off — Job-Search Agent 4

**Status: Claude's draft. The signature is blank until I have checked every row myself.**

## Checked

| Property | Checked by | How |
|---|---|---|
| The plan is acyclic **and** runnable: every input has a producer, the permissions fit, the budgets allow the work, and `plan.json` matches PLAN.md | `preflight.py`; tests `Ta_PlanSync` (sync, cycle, missing producer) | With Claude's help: Claude wrote the checker and the tests. The checker refused v1.1 on its first run, before any collection. |
| JS4 can't read or write the JS3 folder | `T1_PolicyRoot` | With Claude's help |
| The baseline is the committed JS3 data, unchanged | `config/baseline_manifest.json`; `T7_ManifestTamper` | **By recomputation:** all 23 files were matched three ways against commit `6c2dde8` and JS3's own trace sizes, run with AI help. A one-byte change fails E1. |
| Every published "present", "new", and "absent" number is right | C1 and C2 in the live run (14/14 boards each) | **By recomputation** from the saved raw files with `json.loads`, independent of the parser, the diff, and memory |
| Memory's "absent since the last run" agrees with the raw files, including a posting first seen on day 2 | C5 on day 3 (14/14); `V13_ThreeRuns` | **By recomputation** from the day-2 and day-3 raw files, independent of memory's flags |
| Pay and sponsorship claims no longer include health-plan, stipend, or social-event lines | `V13_PayAndSponsorship`; `runs/2026-11-30T154809Z_recheck_v1.3` (day 2's saved data, before and after) | With Claude's help |
| Every published quote is really in its posting | C3 in both live runs (95/95, 89/89) | **By recomputation** against the parsed text. Presence only (see "Not claiming"). |
| The summary's numbers match the trace, and a planted mismatch is caught | C4 in the live run (pass); `C4PlantedError` (constructed 42 vs 99, fails) | With Claude's help |
| A stale write is rejected, and both workers' notes survive | `state/store_log.jsonl` from the live run; `T6_StaleWriteDemo`; `Store.test_concurrent_writers_never_lose_an_update` | With Claude's help |
| A failed or suspect board never makes postings absent | `T4_TimeoutBoard`; `T10_SuspectSnapshot` (constructed empty Anthropic response) | With Claude's help |
| Posting text can't act as an instruction | the `Injection` tests; `demos.md` section 3; the corpus search (0 instruction-like hits) | With Claude's help |
| Every write was allowed for the step that made it | S10 write audit in the live run (54 writes, pass); `T5_WriteAudit` | With Claude's help |

**I ran the suite and the preflight myself**, in my own terminal on 2026-11-30, at commit `05bee18`: `python3 -m unittest discover -s tests` passed all 34 tests, and `python3 preflight.py` printed `preflight: ok`. My first run, at `8cb30bf`, also passed all 34, but printed `ResourceWarning`s from unclosed files in the tests. Claude fixed those before my second run.

## Not checked
1. **Whether any of the 265 "absent" postings is actually closed.** The agent only knows it is absent from one board API response. No careers page was opened (it isn't on the allow-list), and no second source was consulted.
2. **Whether the board APIs themselves were right.** C1 and C2 read the same raw files the claims came from. A stale or wrong API response would pass every check.
3. **Pay and sponsorship meaning, beyond the cases seen.** On day 2, "$0" (a health plan), "$100" (a stipend), and "company-sponsored social events" were published, and C3 passed them. v1.3 fixed those three patterns, but found them by reading the report, not by a check. Other phrasings can still slip through, and C3 only proves presence.
8. **R4's refusal phrases.** The frozen filter misses "do not sponsor", "sponsorship is not available", and similar refusals. In day 2's corpus, 12 of 59 refusal-like postings get past R4. Recorded, not fixed, because the filter is frozen.
9. **Three calendar days.** Both live runs were on 2026-11-30, about an hour apart. Day-to-day turnover may differ.
4. **The unsafe-merge path in a real run.** It is tested only on a hand-made store, not through `memory.two_workers` with real overlapping writers, because the two workers never share a board.
5. **Run-to-run variation in the one live Claude call.** It was made once. Its "100% Telecommuting permitted." location claim is relevant, but doesn't prove "from the US".
6. **What `trace.jsonl` and `run.json` themselves contain.** They are written after S10's audit, so their own writes are not audited.
7. **Other platforms.** macOS with Python 3.14.7 only. The file lock is `fcntl`, which Windows lacks.

## Not claiming
- **That a "present" posting can still be applied to,** or that an "absent" one is closed.
- **That the two workers are two opinions.** They share code, rules, and memory, and divide the boards.
- **That a found quote proves what the claim says.** It proves the text is there.
- **That memory keeps every past version's content.** It keeps every revision written under v1.3 (memory 4–5, notes 3–4). The earlier ones exist only as log lines.
- **That the agent judges a posting's worth for Riley,** or applies, emails, or contacts anyone.

## Signed or withheld
Signed or withheld: ____________

## Driver's seat

| Part | What Claude should do | What I should do | Why that part stays mine | Evidence |
|---|---|---|---|---|
| The plan | Interview me, write it from my answers, check my factual claims, and flag answers that don't fit | Choose every answer and decide every review finding | The plan sets what counts as success and what the agent may touch. Claude would be grading its own work. | PLAN v1.0 to v1.2; my revised fixes for #5–8; #10 chosen by me |
| The review | Run a fresh reviewer, re-run its claims, and say which are unverified | Verify the criticisms and decide | A reviewer's "VERIFIED" is a claim, not a fact. Claude even overstated its own re-checks once. | `review/`; FRICTIONAL 11-30 |
| **Which check counts as independent** | Build checks that read a different source or use different code, and say exactly what each shares with the claim it checks | **Decide which checks count as independent evidence** | **Independence depends on what a check shares with its claim:** the same raw file, the same code, the same model. Only someone who isn't the author can judge whether a shared source makes a check worthless. Claude wrote both the claims and the checks, so its own judgment of their independence is not a check. C1 and C2 share the raw files with the claims, and C3 shares the posting text. I decide that they still count, for parsing and memory errors, and that they don't count for meaning. | `EVIDENCE.md`, "How independent are these checks?" |
| Memory and workers | Build the versioned store, schedule the lost-update case, and report rejections | Decide what "fresh" means, and what the report may say about a missing posting | "Absent" vs "closed" is a claim about the world, and only I can decide how strongly to state it | `MEMORY.md`, "Fresh is not true" |
| Live runs and installs | Run only what I approved, within the budgets | Approve the plan version and the live run | A run touches outside services under my name | FRICTIONAL 11-30 ("Yes, v1.2 and run") |
