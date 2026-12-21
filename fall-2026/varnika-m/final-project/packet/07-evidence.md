# 07 — Evidence

*Commands run by Claude Code on 2026-12-20 on macOS, Python 3.9.6, Claude Code CLI 2.1.283, from this folder. Results
are as observed; each one can be re-run. Grouped by kind, because each kind supports a different claim.*

## A. Code inspection (read, not run)

| Claim | Where |
|---|---|
| The loop observes (fetches each board), decides (classifies the response, retries by rule), acts (writes the raw body and the state), records (trace, run record) and stops with one of four exits | `agent/loop.py`: `Loop.run` line 383, `classify` 67, `should_retry` 90, `compare` 336, `finish` 438, `decide_exit` 109, `EXIT_CODES` 37 |
| Budgets: 5 boards, 8 requests, 120 s, 30 s per request, 20 MB per response; a flag may lower a budget, never raise it | `LIMITS` line 29, `checked_limits` 120; [../GATE.md](../GATE.md) section 2 |
| The stop condition is not a model's: no model is called by the loop | `agent/` imports no Claude code (`grep -n claude agent/*.py` finds nothing) |
| GET only, HTTPS only, three hosts, board paths, no redirects | `agent/policy.py` lines 13, 67; `agent/tools.py` line 65 |
| A decision is bound to the file's bytes at apply | `final/gate.py` `apply` (A1a, A1b); the diff from JS5: [../final/gate-changes.diff](../final/gate-changes.diff) |
| The trail audit imports only the standard library | `final/trail.py`; also a test (`test_the_trail_imports_nothing_from_the_gate_the_agent_or_the_filter`) |

## B. Offline, deterministic (anyone can repeat these)

```bash
python3 -m unittest discover -s tests -t .        # Ran 166 tests ... OK  (122 JS2, 16 JS5, 18 final, 2 F9, 8 review fixes)
python3 -m final.controlled_failure               # outcome: 1_js5_wrote true, 2_trail_failed [T3],
                                                  #   3a_failed [A1b, A1a], 3b_failed [A1a], 4_written true, 4_trail_passed true
python3 -m final.evaluate 2026-12-20T200432Z      # writes eval/RESULTS.md (pass lines below)
python3 -m final.claims                           # 16 of 16 claims recomputed and equal to what the packet states
python3 -m js5.links                              # in the repo: every relative link points to a file that exists
python3 check_run.py jobs/runs/2026-12-20T200432Z.json   # Verdict: the run's claim is SUPPORTED (8 of 8 checks)
python3 -m final.trail                            # trail: no written list in final-project/approved/ (nothing to audit)
```

The controlled failure's output is [../controlled-failure/evidence/run-output.txt](../controlled-failure/evidence/run-output.txt).
Two runs gave byte-identical evidence folders (checked with `diff -r`, about 15:04).

## C. Live, external behavior (the boards; one fetch, 2026-12-20 15:04:32 Eastern)

```bash
python3 -m agent.loop --note "final project live fetch 1 of 2026-12-20, ..."
# Run 2026-12-20T200432Z (live): exit incomplete — greenhouse/js2-deliberately-missing-board failed not_found
#   greenhouse/anthropic 725 postings, 65 new · lever/palantir 315, 11 new · ashby/linear 32, 2 new
python3 -m final.propose 2026-12-20T200432Z
# 10 in the batch, 35 in the queue, fingerprint b34b48a4f40fe933..., expires 2026-12-21T20:04:44+00:00
# evaluated 1072, kept 57, skip rate 94.7%; flagged in batch 7
```

"Incomplete" is the designed exit: JS2's config keeps one board that does not exist, so a missing board is always
visible ([../GATE.md](../GATE.md) section 1). What the boards returned is evidence about these boards at 20:04 UTC, not
about tomorrow.

## D. Model output (Claude; labeled wherever it appears)

| What | Command | Result | Record |
|---|---|---|---|
| 17 held-out and supplementary labels | `python3 -m final.heldout judge / judge-supplement / judge-s1 2026-12-20T200432Z` | 17 accepted; models reported: `claude-opus-5-5`, `claude-haiku-4-5-20251001`; USD 0.80 | `eval/heldout/labels*/` (prompt hash, raw reply, cost per call) |
| The read-only review of the packet | in [09-audit-note.md](09-audit-note.md) | — | `review/` |

The judge's labels are an opinion produced by a model under Varnika's written rule; they are not a person's labels.

## E. Human observation

**None today.** Varnika observed no run, labeled no posting and made no gate decision on 2026-12-20. Her observations
in this agent's record are from JS1–JS5 (for example her two gate decisions of 2026-12-13, [../data/js5-run/](../data/js5-run/2026-12-14T004551Z/decision-f7fa1cc0f5c7.json)).

## Evaluation results (pass lines fixed in [../eval/PLAN.md](../eval/PLAN.md) before tuning)

| Line | Result |
|---|---|
| H1 held-out (AUTH and must-skip-kind SKIP not approvable) | **not tested**: none of the 11 held-out items had those labels |
| H2 held-out (at most 1 FIT lost) | passes, but **cannot fail**: 1 FIT, kept (in the queue, not today's batch). Not informative |
| H1 / H2 supplementary, **not held out** | pass (2 of 2) / pass (3 FIT, 1 lost: F4) |
| H3 skip rate | pass: 1,015 of 1,072 = 94.7% |
| D1 JS5 must-skip with v4 | pass: 25 of 25 |
| 10 deliberate cases | all 10 behaved as written before they ran, including the 3 expected to get through |

**What this sample can and cannot show.** 11 held-out items. **9 of them were already in an earlier fetch**, the kind
of data v4 was compared on; only 2 were new today, one of them the FIT (review finding 1; claim C16). 10 of the 11 are
senior or specialist roles the filter rejects. So the held-out set shows agreement on easy skips and one fit, not that
the gate catches what matters. 0 errors in 11 is
consistent with an error rate up to about 27% (rule of three, 3/11). Labels are one model's, once.
