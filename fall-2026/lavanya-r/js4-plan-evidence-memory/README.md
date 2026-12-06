# Job-Search Agent 4 — The Plan, the Evidence, and the Memory

**Lavanya R** · INFO 7375 · Fall 2026 · Chapters 10–12.

**What it does.** My agent already collects postings (JS2) and filters and scores them (JS3). JS4 makes it:
1. **plan before acting:** PLAN.md was written, reviewed and revised before any JS4 run;
2. **check what it claims:** every claim is checked against a source, not re-read by a model;
3. **remember across days without fooling itself:** versioned memory, a stale-write rule, provenance on every fact, and two workers sharing one notes file.

**Persona:** Priya Nair (fictional, `persona/priya-nair.resume.json`). The agent never applies, emails, messages or logs in. It uses public job-board endpoints only, on an allow-list.

**What I started from:**
- **My own JS3 folder** (`../js3-filter-tool-score` at `f06442e`), copied unchanged in `4484358`. That includes my JS2 loop and policy, FILTER.md v1.1, the Claude judge prompt, and my **real live collection of 2026-11-24**, which is day 1 here.
- JS2's board endpoints came from the instructor's **Lectern** `sources.json`.
- I did not use the Reallocation Engine.

**Read in this order:**
1. [PLAN.md](PLAN.md)
2. [review/review-v0.md](review/review-v0.md)
3. [PREMORTEM.md](PREMORTEM.md)
4. [EVIDENCE.md](EVIDENCE.md)
5. [MEMORY.md](MEMORY.md)
6. The sign-off and driver's seat below
7. [SOURCES.md](SOURCES.md) and [FRICTIONAL.md](FRICTIONAL.md)

## Language and toolchain

| Tool | Version | Needed for |
|---|---|---|
| Python | 3.11.5, **standard library only** (no `pip install`) | everything |
| git | 2.50.1 | the gate (clean tree, HEAD), and the commit history the documents cite |
| Network | `boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`: https GET only | the live day and the C1b lookups; everything else is offline |
| Claude Code CLI | 2.1.312, signed in with my NEU claude.ai login | only to re-run worker B, the claims step and the injection demo. Every reply is committed, so the checks re-run without it. |
| OS | macOS 26.5 | — |

## Commands (from a fresh clone)

```bash
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/lavanya-r/js4-plan-evidence-memory
```

Run every command from this folder.

**1. Tests: 210, offline.** That is JS4's 60 plus JS3's 150, unchanged.
```bash
python3 -B -m unittest discover -s tests -t . -v
```

**2. Re-check the day-2 claims and the planted errors from the committed files**

```bash
python3 -B -m agent.checks --diff v1-to-v2 --no-gets
```
```bash
python3 -B -m agent.checks --diff v1-to-v2 --planted
```

The first skips the 10 live C1b GETs, so it makes no network call. It writes to `out/recheck/`, which should match `out/summary-checked.md` except for the C1b rows. Drop `--no-gets` to repeat the GETs, which rewrites `out/`. Answers can change as postings close.

**3. The stale-write demos and the premortem trigger.** These write only to scratch copies in `out/`.
```bash
python3 -B demos/stale_memory.py
```
```bash
python3 -B demos/premortem_trigger.py
```

**4. The whole pipeline from zero, in order.** Use a scratch clone. The gate refuses a replay when `memory/` exists, so first run `rm -rf memory out` and commit that in the scratch clone; the gate needs a clean tree.

```bash
python3 -B -m agent.js4 day --replay runs/2026-11-24T220432Z-live --seeded
```
```bash
python3 -B -m agent.js4 day --live
```
```bash
python3 -B -m agent.workers A --diff v1-to-v2
```
```bash
python3 -B -m agent.workers B --diff v1-to-v2
```
```bash
python3 -B -m agent.claims --diff v1-to-v2
```
```bash
python3 -B -m agent.checks --diff v1-to-v2
```
```bash
python3 -B demos/injection.py
```

`workers B`, `claims` and `injection.py` need the Claude CLI, signed in. Claude runs from an empty temporary folder with the exact flags in PLAN.md §2.

## What ran (all real, 2026-12-06, ET)

| When | What | Result | Evidence |
|---|---|---|---|
| 16:00 | **PLAN.md v0** committed, before any run | — | `9184382` |
| 16:00 | `claude -p` review call | **failed**: "Invalid API key", then "OAuth session expired" | `logs/js4-00` |
| 16:01–16:03 | review by a fresh Claude subagent (given only the plan) | 13 weaknesses, 5 counterexamples | `review/review-v0.md`, `aa71a68` |
| 16:23 | **PREMORTEM.md** committed | — | `61877ad` |
| ~16:25–16:28 | I re-logged in to Claude Code; a probe call answered `PROBE-OK` | — | `logs/js4-00` |
| 16:29 | **PLAN.md v1**: my decisions on all 13 points; CE1 changed the gate | — | `adc8ed2` |
| 16:31 | Day 1 (SEEDED replay), first attempt | **stopped by my own S3 edge check**: the equation had no baseline term. Nothing written. | `logs/js4-01`, `runs/…213121Z-seeded` |
| 16:31 | Equation fixed (test first); day 1 again | memory v0→v1, 3,117 postings | `9ac8028`, `e18fee1`, `246d915` |
| 16:31 | **Day 2 LIVE**, 6/6 boards, 6 requests, 5.1 s | memory v1→v2: **288 new, 284 absent** | `runs/…213154Z-live`, `1e2bbab` |
| 16:33 | Worker A (rule) on 288 new | 2 keep, 286 reject; notes v0→v1 | `62ebd95` |
| 16:33 | Worker B (Claude): probe + 12 calls | 1 yes, 1 cannot_tell, 10 no; notes v1→v2 | `out/judge/` |
| 16:34 | S6 claims: probe + 1 call | 4 claims about 1 shortlisted posting | `out/claims/`, `ea257bf` |
| 16:36 | S7/S8 checks, with 10 live C1b GETs | 25 claims: 24 checked, 1 unchecked; fresh-is-not-true 284 of 3,117 | `out/summary-checked.md`, `b400359` |
| 16:36 | **Planted errors** (SEEDED) | all 3 caught (C6 16→99, C5, C3) | `out/planted/` |
| 16:36–16:37 | **Premortem trigger**, 2 processes | prediction matched; A's notes lost only in the labeled wrong version | `out/premortem/` |
| 16:37 | Stale-write demos, and the injection demo (1 call, constructed posting) | 3 rejections; planted instruction ignored by Claude and stored as data | `out/stale-demo/`, `out/injection/` |

**Claude calls counted against the budget of 40: 16.** That is 2 gate probes (worker B, claims), 12 judgments, 1 claims call and 1 injection call.

Outside the budget (`logs/js4-00`):
- 2 failed review calls;
- 4 manual login probes (3 failed, 1 `PROBE-OK`).

**Seeded vs live:**
- **Live:** day 2, the C1b GETs, and every Claude call.
- **Seeded:** day 1 (a replay of a real saved response from 2026-11-24) and the planted errors.
- **Constructed:** every posting in `tests/`, and the injection posting.
- **Simulations:** none.

## Sign-off — Job-Search Agent 4

**Checked:**
- **The plan came first.** PLAN.md v0 `9184382` and v1 `adc8ed2` were committed before the first run (`246d915`). The gate refuses an uncommitted plan or uncommitted code: `test_js4.TestGate.test_dirty_plan_refused`.
- **Memory rejects stale writes:**
  - `test_memory.TestStore.test_stale_base_is_rejected_and_file_unchanged`
  - `test_memory.TestStore.test_concurrent_writers_only_one_wins`
  - `test_memory.TestApplyObservation.test_older_observation_is_stale`

  These were shown on real memory (`out/stale-demo/output.txt`).
- **A failed board is never "gone":**
  - `test_memory.TestApplyObservation.test_failed_board_marks_unknown_never_gone`
  - `test_memory.TestApplyObservation.test_empty_ok_board_is_not_a_mass_disappearance`
  - `test_memory.TestEquationV1.test_timeout_board_balances`
- **The two-day diff adds up.** The S3 equation is checked on every write; it stopped my first day-1 run.
- **The checks catch what they claim:**
  - real data: 24 of 25 checked (EVIDENCE.md §2);
  - planted errors: 3 of 3 withdrawn (§3);
  - tests: `test_checks.TestChecks.test_c6_catches_42_vs_99`, `test_c5_pay_present_and_planted`, `test_c4_not_stated_is_wrong_when_words_present`.
- **No lost update on the notes:** the premortem trigger (MEMORY.md §6) and `test_memory.TestNotes.test_lost_update_is_prevented`.
- **Posting text stays data:** `test_memory.TestNotes.test_note_schema_is_closed`, `test_injection_text_is_stored_verbatim_as_data`, `test_render_quote_cannot_break_out_of_code_span`, and the injection demo.
- **The Claude probe is a real call:** `test_claude_call.TestCommand.test_probe_fails_on_auth_error_even_with_exit_0`, using the text the CLI really printed on 2026-12-06.

**How:**
- **By hand** (my three checks in my own browser, 2026-12-06 evening, reported to Claude in chat):
  1. **A "gone" posting.** I opened `https://boards-api.greenhouse.io/v1/boards/databricks/jobs/8929038002`, which memory v1 listed as live. It said "Job not found". This confirms one fresh-is-not-true case myself.
  2. **Claude's 4 claims on the shortlisted posting.** I read `databricks.com/…?gh_jid=8910846002`:
     - location: Mountain View / Remote – California, Hub Cities: **yes**;
     - **hybrid**: the page says hybrid. This is the one claim my code could **not** check, so it is checked by me, by hand, not by code;
     - sponsorship: nothing on the page;
     - pay: nothing on the page.

     All 4 matched.
  3. **The planted error.** `out/summary.md` says Notion **16** new, `out/planted/summary-planted.md` says **99**, and `out/planted/planted-results.json` says **withdrawn** ("summary says 99, raw recount 16").
- **By a test written before the code it tests:** `tests/test_memory.py` (`e7edfa5` before `39da73a`; v1 tests `d2130e8` before `000bb59`; the baseline test `9ac8028` before the fix `e18fee1`). **Claude wrote these tests, not me.** The other JS4 tests were written together with their code.
- **By recomputation:**
  - C6 recounts every summary number from the two days' raw JSON, not from memory;
  - the S2→S3 edge counts each board three ways;
  - C1b re-asks the board for 10 postings;
  - I recomputed A's score without the Databricks footer from its matched-word list (MEMORY.md §5).
- **With Claude's help:** Claude Code wrote all the code, tests and first drafts. It ran every command, proposed the options and recommendations I chose from, and ran as worker B, the claims generator and the plan reviewer.

**Not checked:**
1. **The shortlist is one posting, and A's keep on it rests on boilerplate.** Without the Databricks footer, A scores it 4, below the threshold. The JS3 false friend is still unfixed. B's yes rests on body text, so the two agree for different reasons.
2. **Claude's claims were checked on one posting only (4 claims).** The "hybrid" claim has no code check, because Greenhouse has no structured field for it; only my hand reading supports it. The location claim's "Hub Cities: NYC" part has no structured support either.
3. **"Gone" is mostly a listing fact.** 277 of 284 absences were never looked up directly, and the 74 + 11 Ashby absences can't be, because Ashby has no per-posting endpoint. The 3 possible reposts were not opened.
4. **The quote check does not stop an obeyed injection.** Claude ignored the planted instruction in one call. If it had obeyed, its quote was real posting text and would have passed.
5. **Worker A's rejects outside B's sample:** 276 of 286 were never seen by B, so the 10/10 agreement on rejects says nothing about them.
6. **User-level Claude settings** (`~/.claude`) were not excluded from the Claude calls, because `--bare` requires an API key.
7. **Board terms of use:** as in JS2 and JS3, I relied on public, documented endpoints at one request per board per run, plus 10 lookups. I didn't read each site's terms.

**Not claiming:**
- that the agent finds good jobs for Priya. One posting survived, partly because of a footer;
- that "absent from the listing" means the job closed (it is supported for 7 postings);
- that the two workers are independent opinions;
- that my design stops prompt injection inside Claude. It stops posting text from changing memory or notes;
- that anyone but Claude reviewed PLAN.md.

**Signed or withheld:** *(Lavanya R, date — to be filled in by me)*

## Driver's seat

| Part | What Claude should do | What I should do | Why it stays mine | Evidence |
|---|---|---|---|---|
| The plan | draft it; review it adversarially from a fresh context; find counterexamples | decide on every criticism; choose the counterexample that changes the plan | the plan says what my agent may do and when it must stop; a reviewer can find holes, but which risk I accept is my call | PLAN.md §9, §10 |
| Running and checking | run the steps, the checks and the recounts; report every number with its source | read the withdrawn and unchecked claims, and decide whether the summary can be trusted | a check reports a mismatch; deciding what the agent may still claim is a judgment | `out/summary-checked.md` |
| **Which check counts as independent** | propose checks and say how each one fails | **decide which checks I accept as independent of the generator** | Claude can't certify its own independence. A second Claude reading the same posting is not a second opinion, and only I can decide that a structured ATS field or a raw recount is a different enough source to rely on. I also decided to report A and B's agreement as agreement, not proof. | EVIDENCE.md §1, MEMORY.md §5 |
| Memory | keep versions, provenance and the stale-write rule | decide when "absent" may be treated as "closed" | acting on "closed" means I stop considering a job; a listing glitch would cost me an opportunity | MEMORY.md §4 |
| Whether a posting is worth applying to | filter, judge, extract claims, and say "cannot tell" | decide | the trade-off depends on my visa clock, my time and my risk tolerance, which aren't in any posting | `out/summary-checked.md` |

**Where I didn't keep the driver's seat:**
- I picked the premortem from Claude's ideas, so its wording is Claude's.
- I accepted all of Claude's recommendations on the review.
- Claude wrote every test.

FRICTIONAL.md records this.

## Files

- **Documents:** `PLAN.md`, `PREMORTEM.md`, `EVIDENCE.md`, `MEMORY.md`, `SOURCES.md`, `FRICTIONAL.md`, `review/`, `logs/`. `GATE.md` and `FILTER.md` are JS2's and JS3's, unchanged.
- **New JS4 code:**
  - `agent/memory.py`, `js4.py`, `claude_call.py`, `workers.py`, `claims.py`, `checks.py`;
  - `demos/premortem_trigger.py`, `stale_memory.py`, `injection.py`;
  - `prompts/claims-v1.md`; `config/budgets-js4.json`; `config/seed-js4.txt`.
- **Changed JS3 code:** `agent/policy.py` also allows writes to `memory/` and `out/`; `agent/loop.py` can skip JS2's `state/`.
- **Tests:** JS4's `test_memory` (24), `test_js4` (12), `test_claude_call` (7), `test_workers` (11), `test_checks` (6), plus JS3's 150.
- **Evidence:**
  - `runs/`: the 11-24 source, both day-1 attempts, and day 2;
  - `memory/`: versions, notes and diffs;
  - `out/`: judge and claims replies, checks, liveness, planted, premortem, stale-demo and injection.
