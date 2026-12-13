<!--
Section 0 is Shreyash Yadav's own words and choices, recorded in the Claude Code session on 2026-11-30.
Everything else was drafted by Claude Code from those answers, from the brief, from Chapters 10-12 and
from the review in section 12, and is marked as drafted. Version 1 is kept unchanged in
plan/PLAN-v1.md (commit ef600c73). Text that version 2 changed is marked "(v2, F<n>)", where F<n> is
the review finding that caused the change.
-->

# PLAN — Job-Search Agent 4

**Version 2, after review.** v1 was written 2026-11-30, 15:16–15:21 EST, before any JS4 code or run.
v2 was written 15:42–15:44 EST, after Claude's review and Shreyash's decisions on it, and still before
any JS4 code or run.

**Approval:**
- **v2 is approved.** Shreyash chose "Approve v2" in a dialog, answered between 15:45 and 17:05 EST.
  Claude Code wrote `plan/APPROVED.json` from that answer: his words, the time, and the sha256 of
  Appendix A and of the budget table, the two parts P0 checks before every run (v2, F11).
- **v2.1 and v2.2 change only the text** (section 13). Shreyash approved both in the session at 19:15
  EST. His words:

  > If you agree after reading section 13:
  > I approve PLAN v2.1 and v2.2 because the changes are only in the text and do not change how the watchers run.

  *Claude Code's note:* the plan's executable part (Appendix A and the budget table) did not change,
  so `plan/APPROVED.json` still matches. The code that runs the watchers did change in `469f417`, the
  review fixes, and v2.2's text records those changes.

  **His corrected reason**, given on 2026-12-06 at 20:13 EST. A grading run had pointed out that the
  reason above conflicts with the note. The first reason stays above as given. His words:

  > I approve PLAN v2.2 because it records the problems found during the later review and the fixes made to the code. The code changed to follow the original plan, but the approved step order and budgets stayed the same. I accept these changes because they make the checks stronger without giving the agent extra permissions.
- **What ran before he approved v2.1:** the three check changes logged in v2.1 were made after smoke
  run 1 and were already in the code when Day 1 and Day 2 ran.

**What a run does** (drafted). The run has two watchers: A reads two Greenhouse boards, and B reads
two Lever boards and one Ashby board.

1. Each watcher collects its boards with the JS2 loop.
2. It reads the shared notes and finds what changed since they were written.
3. It filters with Shreyash's filter v1.1 and writes down the claims Alex would rely on for each kept
   posting.
4. It checks each claim against the source.
5. It proposes a new version of the notes. A versioned, create-only store inside `runs/` refuses any
   proposal built on an old version.

Last, one report states only the checked claims, and a separate check recomputes every number in the
report from the saved bytes.

## 0. Shreyash's decisions

**The plan decisions, in his words.** The questions were Claude Code's, and each offered a default.
Appendix B quotes those defaults word for word. These answers were received at 15:16 EST:

> 1. Two watchers: OK. Both watchers will handle different boards but share the same notes file.
>
> 2. Budgets: OK. Only I can change the limits in PLAN.md, not the agent.
>
> 3. Stop and refusal: OK. If something fails or reaches its limit, the agent should stop instead of giving wrong information.
>
> 4. Revision rule: OK. Each watcher should update only its own board data and save the source, time and SHA-256 hash.
>
> 5. Premortem: I think both watchers might read the notes at the same time. One might overwrite the other's changes. I want to test if the system prevents this and saves both updates.
>
> 6. Review and days: OK. I will review Claude's feedback and decide what to change. Day 1 will use November 25 data, Day 2 will be live today, and Day 3 tomorrow if I have time.

**The review decisions.** Shreyash chose these in a four-question dialog. Claude Code wrote the
options, and he picked each recommended one. The dialog opened at about 15:27 EST; the session clock
read 15:41:51 EST when Claude Code read his answers.

1. **"Accept all 12"** of the review's findings (section 12 lists each one and how it was checked).
2. **The notes live "Inside runs/"**, as `runs/memory/`, so GATE.md section 6 ("Paths outside runs/
   should be rejected") stays exactly as written.
3. **"300 s per watcher; PLAN.md rules":**
   - each watcher gets at most 300 seconds in all, lookups included;
   - a dated row in GATE.md says that from JS4 on, budgets change only in PLAN.md.
4. **The counterexample named in section 12 is "F1: seeded day can't run".**

**Where this draft is stricter than a default he accepted** (drafted). The default for decision 3
said that after a rejected stale write, the watcher "re-reads the notes and re-applies its changes
once". Chapter 12 gives "retry automatically at the fresh version" as a wrong version, because it is
last-writer-wins in disguise. So the second attempt here is conditional:

- The watcher re-reads and records what changed.
- If none of the changes touches a fact it wants to change, it proposes again.
- Otherwise it withdraws, and the decision goes to Shreyash (refusal R3).

He accepted this as part of "Accept all 12" and approved v2 (see the heading).

## 1. Objective: three framings, one chosen (drafted)

| | Framing | What it leaves out |
|---|---|---|
| 1 | **Coverage:** show Alex every posting on the watched boards that passes the filter, every day. | Whether what the report says is still true on the day it is read. |
| 2 | **Evidence:** show Alex only claims that were checked against the source on the day of the report, and say plainly which were not checked. | Postings whose claims cannot be checked: Ashby has no single-posting endpoint, and some facts appear in no sentence. It is also slower, and fewer postings reach Alex. |
| 3 | **Memory:** keep a correct, versioned record of what each board listed and when, across days and across both watchers. | The fit judgment entirely. |

**Chosen: framing 2, built on framing 3**, because the evidence needs the memory. This follows
Shreyash's decision 3: "the agent should stop instead of giving wrong information". It leaves out
Alex's interest in seeing every possible match, and anything the boards do not publish. Shreyash
confirms the choice when he approves.

## 2. Inputs, scope, tools and starting point (drafted)

**Starting point** (v2, gap list):
- **The base:** Shreyash's JS3 agent, copied unchanged from `4e40a2b` in `137aa4b`.
- **The Lectern:** its `collectors/monitor.py` was read. Its rule is "closed only after missing from
  TWO consecutive trusted runs", which the "gone" rule in section 8 follows. No code was copied.
- **The Reallocation Engine:** not used.

**Language and toolchain** (v2, gap list):
- **Code:** Python 3.14.6, standard library only, nothing to install, tested with `unittest`.
- **Review only:** the Claude Code CLI 2.1.332 was used for the plan review. No language model runs
  inside the agent.

**Inputs:**
- `boards.json`: the six boards from GATE.md.
- `persona/alex_morgan.json`: fictional.
- `filter-v1.1.json`: Shreyash's FILTER.md v1.1.
- `runs/20261125T220655Z/`: the responses JS3 saved live on 2026-11-25, each with the sha256 its
  trace recorded.
- A replay map, `seed/replay-map-20261125.json`, which points each list URL at one of those files
  (v2, F8).
- The live boards on 2026-11-30, and on 2026-12-01 if Shreyash runs day 3.
- The shared notes, `runs/memory/` (v2, F4).

**Scope:**
- **Allowed:**
  - HTTPS GET requests to the three board APIs: the list endpoints, as in JS2, and the
    single-posting endpoints of Greenhouse and Lever;
  - writes inside `runs/` only. The shared notes are in `runs/memory/` (v2, F4).
- **Never:** applying, emailing, messaging, logging in, any other host, any other HTTP method, or a
  write outside `runs/`.

**Tools** (v2, F4; v1 said wrongly that `jsagent/` would change only in its policy paths):
- **`jsagent/`, unchanged:** the JS2 loop, transport, permission policy and independent run check.
  The inherited `Files` policy cannot do what the notes need. Its write is a check-then-act sequence
  (`exists()`, then `write_bytes`), and what it remembers having created is known only inside one
  process.
- **New in JS4:**
  - `js4/store.py`, the notes store: a temporary file plus `os.link`, inside `runs/memory/` only;
  - `js4/lookup.py`, the single-posting requests, with its own allow-list for those two paths. List
    requests still go through `jsagent.policy`.
- **`js3/filtering.py`**, unchanged: the filter.
- **Everything else in `js4/`**, written after this plan is approved.

## 3. The steps (drafted)

A *watcher step* runs once for A and once for B, in two separate operating-system processes. The
other steps run once per run, in the parent process.

| Step | Runs | Inputs | Outputs | Permissions (v2, F4) |
|---|---|---|---|---|
| **P0 check-plan** | per run | Appendix A, the budget table, `plan/APPROVED.json`, `boards.json`, the replay map for a SEEDED run | `runs/<run>/plan-check.json` | read the project; write `runs/` |
| **P2 collect** | per watcher | the watcher's boards and budget share; the transport (live, or replay for a SEEDED run) | the JS2 loop's raw files, `trace.jsonl` and `summary.json` in `runs/<run>/<W>/collect/`. That folder is the loop's own runs root, new for each run, so the loop's own state stays there (v2, F3). | read the project (the replay map and saved files); GET list endpoints; write `runs/` |
| **P1 read-notes**, after P2 (v2, F9) | per watcher | every `runs/memory/notes-vNNNN.json` | `runs/<run>/<W>/notes-read.json`: the newest version N and its sha256; every version checked (E2) | read the project; write `runs/` |
| **P3 diff** | per watcher | P2's raw files; notes vN | `observations.json`. Per board: `ok`, `failed`, `empty` or `suspect`. Per posting: `listed`, `new`, `not-listed` with its miss count, or `no-observation`. | read; write `runs/` |
| **P4 filter** | per watcher | the postings listed today; `filter-v1.1.json`; the persona | `filter.jsonl`: each posting's verdict, with quotes | read; write `runs/` |
| **P5 claims** | per watcher | P4's kept postings; P3; the raw postings | `claims.json`: every claim Alex would rely on (section 9), each with its producing route, quotes and source | read; write `runs/` |
| **P6 lookup** | per watcher, LIVE runs only | P3's `not-listed` postings first, then P5's kept postings (v2, F7) | `lookups.jsonl`, and each answer's body | read the project; GET single-posting endpoints (Greenhouse, Lever); write `runs/` |
| **P7 verify** | per watcher | P5; P6, which is absent in a SEEDED run; P2's raw files and trace | `verified.json`: each claim `verified`, `failed` or `not-checked`, with the check's name and its evidence | read; write `runs/` |
| **P8 write-notes** | per watcher | P1's N; P3; P6; P7 | `runs/memory/notes-v(N+1).json`, created only if no v(N+1) exists; a record in `runs/memory/attempts/`; `runs/<run>/<W>/write-1.json` | read the project; create files in `runs/memory/` and `runs/`; never overwrite or delete |
| **P8b rewrite-notes** | per watcher, only after P8 was rejected as stale | the newest version M; P3, P6 and P7 | `notes-v(M+1).json`, or a withdrawal or second rejection recorded in `write-2.json` | as P8 |
| **P9 report** | per run, once both watchers have **ended** | the newest notes; each watcher's `verified.json` and step log | `runs/<run>/report.json` and `report.md` | read; write `runs/` |
| **P10 check-report** | per run | P9; the traces, raw files, lookups and notes | `runs/<run>/check-report.json` (exit 1 on any mismatch) | read; write `runs/` |

A watcher has *ended* when it has finished P8 or P8b, has withdrawn, or has stopped.

## 4. Dependencies, and whether the order is executable (drafted)

```text
P0 check-plan ─┬─> A.P2 collect ─┬─> A.P1 read-notes ─> A.P3 diff ─┬─> A.P5 claims ─> A.P6 lookup ─> A.P7 verify ─> A.P8 write ─(stale)─> A.P8b rewrite
               │                 └─> A.P4 filter ──────────────────┘     (P3 also feeds P6 and P8; P1 feeds P3 and P8)
               └─> B.P2 collect ─> ... (the same chain for watcher B)
A ended + B ended ──> P9 report ──> P10 check-report
```

The needs, exactly as the code reads them, are in Appendix A.

**Acyclic: yes.** One topological order:
P0, A.P2, B.P2, A.P1, B.P1, A.P3, A.P4, B.P3, B.P4, A.P5, B.P5, A.P6, B.P6, A.P7, B.P7, A.P8,
B.P8, A.P8b, B.P8b, P9, P10. The second attempt after a stale write is its own step (P8b), so there
is no edge back to P1. P0 rejects a plan whose needs contain a cycle.

**Executable: acyclic is not enough.** P0 refuses the run unless all of these hold.

1. **Every step can start in both modes, LIVE and SEEDED** (v2, F1). P0 walks the order once with
   P6 done (LIVE) and once with P6 skipped (SEEDED), and fails if any step can never start.
   - A need is met when the step it names is `done`.
   - A need on a step that is `skipped` because it is LIVE-only, or because its `only_if` is false,
     is also met. The skipped step's outputs are then absent, and its dependents record what is
     missing (for P6: claims `not-checked (seeded)`).
   - P9's join is met by any final state.
   - v1's rule ("needs must be done") would have left a SEEDED day 1 with no P7 and no P8 at all,
     and P9 waiting forever. That is the counterexample in section 12.
2. **Every input exists before its step.**
   - The notes need a version 0 before the first run. `python3 -m js4 init` creates an empty v0,
     once. Without it the run stops in P0.
   - A SEEDED run needs its replay map, and every file in the map must hash to the sha256 that the
     2026-11-25 `trace.jsonl` recorded for that URL. Otherwise the run stops in P0 (v2, F8). The new
     run's own trace cannot show this, because it hashes whatever bytes the replay served.
3. **Every permission a step needs is granted**, and each step's grants in Appendix A list
   everything the step touches (v2, F4).
   - P6 needs Greenhouse `/v1/boards/{token}/jobs/{id}` and Lever `/v0/postings/{site}/{id}`.
     `js4/lookup.py` allows only those two patterns, on those two hosts.
   - Ashby's public API has no single-posting endpoint, so an Ashby posting's "still listed" claim
     has only the list behind it.
4. **The budgets cover the smallest run.**
   - The smallest run makes 6 list requests (2 for A, 4 for B). GATE.md allows one retry per board,
     which can at most double that: A ≤ 4 and B ≤ 8, for a total of 12.
   - Lookups are capped per watcher (A 12, B 13), and 3 of each are reserved for `not-listed`
     postings (v2, F7).
   - Each watcher has 300 seconds in all (v2, F9). Each lookup's timeout is the smaller of 10 seconds
     and the time left.
   - A watcher that runs out records the claims it has not checked as `not-checked`, and defers.
5. **Ready together is not safe together.** A.P8 and B.P8 have no edge between them, but they write
   the same store. The order is executable only because:
   - creating version N+1 is one atomic operation: the check that it does not exist and the write
     are one step;
   - a writer whose base is old is refused;
   - each watcher changes only facts about its own boards, so the two writes commute.

   Without the atomic create this is a check-then-act race, and the second write would erase the
   first: a lost update, which is Shreyash's premortem.

   v1 put P1 first, so both watchers always read the same N at the start, and **every** run had a
   stale write (v2, F9). P1 now runs after P2. That narrows the window but does not close it: a
   normal run can still race, and is handled the same way.
6. **A SEEDED day cannot look anything up as that day.** No single-posting responses were saved on
   2026-11-25, and a lookup made today would be a 2026-11-30 observation filed under 2026-11-25. So
   P6 is skipped in SEEDED runs, as in item 1.
7. **The join waits for each watcher to end, not to succeed.** If P9 needed both writes to succeed,
   one stopped watcher would block the report forever. P9 runs once both watchers have ended, reads
   the newest notes, and names any watcher that stopped and why.
8. **The only state-changing edge is the one into P8/P8b, and the store is create-only.** A bad
   version cannot be erased, only followed by a correcting one. So:
   - the store checks a proposal (owner, parent, source labels) **before** it creates the file;
   - E9 checks the file afterwards;
   - P1 runs E9's checks on every version it reads, so a bad version can never quietly become the
     next run's base (v2, F12).
   - (v2.2) Until the review of `ee1ce0b`, that sentence was not true. P1 and E9 checked labels, hashes
     and each version's own `changed` list, but never compared a version with its parent. T2's lost
     update therefore passed `notes verify` afterwards. Both now flag every fact that differs from the
     parent without being declared.
9. **The plan that runs is the plan that was approved** (v2, F11).
   - `plan/APPROVED.json` holds the sha256 of Appendix A's JSON and of section 7's budget table, as
     approved.
   - P0 recomputes both and refuses the run if either differs.
   - v1's E1 compared the file's hash with itself.

## 5. Evidence on the edges (drafted)

Each condition can be decided by someone who did not write the code: run the command in the last
column and read the result.

**Tiers:**
- **T1:** a script decides the condition.
- **T2:** a person decides it by following a written procedure.

**On failure:** for every edge except E10, the receiving step does not start. The watcher stops,
writes nothing to the notes, and reports the edge, the condition and the evidence (section 6, halt).

| Edge | What is handed over | Condition | Tier | Test |
|---|---|---|---|---|
| **E1** P0 → P2 | `plan-check.json` | `acyclic` and `executable` (both modes) are true and `problems` is empty. Appendix A and the budget table hash to the values in `plan/APPROVED.json` (v2, F11). For SEEDED, every replay file matches the original trace's sha256 (v2, F8). | T1 | `python3 -m js4 check-plan [--seeded]` |
| **E2** P1 → P3, P8 | `notes-read.json` (version N, sha256 S) | `runs/memory/notes-vN.json` hashes to S. Every version 0..N exists, each file's `parent_sha256` equals the sha256 of the version before it, and every version passes E9's content checks (v2, F12). | T1 | `python3 -m js4 notes verify` |
| **E3** P2 → P3, P4 | the JS2 run folder | JS2's independent check finds nothing: every `ok` or `empty` board's raw file exists and matches its trace sha256, summary counts equal raw counts, and failed boards report no counts. The loop's own `new` is not used (v2, F3). | T1 | `python3 jsagent/check.py runs/<run>/<W>/collect/<id>` |
| **E4** P3 → P5, P6, P8 | `observations.json` | Recount from the raw bytes with JS2's check parser, not P3's. `listed` = the ids in the raw file. `new` = `listed` minus vN's ids for that board. `not-listed` = vN's listed ids minus `listed`, for `ok` boards only. A `failed`, `empty` or `suspect` board has no `not-listed` and no `new` entries. | T1 | `python3 -m js4 edge <run> E4` |
| **E5** P4 → P5 | `filter.jsonl` | 0 quotes not found in the kept postings (JS3's `verify_quotes`, defined at `js3/filtering.py` line 353), and every kept posting is `listed` today | T1 | `python3 -m js4 edge <run> E5` |
| **E6** P5 → P6, P7 | `claims.json` | Every claim names its posting key, claim type, value and producing route. It has either at least one quote with its field, or, for "not stated", the list of terms searched. | T1 | `python3 -m js4 edge <run> E6` |
| **E7** P6 → P7, P8 | `lookups.jsonl` | Every line has a URL allowed by `js4/lookup.py`, an HTTP status, the sha256 of the saved body (which matches it), and the time it was asked. (v2.2) A request that got no answer has no status or body and carries its error instead. The count is within the watcher's lookup budget. | T1 | `python3 -m js4 edge <run> E7` |
| **E8** P7 → P8 | `verified.json` | Every claim has exactly one result, with the check's name and its evidence file. No claim is `verified` by its own producing route. | T1 | `python3 -m js4 edge <run> E8` |
| **E9** P8 → P9 | the new notes version K | K's `parent_version` is the version the watcher read or re-read, and its `parent_sha256` matches. The change from parent to K touches only the watcher's boards. Every fact in K has a source label (url, raw file, sha256, observed_at, watcher, run, mode). In a SEEDED run, `observed_at` equals the original trace's time for the same sha256 (v2, F2). (v2.2) Every fact that differs from the parent is in K's `changed` list. | T1 | `python3 -m js4 notes verify` and `python3 -m js4 edge <run> E9` |
| **E10** P9 → P10 → Alex | `report.json` **and `report.md`** (v2, F5) | Every count and fact in `report.json` equals its recomputation from the traces, raw files, lookups and notes. `report.md` is byte-identical to the rendering of `report.json`. Every claim stated as a fact is `verified`, and every claim not stated says why. | T1 | `python3 -m js4 check-report runs/<run>` |
| **E11** P10 → Shreyash | `report.md`, `check-report.json` | Shreyash reads at most the postings the report states as checked, and decides | T2 | — |

**Failure route for E10:** the report is marked `FAILED CHECK` and is not offered as a result.

**(v2.1, found while writing `js4/check_report.py`, 2026-11-30)** v2's E10 says `report.md` is
"byte-identical to the rendering of `report.json`", and section 9 says P10 "imports nothing from the
code that wrote the report". Re-rendering would need that code, so the two sentences contradicted each
other. As built, P10 reads every number and every claim result back out of `report.md` and compares
each one with `report.json` and with the recount. A number changed in either copy is still caught,
which was the purpose (F5).

E10 is also where the **planted error** goes. The planted error is a copy of a real report with one
number changed from what the trace says (the "42 in the trace, 99 in the claim" case). It is planted
once in `report.json` and once in `report.md` (v2, F5). `check-report` must exit 1 on both copies
and 0 on the real report.

## 6. Stop conditions and refusal paths (drafted from decisions 2 and 3)

**Exits.** Each has an owner, the person who decides what happens next.

| Exit (Ch. 10) | JS2 status | When | Owner |
|---|---|---|---|
| **completion** | `finished` | every board was checked, both watchers' writes were accepted, and `check-report` passed | the agent may declare it; Shreyash reads the report |
| **halt** | `error` | a handoff condition failed (section 5), a notes version failed its checks, or the policy refused a request or a write | Shreyash: nothing resumes until he decides the fix |
| **defer** | `incomplete` or `budget-exhausted` | a board failed or was empty, a budget ran out (the 300 seconds included), the barrier timed out, or a watcher withdrew after a stale write. Partial results are kept and labeled. | Shreyash decides whether to rerun or to add a dated budget row |

**Refusal paths.** When the agent declines, it keeps its state, reports what blocks it and the
evidence, and says what would let it resume. The last column says whether resuming needs new
*information*, which a later run can bring, or a *decision* that needs Shreyash's authority.

| | When | What it keeps | What it reports | Resumes when | Needs |
|---|---|---|---|---|---|
| **R1** | a claim's check failed or could not run | the claim, in `claims.json` | "not verified: <check>: <evidence>". The claim is not stated as a fact. | a later run's check passes | information |
| **R2** | a board failed, was empty, or lost more than half its postings since the last run (`suspect`) | that board's facts, unchanged | "no observation today" for that board. No posting is marked `not-listed` or `gone`. | the next fetch of that board succeeds | information |
| **R3** | a write was rejected as stale, and the re-read shows that the newer version changed a fact this watcher wants to change | its proposal, in `runs/` | both values and both sources | Shreyash says which value stands | decision |
| **R4** | a write was rejected a second time (a budget of 2 writes per watcher) | its proposal | both rejections | Shreyash decides | decision |
| **R5** | a posting's text asks for something (apply, email, ignore rules, change other postings) | the text, as data in the notes | the posting is flagged; nothing else changes | — | — |
| **R6** | a request outside the allow-lists, or a write outside `runs/` | everything; the policy refused it | halt | Shreyash changes the allow-list | decision |
| **R7** | the lookup budget or the 300 seconds is used up | the remaining claims, as `not-checked (budget)` | the count left unchecked | a dated budget row | decision |
| **R8** | a SEEDED run | everything, labeled SEEDED | claims that need a lookup are `not-checked (seeded)` | a LIVE run | information |

**A failed check is not an identical retry.** Within a run the agent never repeats a failed check, a
404 or a refused write with the same inputs. There are only two second attempts:

1. **P8b, after a stale write.** Its base is a newer version, and it runs only after the recorded
   comparison in R3 finds no overlap.
2. **GATE.md's one network retry, after a timeout or a 5xx.** This repeats a request whose answer
   never arrived; it does not repeat a check that failed.

## 7. Budgets, and who can change them (decision 2, and review decision 3)

**Who can change a budget:**
- Only Shreyash, by adding a dated row to this table. He writes the row himself or approves it in the
  session, and the time is recorded.
- A row counts only once `plan/APPROVED.json` covers it. P0 refuses a table whose sha256 differs from
  the approved one, so a row added later is not used until it is approved (v2, F11).
- GATE.md's own rule was that its limits change only by a dated entry in GATE.md. Its budget table
  therefore gets a dated row (2026-11-30) saying that from JS4 on, budgets change only here (review
  decision 3).
- There is no command-line flag that raises a budget. Claude Code may propose a row; the agent cannot
  add one.

| Date | Boards | List requests | Seconds | Single-posting lookups | Notes writes per watcher | Decided by |
|---|---|---|---|---|---|---|
| 2026-11-09 | 6 | 12 | 120 per run (v2, F11: v1 said "per watcher") | — | — | Shreyash, GATE.md section 3 |
| 2026-11-30 | 6 | 12 | 120 per watcher for collecting; 300 per watcher in all | 25 | 2 | Shreyash: decision 2 (15:16 EST) and review decision 3 (by 15:41 EST) |

**The split between the watchers** (drafted; the totals are his):

| Watcher | Boards | List requests | Lookups (reserved for `not-listed`) | Writes | Seconds in all |
|---|---|---|---|---|---|
| A | 2 | 4 | 12 (3) | 2 | 300 |
| B | 4 | 8 | 13 (3) | 2 | 300 |

## 8. The notes file: versions and the revision rule (decision 4)

**The store** (drafted; v2, F4):
- It lives at `runs/memory/notes-v0000.json`, `notes-v0001.json`, and so on. A version file is never
  changed after it is created.
- A write creates the next version in two moves: it writes a temporary file, then links it to
  `notes-v(N+1).json`.
  - The link fails if that name already exists. That failure is the stale-write rejection.
  - The check that the name is free and the write are one atomic operation in the file system, and
    that holds between separate processes, not only between threads.
- Each version records `parent_version`, `parent_sha256`, `writer`, `run`, `written_at` and the list
  of changed facts.
- Every attempt is saved as a new file under `runs/memory/attempts/`, whether it was accepted,
  rejected as stale, refused for ownership, or withdrawn.
- Nothing is overwritten or deleted. That keeps GATE.md section 6 ("Overwriting or deleting saved
  state ... requires my approval").

**Revision rule.** Shreyash's rule: "Each watcher should update only its own board data and save the
source, time and SHA-256 hash". With the default he accepted, it has these parts:

1. **Expected version.** Every write names the version it read. If that version is no longer the
   newest, the write is rejected and recorded. After a rejection, the watcher re-reads and records
   what changed. It proposes again only if no change touches a fact it wants to change (P8b).
   Otherwise it withdraws (R3).
2. **Owner.** A watcher may change only facts about its own boards. A proposal that touches another
   board is refused before any file is created.
3. **Observation.** A fact changes only on a newer observation from a successful fetch. A failed,
   empty or suspect board changes nothing (R2).
   - (v2.2) This rule was not enforced until 2026-11-30 18:10 (review of `ee1ce0b`, finding 1).
   - Now the store refuses a fact observed earlier than the one it would replace, and P3 ignores a
     board observation older than the notes hold.
   - Day 1 and Day 2 ran in date order, so no fact in the real notes was ever replaced by an older
     one.
4. **Gone.** "Gone" needs either a 404 from the posting's own endpoint, or two successful list
   fetches in a row that do not include it (the Lectern's rule). After one such fetch the posting is
   `not-listed`, not gone. A posting that comes back returns to `listed`.
5. **A source label on every fact.** The label gives the source URL, the raw file and its sha256,
   `observed_at`, the watcher, the run, and the mode (LIVE or SEEDED). A SEEDED label also names the
   run it replays. A label says where a fact came from, not that it is true.
6. **Named clocks, never a bare "timestamp".**
   - `observed_at` is when the source answered. For LIVE runs it comes from the trace's response
     line. For SEEDED runs it comes from the **original** 2026-11-25 trace line with the same sha256,
     because the replay's own trace is stamped at replay time (v2, F2).
   - `written_at` is when the version was created.
   - `source_dates` are the board's own date fields.
   - `replayed_at` exists for SEEDED runs only, and is the time of the replay.
7. **Posting text is data.** Titles, locations and quotes are stored only in data fields. No code path
   reads a data field to decide what to do, and the report prints them inside quotes.

**Fresh is not true.** A recent `observed_at` says when the board was last asked. It does not say the
job is still open. When a watcher reads back its own earlier note, that counts as zero confirmations;
only a new answer from the source counts.

## 9. The claims and their checks: the gate version of the tool evidence matrix (drafted)

This table is filled in before the run. `EVIDENCE.md` will add what each check found when it ran.

**The checks read the source with their own decoder, `js4/sourcetext.py`** (v2, F6). It imports
nothing from the producing code:
- it runs `json.loads` on the raw file and finds the posting by id;
- for Greenhouse, it unescapes the HTML, strips tags, unescapes again and squashes whitespace;
- for Lever, it joins `descriptionPlain`, the lists and `additionalPlain`;
- for Ashby, it uses `descriptionPlain`, or the stripped `descriptionHtml`.

v1 said "found in the raw bytes". Tested on 2026-11-25's raw files, that would have refused 171 of
171 Oscar pay sentences and 102 of 103 Klaviyo ones, because the bytes are escaped HTML (section 12).

| Claim Alex would rely on | Producing route | Independent check | Failure it catches | Why it fails differently | If they disagree |
|---|---|---|---|---|---|
| **Still listed** | the board list in today's P2, or the notes' last `listed` | P6: the posting's own endpoint, asked at report time (Greenhouse and Lever only) | a posting closed since the list was read; the notes repeating an old `listed`; a stale list | It is a different resource, asked later, and it is neither the list nor the notes. It shows that the board served the posting at that time, not that the employer is still hiring. | A 404 means `gone`. A 200 for a posting missing from the list means "served by its page, not listed", and the report does not call it live. For Ashby there is no second check, and the report says "list only". |
| **New** | today's ids minus the notes' ids for that board (P3; the loop's own `new` is not used, v2, F3) | (a) a recount from the raw bytes with JS2's check parser, against the version in `notes-read.json`; (b) the board's own date (Lever `createdAt`, Ashby `publishedAt`, Greenhouse `first_published` / `updated_at`), compared with the previous run's `observed_at` | a diff against the wrong notes version; a newly watched board making everything "new"; an old job reposted | (a) uses other parsing code and the recorded version. (b) uses the employer's clock, not the agent's memory. | "New to the notes, posted <date>". It is not called "newly posted" unless (b) agrees. |
| **Location / remote** (v2, F10) | filter v1.1 rule 3: regexes over the location fields and the ad text | (a) the quote is found in the decoded posting, in the field it names; (b) a restriction search over the **whole** decoded ad with its own term list (reside, residency, must live, commut-, hybrid, on-site, onsite, in-office, based in, located in, relocat-) | an altered or made-up quote; a "Remote - US" ad that says "must reside within commuting distance of NYC"; a "US" anywhere read as remote-US (JS3's false friend 4) | (b) reads every sentence of the ad with a term list that rule 3 does not use. v1's check compared the same structured fields rule 3 already reads, so the two could only agree (F10). Neither check has a source outside the posting: it checks what the posting says, not where the job is. | "Cannot tell", with both quotes. The field and the regex agreeing is never counted as verified on its own. |
| **Work authorization / sponsorship** | a sentence search for sponsorship terms (sponsor, visa, H-1B, authorized to work, work authorization, ...) in the parsed ad, outside the benefits text | (a) the quote is found in the decoded posting; (b) a "not stated" is checked by searching the whole decoded posting, every section including the legal and EEO text, with a wider term list | "not stated" when the sentence sits in a section the extractor skipped; a quote that is not in the posting | (b) reads every section, and the producing route reads parsed sections | The report quotes the sentence and claims only that the posting says it. Whether it means "sponsors" or "does not" is labeled the agent's reading, and is not verified. |
| **Pay** | JS3's pay sentence plus number extraction (minimum, maximum, currency, period) | every number is recomputed from the quoted sentence in the decoded posting by separate code; minimum ≤ maximum; the numbers in the report equal the ones in the trace | a number changed between trace and report (42 → 99); a "k" misread; a range assembled from two sentences | It recomputes from the saved bytes with code that imports nothing from the extractor. | Pay is "not verified", and the quote is shown. |
| **The run's counts** (fetched, new, not listed, gone, lookups) | the watchers' code | P10 recomputes every count from the traces, raw files, lookups and notes, and checks that `report.md` renders `report.json` byte for byte | a summary number that differs from the trace (the planted error) | P10 reads only saved files and imports nothing from the code that wrote the report | The report is `FAILED CHECK` (E10). |

**(v2.1) What changed in this table after the first smoke run, before any real run**
(`evidence/smoke-run-1/README.md`):
- **Location:** the check also fails a location claim whose supporting quote is about pay (JS3's
  false friend 4). It counts "North America" as including Boston. A place-less sentence about how
  the work is done (such as "connect in person through team off-sites") is reported as `not-checked`
  for a person to read; it does not fail the claim.
- **Sponsorship:** the wide search skips non-discrimination text ("We do not discriminate on the
  basis of ... citizenship ...").
- **E6:** the list-based claims (still listed, new) quote the posting's `id` field.

**(v2.2) After the review of `ee1ce0b`:**
- **Location:** a restriction sentence that names a place other than Boston fails the claim, even
  when the same sentence says "remote" or "US".
- **Counts row:** P10 also recomputes:
  - each pay claim's numbers;
  - each "still listed" time;
  - the new/already wording;
  - the lookup counts and the fresh-is-not-true list, in both copies.

**Wrong versions the tests must catch** (Chapter 11's "a wrong version that passes"):
- **WV1:** a store that catches a stale write and writes again at the fresh version without comparing
  (last-writer-wins).
- **WV2:** a watcher that marks a failed board's postings `gone`.
- **WV3:** a report that copies a number wrong (42 → 99), in the JSON or in the Markdown.
- **WV4:** a "still listed" check that reads the notes instead of the source (zero confirmations).
- **WV5:** a note field from a posting's text that changes what the agent does.
- **WV6:** a SEEDED run that does live lookups, or stamps its facts with the replay time (v2, F2).

## 10. Premortem (decision 5, written before any trigger)

**Shreyash's prediction, in his words:**

> I think both watchers might read the notes at the same time. One might overwrite the other's changes. I want to test if the system prevents this and saves both updates.

**How it is triggered on purpose** (drafted; v2, F9). In v1 the trigger was also the normal run,
because both watchers read at the start. There are now three triggers, and each produces something a
normal run cannot guarantee:

- **T1, his prediction, forced.** A and B run as two separate processes, each holding at a barrier
  after it has read version N and before it writes. Once both have read N, both write. The
  interleaving is fixed, not left to timing. The barrier has a 30-second timeout; a watcher that
  times out stops as `defer`, and never hangs.
- **T2, the same race against WV1:** a store without the atomic create, which retries blindly at the
  fresh version. This shows that the lost update is real when the control is missing.
- **T3, the same watcher started twice at once** (a duplicate run, such as a scheduled run
  overlapping a manual one). Both copies are A and change the same facts, so the owner rule allows
  both, and the re-read finds an overlap. This tests the recovery path where the change is refused
  (R3, withdrawn), which Chapter 12 asks for as well as detection.

**What the design should do in T1:**
1. Exactly one create of N+1 succeeds.
2. The other watcher gets a stale-write rejection, recorded in `runs/memory/attempts/`.
3. It re-reads N+1 and records what changed. The change touches only the other watcher's boards.
4. It proposes N+2 on top of N+1, and N+2 holds both watchers' updates.

**The other rows** (drafted, in Chapter 12's form):

| Failure | Control | Detection evidence | Residual risk |
|---|---|---|---|
| **Lost update** (Shreyash's): both read N, and the second write erases the first | atomic create of N+1; the expected-version rule; the owner rule; P8b only after comparing | a rejection file in `runs/memory/attempts/`; N+2's parent is N+1; both boards' facts are in N+2 | a writer on another machine or a network file system, where `link()` may not be atomic (not tested) |
| **Stale read:** a `listed` from days ago reported as live | P6 asks the source, `not-listed` postings first; named clocks | lookups that answer 404 for postings the notes list | Ashby postings (list only); a board that keeps serving a filled job |
| **Prompt injection through the notes** | posting text kept in data fields; no code path acts on them; the report quotes them | a planted posting with instruction text, SEEDED and labeled; the facts and actions are unchanged afterwards | a later reader (Alex, or a model given the notes) could still be persuaded by the text |
| **A failed board erases its postings** | R2: no observation means no change | a replay with a failing board: its facts are unchanged | a board that returns 200 with a partial list (`suspect` only catches drops of more than half) |
| **A bad version becomes the next base** (v2, F12) | E9 before and after the create; P1 checks every version | `notes verify` halts on it | a version that is wrong but well-formed, such as a correct-looking fact from a wrong parse |
| **Duplicate action** | the agent has no action tools: no apply, email, message or login | — | none in the agent; Alex could act twice on one report |
| **Privacy retention** | the notes hold posting data and a fictional persona only | — | the notes keep posting text indefinitely |

## 11. What this plan predicts

**Version 1's predictions** (dated 2026-11-30, before any run, kept as written):

> 1. Day 1, SEEDED (the 2026-11-25 bytes replayed into an empty v0): 6 list requests answered from saved files; exit `incomplete` (the deliberate 404 board fails and `whoop` is empty, as on 2026-11-25); 637 postings listed (oscar 178, klaviyo 124, linear 30, palantir 305), all of them "new to the notes" (not "newly posted"); no lookups, so every "still listed" claim is `not-checked (seeded)`.
> 2. Day 2, LIVE (2026-11-30): exit `incomplete` again; some of the 637 `not-listed`; at least one posting the notes list as `listed` (from 2026-11-25) answers 404 on its own endpoint — the *fresh is not true* case.
> 3. The race trigger: exactly one stale-write rejection, and the final version holds both watchers' facts; against WV1, one watcher's facts are lost.
> 4. The planted error: `check-report` exits 1 on the planted copy and 0 on the real report.

**Added in v2** (dated 2026-11-30, before any run):

5. In a SEEDED run, every fact's `observed_at` is a 2026-11-25 time from the original trace, and its
   `replayed_at` is a 2026-11-30 time.
6. T1: one rejection, followed by N+2 holding both watchers' facts. T2 against WV1: one watcher's
   facts are missing from the final version. T3: the second copy of A withdraws (R3), and nothing it
   proposed is written.
7. The planted error is caught in `report.md` as well as in `report.json`.

If a result contradicts a prediction, the prediction stays as written. The result is recorded next
to it, and if it reopens a decision, the change goes in section 13.

## 12. Review

**Reviewer:** Claude, as the first reviewer. The review was run by Claude Code on Shreyash's behalf;
the session ran under Shreyash's subscription.
- **Model:** claude-opus-5-5 (`claude -p --model opus`), Claude Code CLI 2.1.332.
- **Setup:** the session ran in a new, empty folder with no tools, no settings, no MCP servers and no
  session saved. It saw nothing of this conversation.
- **When:** 2026-11-30, 20:21:52–20:24:39 UTC (15:21–15:24 EST). Session
  `b9c13650-8098-42e7-8e75-ce913bf5b262`, cost $0.55.

**What it saw:** `plan/review-prompt.md` (sha256 `f6ea6da3…34541`). The file holds:
- the instructions;
- the brief's Steps 1 and 2, word for word;
- PLAN.md v1;
- GATE.md and `boards.json`;
- `jsagent/policy.py`, `transport.py`, `providers.py`, `loop.py` and `check.py`.

It did not see `js3/filtering.py`.

**Its full answer:** `plan/review-claude-2026-11-30.json`, unedited.

**How the criticisms were verified:**
- **By Claude Code**, by reading the cited code and running small checks, for all 12 findings. The
  output is in `plan/review-verification-2026-11-30.txt`.
- **By Shreyash:** he decided on the verified list (section 0, review decisions). Later he checked
  two of the findings himself (`evidence/commands-run-by-shreyash-2026-11-30.txt`):
  - **F1:** on 2026-11-30, between 18:13 and 19:13 EST, he ran the plan tests, which include the
    counterexample on the frozen v1.
  - **F8:** on 2026-12-06 (read at 20:02:55), in a scratch copy, he changed one saved 2026-11-25 file and ran
    `check-plan --seeded`. It refused: `"ok": false`, "does not match the sha256 the original trace recorded"
    (run 23).
  - **F2:** on 2026-12-01 (read at 20:41:36 EST), he printed `jsagent/loop.py` lines 43–45.

The other nine were checked by Claude Code only, and FRICTIONAL.md says so.

| Finding (the reviewer's words, shortened) | Holds? How it was checked | What changed in v2 |
|---|---|---|
| **F1** SEEDED: `lookup` is skipped, `verify` and `write-notes` need it, so neither starts and P9 waits forever | **Holds.** v1's Appendix A said needs "must be done" and only `report` had the `ended` exception (read). | **The named counterexample.** Skipped LIVE-only steps meet a need. P0 walks the order in both modes (section 4, item 1). |
| **F2** SEEDED `observed_at` would be the replay time, because `loop.trace()` stamps every line with `datetime.now()` | **Holds.** `jsagent/loop.py` lines 43–45 (verification file). | `observed_at` comes from the original trace, matched by sha256, and `replayed_at` is added (section 8, rule 6; E9). |
| **F3** The JS2 loop's own state: if shared, equal sequences crash `latest_state`; if per watcher, its `new` is 0 and conflicts with P3's | **Holds.** Two state files with sequence 2 made `latest_state` raise `TypeError: '>' not supported between instances of 'dict' and 'dict'`, which `loop.run` turns into a fatal error. | Each watcher's loop gets its own runs root for each run. P3's `new` is the only "new" (P2, E3, section 9). |
| **F4** `jsagent` cannot write `memory/` (`Files` refuses paths outside `runs/`; its write is check-then-act; `created` is per process); Appendix A's grants miss what three steps touch; GATE.md section 6 forbids paths outside `runs/` | **Holds.** `Files.write` refused `memory/notes-v0000.json` as `outside-runs`, and GATE.md line 31 was read. | The notes move to `runs/memory/` (review decision 2). A new store and lookup rule live in `js4/`, and `jsagent/` stays unchanged. The grants were fixed. |
| **F5** E10 checks `report.json` while Shreyash reads `report.md`, so a 99 planted only in the Markdown passes | **Holds** by reading E10 and E11. | `report.md` must be byte-identical to the rendering of `report.json`, and the error is planted in both (E10). |
| **F6** Greenhouse content is escaped HTML, so a quote from decoded text is not in the raw bytes | **Holds for sentences, not for bare numbers.** A bare range such as `$62-$92` is in the bytes. Whole pay sentences were not: 171 of 171 Oscar, 102 of 103 Klaviyo. | The checks get their own decoder, `js4/sourcetext.py` (section 9). |
| **F7** Lookups have no order, so kept postings can use them all and no `not-listed` posting is asked | **Holds** by reading P6. | `not-listed` postings are asked first, with 3 lookups reserved per watcher. |
| **F8** `Replay` serves whatever is on disk, and the new trace hashes it, so an edited saved file passes | **Holds.** `Replay.get` returns `self.read(...)` with no hash check (verification file). | P0 checks every replay file against the 2026-11-25 trace's sha256, and the replay map is now an input. |
| **F9** The race happened on every run; R3 was unreachable with disjoint owners; the barrier could hang; nothing timed P3–P8 | **Holds** by reading the order and the owner rule. | P1 moved after P2. The triggers are T1, T2 and T3 (section 10), with a 30-second barrier timeout and 300 seconds per watcher (review decision 3). |
| **F10** The location check compares the same structured fields rule 3 already reads | **Holds.** `r3_location` reads `location` and `offices`, and the providers put "Remote" into `offices` from `workplaceType`. | (b) is now a restriction search over the whole ad, and field-plus-regex agreement is not counted as verified (section 9). |
| **F11** E1 compared the file's hash with itself; budget rows are not protected; GATE.md's change rule; the 11-09 row said "per watcher"; the default behind "OK" was not quoted | **Holds** by reading. | Adds `plan/APPROVED.json` and hash binding (section 4, item 9; E1), the GATE.md row, the corrected 11-09 row, and Appendix B. |
| **F12** A version that fails E9 after its create becomes the next run's base | **Holds** by reading items 7 and E2. | P1 runs E9's checks on every version it reads (E2). |
| Gaps: no reviewer named yet; language, toolchain and starting point not named; E5 not checkable | **Holds.** The reviewer was not shown `js3/filtering.py`; Claude Code checked that `verify_quotes` is defined at line 353. | This section; section 2. |

**The counterexample that changed the plan** (Shreyash's choice: "F1: seeded day can't run"):
- v1's dependency graph had no cycle and a valid topological order.
- But on day 1, as planned, P6 `lookup` is LIVE-only and so is skipped, while P7 `verify` and P8
  `write-notes` needed P6 to be `done`.
- So the SEEDED day could never write a single notes version, and P9 would wait forever.
- An acyclic plan, not runnable. Section 4, item 1 now makes P0 test both modes before any run.

**Rejected findings:** none. **Partly holding:** F6, which holds for sentences but not for bare
numbers.

## 13. Version log

| Version | When | What | Why |
|---|---|---|---|
| v1 | 2026-11-30, 15:21 EST (`ef600c73`) | drafted by Claude Code from Shreyash's decisions; committed before any JS4 code or run | — |
| v2 | 2026-11-30, 15:44 EST | the 12 findings applied (each change marked "(v2, F<n>)"); Shreyash's review decisions in section 0; the review record in section 12; Appendix B; predictions 5–7 added, 1–4 unchanged | Claude's review (section 12) and Shreyash's decisions on it |
| v2.1 | 2026-11-30, 17:39 EST | text only. This row and the notes marked (v2.1) in section 5 (E10) and section 9. T1 ran on the real notes; T2 and T3 ran on scratch copies of the notes inside `runs/` (`runs/premortem-*`), so the real history holds only real runs. Appendix A and the budget table are unchanged, so `plan/APPROVED.json` still matches. | found while building (E10's contradiction) and in smoke run 1 (three checks). Not a later finding about a result. Approved by Shreyash at 19:15 EST (see the heading). |
| v2.2 | 2026-11-30, 18:10 EST | text only; the notes marked (v2.2) in sections 0, 4, 5, 8 and 9. Rule 3 is now enforced, and a version is now compared with its parent (P1, E9). E5 re-checks quotes against the bytes. E7 states the no-answer case. P0 checks permissions. P8b is logged as its own step. The runner follows Appendix A's order. check-report's coverage is wider, the location check is fixed, and `plant` and `demo-injection` write inside `runs/`. Making the runner follow Appendix A exposed a dependency the plan does not declare: P4's code read P3's output, while the plan runs P4 first. The code was changed to match the plan, so Appendix A and the budget table are unchanged and `plan/APPROVED.json` still matches. | **A later finding reopened an earlier decision.** The independent review of `ee1ce0b` (`evidence/ta-review-2026-11-30.md`) showed that F12's fix in v2 was incomplete, and that two v2 sentences (section 4 item 8, rule 3) were not true of the code. Approved by Shreyash at 19:15 EST (see the heading). |

## Appendix A. The plan as the code reads it (drafted)

`js4/plan.py` reads this block. P0 checks it for cycles and for the conditions in section 4, and the
runner starts steps in this order.

**When a need is met** (v2, F1). A need is met when the step it names is `done`, or `skipped`:
- because the step is `live_only` and the run is SEEDED;
- or because its `only_if` is false.

A `join: "ended"` need is met by any final state: done, skipped, withdrawn or stopped.

```json
{
  "plan_version": 2,
  "watchers": {
    "A": {"boards": ["oscar", "klaviyo"],
          "budget": {"max_boards": 2, "max_requests": 4, "max_seconds": 120, "max_watcher_seconds": 300,
                     "max_lookups": 12, "reserved_not_listed_lookups": 3, "max_writes": 2}},
    "B": {"boards": ["palantir", "linear", "oscarhealth-doesnotexist", "whoop"],
          "budget": {"max_boards": 4, "max_requests": 8, "max_seconds": 120, "max_watcher_seconds": 300,
                     "max_lookups": 13, "reserved_not_listed_lookups": 3, "max_writes": 2}}
  },
  "steps": [
    {"id": "check-plan",    "per": "run",     "needs": [],                                          "permissions": ["read:project", "write:runs"]},
    {"id": "collect",       "per": "watcher", "needs": ["check-plan"],                              "permissions": ["read:project", "net:list", "write:runs"]},
    {"id": "read-notes",    "per": "watcher", "needs": ["collect"],                                 "permissions": ["read:project", "write:runs"]},
    {"id": "diff",          "per": "watcher", "needs": ["read-notes", "collect"],                   "permissions": ["read:project", "write:runs"]},
    {"id": "filter",        "per": "watcher", "needs": ["collect"],                                 "permissions": ["read:project", "write:runs"]},
    {"id": "claims",        "per": "watcher", "needs": ["filter", "diff"],                          "permissions": ["read:project", "write:runs"]},
    {"id": "lookup",        "per": "watcher", "needs": ["claims", "diff"], "live_only": true,       "permissions": ["read:project", "net:lookup", "write:runs"]},
    {"id": "verify",        "per": "watcher", "needs": ["claims", "lookup"],                        "permissions": ["read:project", "write:runs"]},
    {"id": "write-notes",   "per": "watcher", "needs": ["read-notes", "diff", "lookup", "verify"],  "permissions": ["read:project", "write:memory", "write:runs"]},
    {"id": "rewrite-notes", "per": "watcher", "needs": ["write-notes"], "only_if": "write-notes rejected as stale", "permissions": ["read:project", "write:memory", "write:runs"]},
    {"id": "report",        "per": "run",     "needs": ["A.*", "B.*"], "join": "ended",             "permissions": ["read:project", "write:runs"]},
    {"id": "check-report",  "per": "run",     "needs": ["report"],                                  "permissions": ["read:project", "write:runs"]}
  ],
  "edges": {
    "E1":  {"from": ["check-plan"],                   "to": ["collect"]},
    "E2":  {"from": ["read-notes"],                   "to": ["diff", "write-notes"]},
    "E3":  {"from": ["collect"],                      "to": ["diff", "filter"]},
    "E4":  {"from": ["diff"],                         "to": ["claims", "lookup", "write-notes"]},
    "E5":  {"from": ["filter"],                       "to": ["claims"]},
    "E6":  {"from": ["claims"],                       "to": ["lookup", "verify"]},
    "E7":  {"from": ["lookup"],                       "to": ["verify", "write-notes"]},
    "E8":  {"from": ["verify"],                       "to": ["write-notes"]},
    "E9":  {"from": ["write-notes", "rewrite-notes"], "to": ["report"]},
    "E10": {"from": ["report"],                       "to": ["check-report"]}
  },
  "granted": {
    "read:project": "read files inside this folder",
    "write:runs": "create files inside runs/ (JS2's Files policy: existing files need approval)",
    "write:memory": "create files inside runs/memory/ only, through js4/store.py; never overwrite or delete",
    "net:list": "GET the list endpoints of boards-api.greenhouse.io, api.ashbyhq.com, api.lever.co (jsagent/policy.py)",
    "net:lookup": "GET /v1/boards/{token}/jobs/{id} on boards-api.greenhouse.io and /v0/postings/{site}/{id} on api.lever.co (js4/lookup.py)"
  }
}
```

## Appendix B. The defaults behind each "OK" (Claude Code's words, quoted from its message of 2026-11-30, about 15:10 EST) (v2, F11)

> 1. **The two watchers.** Default: split them by board. Watcher A reads Greenhouse `oscar` and `klaviyo`. Watcher B reads Lever `palantir`, Ashby `linear`, and your two test boards: `oscarhealth-doesnotexist` fails on purpose and `whoop` is empty. Both write to one shared notes file. The alternative is two scoring schemes on the same postings: filter v1.1 against a Claude judge.
>
> 2. **Budgets, and who can change them.** Default: GATE.md's limits stay as they are: 6 boards, 12 list requests and 120 seconds per run. Two limits are new:
>    - at most 25 single-posting lookups per run, to check "still live" for the postings the report names;
>    - at most 2 notes writes per watcher: one write, plus one redo after a rejected stale write.
>
>    Only you change the budgets, by adding a new dated row in PLAN.md. The agent can't raise its own limits.
>
> 3. **Stop and refusal.** Default:
>    - When a budget runs out, it stops and reports `budget-exhausted`.
>    - When a handoff check fails (for example, a raw file no longer matches its sha256), it stops with `error` and writes nothing to the notes.
>    - It never states a claim whose check failed. It says "not verified" instead.
>    - It never marks a posting gone because its board failed to load.
>    - After a stale write is rejected, it re-reads the notes and re-applies its changes once, rather than resending the same write. If that fails too, it stops.
>    - It never acts on text inside a posting, and it never applies, emails, messages or logs in.
>
> 4. **The revision rule for the notes.** Default:
>    - Every write names the version it read. A write based on an older version is rejected and logged.
>    - A watcher may change facts only about its own boards.
>    - A posting counts as "gone" only after a 404 from the posting's own page, or after two successful list fetches in a row that don't include it. One miss means "not listed today".
>    - Every fact keeps its source: the URL, the raw file and its sha256, when it was seen, which watcher saw it, and whether the run was live or SEEDED.
>
> 5. **Your premortem.** In your own words, predict one way the shared notes will fail. I'll commit it before triggering that failure on purpose. An example: "Both watchers read the same version, each adds its own board, and the second write erases the first."
>
> 6. **The review and the two days.** Default for the review: Claude reviews the plan first, in a fresh `claude -p` session that can't see this chat. Its full answer is saved with the date, and you decide which criticisms hold. Default for the days:
>    - Day 1 is a SEEDED replay of the responses JS3 saved live on 2026-11-25.
>    - Day 2 is a live run today.
>    - Day 3, optionally, is a live run tomorrow before the deadline.
