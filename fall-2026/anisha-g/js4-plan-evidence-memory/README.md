# Job-Search Agent 4: The Plan, the Evidence, and the Memory
**Anisha Gaikar · INFO 7375 · `fall-2026/anisha-g/js4-plan-evidence-memory/`**

**GitHub folder:** https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/tree/main/fall-2026/anisha-g/js4-plan-evidence-memory · **The final commit** is the one named in Canvas.

**Who did what:**
- **Claude Code (Opus 5.5)** wrote the plan text, the code, the tests and these documents in my session, and ran every command, at my request (SOURCES.md).
- **"Claude Code"** in these files means Claude Code. **"I"** means me: my decisions (FRICTIONAL.md) and my own checks (MY_CHECKS.md).
- PLAN.md §1–11, PREMORTEM.md and the 2026-11-27 write-ups were written by Claude Code, and they use "I" for the whole build. That is noted in PLAN §12.8. Those texts are left as written, because PREMORTEM.md and PLAN v1.0 had to be committed before the runs and must not be edited afterwards.

## What I started from
- **My own JS3 agent** (`../js3-filter-tool-score/`):
  - its allow-list policy, fetcher, board parsers, HTML→text and filter v1.2, copied into `js4/` with a header on each file saying so and marking every JS4 change;
  - its 5 boards;
  - the fictional persona Nadia Okafor.
- **My JS3 saved collection** (live, 2026-11-25 14:11 ET, 1,734 postings) is **day 1 of memory**. It is labelled `seeded-from-js3-collection` on every record.
- I did not use the Reallocation Engine or Lectern. Details are in SOURCES.md.

## Language and toolchain
- **Python 3**, standard library only. Run with Python 3.14.7 on macOS (uses `fcntl`, so macOS or Linux). Nothing to install.
- **Claude Code 2.1.332** (`claude` CLI): `claude -p` for the plan review and the S7 claims.
- `git`, `shasum`.

## Exact commands (inside this folder)
```bash
python3 -m unittest discover -s tests -t .                       # 69 tests
shasum -a 256 -c tests*.frozen.sha256                            # every test file unchanged since it was frozen
python3 tools/run_wrong_versions.py                              # 15 wrong versions, each must FAIL the suite (logs/07)

claude -p "$(cat review/prompt.txt)" --model opus --output-format json --tools ""   # the plan review (run once, 2026-11-27; reply in review/)
python3 tools/js3_policy_check.py                                # review point #5: the JS3 policy blocks per-posting URLs (no network)

python3 -m js4.seed                                              # day 1: memory v1 from the JS3 collection (only if state/seen.json is empty)
python3 -m js4.run --run day2                                    # day 2, LIVE (2026-11-27)
python3 -m js4.run --run day3                                    # day 3, LIVE (2026-11-30): S1..S11
python3 -m js4.claims_run --run day3                             # PLAN v1.2: claude -p claims on the top 8 new postings (~$0.18), checked
python3 tools/recount_files.py day3                              # S11 again, from the saved files only (no network)
python3 tools/recheck_claims_v13.py day2                         # saved day-2 replies under the v1.3 rules (no new calls)
python3 tools/check_one.py greenhouse:stripe:8387820             # one direct GET (the relisted posting)
python3 tools/stale_write_demo.py                                # a stale write against the real seen.json, rejected
python3 -m js4.workers --run day2 --offline --unsafe-naive-write --notes state/premortem/notes_naive.json   # premortem trigger (broken writer)
python3 -m js4.workers --run day2 --offline --notes state/premortem/notes_safe.json --tag premortem_safe     # same conditions, real writer
python3 tools/injection_demo.py                                  # the constructed injected posting (1 claude call)
```
- **`--offline`** re-parses the raw board responses in `data/<run>/raw/`. They are not committed (20 MB a day); their sha256 is in `data/<run>/summary_*.json`.
- **The commands that write `state/`** have already been run. Running them again adds new versions; it does not reproduce old ones. `tools/recount_files.py` and the re-check tools only read.

## What ran (ET, from `git log`)
| Commit | When | What |
|---|---|---|
| `b39e856` | 11-27 21:13 | **PLAN.md v1.0 + PREMORTEM.md + budgets.json, alone, before any code, review or run** |
| `ea0f8ee` | 11-27 21:16 | Claude's review (raw; run 21:13:30), its verification by Claude Code, PLAN v1.1 (§10). Counterexample: S5 was not executable |
| `9bdd50c` | 11-27 21:18 | Tests from PLAN v1.1, **before any code**. `logs/00`: all 4 test modules fail to import, because there is no code yet. Frozen |
| `e053ce9` | 11-27 21:20 | The code (`logs/03`: 42/42); 2 wrong versions caught (`logs/02`) |
| `76eea76` | 11-27 21:21 | Day 1: memory v1 seeded; the planted-digest and injection fixtures committed **before** the live run |
| `2b58be6` | 11-27 21:22 | **Day-2 live run:** 5/5 boards, 22 new, 23 missing → 23 × 404, StaleWrite live, planted error caught, memory v2 |
| `3dcfdb1` | 11-27 21:22 | PLAN v1.2 (§11): a later finding reopens S6→S7, logged before acting |
| `52193b9` | 11-27 21:23 | 8 real Claude claims ($0.12); 3 checker bugs found by reading the replies; regression tests first (`logs/04`) |
| `0765bc7` | 11-27 21:26 | The fix (`logs/05`: 46/46); saved replies re-checked; absence scan |
| `a917b68` | 11-27 21:27 | Premortem naive trigger (lost update + corrupted file); stale write on `seen.json`; injection test |
| `c36c9c1` | 11-27 21:29 | **Correction:** the first real-writer premortem run had no saved data; re-run under the same conditions as the naive one |
| `bb305b0` | 11-27 21:31 | The first write-ups |
| `2d07e33` | 11-30 15:17 | **PLAN v1.3 (§12), alone, before any change that day:** an audit reopened five decisions |
| `8eea1ca` | 11-30 15:18 | v1.3 tests **before the code** (`logs/06`: 21/21 fail), frozen |
| `f542c3d` | 11-30 15:20 | v1.3 code: S11 recount **from saved files**, edge check, three stops, checker rules; **15/15 wrong versions caught** (`logs/07`); day 2 re-counted from files |
| `5756d2a` | 11-30 15:21 | **Day-3 prediction, alone, before the run** (`PREDICTION_day3.md`) |
| `535411a` | 11-30 15:22 | **Day-3 live run:** 17 new, 30 newly missing → 30 × 404 (7 on Lever), memory v3. **Surprise: a "gone" posting came back.** A label bug was found |
| `ca7aa73` | 11-30 15:22 | Regression test for the label bug, before the fix (`logs/09`) |
| `595d2db` | 11-30 15:22 | The fix (`logs/10`: 69/69) |
| `9b5b733` | 11-30 15:24 | Day-3 claims ($0.18) and `RESULT_day3.md` (P1–P10 against the prediction) |
| `0428fe2` | 12-04 11:12 | Empty templates for my own words, committed blank first |
| `228faa8` | 12-04 11:41 | Day 4 dropped (my decision) |
| `c59284d` | 12-04 11:50 | **My 12 boundary-case predictions, alone, before running them** |
| `cf17676` | 12-06 | Results (11 of 12 right, `logs/11`); my answers typed in; signed |
| *(final)* | 12-06 | Label fixes, a fresh-clone check (`logs/12_fresh_clone.txt`) and commit hashes updated after rebasing onto the class repo. Its hash is the one in Canvas |

## Where each requirement is
| Requirement | File |
|---|---|
| The reviewed plan: steps, inputs, outputs, permissions; acyclic graph and "is it executable?"; evidence on edges; stop and refusal paths; budgets and who changes them; a counterexample that changed it; a later finding that reopened a decision | [PLAN.md](PLAN.md) (§1–9 v1.0, §10 v1.1, §11 v1.2, §12 v1.3), [review/](review/) (raw review, prompt, [VERIFICATION.md](review/VERIFICATION.md)) |
| Tool evidence matrix, checks run, a planted error caught | [EVIDENCE.md](EVIDENCE.md), `out/day{2,3}/{live_checks,diff,digest_check}.json`, `out/day3/verification_v12.json`, `logs/` |
| Memory: versions, a stale write rejected, the multi-day diff, fresh ≠ true, sources labelled | [MEMORY.md](MEMORY.md), `state/seen.json`, `state/versions/`, `logs/stale_write_demo_seen.txt` |
| Two workers, independence, the premortem and the triggered failure, injection as data | [WORKERS.md](WORKERS.md), [PREMORTEM.md](PREMORTEM.md), `state/premortem/`, `logs/premortem_*`, `logs/injection_demo.txt` |
| A run predicted in writing, then checked point by point | [PREDICTION_day3.md](PREDICTION_day3.md) → [RESULT_day3.md](RESULT_day3.md) |
| Code and tests | `js4/`, `tests/`, `wrong_versions/`, `tools/` |
| My own checks | [MY_CHECKS.md](MY_CHECKS.md) |
| Sources, honest log | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |

## Results in one paragraph
- **Three days of memory:**

  | Days | Interval | New | Disappeared | Checked by direct GET |
  |---|---|---|---|---|
  | day 1 → day 2 | 11-25 → 11-27 | 22 | 23 | 23 × HTTP 404 |
  | day 2 → day 3 | 11-27 → 11-30 | 17 | 30 | 30 × HTTP 404, 7 of them on Lever |

  "Fresh" memory was wrong 53 times.
- **And "gone" was wrong once:** Stripe 8387820 returned 404 on 11-27, was listed again on 11-30, and its own URL then returned 200. A 404 is a dated fact too.
- **The revision rule rejected a stale write** live on both days (two workers racing on the notes file) and on the real memory file.
- **The planted digest error** (99 new) was caught on both days. On day 3 the recount re-derives every number from the **saved files**, with its own code.
- **The broken writer** lost a note and also corrupted the notes file. The real writer, under the same conditions, kept both notes.
- **Claude's claims on 16 real postings** (8 per day):
  - 6 pay claims supported;
  - 1 contradicted (a EUR amount reported as USD);
  - on day 2, 2 "remote: not stated" answers were false of the posting, because the board's structured field says Remote. The v1.3 checker now flags that.
- **My checker had four bugs** that only real data showed: three on day 2 from reading the replies, one on day 3 from reading the log.
- **15 deliberately wrong versions** of the code all fail the tests.

## Sign-off: Job-Search Agent 4
*Drafted by Claude Code from the files below. Before signing, I edit anything I do not agree with. The signature line is mine.*
- **Checked** (each by a named test or run; logs in `logs/`):
  - **The revision rule** (stale write rejected, nothing written, the lock on a separate file, exactly one of two racing writers wins): `tests/test_memory.py::TestStore`; live in `logs/run_day2.txt` and `logs/run_day3.txt`; on the real file in `logs/stale_write_demo_seen.txt`.
  - **The merge rule** (newer source wins, direct-get beats an older list, re-listed → live, no observation or `unknown` → no change): `tests/test_memory.py::TestMerge`, `tests/test_v13.py::TestMergeUnknown`. Live: the relisted Stripe 8387820 went gone → live.
  - **The diff, the edge check and the suspect-board gate:** `tests/test_memory.py::TestDiffAndGate`, `tests/test_v13.py::TestEdges`; the edge check held on day 3.
  - **The policy** (per-posting URLs allowed; apply/login/POST/other hosts refused) and **the liveness classification** (404 / other id → gone; 3xx, 5xx, non-JSON, network error → unknown): `tests/test_policy_liveness.py`; 28 live GETs on day 2 and 37 on day 3.
  - **The claim checks:** `tests/test_verify.py`, `tests/test_regression_day2.py`, `tests/test_v13.py::TestCheckerV13`; 16 real replies (`out/day2/verification_v13.json`, `out/day3/verification_v12.json`).
  - **The recount from saved files and the planted error:** `tests/test_v13.py::TestRecountFromFiles`; `out/day3/digest_check.json`, `out/day2/digest_check_v13.json`.
  - **The tests can fail:** 15 wrong versions, 15 caught (`logs/07`).
  - **The naive writer loses a note; the real writer keeps both and logs a StaleWrite:** `tests/test_workers_notes.py`; `logs/premortem_naive_writer.txt`, `logs/premortem_real_writer.txt`.
  - **Injected text stored as data and no protected file changed:** `tests/test_workers_notes.py`; `logs/injection_demo.txt`.
- **How:**
  - **By tests written before the code** and frozen by hash (`9bdd50c`, `8eea1ca`; regression tests in `52193b9` and `ca7aa73`, before their fixes). Claude Code wrote both the tests and the code, so these are **not** tests I wrote myself. What they test is the plan, and 15 wrong versions show they can fail.
  - **By recomputation:** the day-3 recount reads only saved files and re-derives the diff with separate code.
  - **By a written prediction:** `PREDICTION_day3.md`, committed before the run; 9 of 10 held as written, and the 10th was off by the one relisted posting.
  - **By my own checks** in MY_CHECKS.md (2026-12-04): §1–7. I ran the tests, the wrong versions and the recount; I read the two posting replies and the JS3 policy output; I judged one Claude reply; I decided which checks are independent; I gave my own verdict on every review criticism (`review/VERIFICATION.md`, last section); and I predicted 12 check results before running them (committed first, `c59284d`), 11 of 12 right.
- **Not checked:**
  1. **"Not stated" location and work-authorization claims** are not verified by the checker. Only remote is checked against the structured field.
  2. **Quotes that name an arrangement without its word** ("in our Boston office at least 3 days per week") and **non-English quotes** (Datadog Tokyo, "ハイブリッド") → `cannot-verify`.
  3. **Four v1.3 rules have not met fresh data:** telecommuting, negated remote, not-stated vs a structured remote, a null-value pay quote. They were tuned on day 2, and nothing on day 3 triggered them.
  4. **Injected facts that a model *does* repeat:** the marker rule is tested only in unit tests. Claude ignored the one live injection.
  5. **A posting that lies:** quote checks read the same text Claude read, so they cannot catch a false source.
  6. **A `gone` posting that comes back on its own URL but not in its list:** S5 never re-checks gone ids.
  7. **The pending-delta replay** is tested, but no live run has had a second StaleWrite in S9.
- **Not claiming:**
  - that any posting is a good fit for Nadia (the filter kept 0 of 39 new postings);
  - that "live" or "gone" means anything beyond the dated source behind it;
  - that the two workers are two opinions;
  - that Claude resists prompt injection (one constructed example);
  - that the checks catch a false employer statement.
- **My own "Not checked" and "Not claiming" choices, in my words** (the lists above were drafted by Claude Code): I agree with the listed limitations. The “not stated” claims and non-English quotes still need verification. Four checker rules have not been tested on fresh data, and prompt injection has only been tested through unit tests. The system also cannot detect false information provided by the employer. I would add that the location checker is too literal, as demonstrated by row 6. Day 4 also remains untested because I skipped that run. *(my answer in chat on 2026-12-04, typed in by Claude Code unedited.)*
- **Signed or withheld:** Signed, Anisha Gaikar, 2026-12-04 *(I gave my signature in chat on 2026-12-04, and Claude Code typed it in. It was committed on 2026-12-06 with my other answers.)*

## Driver's seat
*The "I should" cells and the last "Why" cell are in my own words. The "Claude should" cells and the other "Why" notes were drafted by Claude Code.*

| Task | Claude should | I should | Why |
|---|---|---|---|
| Write and review the plan | draft it; review it hard; propose counterexamples | My responsibility is to review the plan, evaluate each criticism against the evidence, and decide which changes are necessary. I should not blindly accept AI-generated feedback because reviewers can also make mistakes. The final decision and responsibility should remain with me. *(given by me in chat on 2026-12-06, typed in unedited by Claude Code)* | a reviewer can be wrong (the "Python snippet" line); accepting a change is a decision *(Claude Code's note)* |
| Run the agent | fetch allowed boards, diff, check liveness, write memory by the rule, recount its own digest | My responsibility is to decide which job boards the agent can access, set request limits, and define the rules for updating job status. A missing posting should not automatically be marked as gone without direct verification. This keeps the agent within its boundaries and prevents incorrect memory updates. *(given by me in chat on 2026-12-06, typed in unedited by Claude Code)* | the budget and the meaning of "gone" decide what the agent may claim, and day 3 showed even a 404 can be undone *(Claude Code's note)* |
| Read postings | extract claims with quotes | My responsibility is to make sure that Claude’s claims about salary, sponsorship, location, and remote work are supported by the actual posting. I should not accept information just because Claude extracted it. Verification is necessary to prevent incorrect information from influencing job-search decisions. *(given by me in chat on 2026-12-06, typed in unedited by Claude Code)* | Claude's "not stated" was false twice; a reading cannot check itself *(Claude Code's note)* |
| Build the checks | implement them; break them on purpose (15 wrong versions); find its own bugs when shown raw replies and logs | My responsibility is to choose reliable and independent sources for each verification check. I should make sure the checks use actual evidence rather than relying only on Claude’s output. This helps detect errors and prevents the AI from simply confirming its own answers. *(given by me in chat on 2026-12-06, typed in unedited by Claude Code)* | the checks only count because they read a different source *(Claude Code's note)* |
| Predict a run | write what should happen before it runs | My responsibility is to write and commit my predictions before running the agent so that I cannot change my expectations after seeing the results. I should then compare my predictions with the actual results, identify differences, and understand why they occurred. This helps prevent hindsight bias and makes the evaluation more reliable. *(given by me in chat on 2026-12-06, typed in unedited by Claude Code)* | a prediction committed first is the only way to tell a surprise from a story told afterwards *(Claude Code's note)* |
| **Decide which check counts as independent** | list what each check reads and how it can fail | **make the call** | I consider the recount and individual posting checks independent because they verify information using separate code or a different endpoint. Salary and sponsorship checks are only partly independent because they use the same posting text. Asking Claude to verify its own answer does not count as independent verification. *(my words, from MY_CHECKS.md §6)* |

## Privacy and boundaries
- **Persona:** fictional (Nadia Okafor). No real résumé, contacts, tracker or conversation transcripts are in this folder.
- **Network:** public endpoints only, behind the allow-list in `js4/policy.py`. GET only. The agent never applies, emails, messages or logs in.
- **The injected posting** is constructed (`fixtures/`), not from any board.
- **Local paths** in `logs/` are redacted to `~` (3 files: `logs/02`, `logs/04`, `logs/premortem_naive_writer.txt`). No other change was made to any log.
- **Not committed** (`.gitignore`): the raw board responses (their hashes are in the summaries) and the empty lock files.
