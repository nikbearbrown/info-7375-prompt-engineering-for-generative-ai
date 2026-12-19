# COMMIT_MAP

The final project was built in a local repository and copied onto this branch (`atharva-final-project`, started from `atharva-js5-gate-register-run` at `7d508a01`) with `git cherry-pick -x`, the same way as JS4 and JS5. Cherry-picking gives every commit a new hash but keeps its original author date, message and content; this folder is identical to the local one (same git tree). The documents cite the **local** hashes. This table maps each one to its commit on this branch, and every commit message here ends with `(cherry picked from commit <local hash>)`. This file was added after the commits it maps, and changes no other file.

| Local hash (cited in docs) | This branch | Date | Commit |
|---|---|---|---|
| `1cb811f` | `001c5ce0` | 2026-12-13 | Seeded Faults: three committed TLC slices (dev Jan 1-10, held-out Jan 11-20, reserve Jan 21-31) and the 16-fault catalogue (8 dev, 8 held-out), set aside before any suite was generated |
| `ecef57f` | `2a80337d` | 2026-12-13 | Seeded Faults: contract, premortem, budget, owners, 11 failure cases with predictions, and tests, before any sf/ code (tests fail on import) |
| `f8b6d76` | `5a1d0076` | 2026-12-13 | Seeded Faults: sf/ implementation (policy, spec, sandbox, faults, proposers, loop, gate, propose, approve, export, evaluate). 25/25 tests. |
| `fc09f0c` | `5228c484` | 2026-12-13 | Seeded Faults: failcases runner (first run: 10 held, 1 broke = FC09 shuffle; FC10 prediction wrong, caught), revise (the reviewed recovery tool), dbt project scaffold |
| `853e38b` | `abecd912` | 2026-12-13 | Seeded Faults: heuristic v1 hands tests over max_new at a time. First real run (v0, kept in out/run-20261213-heuristic-v0-truncated) caught 2/8 dev faults because 30 proposals were truncated to 12 and never re-offered. Rerun: 7/8 (D03 swap uncaught), proposal ce0862d51e8e. Held-out data not yet read. |
| `747001c` | `c71f7457` | 2026-12-13 | Seeded Faults: controlled-failure trigger. sf.evaluate on the unapproved heuristic suite: dev 7/8, held-out faults on held-out data 1/8, 3 tests noisy on clean held-out (pickup range fails all 5000 rows). dbt cross-check in a scratch copy with a fixture approval shows the same 3 failing. |
| `8957e8a` | `087c849e` | 2026-12-13 | Seeded Faults: audit predictions (Claude's), committed before the reviewer runs |
| `0d34237` | `decf0dea` | 2026-12-13 | Seeded Faults: README, packet 01-08 and 10, data boundary, controlled failure (trigger and catch; recovery left to Atharva), sign-off (withheld), driver's seat, stranger-run and demo templates, sources, frictional record; saved test and inspection outputs |
| `d108bd8` | `c9e01cee` | 2026-12-13 | Seeded Faults: clean-clone check by Claude (not a stranger run; pip install not tested) |
| `905392b` | `3f25a9db` | 2026-12-13 | Seeded Faults: independent reviewer findings (Claude subagent, fresh context, reviewed 8957e8a) and its repro scripts, saved before any fix |
| `c7a14d2` | `c185f0eb` | 2026-12-13 | Seeded Faults: regression tests for review findings 1-6, before the fixes (they fail) |
| `d51521c` | `03e4096e` | 2026-12-13 | Seeded Faults: fixes for review findings 1-6 (rationale control chars, duplicate ids + E7, DuckDB errors as rejected-invalid, loop read allow-list, fingerprint v2 over all proposal fields, balanced parens / no block comments), FC08 no longer reads the reserve slice, evaluate checks dbt files byte for byte, symlink test in a temp folder. 34/34 tests. Fresh run run-20261214-heuristic-v2 (fingerprint 91c1a3372056, identical suite, eval 1/8). Contract and docs updated; AUDIT_NOTE and packet 09 written (rulings left to Atharva). |
| `29efd5a` | `f4dffe73` | 2026-12-13 | Seeded Faults: detectability oracles (one per fault) and tests for the film-feedback additions, before the code (tests fail on import) |
| `7e84694` | `09344ff0` | 2026-12-13 | Seeded Faults: film-feedback additions. sf.evaluate: detectability oracles checked before scoring, false-alarm rate with its denominator, the pitch targets reported met/not met, --seeds spread, --baseline fault-by-fault comparison. New sf.explain: clean row, faulted row and the failing check per fault. Bug found by the new tests: detectable() reused an existing table. 44/44 tests. |
| `6d8634a` | `6d3d1799` | 2026-12-13 | Seeded Faults: 10-seed evaluation of the v2 suite (16/16 faults detectable, held-out 1/8 on every seed, pitch targets NOT met), sf.explain worked examples, failcases re-run, suites/README for the person-written baseline, docs updated (README, CONTRACT, CONTROLLED_FAILURE with held-out re-read disclosure, packet 07, DEMO, SIGNOFF, FRICTIONAL, SOURCES). 44/44 tests. |
| `865d432` | `5ff1455d` | 2026-12-13 | Audit round 2: my predictions, before the review; Frictional Dec 13 |
| `551fa70` | `e2c4cc51` | 2026-12-13 | Audit round 2: independent reviewer's findings saved as returned (11 findings, 1 high), its repro scripts, and the prediction-vs-finding map. No fix yet. |
| `87f3d85` | `ab733fee` | 2026-12-13 | Audit round 2: regression tests for findings 1-11, before the fixes (16 fail). Finding 11: the reseed tautology replaced; the pitch-target test now checks the verdicts and the baseline column. |
| `259a51a` | `b27aaa4d` | 2026-12-13 | Audit round 2: fixes for findings 1-10. --baseline validated in full (valid specs, non-empty, unique ids, not under out/) and hashed before the reserve ledger is written; the hash goes into the ledger, result and report. False-alarm caveat on the suite-size denominator; one-decimal percentages with exact verdicts; catch target states the count it means (7/8); per-fault seed counts kept per cell; detectability tracked on every seed; explain shows a changed row the oracle flags and reports a fault that changed nothing; report handles an empty suite. 64/64 tests. |
| `c43aa41` | `8b9d21eb` | 2026-12-13 | Audit round 2: 10-seed evaluation and explain re-run on the v2 suite after the fixes (same numbers, same example rows), audit note section 2b with rulings left to Atharva, contract, controlled failure, packet 07, README, sign-off and session log updated. 64/64 tests. |
| `1af9310` | `7d114598` | 2026-12-13 | My rulings on round 1 and 2 findings; Frictional round 2 entry |
| `ed6f20c` | `60cd2ac2` | 2026-12-13 | My rulings on round 1 and 2 findings (1af9310 held only the Frictional entry) |
| `bf2a10c` | `90561dd6` | 2026-12-13 | Test: a missing --baseline file must be a clean refusal, not a traceback (fails before the fix) |
| `571c321` | `b7c809fe` | 2026-12-13 | A missing --baseline file is refused with a one-line error. 65/65 tests. |
| `2aeb77b` | `382f5a4c` | 2026-12-13 | My baseline suite (written without looking at H01-H08); fare-sum tolerance set on dev data |
| `c041d3c` | `5aaefcf8` | 2026-12-13 | Comparison with my baseline (2aeb77b): baseline 4/8 held-out, 0 false alarms; generated 1/8, 3 noisy |
| `ab07f02` | `0eab1550` | 2026-12-13 | Docs: the person-written baseline exists and was compared (4/8 vs 1/8); SOURCES states what Claude did to the baseline file. |
| `4a7550b` | `1435b7f5` | 2026-12-13 | Frictional: baseline suite, fare-sum fix on dev, comparison, H02 finding |
| `7e1fba3` | `1a77426a` | 2026-12-13 | Gate: rejected v2 suite 91c1a3372056 (pickup range pinned to dev dates; 3 noisy, 1/8 on held-out) |
| `abec652` | `fdcd0952` | 2026-12-13 | Recovery (c), step 1: keep_redundant=true so the loop keeps column tests; export of rejected v2 refused (E1) |
| `afb18b5` | `1b0041c3` | 2026-12-13 | Recovery (c), step 2: loop with keep_redundant, 35 tests, 7/8 dev; proposal 584290e12373 (not for approval) |
| `772d2ef` | `c3225ce2` | 2026-12-13 | Recovery (c), step 3: my revision of the recovery suite (12 changes, reasons in revision.json) |
| `3d5dc91` | `ad5873cf` | 2026-12-13 | Recovery (c), step 4: approved and exported c9f2b0532e8a (29 tests) |
| `9059e83` | `eeadb20e` | 2026-12-13 | Reserve run (once): c9f2b0532e8a caught 5/8 held-out faults, 3/29 noisy; no prediction was committed before this run |
| `b1da4a8` | `b6581484` | 2026-12-13 | Docs: factual record of the recovery (reject v2, keep_redundant, 13-change revision, approve and export c9f2b0532e8a, reserve once: 5/8, 3/29 noisy), the missing pre-reserve prediction stated, the three misses explained; narrative left to Atharva. |
| `9beb0d5` | `cfd23e2f` | 2026-12-13 | Frictional: rejecting v2, recovery choices, reserve run before a prediction |
| `4632098` | `b3e44811` | 2026-12-15 | Fresh-clone dry run (Claude, Dec 15, before the stranger run): fix 2 problems it found |
| `ee1496f` | `bcde69a6` | 2026-12-15 | STRANGER-RUN: record the Dec 15 dry run, before the stranger run |
| `7261a6f` | `959dd66d` | 2026-12-15 | COMMIT_MAP (local hash -> GitHub branch atharva-final-project) and a README line pointing to it |
| `4f32c4d` | `bdde9779` | 2026-12-15 | Recovery narrative in my own words (CONTROLLED_FAILURE §4) |
| `83243c9` | `a46c50f7` | 2026-12-15 | Packet 07 §D: my human observation (two gate sessions, reserve run) |
| `74831d1` | `50709640` | 2026-12-15 | Packet 10: my decision (narrow) and transfer reflection |
| `5ff826a` | `7cbf3f02` | 2026-12-15 | DRIVERS_SEAT: what I did and what stays mine, in my own words |
| `3635ebd` | `028763d7` | 2026-12-15 | SOURCES: my answers, Gemini disclosure, contributions; my Gap Account |
| `fc21904` | `04818659` | 2026-12-15 | DEMO: revised after the real gate decisions; record in a throwaway clone; show recorded decisions and saved reports |
| `afa07c6` | `43e07d98` | 2026-12-15 | Frictional: Dec 15 entry |
| `6bd8c0b` | `e708213d` | 2026-12-17 | MCP server: contract section and 13 tests, before sf/mcp_tools.py and sf/mcp_server.py exist (tests fail on import); requirements adds mcp==2.3.0 |
| `1b2177d` | `edb4075d` | 2026-12-17 | MCP server: sf/mcp_tools.py (four dev-only tools), sf/mcp_server.py (MCPServer, stdio), policy role 'mcp' (reads dev data + fault files + budget; writes out/ only); 13/13 MCP tests and 78/78 overall pass |
| `e95b46f` | `113489b8` | 2026-12-17 | MCP server docs and evidence: README (toolchain, step 9, what ran, what did not run), packets 02/03/04/05/07/08/10, SOURCES, SIGNOFF, DRIVERS_SEAT, session record, DEMO optional segment; scripted MCP client check saved; stale 'no approval yet' lines corrected. 78 links, 0 broken |
| `fcaaaf0` | `5219954a` | 2026-12-17 | Fresh-clone dry run after the MCP server (Claude, Dec 17): new venv installs mcp 2.3.0; 78/78 tests; every README step as designed; recorded in STRANGER-RUN.md as before the stranger run |
| `196668c` | `9051d616` | 2026-12-17 | COMMIT_MAP refreshed for the Dec 15-17 commits (MCP server, docs, dry run) |
| `f91fe0d` | `6b97f17a` | 2026-12-17 | Frictional: Dec 17 entry (MCP decision) |
| `27ca4c2` | `fb7a14d8` | 2026-12-17 | SIGNOFF (Claude's Not-checked and Not-claiming entries) brought up to date: approvals exist, reserve read once, fresh installs tested, MCP limits; review/PREDICTIONS.md round-1 TODO replaced by the recorded fact (none; see AUDIT_NOTE §1) |
| `9892691` | `f85d27c2` | 2026-12-17 | SOURCES: my MCP cell |
| `13836e3` | `72b2247c` | 2026-12-18 | README fixes from the Dec 18 AI-assisted check (not the stranger run): clone command, Python 3.10+, fresh-clone warning, what a fresh run gives with keep_redundant=true (35 tests, held-out 7/8, 6/35 noisy; reproduced, evidence saved); AI report saved unchanged; STRANGER-RUN records it |
| `be26976` | `3a37431f` | 2026-12-18 | COMMIT_MAP refreshed for the Dec 17-18 commits |
| `8c25e65` | `962f5461` | 2026-12-19 | README fixes from the Dec 19 AI-assisted check (not the stranger run): add yourself to approvers in step 4 and --approver <your-name>; 35-prompt review and Ctrl-D behaviour; expected error text in test output; step 6 shows --baseline (the Dec 18 note omitted it); clone size; Python 3.13. Report saved unchanged; STRANGER-RUN records it |
| `2ec7777` | `70e36041` | 2026-12-19 | COMMIT_MAP refreshed for the Dec 18-19 commits |
| `62ef6a5` | `76dcfd51` | 2026-12-19 | Stranger run (Ethan G., Dec 19, his Mac, Claude Code-assisted, approval by him): report saved unchanged; STRANGER-RUN filled in; README fixes for his 6 findings (exact Python 3.10+ venv line; owners.json edit needs no commit; same name in owners.json and --approver; step 6 wording; MCP server stops with Ctrl-D, not Ctrl-C (tested in a real terminal); MCP check's approve refusal is expected); packet 07/10 and SIGNOFF lines updated |
| `bd78ada` | `f04dfefd` | 2026-12-19 | STRANGER-RUN: Ethan did not help build it and agreed to his name appearing (confirmed by Atharva, Dec 19) |
| `8049389` | `500efb72` | 2026-12-19 | Packet 07 §D and packet 10: stranger-run status updated in Atharva's text at Atharva's request (only that phrase changed) |
| `ff8f87f` | `34294834` | 2026-12-19 | Frictional: Dec 18-19 entry |
| `7372ec9` | `f9255c5d` | 2026-12-19 | STRANGER-RUN: what I changed because of it |
| `128c53f` | `7995cb2d` | 2026-12-19 | Demo recorded (Atharva, Dec 18, 4:43): DEMO.md recording section with filename, Drive link, SHA-256 of the local file, tool, and what it shows; SOURCES row for the Claude-drafted narration script (kept private); README's stale 'no demo yet' line removed; .mov ignored |
| `f33e707` | `8e63a028` | 2026-12-19 | SIGNOFF: signed by Atharva on 2026-12-19 (78 tests OK, venv active); Atharva's Not-checked entries and signature inserted word for word |
| `66f5581` | `c4de44f1` | 2026-12-19 | Packet 09 brought up to date (Claude's text): round-1 predictions labelled as Claude's; round 2 with Atharva's predictions, findings and fixes; rulings done (ed6f20c), not 'still open' |
| `3c566d3` | `fd0c6084` | 2026-12-19 | DRIVERS_SEAT and SOURCES: stranger-run and recording status updated in Atharva's text at Atharva's request (only those phrases changed) |
| `cce6137` | `a9ff9c2c` | 2026-12-19 | SIGNOFF: signature re-confirmed by Atharva on 2026-12-19 after the final doc fixes (packet 09, DRIVERS_SEAT and SOURCES status lines) |
