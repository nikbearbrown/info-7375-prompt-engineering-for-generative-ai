# REQUIREMENTS-MAP: every graded line, and where it is met

Ethan Gomes · INFO 7375 · started 2026-12-17, filled in 2026-12-18

One row per requirement of the final project. The last column names the exact file, test and evidence that meets it.
**Pending** means not done yet; each pending row says what is still to come.

## What "agentic" means here

| Requirement | Where it is met (file · test · evidence) |
|---|---|
| A loop that observes, decides, acts, records and stops, with designed exits | `datasentry/run.py` `live()` · tests/test_run.py, tests/test_replay.py · every `runs/<run>/state.json` and `trace.jsonl`; README, "Where the agentic parts live" |
| A budget | `run.py` `MAX_MODEL_CALLS` (4), `MAX_ROUNDS` (3), `CALL_TIMEOUT` (900 s), `WALL_CLOCK` (60 min); `tools.py` `LIMITS` (25 planner, 40 writer tool calls) · tests/test_run.py, tests/test_tools.py `TestBudget` · failure case 5, `runs/2026-12-17_184517_fixture-of-budget` |
| Tools it uses to act or look things up | `datasentry/tools.py`, served over MCP by `datasentry/server.py` · tests/test_tools.py · the tool calls in each run's `trace.jsonl` |
| A permission policy enforced in code | `Tools.call()` (each agent's own tools, budgets, guarded paths); `loop.py` `check_policy()`; `datasentry/limits.py` (version 2's headroom, date and comment rules in `write_checks`); `run.claude_command()` (no built-in tools, strict MCP config, allow-list) · tests/test_tools.py, tests/test_loop.py, tests/test_v2_build.py, tests/test_v2_acceptance.py, tests/test_v2_constants.py, tests/test_must_never.py · failure cases 2–4 |
| Memory or state (or a written reason it needs none) | `state.json`, `trace.jsonl`, `usage-*.json` and the round folders of every run; the writer's session resumed between rounds (`run.py` `_session`) · tests/test_run.py |
| A stop condition that is not "the model said it was done" | `run.decide()` and `live()` (pass line, budget, clean copy with nothing left to report, plan refused, policy refusal, tool error, protected file changed, time limit, `STOP` from Ethan) · tests/test_run.py, tests/test_harness_errors.py, tests/test_v2_build.py `TestThePause` · stop reasons in results/run-report.md |
| A human gate (approve, refuse, defer), bound to what the approver saw | `datasentry/gate.py` (a terminal only, refuses inside Claude Code, the checks' sha typed back, bound to the checks, plan, data, scorer commit, contract, models, run id and view sha) · tests/test_gate.py, tests/test_v2_build.py `TestTheGateInVersion2` · `approved/gate-log.jsonl` (2 decisions in version 1, 4 in version 2) and each `runs/<run>/gate/view-*.md` |

## The packet (ten documents, linked; every link checked)

| Document | Where it is met |
|---|---|
| brief | Pending: `packet/01-brief.md` (Ethan) |
| data-boundary | `packet/02-data-boundary.md` (Claude's draft, checked by Ethan on 2026-12-19) |
| action-surface map | `packet/03-action-surface-map.md` (Claude's draft, checked by Ethan on 2026-12-19) |
| plan | Pending: `packet/04-plan.md` (Ethan) |
| gates | Pending: `packet/05-gates.md` (Ethan); the decisions themselves are in `approved/gate-log.jsonl` |
| premortem (written before building) | `packet/06-premortem.md` (Ethan's, committed before the build) |
| evidence (each result labeled: code inspection, fixture output, model output, human observation) | `packet/07-evidence.md` (Claude's draft, checked by Ethan on 2026-12-19); the numbers come from results/run-report.md |
| artifact | `packet/08-artifact.md` (Claude's draft, checked by Ethan on 2026-12-19); the system itself is this folder |
| audit-note (predictions first, findings judged, failed cases, Gap Account) | `packet/09-audit-note.md` (Ethan's): his predictions committed first (`b31b84aa`), then a fresh Claude Code review on 2026-12-20 (section 2). Pending: his rulings and the comparison |
| transfer-reflection (ship, narrow, defer or stop) | Pending: `packet/10-transfer-reflection.md` (Ethan) |
| Every link opened and confirmed | Pending: the final check, after every document exists |

## What the system must demonstrate

| Requirement | Where it is met |
|---|---|
| Runs from a fresh clone, with exact commands and a toolchain list | README, "Setup" and "Running it"; `requirements.txt` (pinned); `setup_data.py` (rebuilds every data file and checks its sha256, 15 of 15, including the planted copies each approval is bound to); `run_tests.sh`; `run_demo.sh`. Fresh-clone check on Ethan's Mac, 2026-12-19: every step worked after one fix (see packet/07-evidence.md). Pending: a clone from GitHub after the push, and the stranger run |
| Held-out cases set aside before tuning (development versus held-out) | `heldout/MANIFEST.json` (version 1, commit f6ae039f, before any development run), `heldout/MANIFEST-v2.json` (before any version 2 run); development on September 2026 only; `datasentry/score.py` refuses after-approval sets · tests/test_must_never.py `TestFebruaryAndGreenOnlyAfterApproval`, tests/test_v2_build.py `TestTheScorerGap` |
| At least five deliberate failure cases | Seven, scripted with no model calls: `eval/failures/summary.json` (injection, held-out path, banned code, refused plan, budget, February before approval, changed after approval) · tests/test_failures.py; plus the live injection run `runs/2026-12-17_215136_injection-live` |
| An honest statement of what the sample can and cannot show | CONTRACT.md section 16 ("What a pass does NOT prove"); README, "What did not run, or doesn't show" and "Known limits"; Ethan's audit note (pending) |
| A controlled failure: predicted, triggered, caught by an independent check, reviewed recovery | Predicted: `packet/06-premortem.md`. Triggered: `datasentry/controlled.py`, `eval/controlled-failure/clean-copy.json`, `runs/2026-12-17_194130_controlled-failure`. Caught by the scorer: 14/18, pass line not met. Recovered: `runs/2026-12-17_202751_controlled-failure-rerun`, approved by Ethan at the gate (`approved/2026-12-17_202751_controlled-failure-rerun/`). Ethan's note: `packet/controlled-failure-stop-point.md` · tests/test_controlled.py |
| The gate device: the contract and tests written before Claude implemented | `CONTRACT.md` (Ethan's; versions 1 and 2, each committed before the code it governs); the tests committed before each piece of code (each "Test … before …" commit), including tests/test_v2_acceptance.py from Ethan's decisions. The tests were written by Claude from the contract (see DRIVERS-SEAT.md, pending) |
| The sign-off: checked, how, not checked, not claiming, signed or withheld | Pending: `SIGNOFF.md` (Ethan, written last) |
| The driver's seat: what Claude did, what I did, why that part stays mine | Pending: `DRIVERS-SEAT.md` (Ethan); facts in SOURCES.md |
| The stranger run (`STRANGER-RUN.md`) | Pending: the run, by someone who did not help build it, then `STRANGER-RUN.md` |
| The demo (five minutes or less; the loop, tools and human gate shown) | Pending: Ethan's recording; filename, link and SHA-256 to go in the README |
| Privacy: synthetic or public data; other people's data, consent, contest | Public NYC TLC data only (SOURCES.md); no personal data, credentials or conversation transcripts committed · tests/test_must_never.py `TestNothingCommittedThatMustNotBe` (no data, media, caches, credentials, transcripts or home-folder paths). Details: `packet/02-data-boundary.md` (pending) |

## What to submit

| Item | Where it is met |
|---|---|
| README.md (what it is, language, toolchain, exact commands, what ran, what did not, what changed since October) | README.md |
| The code and tests | `datasentry/`, the top-level scripts, `tests/` (353 tests, `./run_tests.sh`) |
| Saved evidence and raw outputs | `runs/` (every run, interrupted ones too), `approved/`, `eval/`, `results/` (including results/run-report.md) |
| The recording: its link, filename and SHA-256 (the MP4 kept out of GitHub) | Pending: the README's "Demo" section; `*.mp4` is in `.gitignore` |
| SOURCES.md (what I used, what I wrote, what Claude contributed, third-party licenses) | SOURCES.md |
| FRICTIONAL.md | Pending: `FRICTIONAL.md` (Ethan) |
| Canvas: the zip, the GitHub folder link, the final commit hash, the run instructions | Pending: at submission (`Gomes_Ethan_INFO7375_FinalProject.zip`) |
| Left out: caches, credentials, private data | `.gitignore` (data, `.venv`, caches, recordings, planted copies) · tests/test_must_never.py `TestNothingCommittedThatMustNotBe` |
