# PLAN.md — Job-Search Agent 4: The Plan, the Evidence, and the Memory

Chapters 10–12: planning before acting, tool use and verification, memory
and multiple agents.

**Status of this file.** The first draft was written 2026-11-30 (UTC)
before any JS4 code existed, and committed on its own (`0b3dcf6`). This
version is the same plan after a self-review (section 10), also committed
before any code. Sections 1–5 and 7 below are the **revised** plan. The
draft's text for every changed part is quoted in section 10, so the
before and after are both readable here, not only in `git diff`.

## Starting point (read-only, never modified)

- **JS1** `~/Desktop/js1-contract-and-watch`: the persona `resume.json`
  (Priya Nair, fictional; `visa_sponsorship_needed: true`,
  `location_preference: {current_location: "Boston, MA", open_to_remote: true}`).
- **JS2** `~/Desktop/js2-loop-tools-diff`: `agent.loop.run()` (budgets,
  exits, error policy, repeat rule, removal detection), `agent.permissions`
  (`check_url` host allow-list, `WritePolicy`), `agent.boards` (gitlab,
  stripe on Greenhouse; palantir on Lever).
- **JS3** `~/Desktop/js3-filter-tool-score`: `js3.filter_v110` (FILTER.md
  v1.1.0 = rules 1–3 + rule 4), `js3.postings.load_run`, `js3.grounding`
  (exact-substring standard), `js3.shortlist` (Claude judge,
  `shortlist-v1`).

JS4 imports these modules from their folders (the same way JS3 imported
JS2). It never writes into them. JS2's `run(root=...)` already confines
every write to the root it is given; JS4 passes its own root.

## 1. Steps

Every step lists inputs, outputs, and permissions. Permissions reuse JS2's
model: a host allow-list enforced in `check_url`, and a `WritePolicy`
that confines writes to `evidence/`, `state/`, `logs/` of this project.

JS4 hosts (`js4/permissions.py`):
- `boards-api.greenhouse.io` (gitlab, stripe) — HTTPS only
- `api.lever.co` (palantir) — HTTPS only
- `api.anthropic.com` — for judgment calls only. JS2 removed it from its
  list "until judgment code exists"; JS4 adds it back in the same change
  that wires in the judge, as JS2's GATE.md said to.

Never: apply, email, message, log in. There is no code path for these.

**Only S1 talks to the job boards.** (Revision R1, section 10.)

| # | Step | Inputs | Outputs | Network | Writes |
|---|---|---|---|---|---|
| S1 | **collect** — JS2's `loop.run(["gitlab","stripe","palantir"], root=JS4)` unchanged | JS2 code; `state/<board>_seen.json` (JS2's own state, may be absent on first run) | `logs/run_<stamp>.json`, `evidence/<board>_<stamp>[_pN].json`, updated `state/<board>_seen.json` | greenhouse, lever | evidence/, state/, logs/ (JS2 WritePolicy) |
| S2 | **filter** — `js3.filter_v110.run_filter` over `js3.postings.load_run(run report)` | `logs/run_<stamp>.json` + its evidence files | `logs/filter_<stamp>.json` (one record per posting: bucket, reasons, quotes) | none | logs/ |
| S3 | **tool evidence checks** — the five checks of the Tool Evidence Matrix (EVIDENCE.md). Check 1 runs over **every posting the previous memory lists as live**, against S1's fetch; checks 2–5 run over this run's relevant postings | filter output, run report, raw evidence, `state/memory.json` **as it was before this run (version v)** | `logs/checks_<stamp>.json` (one row per claim: claim, check, result, source file + sha256) | **none** | logs/ |
| S4 | **shortlist judgment** — `js3.shortlist.judge` per relevant posting [key] | relevant postings, resume.json | `logs/shortlist/…` transcripts + `logs/judgment_<stamp>.json` | api.anthropic.com | logs/ |
| S5 | **memory write** — versioned compare-and-swap of `state/memory.json`, expected version v | run report, check results, memory version v | `state/memory.json` (version v+1), every fact labeled with run, check, timestamp | none | state/ |
| S6 | **two-worker notes write** — Worker A (filter record) and Worker B (judge) each write conclusions to `state/notes.json` | filter output (A), judgment output (B) | `state/notes.json` (versioned, same store as S5) | none (B's judgment is S4's output) | state/ |

## 2. Dependency graph

```
             ┌──────────────> S3 checks ─────────────> S5 memory write
             │                  ▲   ▲                     (reads memory v,
S1 collect ──┼──> S2 filter ────┘   │                      writes v+1)
             │        │             │
             │        ├──> S4 judgment [key] ──┐
             │        │                        ├──> S6 notes (A and B)
             │        └────────────────────────┘
             │
 state/memory.json version v (written by the PREVIOUS run's S5) ──> S3
```

Edges: S1→S2, S1→S3, S2→S3, S2→S4, S1→S5, S3→S5, S2→S6, S4→S6, plus the
input edge "memory v (previous run) → S3". (Revision R3 removed the
draft's S3→S4 and S4→S5 edges; section 10.)

**Acyclic:** a topological order exists — S1, S2, S3, S4, S5, S6 — and
every edge goes from earlier to later in it. The only edge into this run
from outside is memory version v, produced by the previous run.

**Acyclic but not runnable — what that would look like, and the specific
trap this plan has to avoid.** A graph can have no cycles and still be
impossible to execute as stated, when a step needs an artifact that only
a later step produces, or needs an artifact *in a state* that an earlier
step has already destroyed. Two concrete versions of this exist here:

1. *Reading the future.* If S3's "new?" or "still live?" check read
   `state/memory.json` as written by S5 of the *same* run, the graph
   would have no cycle (S3 → S5 is a forward edge), but S3 would be
   waiting on a file that does not exist until after it finishes — or, in
   practice, would silently read the previous run's file and believe it
   was this run's.
2. *Reading an input after it was overwritten.* S3 needs the memory's
   pre-run view (version v) to compare against S1's fresh fetch. If S5
   ran before S3, or if anything between S1 and S3 rewrote
   `state/memory.json`, then S3 would compare the fresh fetch against a
   memory that already contains the fresh fetch, and every check would
   pass trivially. The order S3-then-S5 is therefore load-bearing, not
   cosmetic. It is enforced, not just intended: S3 records the version
   it read (v), and S5's compare-and-swap writes only if the file is
   still at v (section 7). If anything else wrote in between, S5 is
   rejected rather than writing a memory whose checks were made against
   a different version.

   The same trap exists one layer down and is why check 2 does **not**
   read JS2's `state/<board>_seen.json`: S1 (JS2's loop) rewrites that
   file during collection, before S3 runs, so by S3 time every fetched id
   is already in it. Check 2 reads `state/memory.json`, which only S5
   writes.

Every artifact each step reads is produced by a step earlier in the
order, or existed before the run started:

| Step | Reads | Produced by |
|---|---|---|
| S2 | `logs/run_<stamp>.json`, evidence | S1 |
| S3 | filter output; evidence; `state/memory.json` version v | S2; S1; previous run's S5 |
| S4 | relevant postings (filter output), resume.json | S2; JS1 (static) |
| S5 | run report, check results, memory version v | S1, S3, previous run's S5 |
| S6 | filter output, judgment output | S2, S4 |

## 3. Evidence on every edge

An edge may be traversed only if its condition holds. Each condition is a
test a stranger can run against the files on disk, implemented in
`js4/edges.py` and checked by the pipeline before the next step starts.

- **S1→S2:** `logs/run_<stamp>.json` exists, parses as JSON, has `exit` in
  {`finished`, `incomplete`, `budget-exhausted`}, and at least one board
  has `board_status == "ok"`; for every ok board, every file in
  `evidence_files` exists and `js3.postings.load_run` reads exactly
  `postings_in_response` postings from it (JS3's `CountMismatch` check);
  the total postings list is non-empty.
- **S1→S3 and S1→S5:** the same evidence files still hash to the sha256
  values S2 recorded.
- **S2→S3, S2→S4, S2→S6:** `logs/filter_<stamp>.json` exists; `relevant +
  rejected + insufficient_data == total`; `total` equals the number of
  postings `load_run` returns for the same run; `filter_version` equals
  `js3.filter_v110.VERSION`.
- **memory v → S3:** either `state/memory.json` is absent (first run:
  every check-2 result is `baseline`, never `new`, JS2's baseline rule),
  or it parses, its `version` is an integer ≥ 1, and S3 records that
  version number in its output.
- **S3→S5:** `logs/checks_<stamp>.json` exists; it records
  `memory_version_read`; every row's `result` is one of that check's
  allowed labels; every `supported` row's quote is an exact substring of
  the posting's text (re-run `js3.grounding.label_claim`).
- **S4→S6:** `logs/judgment_<stamp>.json` exists; every result's status is
  `ok`, `JUDGMENT_INVALID` or `JUDGMENT_ERROR`; or the file records
  `blocked_on_key: true` and zero calls were made.
- **S5 done:** `state/memory.json` parses; its `version` is exactly
  `memory_version_read + 1`; every fact in it has `source.run`,
  `source.check`, `source.at`.

## 4. Stop conditions and refusal paths

Reusing JS2's error-policy pattern: a failure is never retried with the
identical action that just failed; the second action is different.

- **S1 fails** (`exit == "error"`, or no ok board): the run stops; nothing
  downstream runs. JS2's own retry policy (2 retries, 5xx/timeout only)
  is already inside S1 — JS4 does not add a retry around it.
- **An edge condition fails:** the run stops at that edge and writes
  `logs/stopped_<stamp>.json` naming the edge and the failed condition.
  No silent continuation.
- **Live check (check 1) cannot be made** for a board (that board is
  `failed`/`interrupted`/not attempted in S1): there is no second fetch
  and no re-ask. Every remembered posting on that board is recorded
  `cannot_verify` with S1's error. "Cannot verify" is never shown as
  "live", and the memory's previous liveness fact is kept with its old
  timestamp, not refreshed.
- **Grounding check fails** (quote not in posting text): the claim is
  labeled `insufficient`; the claim is not re-asked of the producer. A
  pay summary whose number does not match is labeled `mismatch` and the
  posting text's own numbers are shown next to it.
- **Judgment invalid / error:** reported as unavailable (JS1/JS3
  pattern). No re-ask with the same prompt in the same run.
- **No API key:** S4 records `blocked_on_key` and makes zero calls; S5
  does not depend on S4 and runs normally; S6 runs with Worker B's
  conclusions marked blocked.
- **Stale memory write** (version moved since S3 read it): S5's write is
  rejected (section 7). The different action: S5 does **not** retry the
  same write and does **not** re-run S3 silently. It writes
  `logs/stopped_<stamp>.json` with `stale_write` and both version
  numbers; the run's checks stay in `logs/checks_<stamp>.json` as a
  record of what was checked against version v. (For the notes file in
  S6, where the two workers' contributions are independent of each other,
  the different action is: re-read the newer version and re-apply only
  this worker's own entries, once; a second rejection stops — see
  PREMORTEM.md.)
- **Budget hit:** stop that step, report the budget, do not start further
  checks/judgments.

## 5. Budgets

| Budget | Limit | Enforced where |
|---|---|---|
| Collection (JS2's) | 5 boards, 15 requests, 120 s per collect | JS2 `loop.py`, unchanged |
| `MAX_COLLECT_RUNS_PER_RUN` | 1 (S1 only; no step after it fetches) | `js4/budgets.py` |
| `MAX_CHECKS_PER_RUN` | 5000 check evaluations (check 1 runs over every remembered live posting, ~1,300 today) | `js4/budgets.py` |
| `MAX_JUDGMENT_CALLS_PER_RUN` | 14 Claude calls (**was 10** in commits `0b3dcf6`–`7f62fc5`; raised 2026-11-30 after run 1 found 14 postings with located work-authorization text, FRICTIONAL.md entry 10) | `js4/budgets.py` |
| `MAX_NOTES_STALE_RETRIES` | 1 (S6 only; S5 never retries) | `js4/budgets.py` |

Who can change them: only by editing this table and the constants in
`js4/budgets.py` in the same commit. There is no CLI flag or environment
variable for any budget. A test asserts the constants equal this table.

## 6. Tool Evidence Matrix (summary; full version in EVIDENCE.md)

| Claim | Check | Catches | Why independent of the claim's producer |
|---|---|---|---|
| 1. still live | every posting memory v lists as live is looked up in S1's fetch, which is later in time than memory's fact; absent = `gone` (JS2's removal rule: in the previous fetch, absent from this one) | memory still listing a posting that has been taken down ("fresh is not true") | a new HTTP response, fetched after the fact was remembered — not the run that made the claim |
| 2. new | id not in memory v's seen ids (JS2 repeat rule) | JS2 state reset/corruption calling old postings new, or calling new ones old | different file (`state/memory.json`, written only by S5) from JS2's `state/<board>_seen.json` |
| 3. location/remote | the claimed location string is an exact substring of the posting's content (js3.grounding) | metadata/summary location the body text does not support | the claim comes from ATS metadata or a model summary; the check reads the posting body |
| 4. work authorization | locate sponsorship/authorization sentences in the text; supported if quoted text exists, else `insufficient` | a "sponsors visas" claim with nothing behind it | reads the posting text, not the claim |
| 5. pay | every number in the pay summary appears in the posting's text, digit for digit | a summary that changed a number | re-reads raw evidence from disk |

## 7. Memory with a revision rule

`state/memory.json` builds on JS2's state format: per board `seen_ids`,
`last_fetch_ids`, `runs[]`. Added:

- `version`: an integer, incremented on every successful write.
- **Stale-write rejection:** every write carries `expected_version` (the
  version it read). If the file's current version differs, the write
  raises `StaleWrite` and the file is unchanged. Never merged, never
  overwritten.
- **The compare and the replace are one atomic step** (revision R2,
  section 10). Both happen while holding an exclusive `fcntl.flock` on
  `state/.memory.json.lock` (one lock file per store). The file is read,
  its version compared, and the new content `os.replace`d into place
  inside the lock; the lock is released only after the replace. Readers
  that intend to write must read the version they will pass as
  `expected_version` — the lock does not make a stale read fresh, it
  makes the check-then-write impossible to interleave.
- **Provenance:** every remembered fact (a seen id, a liveness result, a
  check result) carries `source: {run, check, at, evidence_file}`.

## 8. Two workers, one notes file

`state/notes.json`, same versioned store. Worker A = `js3.filter_v110`
(a record). Worker B = `js3.shortlist.judge` (a judgment; blocked on key
overnight). Independence is discussed honestly in NOTES-INDEPENDENCE.md.
A premortem (PREMORTEM.md) is committed before any code that triggers the
predicted failure.

## 9. What is out of scope tonight

No Claude API calls (no key). Every [key] step is built, tested offline
with fakes, and marked blocked-on-key with the exact command to run.

## 10. SELF-REVIEW

**Reviewer:** Claude (Claude Code, model `claude-opus-5-5`), acting as this
plan's first reviewer, as the assignment allows. Same session that wrote
the draft, so this is not an independent review; it is a second, adversarial
read by the author. Om has not reviewed this plan yet.

**Reviewed:** the first draft, commit `0b3dcf6`, 2026-11-30 (UTC).
**Revised:** 2026-11-30 (UTC), this commit, still before any code.

### R1 (the substantive one): check 1 could never fail where the draft put it

**The problem.** The draft placed the "still live" check in S3 as a fresh
re-fetch, run over *this run's relevant postings*:

> S3 | **tool evidence checks** — the five checks … on each relevant
> posting | … | greenhouse, lever (live re-fetch only) | logs/, evidence/

> 1. still live | re-fetch the board later; id in the new fetch (JS2
> removal detection) | a posting removed since collection | a new HTTP
> response, later in time, not the run that made the claim

with a budget row `MAX_LIVE_CHECK_RUNS_PER_RUN | 1 re-fetch run`.

Walking that through as a stranger would: a "relevant posting" in S3 is,
by construction, one that S1 fetched a few seconds earlier in the same
run. Re-fetching it seconds later tests "was it there ten seconds ago and
is it there now". That check passes for essentially every posting, every
time. **A check that cannot realistically fail is not evidence.** It would
have produced hundreds of green "live" rows and caught nothing.

Worse, the real claim the agent makes about liveness is not about
postings it just fetched. It is about postings it *remembers*: memory
says "posting X is live" with a timestamp from an earlier run, and the
agent would keep presenting X. That is exactly the "fresh is not true"
failure Chapter 12 asks for, and in the draft nothing checked it,
because the check ran over the wrong set.

The draft also had two side effects I had not noticed until walking it
through: the re-fetch would be a second `agent.loop.run()`, which (a)
rewrites JS2's `state/<board>_seen.json` a second time inside one run,
so the *next* run's JS2 "new" list would be computed against the
re-fetch rather than the collect, and (b) writes a second
`logs/run_<stamp>.json`, so "the run" no longer names one file.

**The change.**
- Check 1 now runs over **every posting that memory version v lists as
  live**, and its "re-fetch" is S1 itself, which is later in time than
  every fact in memory v. Absent from S1's fetch → `gone` (JS2's removal
  rule: in the previous successful fetch, absent from this one). Board
  not ok in S1 → `cannot_verify`.
- S3 has **no network access**. Only S1 talks to the boards
  (`MAX_COLLECT_RUNS_PER_RUN = 1`). `MAX_LIVE_CHECK_RUNS_PER_RUN` is
  gone.
- Because check 1 now covers ~1,300 remembered postings rather than a
  handful of relevant ones, `MAX_CHECKS_PER_RUN` went from 200 to 5000.
  The draft's 200 would have been exhausted by check 1 alone on the
  first real second run.
- Section 2 now states the ordering constraint this creates (S3 must
  read memory v before S5 writes v+1) and how it is enforced.

**What this costs.** Check 1 can only be as recent as the latest collect;
it cannot tell whether a posting was removed in the minutes since S1. That
limit is stated, not hidden.

### R2: the stale-write rule, as drafted, was not atomic

**The problem.** The draft said:

> every write carries `expected_version` (the version it read). If the
> file's current version differs, the write raises `StaleWrite` and the
> file is unchanged.

and stopped there. Implemented literally — read the file, compare the
version, then `os.replace` the new file in — this is a check-then-act
race. Two processes can both read version 5, both pass the comparison,
and both replace; the second silently wins. S6 runs two workers against
one file, which is precisely when this happens. The draft's rule would
have been true in a single-process unit test and false in the one place
it matters.

**The change.** Section 7 now requires the read, the compare and the
replace to happen inside one exclusive `fcntl.flock` on a per-store lock
file in `state/`. The Step 3 test must construct the race (a write
between another writer's read and its write) and show the rejection; a
cross-process trigger of the same race belongs to Step 4's premortem.

### R3: false dependencies on the judgment step

**The problem.** The draft's graph was a straight line
`S3 → S4 → S5 → S6`, with an S4→S5 edge condition. Nothing in S5 (memory)
reads S4's output, and nothing in S4 needs S3's. The line made memory
writes depend on the Claude API: with no key, or an API outage, the
draft's own edge rules would block the memory write, even though section
4 of the same draft said "S5/S6 still run with Worker B's slot marked
blocked". The draft contradicted itself.

**The change.** Edges are now the real data dependencies: S4 depends only
on S2; S5 on S1, S3 and memory v; S6 on S2 and S4. Section 4 no longer
retries a stale S5 write (the draft re-ran "recompute on top of the newer
version", which would silently re-do S3 against a version S3 never
checked); it stops and records both versions instead.

### Not changed, noted

- Check 4 (work authorization) can only locate text mechanically; whether
  "we cannot sponsor" supports or contradicts a claim needs reading. The
  plan marks that part blocked-on-key rather than pretending a regex can
  interpret negation.
- JS3's `filter_v110.VERSION` string is `"1.1.0-candidate"`, although
  FILTER.md's 2026-11-22 amendment promoted it to v1.1.0. JS4 uses the
  module unchanged and records the string the module reports. Recorded
  in FRICTIONAL.md, not fixed (JS3 is read-only).
