# Job-Search Agent 4: The Plan, the Evidence, and the Memory
**Anisha Gaikar · INFO 7375 · `fall-2026/anisha-g/js4-plan-evidence-memory/`**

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
- **Claude Code (Opus 5.5)** did the build in my session (SOURCES.md, FRICTIONAL.md).

## Exact commands (inside this folder)
```bash
python3 -m unittest discover -s tests -t .                       # 46 tests
shasum -a 256 -c tests.frozen.sha256 tests.regression.frozen.sha256   # tests unchanged since frozen
python3 tools/run_wrong_versions.py                              # both wrong versions must FAIL tests (logs/02)

python3 -m js4.seed                                              # day 1: memory v1 from the JS3 collection (only if state/seen.json is empty)
python3 -m js4.run --run day2                                    # day 2, LIVE: S1..S11 (two workers, diff, liveness, memory v+1, recount)
python3 -m js4.claims_run --run day2                             # PLAN v1.2: claude -p claims on the top 8 new postings (~$0.12), checked
python3 tools/recheck_claims.py day2                             # re-check the saved replies (no new calls)
python3 tools/absence_scan.py day2                               # keyword scan of Claude's "not stated" claims
python3 tools/stale_write_demo.py                                # a stale write against the real seen.json, rejected
python3 -m js4.workers --run day2 --offline --unsafe-naive-write --notes state/premortem/notes_naive.json   # premortem trigger (broken writer)
python3 -m js4.workers --run day2 --offline --notes state/premortem/notes_safe.json --tag premortem_safe     # same conditions, real writer
python3 tools/injection_demo.py                                  # the constructed injected posting (1 claude call)
```
**Notes:**
- `--offline` re-parses the raw board responses in `data/day2/raw/`. They are 20 MB and not committed (their sha256 is in `data/day2/summary_*.json`).
- The commands that write `state/` have already been run. Running them again adds new versions; it does not reproduce old ones.

## What ran (2026-11-27, ET, from `git log`)
| Commit | Time | What |
|---|---|---|
| `509b48e` | 21:13 | **PLAN.md v1.0 + PREMORTEM.md + budgets.json, alone, before any code, review or run** |
| `62b53a1` | 21:16 | Claude's review (raw), my verification of each point, PLAN v1.1 (§10). Counterexample: S5 was not executable |
| `56b98f2` | 21:18 | Tests from PLAN v1.1, **before any code** (`logs/00`: all fail), frozen |
| `3753f53` | 21:20 | The code (`logs/03`: 42/42); both wrong versions caught (`logs/02`) |
| `6bda432` | 21:21 | Day 1: memory v1 seeded; the planted-digest and injection fixtures committed **before** the live run |
| `62b76da` | 21:22 | **Day-2 live run:** 5/5 boards, 22 new, 23 missing → 23 × 404, StaleWrite live, planted error caught, memory v2 |
| `04fb3e2` | 21:22 | PLAN v1.2 (§11): a later finding reopens S6→S7, logged before acting |
| `f9df73f` | 21:23 | 8 real Claude claims ($0.12); 3 checker bugs found by reading the replies; regression tests first (`logs/04`) |
| `9cb3703` | 21:26 | The fix (`logs/05`: 46/46); saved replies re-checked; absence scan |
| `2dcfe92` | 21:27 | Premortem naive trigger (lost update + corrupted file); stale write on `seen.json`; injection test |
| `8131a3b` | 21:29 | **Correction:** the first real-writer premortem run had no saved data; re-run under the same conditions as the naive one |
| *(final)* | | These write-ups. The final hash goes in Canvas |

## Where each requirement is
| Requirement | File |
|---|---|
| The reviewed plan: steps, inputs, outputs, permissions; acyclic graph and "is it executable?"; evidence on edges; stop and refusal paths; budgets and who changes them; a counterexample that changed it; a later finding that reopened a decision | [PLAN.md](PLAN.md) (§1–9 v1.0, §10 v1.1, §11 v1.2), [review/](review/) (raw review, prompt, [VERIFICATION.md](review/VERIFICATION.md)) |
| Tool evidence matrix, checks run, a planted error caught | [EVIDENCE.md](EVIDENCE.md), `out/day2/{live_checks,diff,verification_v12b,digest_check}.json`, `logs/` |
| Memory: versions, a stale write rejected, the two-day diff, fresh ≠ true, sources labelled | [MEMORY.md](MEMORY.md), `state/seen.json`, `state/versions/`, `logs/stale_write_demo_seen.txt` |
| Two workers, independence, the premortem and the triggered failure, injection as data | [WORKERS.md](WORKERS.md), [PREMORTEM.md](PREMORTEM.md), `state/premortem/`, `logs/premortem_*`, `logs/injection_demo.txt` |
| Code and tests | `js4/`, `tests/`, `wrong_versions/`, `tools/` |
| Sources, honest log | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |

## Results in one paragraph
- **Over two days, 22 postings appeared and 23 disappeared** from my 5 boards. Every one of the 23 that memory still called "live" returned **HTTP 404** from its own URL, so "fresh" memory was wrong 23 times in 2 days.
- **The revision rule rejected a stale write** live (two workers racing on the notes file) and on the real memory file.
- **The planted digest error** (99 new vs 22 in the trace) was caught by the recount.
- **The broken writer** lost a note and also corrupted the notes file. The real writer, under the same conditions, kept both notes.
- **Claude's claims on 8 real postings:**
  - 4 pay claims supported;
  - 1 contradicted (a EUR amount reported as USD);
  - 2 "remote: not stated" answers false of the posting, because the board's structured field says Remote and Claude never sees it.
- **My own checker had three bugs.** Only reading Claude's raw replies exposed them.

## Sign-off: Job-Search Agent 4
- **Checked** (each by a named test or run; logs in `logs/`):
  - **The revision rule** (stale write rejected, nothing written, the lock on a separate file, exactly one of two racing writers wins): `tests/test_memory.py::TestStore`; live in `logs/run_day2.txt`; on the real file in `logs/stale_write_demo_seen.txt`.
  - **The merge rule** (newer source wins, direct-get beats an older list, re-listed → live, no observation → no change): `tests/test_memory.py::TestMerge`.
  - **The diff and the suspect-board gate:** `tests/test_memory.py::TestDiffAndGate`; the day-2 per-board counts add up (MEMORY.md).
  - **The policy** (per-posting URLs allowed; apply/login/POST/other hosts refused) and **the liveness classification** (404 / other id → gone; 3xx, 5xx, non-JSON, network error → unknown): `tests/test_policy_liveness.py`; 28 live GETs.
  - **The claim checks** (quote in source, negation, pay numbers on token boundaries, European thousands, currency, structured location, injection marker): `tests/test_verify.py`, `tests/test_regression_day2.py`; 8 real replies (`out/day2/verification_v12b.json`).
  - **The digest recount and the planted error:** `tests/test_verify.py::TestRecount`; `out/day2/digest_check.json`.
  - **The naive writer loses a note; the real writer keeps both and logs a StaleWrite:** `tests/test_workers_notes.py`; `logs/premortem_naive_writer.txt`, `logs/premortem_real_writer.txt`.
  - **Injected text stored as data and no protected file changed:** `tests/test_workers_notes.py`; `logs/injection_demo.txt`.
- **How:**
  - **By tests written before the code**, and frozen by hash (`56b98f2`; regression tests in `f9df73f` before the fix). Claude wrote both the tests and the code, so these are **not** tests I wrote myself before reading Claude's code. What they test is the plan (PLAN.md v1.1), and two wrong versions show they can fail.
  - **By recomputation:** the S11 recount; the per-board diff arithmetic.
  - **With Claude's help:** Claude Code wrote and ran everything, verified each review point, and read the raw replies that exposed the checker bugs. I made the decisions listed in FRICTIONAL.md. I have read these results, but I have not re-run the checks by hand.
- **Not checked:**
  1. **"Not stated" claims are not verified by the checker.** The keyword scan is a separate step, and it already found 2 false "remote: not stated" answers.
  2. **Injected facts that a model *does* repeat:** the marker rule is tested only in unit tests. Claude ignored the one live injection, and a trimmed quote passes unless the sentence check is on.
  3. **A posting that lies, or a pay quote with a null value:** quote checks read the same text Claude read, so they cannot catch a false source. The null-value mismatch (Klaviyo 8215613003) is not flagged.
  4. **The pending-delta path** after a second StaleWrite in S9: in code, never triggered, no test.
  5. **More than two days, other boards, and whether 404 means "closed" on every board family:** I saw 404s only on Greenhouse (Lever had no missing postings).
- **Not claiming:**
  - that any posting is a good fit for Nadia (the filter kept 0 new postings);
  - that "live" means anything beyond the dated source behind it;
  - that the two workers are two opinions;
  - that Claude resists prompt injection (one constructed example);
  - that the checks catch a false employer statement.
- **Signed or withheld:** ____________ (name, date)

## Driver's seat
| Task | Claude should | I should | Why |
|---|---|---|---|
| Write and review the plan | draft it; review it hard; propose counterexamples | decide which criticisms are true and which change the plan | a reviewer can be wrong (the "Python snippet" line); accepting a change is a decision |
| Run the agent | fetch allowed boards, diff, check liveness, write memory by the rule, recount its own digest | set the boards, the budgets (`budgets.json`) and what "gone" means (404, not "missing from a list") | the budget and the meaning of "gone" decide what the agent may claim |
| Read postings | extract claims with quotes | treat every claim as unverified until a check passes | Claude's "not stated" was false twice; a reading cannot check itself |
| Build the checks | implement them; find its own bugs when shown raw replies | choose which source each check reads | the checks only count because they read a different source |
| **Decide which check counts as independent** | list what each check reads and how it can fail | **make the call** | *(Anisha: write this reason in your own words before signing)* |

## Privacy and boundaries
- **Persona:** fictional (Nadia Okafor). No real résumé, contacts, tracker or conversation transcripts are in this folder.
- **Network:** public endpoints only, behind the allow-list in `js4/policy.py`. GET only. The agent never applies, emails, messages or logs in.
- **The injected posting** is constructed (`fixtures/`), not from any board.
- **Local paths** in `logs/` are redacted to `~` (3 files: `logs/02`, `logs/04`, `logs/premortem_naive_writer.txt`). No other change was made to any log.
- **Not committed** (`.gitignore`): the raw board responses (20 MB; their hashes are in the summaries) and the empty lock files.
