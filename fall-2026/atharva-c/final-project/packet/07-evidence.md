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
| Stranger run, 2026-12-19: a friend on his own Mac, Claude Code typing the commands, the approval run by him | every step matched once a Python 3.10+ was used; 6 findings, fixed in the README | [STRANGER-RUN.md](../STRANGER-RUN.md), `out/evidence/stranger-run-20261219.pdf` |
| README from a fresh clone, 2026-12-15 (Claude, not the stranger run) | 2 problems found and fixed in `4632098`; then every step matched the record | `out/evidence/dryrun-20261215.txt` |
| `python -m unittest discover -s tests -t .` after the MCP server (2026-12-17) | 78 tests, OK (13 new in `tests/test_mcp.py`, committed failing in `6bd8c0b`) | this table |
| `python out/evidence/mcp_client_check.py`: a scripted MCP client starts `python -m sf.mcp_server` over stdio in a fresh clone and calls every tool | exactly 4 tools; 8 dev faults listed, no held-out; D04 example 1 → 9, detectable; proposal 35 tests, 7/8 dev; H01, `../approvals` and an `approve` call refused | `out/evidence/mcp-e2e-20261217.txt` |

The heuristic is deterministic: the same data and the same code give the same suite. It is labelled as a heuristic everywhere and is never presented as model output.

## C. Model output

**None yet.** One attempt to call the `claude` CLI on 2026-12-13 returned `Failed to authenticate: OAuth session expired and could not be refreshed`. No reply was produced and none is shown anywhere. The reviewer's findings in [09 · Audit note](09-audit-note.md) are a Claude subagent's output, dated 2026-12-14. They are a review of the code, not output of the system.

## D. Human observation

- **Gate session 1 — rejecting `out/run-20261214-heuristic-v2` (`91c1a3372056`, committed `7e1fba3`):** I inspected all 7 proposed tests (`[1/7]` through `[7/7]`) in `sf.approve`, checking each compiled SQL `WHERE` clause, `error_if` threshold, and clean/dev fault count (about 5 minutes). Seeing `tpep_pickup_datetime_range` pinned to the Jan 1–10 dev dates (`2024-01-01 00:04:58` to `2024-01-10 23:47:37`) alongside dev min/max bounds on `PULocationID` (`4–265`) and `fare_amount` (`-80.0` to `303.3`) confirmed why held-out evaluation produced 3 noisy tests and only 1/8 catches, so I recorded `reject` and verified `sf.export` refused with `E1`.
- **Recovery decision, gate session 2 (`3d5dc91`), and reserve run (`9059e83`):** I chose recovery option (c)—enabling `keep_redundant` (`abec652`) and applying 13 revisions in `revision.json` (dropping 6 dev-pinned range tests and replacing 7 limits with NYC TLC data-dictionary domains). In `sf.approve` on `out/run-20261214-recovery-keep-r1` (`c9f2b0532e8a`), I reviewed all 29 tests (`[1/29]` through `[29/29]`, about 10 minutes), confirmed the revised bounds and restored column checks had `clean=0` on dev, recorded `approve` (`3d5dc91`), and exported the dbt project. Running `python -m sf.evaluate out/run-20261214-recovery-keep-r1 --reserve` (`9059e83`) caught **5/8** held-out faults with **3/29** noisy tests (`trip_distance_range`, `fare_amount_range`, and `improvement_surcharge_values`, 2 clean rows each); I ran `--reserve` before committing a written prediction and disclosed that ordering error in `FRICTIONAL.md`.
- **Stranger run:** *Not yet run — to be added after a classmate/friend runs the repo from `README.md` on a clean machine (see `STRANGER-RUN.md`).*
