# Seeded Faults: data-quality tests, tested

**An agent writes data-quality tests for one table. It then measures them by planting known faults in copies of the data and counting what the tests catch. A person approves the suite before it is written into a dbt project.**

Atharva C · INFO 7375 Final Project · Fall 2026 · Python 3.12 + DuckDB (dbt optional)

## Where this came from, and what changed since October

This is my October pitch ([`../final-project-film/PROJECT-BRIEF.md`](../final-project-film/PROJECT-BRIEF.md)), built. What changed:

- **It is now an agent with a gate.** The pitch was "a Claude Code workflow that writes tests". The final project is a bounded loop with tools, a permission policy, a budget, designed exits and a human approval step bound to a fingerprint. The course's agentic requirements are why.
- **dbt is the output, not the engine.** Tests run in a sandboxed in-memory DuckDB. dbt receives the approved suite as singular tests (`dbt_project/tests/sf_*.sql`), and `dbt build` runs it.
- **The model is one of three proposers.** `heuristic` (rule-based, runs anywhere), `claude` (the `claude` CLI, model gets no tools), `replay` (saved model replies). On 2026-12-13 the CLI's sign-in had expired, so **every run in this folder so far uses the `heuristic` proposer. No Claude model output appears anywhere in the results yet.**
- **Data:** the pitch's NYC TLC January 2024 file. It is cut into dev, held-out and reserve slices instead of one sample, so the evaluation can say no.
- **I first started the final on my JS5 job-search agent,** then switched back to Seeded Faults on 2026-12-13. That attempt is on branch `final-project-js5-attempt` and is not part of this submission.

## What the agent is, and where each piece lives

| Requirement | Where |
| :--- | :--- |
| **Loop** that observes, decides, acts, records and stops | `sf/loop.py` `run()`. Events `observe → decide → act → record → exit` in `out/<run>/trace.jsonl` |
| **Budget** and designed **exits** | `budget.json`. Exits: `complete`, `plateau`, `budget-exhausted`, `error`, `paused` ([CONTRACT.md](CONTRACT.md#the-loop-sfloopy)) |
| **Stop condition** that is not "the model said done" | `complete` requires every dev fault caught with zero dev noise. An empty proposal only counts toward `plateau` (`tests/test_loop_gate.py::test_empty_proposals_end_in_plateau_not_complete`, failure case FC04) |
| **Tools** | `sf/db.py` (profile, run tests: in-memory DuckDB with file access switched off after load), `sf/faults.py` (plant faults), `sf/proposers.py` (decide). The same tools are offered to outside agents through an **MCP server** (`sf/mcp_server.py`), dev data only, with no approve or export tool |
| **Permission policy, enforced in code** | `sf/policy.py`: per-role read and write rules. The loop cannot read held-out data or faults. Only `sf.approve` writes `approvals/`, only `sf.export` writes `dbt_project/` ([action-surface map](packet/03-action-surface-map.md)) |
| **Memory / state** | `out/<run>/state.json`, written after every iteration. The proposal, approvals log and export log persist across runs ([packet/04-plan.md](packet/04-plan.md#state-and-memory)) |
| **Human gate** bound to what the approver saw | `sf/approve.py` shows each test's SQL and counts, then asks for the first 12 characters of the fingerprint. `sf/export.py` refuses unless checks E1–E6 pass ([packet/05-gates.md](packet/05-gates.md)) |

## Toolchain

- Python 3.12.7 (macOS, Darwin 27.2)
- `duckdb==1.5.6` and `mcp==2.3.0` (the MCP Python SDK), the two required packages (`requirements.txt`)
- Optional, to run the exported suite: `dbt-core==1.12.5`, `dbt-duckdb==1.11.0`
- Optional, for `--proposer claude`: Claude Code CLI 2.1.283 (`claude`), signed in

**Commit hashes:** the documents cite hashes from the local repository where this was built; [COMMIT_MAP.md](COMMIT_MAP.md) maps each to its commit on the GitHub branch `atharva-final-project`.

## Run it from a fresh clone

**You need** git and **Python 3.10 or newer** (the `mcp` package requires 3.10+; this was built on 3.12.7, and an AI-assisted check also ran it on 3.13). Check with `python3 --version`. Many Macs ship Apple's Python 3.9 as `python3`. If yours does, install a newer one (for example from python.org), then use it by name **only in the venv line below**: `python3.12 -m venv .venv` (or `python3.13`, or the full path of any Python 3.10+, such as `/opt/anaconda3/bin/python3`). After `source .venv/bin/activate`, plain `python` is the venv's Python, so every later step works unchanged.

**Use a fresh clone, never your working folder.** Steps 4–5 write to `approvals/approvals.jsonl`, `out/export-log.jsonl` and `dbt_project/`, which hold the recorded approvals and the exported suite. In a clone that does not matter; in the author's own folder it would overwrite the submission's evidence.

```bash
git clone --branch atharva-final-project https://github.com/Arc-211/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/atharva-c/final-project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The clone downloads the whole course repository (about 19,000 files), so it can take a few minutes on a slow connection.

1. **Tests:**
   ```bash
   python -m unittest discover -s tests -t .
   ```
   It should end with `Ran 78 tests` and `OK`. Lines such as `python -m sf.evaluate: error: duplicate test ids in the baseline` appear before that: they come from tests that check the error paths, and are expected.
2. **The loop**, offline with the heuristic proposer:
   ```bash
   python -m sf.loop --proposer heuristic --run-id my-run
   ```
   It should end in `plateau` with 7/8 dev faults caught (D03 is never caught) and **exit code 1**. That is expected: the exit codes are complete 0, plateau 1, budget-exhausted 2, error 3, paused 4 (`EXIT_CODES` in [sf/loop.py](sf/loop.py)).

   **Your suite will have 35 tests, not the 7 of the reported v2 run.** `budget.json` now has `"keep_redundant": true` (Atharva's recovery edit, `abec652`, Dec 13), so the loop keeps column tests that catch no new dev fault. The v2 run reported below was built on Dec 14 with `keep_redundant: false` (its `out/run-20261214-heuristic-v2/state.json` records it). Step 6 therefore gives different numbers from the v2 report; see the note there.
3. **Build the proposal.** This writes `out/my-run/proposal.md`; read it.
   ```bash
   python -m sf.propose out/my-run
   ```
4. **The human gate**, run by a person. First add your own name to the `"approvers"` list in `owners.json` in your clone, for example `"approvers": ["atharva", "sam"]` (only `atharva` is there). Edit the file in your clone; you do not need to commit it (the file's note about committed edits applies to the project's own copy). Use exactly the same name in `owners.json` and after `--approver`. Then:
   ```bash
   python -m sf.approve out/my-run --approver <your-name>
   ```
   It shows each of the 35 tests (its SQL and how many rows it flags on clean data and on each fault) and asks `reviewed? [y/N]` for each, then asks you to type the first 12 characters of the fingerprint and choose `approve`, `reject` or `defer`. Allow a few minutes. `sf.approve` does not check `owners.json` itself: an unlisted name is recorded, and step 5 refuses it (E1). Ending the input early (Ctrl-D) stops it with a Python `EOFError` traceback and records nothing.
5. **Export to dbt.** This refuses unless an approval matches:
   ```bash
   python -m sf.export out/my-run
   ```
6. **Evaluate on held-out data.** Do this every time; it is the step that can say no.
   ```bash
   python -m sf.evaluate out/my-run --baseline suites/atharva.json
   ```
   `--baseline suites/atharva.json` compares a person-written suite (Atharva's 8 tests); without it the baseline line says "not measured". Add `--seeds 10` for the spread over 10 seeds per fault. See [suites/README.md](suites/README.md) for the baseline suite.

   **What a fresh run gives with the current budget** (Claude, 2026-12-18, fresh clone at `9892691`, run with `--baseline suites/atharva.json`, saved in [out/evidence/fresh-run-20261218-heldout.md](out/evidence/fresh-run-20261218-heldout.md)): held-out faults on held-out data **7/8**, **6/35 tests noisy** on clean held-out data (both datetime ranges fail all 5,000 rows); targets: catch **met**, false alarms **NOT met** (17.1%), "no worse than the baseline" **met** (7/8 against 4/8). The Dec 18 suite behind these numbers was never reviewed or approved (yours will have been, if you approved it in step 4). To reproduce the reported v2 result (1/8, 3/7 noisy), set `"keep_redundant": false` in `budget.json` in your clone first.
7. **Worked examples:** one clean row, the same row after the fault, and the check that fails, for each fault:
   ```bash
   python -m sf.explain out/my-run
   ```
   Add `--fault D04` for just one fault.
8. **The deliberate failure cases.** This exits 1, because one case is known to break the system.
   ```bash
   python -m sf.failcases
   ```

9. **The MCP server** (optional to try). An AI agent can list the dev faults, score a suite, see a worked example and draft a proposal, all on dev data. It has no tool that approves, exports or touches held-out data:
   ```bash
   python -m sf.mcp_server
   ```
   It speaks MCP over stdio, so it waits silently for a client. **Stop it with Ctrl-D** (end of input), which exits cleanly; Ctrl-C does not stop it (checked on 2026-12-19 in a real terminal: one, two and three presses all left it running). To check it end to end without an AI client, run `python out/evidence/mcp_client_check.py "$(which python)" "$PWD"` (it starts the server, calls every tool, and writes one `out/mcp-e2e-<time>/` run). It exits 0. Its first line, `Tool 'approve' failed: 'Unknown tool: approve'`, is expected: the check confirms that an AI client cannot approve. To use it from Claude Code: `claude mcp add seeded-faults -- "$(which python)" -m sf.mcp_server --root "$PWD"`. For Claude Desktop, add the same command and arguments under `mcpServers` in its config file.

Optional:

- `cd dbt_project && dbt build --profiles-dir .` runs the exported suite in dbt.
- `python -m sf.loop --proposer claude --model sonnet` makes real model calls; you must be signed in to `claude`. Prompts and replies are saved to `out/<run>/model/`.
- `python -m sf.loop --proposer replay --from out/<claude-run>` replays a saved Claude run offline.

**Approvals.** `owners.json` lists who may approve (`atharva`). To try the gate yourself, add your name there in your own copy. **Do not use `--simulated` for a real approval**: export always refuses simulated rows.

**Pause.** Create a file named `PAUSE` in this folder. The loop stops before its next iteration and export refuses.

**The reserve slice** (`python -m sf.evaluate out/<run> --reserve`) can be read **once** per project (`out/reserve-ledger.jsonl`). Leave it alone unless you are doing the recovery step in [CONTROLLED_FAILURE.md](CONTROLLED_FAILURE.md).

## What ran (UTC, 2026-12-13/14; all by Claude in this repository unless marked)

| What | Result | Record |
| :--- | :--- | :--- |
| Data slices built twice from the Oct 9 source file | byte-identical | `data/DATA.md`, `1cb811f` |
| Fault catalogue (8 dev, 8 held-out) committed before any suite | — | `faults/catalogue.json`, `1cb811f` |
| Contract, premortem, tests, 11 failure-case predictions committed before `sf/` | tests fail on import | `ecef57f` |
| Unit tests after implementation | 25/25 (after fixing 1 code bug and 2 test mistakes; FRICTIONAL) | `f8b6d76` |
| Failure cases | **10 held, 1 broke** (FC09: fares shuffled between rows, invisible). FC10 prediction wrong | `out/failcases/report.md` |
| Heuristic loop, v0 | plateau, 2/8 dev faults: proposals truncated by the budget, never re-offered (bug) | `out/run-20261213-heuristic-v0-truncated/` |
| Heuristic loop, v1 | plateau, **7/8** dev faults (D03 uncaught), 7 tests, 28 rejected as redundant | `out/run-20261213-heuristic/` |
| **Controlled-failure trigger:** evaluate the unapproved v1 suite | held-out faults on held-out data **1/8** [0.02, 0.47]; **3 tests noisy** on clean held-out | `out/run-20261213-heuristic/eval/report.md` |
| dbt cross-check (scratch copy, **fixture** approval) | dev 8/8 pass; held-out: the same 3 tests fail | `out/evidence/dbt-crosscheck-heuristic.txt` |
| Independent reviewer (Claude subagent, fresh context, reviewed `8957e8a`) | 8 findings (1 high, 4 medium, 3 low), most reproduced | `review/findings.md`, [AUDIT_NOTE.md](AUDIT_NOTE.md) |
| Regression tests for findings 1–6, committed failing, then fixes | 9 new tests failed on `c7a14d2`; all 34 pass after the fixes; the reviewer's repro scripts now refused | `tests/test_review_fixes.py`, `out/evidence/tests.txt` |
| Recovery, option (c), by Atharva: v2 **rejected** at the gate; loop re-run with `keep_redundant`; 13-change revision; 29-test suite **approved** and exported; reserve evaluated **once** (no prediction was committed first) | reserve: **5/8** held-out faults, 3/29 noisy; pitch targets still NOT met | [CONTROLLED_FAILURE.md §4](CONTROLLED_FAILURE.md#4-recovery-atharvas-decision), `7e1fba3` → `9059e83` |
| Atharva's baseline suite (`suites/atharva.json`, 8 tests, committed `2aeb77b` before the comparison; fare-sum tolerance set on dev data) against the generated v2 suite, `--seeds 10` | baseline **4/8** held-out faults, **0** false alarms on clean held-out data; generated 1/8, 3 noisy; target "no worse than the person-written suite" **NOT met** | `out/run-20261214-heuristic-v2/eval/`, `c041d3c` |
| Audit round 2 on the film-feedback code: Atharva's predictions first (`865d432`), fresh reviewer, 11 findings (1 high), failing tests then fixes | 64/64 tests; same evaluation numbers after the fixes | `review/round2/`, `551fa70` → `87f3d85` → `259a51a` |
| MCP server (added 2026-12-17 at Atharva's request, after the recovery): contract and 13 tests first (`6bd8c0b`), then the code (`1b2177d`); a scripted MCP client over stdio called every tool | 78/78 tests; client saw exactly 4 tools, dev faults only; H01, a path-escape run name and an `approve` call all refused | `out/evidence/mcp-e2e-20261217.txt` |
| Film-feedback additions: detectability oracles, false-alarm rate, pitch targets, `--seeds`, `--baseline`, `sf.explain`; tests committed first | 44/44 tests; a bug the new tests found was fixed (`detectable()` reused an existing table) | `29efd5a` → `7e84694` |
| `sf.evaluate out/run-20261214-heuristic-v2 --seeds 10` | all 16 faults detectable by their oracles; **pitch targets NOT met** (held-out 1/8 against ≥ 83%; false alarms 3/7 tests against ≤ 5%); the spread is flat (1/8 on all 10 seeds) | `out/run-20261214-heuristic-v2/eval/report.md` |
| `sf.explain out/run-20261214-heuristic-v2` | 16 worked examples: clean row, faulted row, oracle counts, suite tests that catch it | `out/run-20261214-heuristic-v2/explain.md` |
| Fresh heuristic run on the fixed code (Dec 14, `keep_redundant: false`) | identical suite and scores, fingerprint v2 `91c1a3372056`, evaluation 1/8 again | `out/run-20261214-heuristic-v2/` |
| Fresh run with the current budget (`keep_redundant: true`), Dec 18, after an AI-assisted check found the README's numbers did not match a fresh run | 35 tests; held-out 7/8, 6/35 noisy; never approved | [out/evidence/fresh-run-20261218-heldout.md](out/evidence/fresh-run-20261218-heldout.md) |

## What did not run, or is not done

- **No `claude`-proposer run.** The CLI's sign-in had expired on 2026-12-13 (`Failed to authenticate: OAuth session expired`). The code path is written and its parsing is tested, but no real model reply has gone through the loop yet.
- **The MCP server was checked by tests and a scripted MCP client only** (`out/evidence/mcp-e2e-20261217.txt`), not yet from Claude Desktop or Claude Code.
- **The stranger run was Claude Code–assisted** ([STRANGER-RUN.md](STRANGER-RUN.md)): a friend ran the README on his own Mac on Dec 19 with Claude Code typing the commands, and ran the approval himself. No person has typed every command by hand. **No demo recording yet** ([DEMO.md](DEMO.md)).
- No other Mac yet. An AI-assisted check, run on Linux with Python 3.12.3 at the request of the friend doing the stranger run, followed this README on Dec 18 ([STRANGER-RUN.md](STRANGER-RUN.md)); it is not the stranger run.

## The packet

The ten documents are in [`packet/`](packet/README.md). The evidence chain also runs through [CONTRACT.md](CONTRACT.md), [PREMORTEM.md](PREMORTEM.md), [CONTROLLED_FAILURE.md](CONTROLLED_FAILURE.md), [AUDIT_NOTE.md](AUDIT_NOTE.md), [SIGNOFF.md](SIGNOFF.md), [DRIVERS_SEAT.md](DRIVERS_SEAT.md), [STRANGER-RUN.md](STRANGER-RUN.md), [DEMO.md](DEMO.md), [SOURCES.md](SOURCES.md) and [FRICTIONAL.md](FRICTIONAL.md).
