# 07 · Evidence

*Drafted by Claude. Every command was run from `final-project/` with Python 3.12.7 and duckdb 1.5.6 (on this Mac, the venv at `~/Projects/seeded-faults-sandbox/.venv`). The outputs are saved where the table says. Kinds are kept apart, as the assignment asks.*

## A. Code inspection (read, not run)

| Claim | How checked | Where |
| :--- | :--- | :--- |
| No module in `sf/` makes an HTTP request or opens a socket; the only subprocess is the `claude` CLI | `grep -rn -E "urllib\|requests\|http\|socket" sf/` → no matches; `grep -rn subprocess sf/` → only `sf/proposers.py` | `out/evidence/inspection.txt` |
| The model gets no tools | `sf/proposers.py` `ClaudeCLI` passes `--tools ""` | source |
| Only `sf/export.py` writes `dbt_project/`; only `sf/approve.py` writes `approvals/` | `grep -rn "Policy(root, \"export\")\|Policy(root, \"approve\")" sf/` | `out/evidence/inspection.txt` |

## B. Fixture and deterministic output (no model, no person)

| Command | Observed | Saved |
| :--- | :--- | :--- |
| `python data/make_data.py <source>` (twice) | same 3 SHA-256 values both times | `data/DATA.md` |
| `python -m unittest discover -s tests -t .` (before the review) | 25 tests, OK | `git show d108bd8:fall-2026/atharva-c/final-project/out/evidence/tests.txt` |
| `python -m sf.failcases` | 11 cases: 10 held, **1 broke** (FC09); exit 1 | `out/failcases/report.md` |
| `python -m sf.loop --proposer heuristic` (v0, bug) | plateau, 2/8 dev faults | `out/run-20261213-heuristic-v0-truncated/` |
| `python -m sf.loop --proposer heuristic --run-id run-20261213-heuristic` | plateau, 7/8 dev faults, 7 tests, 28 rejected `redundant` | `out/run-20261213-heuristic/report.json`, `trace.jsonl` |
| `python -m sf.propose out/run-20261213-heuristic` | fingerprint `ce0862d51e8e…` | `proposal.json`, `proposal.md` |
| `python -m sf.evaluate out/run-20261213-heuristic` | held-out faults on held-out data **1/8** (Wilson [0.022, 0.471]); dev faults on held-out data 4/8; 3 tests noisy on clean held-out | `out/run-20261213-heuristic/eval/report.md`, `result.json` |
| after the review fixes: `python -m sf.loop --proposer heuristic --run-id run-20261214-heuristic-v2`, then propose and evaluate | identical suite and scorecard; fingerprint v2 `91c1a3372056`; evaluation identical (1/8) | `out/run-20261214-heuristic-v2/` |
| `python -m unittest discover -s tests -t .` after the round-2 fixes | 64 tests, OK | `out/evidence/tests.txt` |
| `python -m sf.evaluate out/run-20261214-heuristic-v2 --seeds 10` | 16/16 faults detectable; held-out 1/8 on every seed; pitch targets NOT met (12.5% against ≥ 83.3%; false alarms 42.9% against ≤ 5%); re-run after the round-2 fixes with the same numbers | `out/run-20261214-heuristic-v2/eval/report.md` |
| `python -m sf.evaluate out/run-20261214-heuristic-v2 --seeds 10 --baseline suites/atharva.json` (run by Atharva) | baseline 4/8 held-out faults, 0 noisy; generated 1/8, 3 noisy; "no worse than baseline" NOT met | `out/run-20261214-heuristic-v2/eval/report.md`, `result.json` |
| `python -m sf.evaluate out/run-20261214-recovery-keep-r1 --reserve` (run once, by Atharva) | 5/8 held-out faults, 3/29 noisy, targets NOT met | `out/run-20261214-recovery-keep-r1/eval-reserve/report.md`, `out/reserve-ledger.jsonl` |
| `python -m sf.explain out/run-20261214-heuristic-v2` | clean row and faulted row for each of 16 faults, with oracle counts | `out/run-20261214-heuristic-v2/explain.md` |
| `sf.export` + `dbt build` in a scratch copy, **fixture approval** | dev PASS=8; held-out ERROR=3 (the same 3 tests) | `out/evidence/dbt-crosscheck-heuristic.txt` |

The heuristic is deterministic: the same data and the same code give the same suite. It is labelled as a heuristic everywhere and is never presented as model output.

## C. Model output

**None yet.** One attempt to call the `claude` CLI on 2026-12-13 returned `Failed to authenticate: OAuth session expired and could not be refreshed`. No reply was produced and none is shown anywhere. The reviewer's findings in [09 · Audit note](09-audit-note.md) are a Claude subagent's output, dated 2026-12-14. They are a review of the code, not output of the system.

## D. Human observation

*TODO-ATHARVA:*

- Your approval session: what you read, how long it took, and whether you approved, rejected or deferred.
- The recovery decision and the reserve result.
- What the stranger did.

The approval sessions and the reserve run happened (`7e1fba3` rejected v2; `3d5dc91` approved the revision; `9059e83` reserve). Their description here is Atharva's to write. The stranger run has not happened.
