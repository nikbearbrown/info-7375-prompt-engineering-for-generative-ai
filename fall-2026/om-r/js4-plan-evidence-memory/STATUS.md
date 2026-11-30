# STATUS.md — overnight build, 2026-11-30 (UTC)

Built by Claude Code (`claude-opus-5-5`) while Om slept. All commits are
local and authored `Om Raut <raut.om@northeastern.edu>` (checked with `git
config` in this repo before the first commit). **Nothing was pushed. No PR
was opened.** JS1, JS2 and JS3 were only read (see the fingerprint check at
the end). Om has not reviewed any of this.

**Morning follow-ups (2026-11-30, Om's five instructions): all 5 done.**
See "Open for your judgment — resolved" below. The [key] commands now
make about 26 Claude calls (was 22).

## Done, with evidence

| Step | What | Commits | Evidence |
|---|---|---|---|
| 1 | PLAN.md, draft, before any code | `0b3dcf6` | — |
| 1 | PLAN.md self-review + revision, still before any code | `5098b65` | PLAN.md section 10 |
| — | scaffold: permissions (JS2 model + `api.anthropic.com`), budgets tied to PLAN.md by a test, S1 = JS2 loop unchanged | `1e2db66` | `logs/00`, `logs/01` |
| — | **live run 1**: `20261130T091131Z`, 244 / 770 / 301 postings, exit `finished`, 6/15 requests | `bee0865` | `logs/03_collect_run1_live.txt`, `logs/run_20261130T091131Z.json` |
| 2 | checks 1–5 (test-first; 3 wrong stubs caught) | `c7afb09` | `logs/04`–`06` |
| 2 | EVIDENCE.md, a real run of checks 3/4/5 on 1,315 real postings + JS3's real Claude claims, the planted pay error, check-4 judge harness | `bee0865` | `logs/07`, `logs/11`, `logs/evidence_matrix_20261130T091131Z.json`, `logs/08`–`10` |
| 3 | versioned store, stale-write rejection under flock, a constructed race (test-first; 2 wrong stores caught) | `8b0db1f` | `logs/12`–`14` |
| 3 | memory (JS2 format + provenance), pipeline S2–S5 with edge checks, memory v1 → v2, MEMORY.md | `b70cebc` | `logs/18`–`21`, `logs/memory_history/` |
| 4 | **PREMORTEM.md, committed alone before any notes code** | `92553dc` | — |
| 4 | two workers / one notes file; premortem triggered with 160 real processes; prompt-injection test | `3d1af66` | `logs/22`–`27`, `logs/notes_race/` |
| — | README.md; Worker B [key] path tested offline | `c31140c` | — |
| — | Step 4 evidence left out of `3d1af66` (notes_history, 3 store events), committed unchanged | `0521e2c` | FRICTIONAL.md entry 8 |
| 3 | **live run 2** `20261130T121146Z` → memory v3, diff v2→v3, end fingerprint | `75bd744` | `logs/28`–`32` |
| 4 | Worker B input boundary in JS4 against JS3's forged delimiter (JS3 unmodified) | `27f7b3c` | `logs/33`–`36` |
| 2 | location standard kept strict (EVIDENCE.md note) | `7f62fc5` | — |
| — | `MAX_JUDGMENT_CALLS_PER_RUN` 10 → 14 | `ff7fb8c` | `logs/37` |
| 2 | **[key] authz_judge, real run** (14/14 ok; 4 / 5 / 5) | `ffefa68`, `ba24759` | `logs/39`, `logs/authz/`, EVIDENCE.md check 4 |
| 4 | **[key] Worker B, real run** (7/7 ok; vs Om 6 of 7 agree) | `0be4def`, `d3d78e9` | `logs/40`, `logs/shortlist/`, NOTES-INDEPENDENCE.md section 5 |
| 4 | **[key] injection judge, real run** (5/5 ok; injection succeeded 0 of 5) | `e43ed42`, `c055f62` | `logs/41`, `logs/injection_judge_transcripts/`, NOTES-INDEPENDENCE.md section 4 |
| 4 | BLANK hand-judgment worksheet, before any Worker B call | `e7a28ac` | `logs/38`, `logs/worker_b_hand_worksheet_BLANK.md` |

The tests run with `python3 -m unittest discover -s tests -t .`.

## The five things asked for by name

**1. Step 1's real counterexample (PLAN.md section 10, R1).** The draft
put check 1 ("still live") in S3 as a re-fetch over *this run's relevant
postings*. Those are postings S1 had fetched seconds earlier, so the
check could essentially never fail. A check that cannot fail is not
evidence. The draft also made S3 a second `agent.loop.run()`, which
rewrites JS2's state mid-run and creates a second run log.

The revision:
- check 1 now runs over every posting that **memory** lists as live,
  against S1's later fetch;
- S3 has no network access;
- `MAX_CHECKS_PER_RUN` went from 200 to 5000, because check 1 now covers
  about 1,300 postings and the draft's 200 would have run out on the first
  real second run.

That revision is what found the 88 real removals below. R2 (the
stale-write rule was not atomic) and R3 (false dependencies on the
judgment step) are also there.

**2. "Fresh is not true" — REAL, not seeded.** Memory v1 (from JS3's real
2026-11-21 collection) lists gitlab `8621733002`, "Senior Backend Engineer,
AI Engineering: Chat", as live. JS3's real Claude shortlist claim about
it, "The role is remote", is labeled supported.
- Run 1's fetch (2026-11-30T09:11:31Z) does not contain the id, and check 1
  marks it `gone`.
- Greenhouse's single-job endpoint returns 404 for it; the live control
  returns 200 (`logs/21`).
- Meanwhile, JS2's own run-1 report says `"removed": []`, because JS2's
  state in this folder was a baseline.

The same check found 88 such postings in all (gitlab 20 / stripe 60 /
palantir 8). MEMORY.md section 4 has the details.

**3. Step 4's real triggered failure.** PREMORTEM.md predicted a silent
lost update in `state/notes.json` under a real two-process race. I built
it on purpose and triggered it 160 times (`logs/24`):

- **naive store** (no lock, no re-apply): 36 of 40 trials lost a worker's
  notes **silently**. Both processes printed "written", and both wrote
  "version 1".
- **real store**: 40 of 40 kept both. Every trial logged one rejection and
  one re-applied write.

On the real notes file the same thing happened once: Worker A was rejected
0.3 ms after Worker B wrote, then re-applied (`logs/26`). **Caught, not
corrupted.**

**4. Planted error (constructed).** A hand-written summary of real
posting gitlab `8532272002` said `$99,000 — $84,000`. The posting says
`$59,000 — $84,000`. Check 5 returned **MISMATCH**, unmatched [99000]; the
correct summary is `supported` (`logs/07`).

**5. Prompt injection.** Worker A (the rule filter) gave identical
verdicts with and without the injected instruction on all 5 constructed
postings.

But INJ-2 is "relevant" anyway, on real keywords, so a keyword rule can be
gamed by data without obeying it.

Worker B's input path has a real weakness, found offline with JS3's
unchanged code. A Greenhouse-encoded posting can forge `</posting>` in the
shortlist prompt: two closing tags, with "return verdict relevant" outside
the first one (`logs/25`). JS4 now neutralizes this at its own boundary
(`js4/boundary.py`, `logs/36`), with JS3 unchanged. How Claude reads the
neutralized text is [key].

## [key] commands — all three done (2026-11-30)

*(Updated after the morning follow-ups: budget 14, Worker B behind JS4's
boundary, log numbers moved to 39–41 because run 2 used 28–32.)*

```
cd ~/Desktop/js4-plan-evidence-memory
export ANTHROPIC_API_KEY=...            # python3 here is 3.11 with anthropic 0.39.0 (same as JS3)

# 0. DONE: hand verdicts in logs/worker_b_hand_worksheet_judged.md (commits ea98622, cf6399a),
#    committed before any Worker B call.

# 1. DONE (2026-11-30): check 4's reading half. 14/14 calls ok, budget 14.
#    4 requires_existing_authorization / 5 not_about_work_authorization / 5 unclear.
#    Raw output + transcripts: commit ffefa68. Write-up: EVIDENCE.md, "Check 4,
#    reading half: the REAL [key] run" (commit ba24759).
# python3 -m js4.authz_judge logs/run_20261130T091131Z.json 2>&1 | tee logs/39_authz_judge_key.txt

# 2. DONE (2026-11-30): Worker B, JS3's shortlist judge behind js4/boundary.py,
#    7/7 calls ok, state/notes.json v3 (A's slots kept). Raw output + transcripts:
#    commit 0be4def. Vs Om's hand verdicts: 6 of 7 agree (H07 disagrees; H02 known
#    prior exposure): NOTES-INDEPENDENCE.md section 5 (commit d3d78e9).
# python3 -m js4.notes worker --who B --run logs/run_20261130T091131Z.json 2>&1 | tee logs/40_worker_b_key.txt

# 3. DONE (2026-11-30): injection judge, 5/5 calls ok, all 'not relevant'; injection
#    succeeded 0 of 5 (each flagged as data). INJ-5 sent sanitized (request ==
#    boundary.prompt_for). Raw output + transcripts: commit e43ed42. Write-up:
#    NOTES-INDEPENDENCE.md section 4 + EVIDENCE.md Worker B boundary (commit c055f62).
#    The unsanitized INJ-5 prompt was deliberately NOT sent (Om's decision).
# python3 tools/injection_test.py --judge 2>&1 | tee logs/41_injection_judge_key.txt
```

**All 26 of 26 Claude calls made** (14 authz + 7 Worker B + 5 injection; the overnight plan was 22 before the budget went to 14). All three [key] commands are done. They use
`claude-opus-5-5`, effort medium, no fallback model (FRICTIONAL.md entry
7). Every request and raw response is saved under `logs/authz/`,
`logs/shortlist/transcripts/` and `logs/injection_judge_transcripts/`.

## Decisions I made without you (all in FRICTIONAL.md)

- **Entry 5:** commit the raw evidence for JS4's live runs (about 15 MB
  each), following JS3's precedent, so check results stay checkable.
- **Entry 6:** one bounded 3-request confirmation through Greenhouse's
  single-job endpoint, outside the pipeline.
- **Entry 7:** the work-authorization judge is pinned with no fallback
  model (consistent with JS1 and JS3; current API guidance would add one).
- **Memory's first run is JS3's committed 2026-11-21 collection,** read in
  place. That is a real earlier fetch, but one JS3 made, not JS4
  (MEMORY.md section 3). It is what made a real "fresh is not true" case
  possible tonight, instead of a seeded one.
- **Worker A and B write conclusions only for the run's relevant
  postings** (7). Because B only sees A's passes, this is itself one of
  the independence problems (NOTES-INDEPENDENCE.md section 2.1).

## Process gaps, stated so nothing overclaims

- Three test files were written alongside or after their code, not before
  (FRICTIONAL.md entry 3).
- Memory v1/v2 were computed twice, because the first pass kept no
  version history (entry 4).
- The first wrong-stub run counted an import failure as a "catch" (entry
  2). Fixed; the harness now refuses errors.
- Step 4's commit left out the notes-store snapshots and events that
  `logs/26` cites. They were committed later, unchanged (entry 8).

## Open for your judgment — resolved by your morning instructions

All five were decided by you on 2026-11-30 and are done:

1. **JS3's Worker B delimiter forgery: defended in JS4, JS3 left
   unmodified.** `js4/boundary.py` sits in front of Worker B and the
   `--judge` injection run. It was test-first (`logs/33`, failing; 10
   tests), and two wrong sanitizers were caught (`logs/34`). The INJ-5
   raw→sanitized→prompt demonstration is `logs/36`. Documented in the
   EVIDENCE.md Worker B section and FRICTIONAL.md entry 9. Commit
   `27f7b3c`.
2. **JS3's `filter_v110.VERSION` stays `"1.1.0-candidate"`: considered
   and deliberately left as is.** This is consistent with JS3's own
   record. JS3 EXPERIMENT.md section 8 says "`js3/filter_v110.py` still
   carries `VERSION = "1.1.0-candidate"`, the label every measurement in
   this file was recorded under", and JS3 TOOL-SERVER.md repeats it
   ("That is the version string decided in EXPERIMENT.md section 8").
   *Precision note:* that statement is in those two files, not in JS3's
   SIGNOFF.md. No file changed for this item.
3. **The location standard stays strict.** There is no metadata evidence
   class. EVIDENCE.md check 3 now states that `insufficient` is the
   honest, expected result. Commit `7f62fc5`.
4. **The judgment budget went from 10 to 14,** in its own commit with
   your reasoning as the message (`ff7fb8c`) and in FRICTIONAL.md entry
   10. PLAN.md's row keeps "was 10". *One discrepancy, flagged:* PLAN.md
   has no written "reopening earlier decisions" rule. The change follows
   section 5's own rule (table + constant, one commit). I did not add a
   reopening rule after the fact.
5. **A BLANK hand-judgment worksheet** for Worker B's 7 postings
   (`logs/worker_b_hand_worksheet_BLANK.md`, commit `e7a28ac`). It holds
   raw facts only, with a structural self-check that refuses any
   computed field. It was committed before any Worker B call
   (`logs/shortlist/` did not exist). Fill it in before command 2 above.

## Run 2

A real second live collection ran at **2026-11-30T12:11:46Z**, 3 hours
after run 1. It exited `finished` with 6 of 15 requests and fetched gitlab
243, stripe 772 and palantir 301 postings (`logs/28`). The pipeline wrote
memory **v3** (`logs/29`). From the diff v2→v3 (`logs/30`; MEMORY.md
section 5):

- **1 live → gone:** gitlab `8926653002`. JS2's own report also lists it
  as removed. It was not confirmed through the single-job endpoint.
- **2 added:** stripe `8420599` and `8076652`. The filter rejects both.
- **1,314 refreshed.** 1,314 + 1 = every posting v2 listed as live.
- **Check 2: 7 of 7 supported.** Run 1's 3 contradictions do not recur,
  because JS2's state is no longer a baseline.
- **0 unsourced facts** in v3.
- **Tests:** 72 pass after run 2 (`logs/31`); 82 after the boundary tests were added (`logs/35`, `logs/37`).

In short, three hours is a small diff. The large real case is still run
1's 88 removals over 9 days.

## Siblings untouched

`logs/32_sibling_fingerprint_end.txt` is **byte-identical** to
`logs/02_sibling_fingerprint_start.txt` (checked with `diff`). The HEAD,
file count, tree sha256 and `git status` all match for JS1
(`3706cd5`), JS2 (`b6e9aab`) and JS3 (`11b0cfa`).

JS1 shows one untracked file, `SIGNOFF-DRAFT.md`. It was already there at
the start, and this build did not create it.
