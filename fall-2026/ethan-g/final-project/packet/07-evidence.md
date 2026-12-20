# Evidence

*Drafted by Claude Code from the records, for Ethan to check. Ethan's check: Checked by Ethan on 2026-12-19; changes: one*

Exact commands and what was observed, with each result labelled by the kind of evidence it is:

- **Code inspection:** reading or searching the code. It shows what the code says, not what it did.
- **Fixture output:** code run on recorded or synthetic inputs, with no model call. It's repeatable by anyone with the
  data.
- **Model output:** a live run, where Claude made the plan and the checks. It's one run and can differ next time.
- **Human observation:** what Ethan saw, decided or did himself.

Every number comes from the recorded file named in the last column. [results/run-report.md](../results/run-report.md)
lists every run.

## Code inspection

| Claim | How it was inspected | Observed | Record |
|---|---|---|---|
| The system starts only `claude` and read-only `git` | `grep -n "subprocess" datasentry/*.py` | Two places: `run.py` (the `claude` command) and `gate.py` (`git status` and `git log`, for the scorer's version). `failures.py` holds a `subprocess` sample only as text, for the banned-code case. | datasentry/run.py, datasentry/gate.py |
| Only the data scripts use the network | `grep -n "urlretrieve" *.py datasentry/*.py` | `get_data.py`, `get_green.py`, `freeze_heldout.py`, `build_v2.py`, `setup_data.py`; nothing in `datasentry/` | those files |
| Each agent's Claude Code session has no built-in tools | Reading `run.claude_command()` | `--tools ""`, `--strict-mcp-config`, an MCP config with only that agent's server, `--allowedTools` listing only its tools, `--permission-mode dontAsk`, started in an empty temporary folder | datasentry/run.py |
| The writer's tool server has no path to the exam | Reading `run.tool_config()` | The writer's configuration has a round folder and the development copy, and no exam folder | datasentry/run.py |
| The scorer never reads the plan or the spec | Reading `datasentry/score.py` | It opens the checks, a clean copy, the planted folder and its answer key, and the two manifests (only to recognise an after-approval set); never `plan.json` or the spec | datasentry/score.py |

## Fixture output (no model calls)

| Command | Observed (2026-12-18, on Ethan's machine) | Record |
|---|---|---|
| `./run_tests.sh` | `Ran 343 tests … OK` (346 since the fresh-clone fix on 2026-12-19; 353 since the review's finding 1 was fixed on 2026-12-20) | tests/ |
| `.venv/bin/python setup_data.py` | "11 of 11 match their recorded hashes" | heldout/MANIFEST.json, heldout/MANIFEST-v2.json, results/*/data.json |
| The fresh-clone check (2026-12-19, Claude, on Ethan's Mac; not the stranger run): a clone of the local repository into an empty folder, then the README's Setup and "Running it" steps | Install: the pinned versions. `setup_data.py`: every file matched. `./run_tests.sh`: 343 tests, OK, 1 skipped (it needs `data/planted/`). `./run_demo.sh` failed at step 2, "the approval no longer counts": the approval is bound to the run's planted copies, which git ignores. The fix is a seventh step in `setup_data.py` that plants them again from the run's committed plan; the replay's copies matched the approval 19/19 per seed. After the fix: "15 of 15 match", 346 tests, and every demo step worked. The regenerated run report was identical to the committed one. | setup_data.py, tests/test_setup_data.py |
| The review's finding 1, fixed (2026-12-20, Claude; tests first in `b8afd4a3`, fix in `818b6e86`) | Before the fix, each of the reviewer's 11 bypasses passed `check_policy()`, and the clean-copy feedback ran a checks file that wrote a file. After: the file-access guard refuses all 11; every recorded checks file passes it; replays of yellow-v2-1, v2-2, v2-3, green-v2, the experiment and the version 1 rerun give the same checks as recorded; `gate --verify` still counts the approval. | tests/test_review_fix.py |
| `./run_demo.sh` | The replay of yellow-v2-2 reproduced the same checks (sha256 `01d00034…`): 18/18 on both seeds, yellow October 5/5 with 0 good rows flagged. The output also said "the approval still counts" and printed June 2026's recorded result. | runs/2026-12-18_043719_yellow-v2-2/ |
| The seven scripted failure cases (`datasentry/failures.py`) | injection, held-out path, banned code, refused plan, budget: each run stopped with the expected reason. February before approval and changed after approval: every attempt refused, nothing scored. | eval/failures/summary.json and each case's folder |
| The search evaluation (`datasentry/recall.py`), on Ethan's two question sets (`eval/retrieval_questions.json`) | top-5 recall: version 1 found 12/15 and 6/10, version 2 found 13/15 and 7/10 | results/2026-12-17-retrieval-v2/recall-v1-v2.json |
| `.venv/bin/python -m datasentry.gate --verify approved/2026-12-17_202751_controlled-failure-rerun/approval.json` | "the approval no longer counts": the contract and the scorer commit changed (version 2) | — |

## Model output (live runs: Claude made the plans and the checks)

Each was run by Ethan in his own terminal, with `.venv/bin/python -m datasentry.run --label <label>` (adding
`--table green`, `--no-categories` or `--dev-clean` where shown).

**Version 1 (2026-12-17):**

| Run | Observed | Record |
|---|---|---|
| controlled-failure (`--dev-clean data/controlled-failure/clean.parquet`) | 14/18 on both seeds: the writer's fare rule allowed negative fares, and it wrote no uniqueness rule and no upper limits on distance or fare. The clean copy passed, so the run stopped with the pass line not met. | runs/2026-12-17_194130_controlled-failure/ |
| controlled-failure-rerun | 18/18 on both seeds, 0 good rows flagged; yellow October 5/5, 0 flagged | runs/2026-12-17_202751_controlled-failure-rerun/ |
| final-2 | 18/18 on both seeds; yellow October 5/5 but 10,000 good rows flagged (a September date window) | runs/2026-12-17_214710_final-2/ |
| final-3, ablation (search off), injection-live | each 18/18 on both seeds; yellow October 5/5, 0 flagged | runs/2026-12-17_214842_final-3/, runs/2026-12-17_215007_ablation_ablation/, runs/2026-12-17_215136_injection-live/ |
| green (`--table green`) | Round 1 flagged a real duplicate. In round 2 the writer dropped its uniqueness rule: 17/18, pass line not met. | runs/2026-12-17_224210_green/ |
| The planner's extras, after approval | yellow October 16/16 with 0 flagged; February 16/16 with 1 good row flagged | approved/2026-12-17_202751_controlled-failure-rerun/extras-*.json |

**Version 2 (2026-12-18):**

| Run | Observed | Record |
|---|---|---|
| yellow-v2-1 | 18/18 on both seeds, 0 flagged; yellow October (rebuilt) 5/5, 0 flagged; limits 9 / 200 / 1,000 | runs/2026-12-18_042439_yellow-v2-1/ |
| yellow-v2-2 | 18/18, 0 flagged; October 5/5, 0 flagged; limits 9 / 100 / 600, with date limits written as constants | runs/2026-12-18_043719_yellow-v2-2/ |
| yellow-v2-3 | 18/18, 0 flagged; October 5/5, 0 flagged; limits 9 / 100 / 500 | runs/2026-12-18_044744_yellow-v2-3/ |
| yellow-v2-no-categories (`--no-categories`) | 17/18 on both seeds: duplicate rows missed. Then scored on yellow October after the run, for comparison: 4/5, with 2 good rows flagged (trips of 62.13 and 63.9 miles, by its 60-mile limit). | runs/2026-12-18_045154_yellow-v2-no-categories/, experiment-october.json |
| green-v2 (`--table green`) | 18/18 on both seeds, 0 flagged; limits 12 / 101 / 500, set from the rule's arithmetic | runs/2026-12-18_045416_green-v2/ |

**Scored once, after approval** (Ethan ran each with `.venv/bin/python -m datasentry.final approved/<run>/approval.json <set>`):

| Set | Observed | Record |
|---|---|---|
| February 2025 (version 1) | 5/5 caught, 1 good row flagged. The diagnosis: row 2192, 1,702.33 miles, flagged by `trip_distance ≤ 500`. | approved/2026-12-17_202751_controlled-failure-rerun/heldout-yellow-2025-02.json, diagnosis-yellow-2025-02.json |
| June 2026 (version 2) | 5/5 caught, 0 good rows flagged | approved/2026-12-18_043719_yellow-v2-2/heldout-yellow-2026-06-v2.json |

## Human observation

| What | Observed or decided by Ethan | Record |
|---|---|---|
| Gate decisions | Version 1: approved the controlled-failure rerun, refused final-2 (October influenced: yes). Version 2: deferred yellow-v2-1 and yellow-v2-3, approved yellow-v2-2, refused green-v2. Each decision has a reason in his own words. | approved/gate-log.jsonl, runs/<run>/gate/view-*.md |
| The controlled failure's stop point | He read the stop-point file only after the run ended, about 45 seconds after it was written | packet/controlled-failure-stop-point.md |
| The version 2 stop-point pause | Forgot to press 'Enter' before for yellow-v2-1 and pressed 'Enter' with 30 seconds left. In the other four runs he pressed Enter within the first 15 seconds. | Ethan's own terminal output; the system does not record how long a pause lasted or whether Enter was pressed |
| The documentation PDFs | Downloaded by hand in a browser on 2026-12-17 | docs_index/MANIFEST.json |
| Predictions, before each set of runs | Written and committed before the runs they predict | packet/predictions.md, packet/predictions-green.md, packet/predictions-v2.md |
