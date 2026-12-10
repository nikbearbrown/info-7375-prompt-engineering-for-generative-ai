# Job-Search Agent 4 — the plan, the evidence, and the memory

**Author:** Aditya Hasija (INFO 7375, Fall 2026)

**What it does:** the agent **plans before it acts**, from a plan reviewed before the run. It **checks the claims it makes** with lookups that fail differently from what produced them. It **remembers across days** in a versioned shared memory that rejects stale writes and labels where every fact came from. Two workers, split by board, write to that one store. The persona is the fictional Maya Sehgal.

**Started from:**
- my JS2 collector and permission policy (`jobwatch2/`);
- my JS3 `filter-v1.2`, evidence rules and saved Nov 30 collection;
- the instructor's Lectern, as a reference only (its seen-set "delta" idea). No Lectern or Reallocation Engine code is used.

| deliverable | file |
|---|---|
| **The plan, with its review**, written before the run (v1 `fc3b46fa` → reviewed → v2 `2e8278c2`, both before any code); reopened decisions in §9 | [PLAN.md](PLAN.md) |
| The tool evidence matrix and the output of the checks run | [EVIDENCE.md](EVIDENCE.md) · `runs/20261207T033102Z/reports.json`, `trace.jsonl` · `runs/demos/` |
| State file versions, the stale-write rejection, the two-day diff, fresh-is-not-true, source labels | [MEMORY.md](MEMORY.md) · `memory/state.json` (v3) |
| Two workers and independence; the premortem and the failure triggered; injection as data | [WORKERS.md](WORKERS.md) · [PREMORTEM.md](PREMORTEM.md) (committed in `680f4512`, before any code) · `runs/premortem/` |
| Provenance and the honest log | [SOURCES.md](SOURCES.md) · [FRICTIONAL.md](FRICTIONAL.md) |

## Language and toolchain

- **Python 3** (tested on 3.13.3), **standard library only**; macOS 15.5.
- **Network:** only `boards-api.greenhouse.io`, `api.ashbyhq.com`, `api.lever.co`, through JS2's permission policy.
- **Claude Code CLI:** `claude -p`, model reported as `claude-sonnet-5-5`, used for the S6 extraction and the injection demo. The tests and all the demos except `injection` run offline.

## Exact commands (from a fresh clone; run from this folder)

```bash
cd fall-2026/aditya-h/js4-plan-evidence-memory
```
```bash
python3 -m unittest discover -s tests -v
```
```bash
python3 premortem_trigger.py memory/state.json runs/premortem-yours
```
```bash
python3 demos.py runs/20261207T033102Z planted
```
```bash
python3 demos.py runs/20261207T033102Z fresh
```
```bash
python3 demos.py runs/20261207T033102Z diff
```
```bash
python3 demos.py runs/20261207T033102Z versions
```
```bash
python3 recheck_claims.py runs/20261207T033102Z
```

What each one does:
- **The tests:** 34 tests, offline. Run them from this folder; the imports depend on the working directory.
- **`premortem_trigger.py`:** the lost-update trigger, run on *copies* of memory. The naive write loses A's change; the compare-and-swap write rejects the stale write and keeps both.
- **`demos.py … planted`:** 99 against a trace of 85 gives FAIL.
- **`demos.py … fresh`:** the 164 postings remembered as live that are gone.
- **`demos.py … diff`:** the two-day diff table.
- **`demos.py … versions`:** v1 rebuilt, plus the version history from the trace.
- **`recheck_claims.py`:** re-runs the claim checks on the saved Claude replies.
- **`python3 recount.py runs/20261207T033102Z`:** the **independent** new/gone recount from the snapshot and raw files.

**Needs:** the `fresh`, `diff`, `versions` and `recount` commands rebuild memory v1 from `../js3-filter-tool-score/runs/20261201T003105Z-daac8f/`. That folder is in the repo, but **not** in a zip of this folder alone. Also: POSIX only (`fcntl` locking: macOS/Linux), and the demos rewrite `runs/demos/*`.

**Live (optional; changes `memory/`):**
- `python3 agent.py run` runs one live day.
- `python3 demos.py runs/20261207T033102Z injection` makes 1 Claude call.
- **To try a run without touching the committed memory,** copy the folder first.
- The day-1 replay reads `../js3-filter-tool-score/runs/20261201T003105Z-daac8f/` **read-only**, after checking 6 sha256 values (PLAN §1a).

## What ran (2026-12-06 EST)

| when | what | result | evidence |
|---|---|---|---|
| — | PLAN v1, an independent Claude review (11 criticisms), Aditya accepted all, PLAN v2 | the counterexample: memory was written before the summary check | PLAN.md §8 |
| 22:09 | **live run 1** | S1 replay wrote memory v1 (2,736). Then the policy **refused** my double query, and worker B **hung** at the race barrier. No memory write. | `runs/20261207T030929Z/` |
| — | test-first fix: run-wide stop + barrier abort | `tests/test_agent.py` | `1cb17349` |
| 22:31 | **live run 2** | 5 requests, 7 Claude calls (12 Claude calls in total across run 1's 4, run 2's 7 and the injection demo's 1). 207 new, 164 gone. A's write **stale-rejected**, then merged → v3. S10 pass. | `runs/20261207T033102Z/` |
| 22:31 → | checks v2 (sponsorship false friend), checks v3 (injection-fooled lookup), both test-first | saved replies re-checked: 1 result changed (fail → pass) | `recheck-claims-v2.json` |
| 22:32 | the constructed injection posting through Claude | Claude didn't follow it; my lookup did, until v3 | `runs/demos/injection.json` |
| after | premortem triggered on copies of v3 | naive: A's change lost; compare-and-swap: rejected, then merged | `runs/premortem/premortem-result.json` |
| after | **independent TA-style review** (a Claude subagent), then fixes | independent recount: all 5 boards agree; checks v4 **caught Claude's miss** on `stripe:8422270` ("US - Remote"); docs corrected | `recount-independent.json`, `recheck-claims-v2.json` |

**Size:** `runs/` is ~38 MB (day-2 raw responses).

---

## Sign-off — Job-Search Agent 4

*Drafted by Claude Code on 2026-12-06; reviewed and signed by Aditya in chat on 2026-12-06.*

**Checked**
- **Stale writes are rejected; no update is lost:**
  - `tests/test_memory.py::CompareAndSwap` (6 tests, including concurrent commits);
  - live: A's write rejected and merged (trace);
  - the premortem trigger (`runs/premortem/`).
- **Gone versus unknown, suspect boards, baselines, reappeared ids:** `tests/test_memory.py::Assess`.
- **Every summary number equals the trace:**
  - `tests/test_checks.py::SummaryVsTrace`, including **42 vs 99**;
  - `demos.py planted` (85 vs 99 caught).
  - The live S7 and S10 checks were *consistency* checks. The **independent** recount (`recount.py`, `test_review_fixes.py`) agrees on all 5 boards.
- **Claims are checked by lookups, not by re-reading:** `tests/test_checks.py::ClaimChecks`; 21 live claim checks plus a re-check.
- **Posting text is data:** `tests/test_checks.py::Injection` (3 tests); the live injection demo.
- **A policy refusal in one worker stops both, with no write:** `tests/test_agent.py`.
- **The budgets equal the plan:** `BudgetsMatchPlan`.

**How**
- **By hand (Aditya):**
  - choosing the reviewer, the day-1 source, the worker split and Claude extraction;
  - **accepting each of the 11 review criticisms**;
  - signing or withholding the sign-off.
- **With tests written before the code:** tests were committed before the implementation (`94489690` before `19fcba47`). For the later fixes, the new tests failed in the session before the fix, but they share commits with their fixes (`1cb17349`, `a96cf3ec`, `ae8fee4c`), so git can't show the order.
- **By recomputation:**
  - the summary slots from the trace;
  - memory v1 rebuilt from hash-checked files;
  - the claim re-checks on saved replies.
- **With Claude's help:**
  - the plan review (an independent Claude subagent; Aditya decided);
  - all the code, the demos and the drafts;
  - the claim extraction (7 calls) and the injection demo (1 call).

**Not checked**
1. **Whether a "live" posting still accepts applications.** Liveness only means the id is in the board listing.
2. **Whether stated sponsorship is a commitment.** It's the employer's text.
3. **A subtler injection.** The suspicious-text rule is a regex; text that persuades without saying "ignore … instructions" would pass it.
4. **Two processes on two machines.** The lock is a local `flock`; a network filesystem might not honor it.
5. **Pay that appears only beyond the first 6,000 characters** of a posting (Claude sees 6,000), or that appears only on a separate page.
6. **Postings removed and re-posted under a new id** count as gone plus new, not as one posting.
7. **One live day-2 run only.** Run-to-run variation of the Claude extraction wasn't measured.

**Not claiming**
- That two workers are two opinions. They share code, rules and model.
- That "gone" is permanent. `reappeared` exists for that reason, though none occurred.
- That the review was by a human. It was Claude as first reviewer, with my verification and decisions.
- That the agent applies, emails, messages or logs in. It never does.

**Signed or withheld:** Signed: Aditya Hasija, 2026-12-06 (given in chat as "Signed, push approved")

## Driver's seat

| Task | Claude should | I should | Why that part stays mine | Evidence |
|---|---|---|---|---|
| The plan | draft it, review it independently, name counterexamples | **decide which criticisms are true and change the plan** | a plan is a commitment about what the agent may do. Accepting a criticism changes that commitment. | PLAN.md §8: all 11 decided by me; #1 changed the write order |
| **Which check counts as independent** | propose checks, run them, show failures | **decide whether a check really fails differently from the generator, and which side to believe when they disagree** | "independent" is a judgment about failure modes, not a property a tool can report. Twice a check that *did* fail differently was *wrong* ("sponsored labeling"; the injected sentence). | EVIDENCE.md results; PLAN.md §9 |
| Memory and the premortem | draft the prediction before any code (Claude Code did); implement compare-and-swap; trigger the failure | **own the trade-off** of rejecting writes, and decide whether the prediction is the right one to bet on | a premortem written after the failure isn't one, so it was committed first. Here Claude drafted it and I let it stand; SOURCES says so. | PREMORTEM.md, commit `680f4512` before `19fcba47` |
| Claims about a job | extract them, quote them, look them up | judge whether a job is worth Maya's time | a verified claim ("hybrid, 3 days") isn't a decision; fit is personal | MEMORY.md "fresh is not true" |
| Publishing | stop and ask | approve every push | public posting is mine to authorize | nothing pushed without my approval |
