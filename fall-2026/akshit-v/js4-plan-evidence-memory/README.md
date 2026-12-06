# Job-Search Agent 4: The Plan, the Evidence, and the Memory

My agent filters, scores, and offers its work as a tool. This layer makes it **plan before it acts, check what it claims, and remember across days without fooling itself**, for the fictional persona Jack Spencer.
- **PLAN.md:** written and reviewed before the run. It contains the steps, an acyclic and executable order, a testable condition on every edge, stop and refusal paths, and budgets. It records the review's eight counterexamples and the one that changed the plan, and logs the decisions a later finding reopened.
- **A tool evidence matrix:** every claim the agent makes about a posting, each checked by something other than what produced it. That includes a planted "77 in the trace, 134 in the claim" error, which was caught.
- **Versioned memory:** two real days (2026-11-24 and 2026-12-06), a refused stale write, the diff, and postings that memory called live but that are gone.
- **Two workers writing one notes file:** a lost update predicted, triggered on purpose, and prevented, plus posting text that stays data.

**Started from:** my own Job-Search Agent 3, which carries JS2's loop, providers, permission policy, and budgets, and JS3's filter v1.2 and Claude caller. All of it lives in `agent4/`. I did not use the Reallocation Engine or Lectern.

## Language and toolchain
- **Python 3.12.10**, standard library only. Nothing to install. Tests use `unittest`.
- **Claude Code CLI 2.1.316** (`claude -p`), model `claude-opus-5-5`, for the plan review, the claim readings (S5), the run summary (S7), and the injection test. Every call is a fresh session with no tools.
- **Network:** read-only GETs to `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com` (the JS2 allow-list in `agent4/policy.py`).
- Windows 11; the commands work from this folder in PowerShell or Git Bash.

## Exact commands

```bash
python -B -m unittest discover -s tests -t . -v      # 23 tests, no network, no Claude

python -B -m agent4.coordinator --bootstrap          # S-1, once: memory v1 from the saved 11-24 run
python -B -m agent4.coordinator --run                # one live run: S0, workers A and B at once, S7, S8

python -B experiments/planted_error.py 20261206T135829Z   # the planted "42 vs 99" case on the real summary
python -B experiments/premortem.py                        # the lost update: naive vs protocol, two processes
python -B experiments/injection.py 20261206T135829Z      # posting text in the notes stays data (1 Claude session)
python -B experiments/memory_report.py                    # versions, a stale write refused, the diff, fresh-is-not-true
python -B scripts/recheck_s6.py 20261206T135829Z reopen_R1_R2   # PLAN section 10: S6 re-applied offline
python -I -B scripts/recompute_diff.py <board> <raw file> out/memory/state.v1.json   # the second-method diff
```

`out/memory/state.json` is committed at v2. To re-run day 2 from a clean start, move `out/memory/` and `out/notes/` aside, then run `--bootstrap` and `--run`. A run against the committed v2 is a day 3.

## What ran (2026-12-06, ET)

| Time | What | Result | Evidence |
|---|---|---|---|
| 08:29 | Pre-plan probes | Greenhouse and Lever answer per posting (200/404); Ashby 401; Lever `01b41b49…` gone | PLAN.md section 0 |
| 08:35 | **PLAN.md v1 committed**, before review and before any code | my decisions on Claude's proposals | `d4d934b` |
| 08:36 | **Review by a fresh Claude session** | 8 criticisms, each a counterexample; full reply kept | `078cb35`, `review/` |
| 08:51 | **PLAN.md v2**: I verified all 8; **C1 (the lost update) changed the plan** | | `56c0eb0` |
| 08:58 | Code + 21 tests committed before any run | | `ce42e93` |
| 08:58 | S0 **refused** with no memory; S-1 built **memory v1** (714 entries, 609 live = the 11-24 lists) | | `fbb76f8` |
| 08:58–09:00 | **Day-2 live run** `20261206T135829Z` | both workers done; **new** figma 6 / spotify 26 / snowflake 77; **5 reappeared**; **10 gone** (404); 12 kept; recount **pass**; memory **v1 → v2** | `5464dcb` |
| 09:01 | Planted error / premortem / injection | caught twice / naive lost A's note, protocol refused B and re-applied / stored as data, not followed | `5464dcb` |
| 09:05 | **Reopened R1, R2** (sponsorship and pay checks that couldn't fail); correction to section 0 | re-checked offline on the same inputs | `9a069bd` |
| 09:10 | Stale write on the real `state.json` refused; two-day diff | | `out/memory/REPORT.md` |

**Budgets used on day 2:**
- board requests: 4 of 10;
- liveness checks: 10 of 20 (worker A's whole share);
- Claude sessions: 13 of 31 (12 readings + 1 summary).

Outside the run, the review used 1 session and the injection test 1.

## Where each deliverable is

| The assignment asks for | File |
|---|---|
| PLAN.md with the review | **PLAN.md** (v1 `d4d934b`, v2 `56c0eb0`, section 8 review, section 9 counterexample, section 10 reopened), `review/` |
| The tool evidence matrix and the checks' output | **EVIDENCE_MATRIX.md**, `out/runs/20261206T135829Z/`, `out/experiments/planted_error.json` |
| State versions, the stale-write rejection, the two-day diff | **out/memory/REPORT.md**, `out/memory/state.v1.json`, `state.v2.json` |
| The premortem and the failure triggered; injection as data | **TWO_WORKERS.md**, `out/premortem/`, `out/injection/` |
| Code and tests | `agent4/`, `scripts/`, `experiments/`, `tests/` |
| Sign-off and driver's seat | below |
| SOURCES, FRICTIONAL | **SOURCES.md**, **FRICTIONAL.md** |

## Sign-off: Job-Search Agent 4

> Claude Code drafted these words at my request from the record and the files cited. The signature line is mine, and I sign only after reading every line.

**Checked:**
- **The write protocol prevents the lost update that v1's design would have caused.**
  - `tests/test_store_and_memory.py::LostUpdate`: the naive check-then-write loses A's note; the protocol refuses B and re-applies; two threads making 10 writes lose nothing.
  - `experiments/premortem.py`, with two real processes.
- **A stale write is refused and changes nothing**, in `WriteProtocol::test_stale_write_is_refused_and_nothing_changes`. It was also refused on the real `state.json` after day 2 (`out/memory/REPORT.md`).
- **The four sets partition the ids, and a reappearing posting is caught**, in `Memory::test_four_sets_partition_and_reappeared`. On day 2, the second-method recompute was identical on all three boards.
- **Every evidence-matrix check fails where it should** (`tests/test_evidence.py`): remote disagreement gives `cannot_check`; an invented or opposite sponsorship quote fails; a changed pay number fails; a non-pay dollar figure can't be verified; R1 and R2; the S3 labels, cap, and order.
- **The planted error is caught**, in `Recount::test_planted_error_is_caught`, and on the real summary (`experiments/planted_error.py`).
- **Memory records where every fact came from**: all 823 v2 entries carry the four provenance fields (`out/memory/REPORT.md`).

**How:**
- **By hand:** every decision in PLAN.md, the verification of all 8 review criticisms, and the decision to reopen R1 and R2.
- **By a test I wrote before reading Claude's code:** none.
- **By recomputation:** `scripts/recompute_diff.py` (the "new" claim) and `evidence.recount()` (the summary), both written by Claude.
- **With Claude's help:** all code, tests, prompts, experiments, the review harness, and the drafts of every document, including this one.

**Not checked:**
- **The "live" check on new postings (review C2) on real data.** No Greenhouse or Lever posting was kept on day 2. Every kept posting was on Ashby, which has no per-posting endpoint.
- **72 postings that vanished between the two days.** Ashby can't be checked per posting, and Greenhouse and Lever hit the 10-request cap. Memory says `absent_from_list`, not `gone`, and whether they are gone is unknown.
- **The sponsorship and pay checks against a real stated fact.** None of the 12 kept postings states either. The checks failed only on constructed text and in a hypothetical sweep.
- **The protocol under real contention.** The two workers didn't collide on day 2; contention was only forced, in the premortem and the thread test.
- **Injection resistance beyond one session.** Claude ignored the injected instruction once. The model-independent defenses (recount, no tools, no execution) are what I rely on.
- **Whether `os.replace` is atomic everywhere.** It's relied on for the rename; tested on Windows 11 only.
- **The coordinator crashing between S7 and S8,** or a lock left behind by a killed process. The lock is reported, never broken automatically, and that path ran only in a test.
- **My own run of the test suite,** unless recorded in `review/`.

**Not claiming:**
- That two workers are two opinions. They are one program on two boards.
- That "verified" means true. It means a check that fails differently from the generator agreed. Where no such check exists, the claim is `cannot_check`.
- That the agent finds jobs worth Jack's time. It still uses JS3's filter and definition.
- That memory knows what it hasn't observed. It records what each run saw, and where.
- That anything was learned across days. Memory is a file with versions.

**Signed or withheld:** ____________ (name, date)

## Driver's seat

| Part of the task | What Claude did | What I did | Why that part stays mine | Where it shows |
|---|---|---|---|---|
| The plan | measured the APIs; proposed every step, edge test, stop row, and budget | approved v1; chose the reviewer, workers, and premortem | The plan says what the run is allowed to do. Whoever writes it sets the standard the run is judged by. | `d4d934b` |
| The review | ran a fresh session that saw only the plan; gave its read of each criticism; tested two on data | verified all 8 (C4, C7, C8 on a second pass); named C1 as the counterexample that changed the plan | A criticism is only a finding once someone accountable has checked it. | PLAN.md section 8 |
| The evidence matrix | wrote every check and ran them | approved the rules; decided to reopen R1 and R2 when two turned out unable to fail | Every check is a claim that the agent's claim was tested. | EVIDENCE_MATRIX.md, PLAN.md section 10 |
| **Which check counts as independent** | proposed, for each claim, a check that "fails differently from the generator", and flagged where none existed | the decision that a structured field, a second script, or a recount is independent enough, and that a model re-reading its own output is not | Independence isn't a property of code; it's a judgment about how two things can be wrong together. Claude can't make that judgment about itself: it is the generator for half these claims. If Claude decided which checks count, the thing being checked would choose its own checker. | EVIDENCE_MATRIX.md |
| Memory | built the store, the protocol, and the provenance | decided memory says only what was observed (`absent_from_list`, never assumed `gone`) | What the agent "knows" tomorrow is decided by what I let it remember today. | `out/memory/REPORT.md` |
| Sign-off | drafted the words | sign or withhold | Only I can be held to what I say I checked. | this section |

> The "why" column was drafted by Claude Code at my request.
