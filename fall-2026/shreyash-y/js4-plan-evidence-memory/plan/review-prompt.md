You are the first reviewer of a student's plan, PLAN.md, for a course assignment on agentic AI (planning before acting, tool use and verification, memory and multiple agents). The student must have the plan reviewed before the agent runs, then verify your criticisms himself and change the plan only where they hold. Nothing has run yet and the JS4 code (js4/) does not exist yet; the agent code it builds on (jsagent/) is included below and is real.

Your job: find counterexamples. A counterexample is a concrete situation (board responses, timing, file contents, an ordering of the two watchers, a planted input) in which following PLAN.md exactly would (a) produce a report or a notes version that states something false, (b) lose or corrupt remembered facts, (c) be unable to run although the plan says it is executable, (d) let an edge condition pass while the handoff is actually bad (the condition fits its wording but fails its purpose), or (e) stop or refuse wrongly.

For each finding give: an id; the plan section, step or edge it attacks; the concrete scenario; what goes wrong and how a stranger would see it; whether it is likely in this student's actual runs (the boards in boards.json, the saved 2026-11-25 run, a live run on 2026-11-30) or only possible; and the smallest change to the plan that would fix it. Then list any requirement of the brief's Step 1 that the plan does not meet. Check claims the plan makes about the existing code against the code shown. Rank findings by severity. No praise, no summary of the plan, no generic advice; at most 1,500 words.

=== The assignment brief (Steps 1 and 2, verbatim) ===
## What this assignment is

Your agent filters, scores, and offers its work as a tool. Now it must **plan before it acts, verify what it claims, and remember across days without fooling itself.** It applies Chapters 10–12: planning before acting (Chapter 10), tool use and verification (Chapter 11), and memory and multiple agents (Chapter 12).

Build on your earlier work, the [Reallocation Engine](https://github.com/nikbearbrown/the-reallocation-engine) (its liveness check and run recipes), or the instructor's [Lectern](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/tree/main/fall-2026/nik-bear-brown/lectern). Say what you started from.

**Use any programming language you like.** Name it, give exact commands, and list your toolchain.

## Step 1 — The gate: the reviewed plan, written before the run

A search run is a plan. Write `PLAN.md` **before** you run the agent, and have it reviewed (by a classmate, a TA, or Claude as a first reviewer: say which, and verify its criticisms yourself). It must contain:

- **The steps**, with each step's inputs, outputs, and permissions.
- **Dependencies**, as a graph with **no cycles**, and an answer to "is this order actually executable?" (acyclic is not the same as runnable).
- **Evidence on the edges:** what each step must hand to the next, as a condition a stranger could test. "Looks good" is not a condition.
- **Stop conditions and refusal paths:** when the agent stops, when it declines to continue, and what it reports. A failed check is not an identical retry.
- **Budgets** and who can change them.
- **One counterexample** your review found that changed the plan.

A later finding can reopen an earlier decision. If that happens during the assignment, **say so** and log what changed and why; do not edit the plan to look as if you knew.

## Step 2 — Build

1. **A tool evidence matrix (Chapter 11).** List every claim your agent makes about a posting that you would rely on: still live, new, location or remote status, what the employer says about work authorization or sponsorship, pay. For each claim write: which check supports it, **what failure that check catches**, and why it **fails differently** from the thing that produced the claim (a model's reading is not a check on itself; a lookup against the source is). **Run** at least three of the checks, including one that catches a planted error: a claim in the agent's summary whose number or fact differs from the trace (a "42 in the trace, 99 in the claim" case).
2. **Memory with a revision rule (Chapter 12).** Your seen-postings state is shared memory. Give it a version, reject a stale write, and show it. Run the agent on **two days** (or a second run against a saved earlier response, labeled as seeded) and show the **diff**. Show one case where *fresh is not true*: a posting your memory lists as live that is gone. Label every remembered fact with where it came from.
3. **Two workers, one notes file (Chapter 12).** Run two watchers (two boards, or two scoring schemes) that write to the same notes. Say honestly whether they are **independent**: two copies of the same model reading the same text are not two opinions. Write the **premortem**: predict one way the shared memory will fail, then **trigger that failure on purpose** and show what your design did. If the notes file accepts text from a posting, show that it is treated as data, never as instructions.

=== FILE: PLAN.md ===
<!--
Section 0 is Shreyash Yadav's own words, pasted into the Claude Code session on 2026-11-30 and
received at 15:16 EST (the session clock read 15:16:13 when Claude Code first read them). Everything
else was drafted by Claude Code from those answers, from the brief and from Chapters 10-12, and is
marked as drafted. This version (v1) was committed before any JS4 code existed and before any JS4 run.
-->

# PLAN — Job-Search Agent 4

**Version 1, before review.** Written 2026-11-30, 15:16–15:21 EST, before any JS4 code or run.
**Approval:** pending. The plan is approved only when Shreyash says so in the session; the time is
then recorded in section 13.

**What a run does, in one paragraph** (drafted). The run has two watchers: A reads two Greenhouse
boards and B reads two Lever boards and one Ashby board. Each watcher reads the shared notes file,
collects its boards with the JS2 loop, and finds what changed since the notes were written. It filters
with Shreyash's filter v1.1 and writes the claims Alex would rely on for each kept posting. It checks
each claim against the source and proposes a new version of the notes. A versioned, create-only store
refuses a proposal built on an old version. Last, one report states only the checked claims, and a
separate check recomputes every number in the report from the saved bytes.

## 0. Shreyash's decisions (his words, unchanged)

The questions were Claude Code's; each offered a default. These are his answers, as pasted:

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

"OK" means the default Claude Code offered. The defaults are written out where they apply: sections
6 and 7 (decisions 2 and 3), 8 (decision 4), 10 (decision 5) and 11 (decision 6).

**One place where this draft is stricter than the default he accepted** (drafted). The default for
decision 3 said that after a rejected stale write, the watcher "re-reads the notes and re-applies its
changes once". Chapter 12 gives "retry automatically at the fresh version" as a wrong version: it is
last-writer-wins in disguise. So this plan makes the second attempt conditional. The watcher re-reads
and compares what changed. It proposes again only if none of the changes touches a fact it wants to
change. Otherwise it withdraws and the decision goes to Shreyash (section 6, refusal R3). Shreyash
confirms or rejects this at approval.

## 1. Objective: three framings, one chosen (drafted)

| | Framing | What it leaves out |
|---|---|---|
| 1 | **Coverage:** show Alex every posting on the watched boards that passes the filter, every day. | Whether what the report says is still true on the day it is read. |
| 2 | **Evidence:** show Alex only claims that were checked against the source on the day of the report, and say plainly which claims were not checked. | Postings whose claims cannot be checked: Ashby has no single-posting endpoint, and some facts appear in no sentence. Also speed: fewer postings reach Alex. |
| 3 | **Memory:** keep a correct, versioned record of what each board listed and when, across days and across both watchers. | The fit judgment entirely. |

**Chosen: framing 2, built on framing 3** (the evidence needs the memory). This follows Shreyash's
decision 3: "the agent should stop instead of giving wrong information". It leaves out Alex's
interest in seeing every possible match, and anything the boards do not publish. Shreyash confirms
the choice at approval.

## 2. Inputs, scope and tools (drafted)

**Inputs:**
- `boards.json`: the six boards from GATE.md.
- `persona/alex_morgan.json`: a fictional persona.
- `filter-v1.1.json`: Shreyash's FILTER.md v1.1.
- `runs/20261125T220655Z/`: the responses JS3 saved live on 2026-11-25, each with the sha256 its
  trace recorded.
- The live boards on 2026-11-30, and on 2026-12-01 if Shreyash runs day 3.
- `memory/`: the shared notes.

**Scope:**
- **Allowed:** HTTPS GET requests to the three board APIs. These are the list endpoints (as in JS2)
  and, new in JS4, the single-posting endpoints of Greenhouse and Lever. The agent writes only inside
  `runs/` and `memory/`.
- **Never:** applying, emailing, messaging, logging in, any other host, any other HTTP method, or a
  write anywhere else.
- **No language model in the run:** every check in it is code or a lookup against the source.
  Claude is used outside the run, only to review this plan.

**Tools:**
- the JS2 loop, transport and permission policy (`jsagent/`), unchanged, except that the policy needs
  the single-posting paths;
- the JS3 filter (`js3/filtering.py`);
- the JS4 store, watchers, checks and report (`js4/`, written after this plan is approved).

## 3. The steps (drafted)

A *watcher step* runs once for A and once for B, in two separate operating-system processes. The
other steps run once per run, in the parent process.

| Step | Runs | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| **P0 check-plan** | per run | this file (its appendix and budget table), `boards.json`, the policy's allow-list | `runs/<run>/plan-check.json` | read the project; write `runs/` |
| **P1 read-notes** | per watcher | the newest `memory/notes-vNNNN.json` and every earlier version | `runs/<run>/<W>/notes-read.json`: the version number N and its sha256 | read the project; write `runs/` |
| **P2 collect** | per watcher | the watcher's boards; its budget share; the transport (live, or replay for a SEEDED run) | the JS2 loop's raw files, `trace.jsonl` and `summary.json` under `runs/<run>/<W>/collect/` | GET list endpoints on the three allow-listed hosts; write `runs/` |
| **P3 diff** | per watcher | P2's raw files; notes vN | `observations.json`: per board `ok`, `failed`, `empty` or `suspect`; per posting `listed`, `new`, `not-listed` (with its miss count) or `no-observation` | read; write `runs/` |
| **P4 filter** | per watcher | the postings listed today; `filter-v1.1.json`; the persona | `filter.jsonl`: each posting's verdict, with quotes | read; write `runs/` |
| **P5 claims** | per watcher | P4's kept postings; P3; the raw postings | `claims.json`: every claim Alex would rely on (section 9), each with its producing route, quotes and source | read; write `runs/` |
| **P6 lookup** | per watcher, LIVE runs only | P5's kept postings; P3's `not-listed` postings | `lookups.jsonl`, plus each answer's body | GET single-posting endpoints (Greenhouse, Lever); write `runs/` |
| **P7 verify** | per watcher | P5; P6; P2's raw files and trace | `verified.json`: each claim `verified`, `failed` or `not-checked`, with the check's name and its evidence | read; write `runs/` |
| **P8 write-notes** | per watcher | P1's N; P3; P6; P7 | `memory/notes-v(N+1).json`, created only if no v(N+1) exists; or `runs/<run>/<W>/write-1.json` recording the rejection | create new files in `memory/`; never overwrite or delete |
| **P8b rewrite-notes** | per watcher, only after P8 was rejected as stale | the newest version M; P3, P6 and P7 | `memory/notes-v(M+1).json`, or `write-2.json` recording the withdrawal or second rejection | as P8 |
| **P9 report** | per run, once both watchers have **ended** | the newest notes version; each watcher's `verified.json` and step log | `runs/<run>/report.json` and `report.md` | read; write `runs/` |
| **P10 check-report** | per run | P9; the traces, raw files, lookups and notes | `runs/<run>/check-report.json` (exit 1 on any mismatch) | read; write `runs/` |

A watcher has *ended* when it has finished P8 or P8b, has withdrawn, or has stopped.

## 4. Dependencies, and whether the order is executable (drafted)

```text
P0 check-plan ─┬─> A.P1 read-notes ─────────────────────┐
               ├─> A.P2 collect ─┬─> A.P3 diff ─┬─> A.P5 claims ─> A.P6 lookup ─> A.P7 verify ─> A.P8 write ─(rejected)─> A.P8b rewrite
               │                 └─> A.P4 filter ┘        (P3 also feeds P6 and P8; P1 feeds P3 and P8)
               ├─> B.P1 ... (the same chain for watcher B)
               └─> B.P2 ...
A ended + B ended ──> P9 report ──> P10 check-report
```

The needs, exactly as the code reads them, are in the appendix.

**Acyclic: yes.** One topological order:
P0, A.P1, A.P2, B.P1, B.P2, A.P3, A.P4, B.P3, B.P4, A.P5, B.P5, A.P6, B.P6, A.P7, B.P7, A.P8,
B.P8, A.P8b, B.P8b, P9, P10. The second attempt after a stale write is its own step (P8b), so it is
not drawn as an edge back to P1. P0 rejects a plan whose needs contain a cycle.

**Executable: an acyclic order is not enough.** P0 refuses the run unless all of these hold:

1. **Every input exists before its step.** The notes must have a version 0 before the first run;
   `python3 -m js4 init` creates an empty v0, once. If `memory/` has no v0, the run stops in P0.
2. **Every permission a step needs is granted.** P6 needs two URL patterns that JS2's allow-list does
   not have: Greenhouse `/v1/boards/{token}/jobs/{id}` and Lever `/v0/postings/{site}/{id}`. Ashby's
   public API has no single-posting endpoint. So an Ashby posting's "still listed" claim has only the
   list behind it, and section 9 says so.
3. **The budgets cover the smallest run.**
   - The smallest run makes 6 list requests (2 for A, 4 for B). The one retry GATE.md allows per
     board can at most double that: A ≤ 4, B ≤ 8, a total of 12, the budget.
   - Lookups are capped per watcher (A 12, B 13). If a watcher runs out, its remaining claims are
     marked `not-checked`; the run does not stop.
4. **Ready together is not safe together.** A.P8 and B.P8 have no edge between them but write the
   same store. The order is executable only because three things hold:
   - creating version N+1 is one atomic operation: the check that it does not exist and the write
     are one step;
   - a writer whose base is old is refused;
   - each watcher changes only facts about its own boards, so either order of the two writes gives
     the same final facts.
   Without the atomic create this is a check-then-act race, and the second write would erase the
   first: a lost update, which is Shreyash's premortem in section 10.
5. **A SEEDED day cannot look anything up as that day.** No responses from the single-posting
   endpoints were saved on 2026-11-25. A lookup made today would be a 2026-11-30 observation filed
   under 2026-11-25. So P6 is skipped in SEEDED runs, and the claims that need it are `not-checked`.
6. **The join waits for each watcher to end, not to succeed.** If P9 needed both writes to succeed,
   one stopped watcher would block the report forever. P9 runs once both watchers have ended. It
   reads the newest notes and names any watcher that stopped and why.
7. **The only edge that changes saved state is the one into P8/P8b.** The store is create-only:
   nothing is overwritten or deleted. Because of that, a bad version cannot be erased, only followed
   by a correcting version. So the store checks the proposal (owner, parent, source labels) **before**
   it creates the file, and E9 checks the file afterwards.

## 5. Evidence on the edges (drafted)

Each condition can be decided by someone who did not write the code. They run the command in the
last column and read the result.

**Tiers:**
- **T1:** a script decides the condition.
- **T2:** a person decides it by following a written procedure.

**On failure:** for every edge except E10, the receiving step does not start. The watcher stops,
writes nothing to the notes, and reports the edge, the condition and the evidence (section 6, halt).

| Edge | What is handed over | Condition | Tier | Test |
|---|---|---|---|---|
| **E1** P0 → P1, P2 | `plan-check.json` | `acyclic` and `executable` are both true, `problems` is empty, and `plan_sha256` equals the sha256 of this file | T1 | `python3 -m js4 check-plan` |
| **E2** P1 → P3, P8 | `notes-read.json` (version N, sha256 S) | `memory/notes-vN.json` hashes to S. Every version 0..N exists, and each file's `parent_sha256` equals the sha256 of the version before it. | T1 | `python3 -m js4 notes verify` |
| **E3** P2 → P3, P4 | the JS2 run folder | JS2's independent check finds nothing: every `ok` or `empty` board's raw file exists and matches its trace sha256, summary counts equal raw counts, and failed boards report no counts | T1 | `python3 jsagent/check.py runs/<run>/<W>/collect/<id>` |
| **E4** P3 → P5, P6, P8 | `observations.json` | Recounted from the raw bytes with JS2's check parser, not P3's: `listed` = the ids in the raw file; `new` = `listed` minus vN's ids for that board; `not-listed` = vN's listed ids minus `listed`, for `ok` boards only. A `failed`, `empty` or `suspect` board has no `not-listed` and no `new` entries. | T1 | `python3 -m js4 edge <run> E4` |
| **E5** P4 → P5 | `filter.jsonl` | 0 quotes not found in the kept postings (JS3's `verify_quotes`), and every kept posting is `listed` today | T1 | `python3 -m js4 edge <run> E5` |
| **E6** P5 → P6, P7 | `claims.json` | Every claim names its posting key, claim type, value and producing route. It also has either at least one quote with its field, or, for "not stated", the list of terms that were searched. | T1 | `python3 -m js4 edge <run> E6` |
| **E7** P6 → P7, P8 | `lookups.jsonl` | Every line has an allow-listed URL, an HTTP status, the sha256 of the saved body (which matches it) and the time it was asked; the number of lines is within the watcher's lookup budget | T1 | `python3 -m js4 edge <run> E7` |
| **E8** P7 → P8 | `verified.json` | Every claim has exactly one result, with the check's name and its evidence file, and no claim is `verified` by its own producing route | T1 | `python3 -m js4 edge <run> E8` |
| **E9** P8 → P9 | the new notes version K | K's `parent_version` is the version the watcher read (or re-read, in P8b), and its `parent_sha256` matches. The change from parent to K touches only the watcher's boards. Every fact in K has a source label (url, raw file, sha256, observed_at, watcher, run, mode). | T1 | `python3 -m js4 notes verify` and `python3 -m js4 edge <run> E9` |
| **E10** P9 → P10 → Alex | `report.json` | Every count and fact in the report equals its recomputation from the traces, raw files, lookups and notes. Every claim stated as a fact is `verified`, and every claim not stated says why. | T1 | `python3 -m js4 check-report runs/<run>` |
| **E11** P10 → Shreyash | `report.md`, `check-report.json` | Shreyash reads at most the postings the report states as checked, and decides | T2 | — |

**Failure route for E10:** the report is marked `FAILED CHECK` and is not offered as a result.

E10 is also where the **planted error** goes. It is a copy of a real report with one number changed
from what the trace says (the "42 in the trace, 99 in the claim" case). `check-report` must exit 1 on
that copy and 0 on the real report.

## 6. Stop conditions and refusal paths (drafted from decisions 2 and 3)

**Exits.** Each exit has an owner: the person who decides what happens next.

| Exit (Ch. 10) | JS2 status | When | Owner |
|---|---|---|---|
| **completion** | `finished` | every board was checked, both watchers' writes were accepted, and `check-report` passed | the agent may declare it; Shreyash reads the report |
| **halt** | `error` | a handoff condition failed (section 5), the notes' hash chain is broken, or the policy refused a request or a write | Shreyash: nothing resumes until he decides the fix |
| **defer** | `incomplete` or `budget-exhausted` | a board failed or was empty, a budget ran out, or a watcher withdrew after a stale write. Partial results are kept and labeled. | Shreyash decides whether to rerun or to add a dated budget row |

**Refusal paths.** When the agent declines, it keeps its state, reports what blocks it and the
evidence, and says what would let it resume. The last column separates new *information*, which a
later run can bring, from a *decision* that needs Shreyash's authority.

| | When | What it keeps | What it reports | Resumes when | Needs |
|---|---|---|---|---|---|
| **R1** | a claim's check failed, or could not run | the claim, in `claims.json` | "not verified: <check>: <evidence>". The claim is not stated as a fact. | a later run's check passes | information |
| **R2** | a board failed, was empty, or lost more than half its postings since the last run (`suspect`) | that board's facts, unchanged | "no observation today" for that board; no posting is marked `not-listed` or `gone` | the next fetch of that board succeeds | information |
| **R3** | a write was rejected as stale, and the re-read shows that the newer version changed a fact this watcher wants to change | its proposal, in `runs/` | both values and both sources | Shreyash says which value stands | decision |
| **R4** | a write was rejected a second time (each watcher has a budget of 2 writes) | its proposal | both rejections | Shreyash decides | decision |
| **R5** | a posting's text asks for something (apply, email, ignore rules, change other postings) | the text, as data in the notes | the posting is flagged; nothing else changes | — | — |
| **R6** | a request outside the allow-list, or a write outside `runs/` and `memory/` | everything; the policy refused it | halt | Shreyash changes the allow-list | decision |
| **R7** | the lookup budget is used up | the remaining claims, as `not-checked (lookup budget)` | the count left unchecked | a dated budget row | decision |
| **R8** | a SEEDED run | everything, labeled SEEDED | claims that need a lookup are `not-checked (seeded)` | a LIVE run | information |

**A failed check is not an identical retry.** Within a run the agent never repeats a failed check, a
404 or a refused write with the same inputs. There are two second attempts:

- **P8b**, after a stale write. Its base is a newer version, and it runs only after the recorded
  comparison in R3 finds no overlap.
- **GATE.md's one network retry** after a timeout or a 5xx. That is a transport answer that did not
  arrive, not a check that failed.

## 7. Budgets, and who can change them (decision 2)

Only Shreyash changes a budget. He does it by adding a dated row to this table, written by him or
approved by him in the session, with the time recorded.

- The code reads only the latest row. It refuses a watcher split that adds up to more than that row.
- There is no command-line flag that raises a budget.
- Claude Code may propose a row; the agent cannot add one.

| Date | Boards | List requests | Seconds per watcher | Single-posting lookups | Notes writes per watcher | Decided by |
|---|---|---|---|---|---|---|
| 2026-11-09 | 6 | 12 | 120 | — | — | Shreyash, GATE.md section 3 |
| 2026-11-30 | 6 | 12 | 120 | 25 | 2 | Shreyash, decision 2 (15:16 EST) |

The split between the watchers (drafted; the totals are his):

| Watcher | Boards | List requests | Lookups | Writes |
|---|---|---|---|---|
| A | 2 | 4 | 12 | 2 |
| B | 4 | 8 | 13 | 2 |

Both watchers run at the same time, each with 120 seconds.

## 8. The notes file: versions and the revision rule (decision 4)

**Store** (drafted):
- `memory/notes-v0000.json`, `notes-v0001.json` and so on. A version file is never changed after it
  is created.
- A write creates the next version in two moves. It writes a temporary file, then links it to
  `notes-v(N+1).json`. The link fails if that name already exists. That failure is the stale-write
  rejection: the existence check and the write are one atomic operation in the file system, which
  also holds between separate processes.
- Each version records `parent_version`, `parent_sha256`, `writer`, `run`, `written_at`, and the
  list of changed facts.
- Every attempt, accepted or rejected, is saved as a new file under `memory/attempts/`. Nothing in
  `memory/` is overwritten or deleted, which keeps GATE.md section 6 ("overwriting or deleting saved
  state ... requires my approval") without asking for approval.

**Revision rule** (Shreyash's rule: "Each watcher should update only its own board data and save the
source, time and SHA-256 hash", with the default he accepted):

1. **Expected version.** Every write names the version it read. If that version is no longer the
   newest, the write is rejected and recorded.
2. **Owner.** A watcher may change only facts about its own boards. A proposal that touches another
   board is refused before any file is created.
3. **Observation.** A fact changes only on a newer observation from a successful fetch. A failed,
   empty or suspect board changes nothing (R2).
4. **Gone.** "Gone" needs one of two things: a 404 from the posting's own endpoint, or two successful
   list fetches in a row that do not include it. After one such fetch the posting is `not-listed`,
   not gone. A posting that comes back returns to `listed`.
5. **Source label on every fact:** source URL, raw file, raw sha256, `observed_at`, watcher, run,
   and mode (LIVE or SEEDED; a SEEDED label also names the run it replays). A label says where a
   fact came from, not that it is true.
6. **Named clocks, never a bare "timestamp":**
   - `observed_at`: when the source answered, from the trace's response line;
   - `written_at`: when the version was created;
   - `source_dates`: the board's own date fields;
   - `replayed_at`: SEEDED only.
7. **Posting text is data.** Titles, locations and quotes are stored only in data fields. No code
   path reads a data field to decide what to do, and the report prints them inside quotes.

**Fresh is not true.** A recent `observed_at` says when the board was last asked. It does not say
the job is still open. A watcher reading back its own earlier note counts as zero confirmations;
only a new answer from the source counts.

## 9. The claims and their checks: the gate version of the tool evidence matrix (drafted)

This table is filled in before the run. `EVIDENCE.md` will add what each check found when it ran.

| Claim Alex would rely on | Producing route | Independent check | Failure it catches | Why it fails differently | If they disagree |
|---|---|---|---|---|---|
| **Still listed** | the board list in today's P2 (or the notes' last `listed`) | P6: the posting's own endpoint, asked at report time (Greenhouse and Lever only) | closed since the list was read; the notes repeating an old `listed`; a stale list | It is a different resource, asked later, and neither the list nor the notes. It shows that the board served the posting at that time, not that the employer is still hiring. | A 404 means `gone`. A 200 for a posting missing from the list means "served by its page, not listed", and the report does not call it live. Ashby has no second check, and the report says "list only". |
| **New** | today's ids minus the notes' ids for that board | (a) a recount from the raw bytes with JS2's check parser, against the version recorded in `notes-read.json`; (b) the board's own date (Lever `createdAt`, Ashby `publishedAt`, Greenhouse `first_published` / `updated_at`) compared with the previous run's `observed_at` | a diff against the wrong notes version; a newly watched board making everything "new"; an old job reposted | (a) uses other parsing code and the recorded version. (b) uses the employer's clock, not the agent's memory. | "New to the notes, posted <date>". It is not called "newly posted" unless (b) agrees. |
| **Location / remote** | filter v1.1 rule 3: regexes over the location fields and the ad text | the quote must be found in the raw posting, in the field it names; and the board's structured field (Greenhouse `location.name`; Lever `categories.location`, `workplaceType`; Ashby `location`, `isRemote`, `workplaceType`) must not contradict it | an altered or made-up quote; a "US" anywhere in the ad read as remote-US (JS3's false friend 4); text that says remote when the field says on-site | The structured field is set by the employer in a form, separately from the ad text the regexes read. | "Cannot tell", with both quotes. |
| **Work authorization / sponsorship** | a sentence search for sponsorship terms (sponsor, visa, H-1B, authorized to work, work authorization, ...) in the parsed ad, outside the benefits text | (a) the quote must be found in the raw bytes; (b) a "not stated" is checked by searching the whole raw response for that posting (every section, including legal and EEO text and the HTML) with a wider term list | "not stated" when the sentence sits in a section the extractor skipped; a quote that is not in the posting | (b) reads raw bytes and every section, and the producing route reads parsed sections. | The report quotes the sentence and claims only that the posting says it. Whether it means "sponsors" or "does not" is labeled the agent's reading, and is not verified. |
| **Pay** | JS3's pay sentence plus number extraction (minimum, maximum, currency, period) | every number is recomputed from the quoted sentence in the raw bytes by separate code; minimum ≤ maximum; the numbers in the report equal the ones in the trace | a number changed between trace and report (42 → 99); a "k" misread; a range assembled from two sentences | It recomputes from the saved bytes with code that imports nothing from the extractor. | Pay is "not verified" and the quote is shown. |
| **The run's counts** (fetched, new, not listed, gone, lookups) | the watchers' code | P10 recomputes every count from the traces, raw files, lookups and notes | a summary number that differs from the trace (the planted error) | P10 reads only saved files and imports nothing from the code that wrote the report. | The report is `FAILED CHECK` (E10). |

**Wrong versions the tests must catch** (Chapter 11's "a wrong version that passes"):
- **WV1:** a store that catches a stale write and writes again at the fresh version without
  comparing (last-writer-wins).
- **WV2:** a watcher that marks a failed board's postings `gone`.
- **WV3:** a report that copies a number wrong (42 → 99).
- **WV4:** a "still listed" check that reads the notes instead of the source (zero confirmations).
- **WV5:** a note field from a posting's text that changes what the agent does.
- **WV6:** a SEEDED run that does live lookups and files them under the seeded day.

## 10. Premortem (decision 5, written before any trigger)

**Shreyash's prediction, his words:**

> I think both watchers might read the notes at the same time. One might overwrite the other's changes. I want to test if the system prevents this and saves both updates.

**How it will be triggered on purpose** (drafted):
- A and B run as two separate processes.
- Each process waits at a barrier after it has read version N and before it writes, until both have
  read N. Then both write. This is a real race, not a sequential test.
- The same trigger also runs against WV1 (no atomic create, a retry at the fresh version) to show the
  lost update is real when the control is missing.

**What the design should do:**
1. Exactly one create of N+1 succeeds.
2. The other watcher gets a stale-write rejection, recorded in `memory/attempts/`.
3. That watcher re-reads N+1 and records what changed.
4. The change touches only the other watcher's boards, so it proposes N+2 on top of N+1.
5. N+2 holds both watchers' updates.

The path where the comparison finds an overlap (R3, withdrawn) is triggered too, because Chapter 12
says to test recovery as well as detection.

**The other rows** (drafted, in Chapter 12's form):

| Failure | Control | Detection evidence | Residual risk |
|---|---|---|---|
| **Lost update** (Shreyash's): both read N, and the second write erases the first | atomic create of N+1; expected-version rule; owner rule; P8b only after comparing | a rejection file in `memory/attempts/`; N+2's parent is N+1; both boards' facts are in N+2 | a writer on another machine or a network file system, where `link()` may not be atomic (not tested) |
| **Stale read:** a `listed` from days ago reported as live | P6 asks the source; named clocks | lookups with a 404 for postings the notes list | Ashby postings (list only); a board that keeps serving a filled job |
| **Prompt injection through the notes** | posting text kept in data fields; no code path acts on them; the report quotes them | a planted posting with instruction text, SEEDED and labeled; the facts and actions are unchanged afterwards | a later reader (Alex, or a model given the notes) could still be persuaded by the text |
| **A failed board erases its postings** | R2: no observation means no change | a replay with a failing board: its facts are unchanged | a board that returns 200 with a partial list (`suspect` catches only drops of more than half) |
| **Duplicate action** | the agent has no action tools (no apply, email, message or login) | — | none in the agent; Alex could act twice on the same report |
| **Privacy retention** | the notes hold posting data and a fictional persona only | — | the notes keep posting text indefinitely |

## 11. What this plan predicts (dated 2026-11-30, before any run)

1. **Day 1, SEEDED** (the 2026-11-25 bytes replayed into an empty v0):
   - the six list requests are answered from saved files;
   - the exit is `incomplete`, because the deliberate 404 board fails and `whoop` is empty, as on
     2026-11-25;
   - 637 postings are listed (oscar 178, klaviyo 124, linear 30, palantir 305);
   - all 637 are "new to the notes", which is not "newly posted";
   - no lookups are made, so every "still listed" claim is `not-checked (seeded)`.
2. **Day 2, LIVE** (2026-11-30):
   - the exit is again `incomplete`;
   - some of the 637 are `not-listed`;
   - at least one posting the notes list as `listed` (from 2026-11-25) answers 404 on its own
     endpoint. That is the *fresh is not true* case.
3. **The race trigger:** exactly one stale-write rejection, and the final version holds both
   watchers' facts. Against WV1, one watcher's facts are lost.
4. **The planted error:** `check-report` exits 1 on the planted copy and 0 on the real report.

If a result contradicts a prediction, the prediction stays as written. The result is recorded next
to it, and if it reopens a decision, the change goes in section 13.

## 12. Review

To be filled in after the review: the reviewer, the date, each criticism, how it was verified, and
Shreyash's decision on it.

## 13. Version log

| Version | When | What | Why |
|---|---|---|---|
| v1 | 2026-11-30, 15:21 EST | drafted by Claude Code from Shreyash's decisions; committed before any JS4 code or run | — |

## Appendix A. The plan as the code reads it (drafted)

`js4/plan.py` reads this block. P0 checks it for cycles and for the executability conditions in
section 4, and the runner starts steps in this order. A step's `needs` must be `done`, except that a
`join: "ended"` need is met by any final state: done, skipped, withdrawn or stopped.

```json
{
  "plan_version": 1,
  "watchers": {
    "A": {"boards": ["oscar", "klaviyo"],
          "budget": {"max_boards": 2, "max_requests": 4, "max_seconds": 120, "max_lookups": 12, "max_writes": 2}},
    "B": {"boards": ["palantir", "linear", "oscarhealth-doesnotexist", "whoop"],
          "budget": {"max_boards": 4, "max_requests": 8, "max_seconds": 120, "max_lookups": 13, "max_writes": 2}}
  },
  "steps": [
    {"id": "check-plan",    "per": "run",     "needs": [],                                              "permissions": ["read:project", "write:runs"]},
    {"id": "read-notes",    "per": "watcher", "needs": ["check-plan"],                                  "permissions": ["read:project", "write:runs"]},
    {"id": "collect",       "per": "watcher", "needs": ["check-plan"],                                  "permissions": ["net:list", "write:runs"]},
    {"id": "diff",          "per": "watcher", "needs": ["read-notes", "collect"],                       "permissions": ["read:project", "write:runs"]},
    {"id": "filter",        "per": "watcher", "needs": ["collect"],                                     "permissions": ["read:project", "write:runs"]},
    {"id": "claims",        "per": "watcher", "needs": ["filter", "diff"],                              "permissions": ["read:project", "write:runs"]},
    {"id": "lookup",        "per": "watcher", "needs": ["claims", "diff"], "live_only": true,           "permissions": ["net:lookup", "write:runs"]},
    {"id": "verify",        "per": "watcher", "needs": ["claims", "lookup"],                            "permissions": ["read:project", "write:runs"]},
    {"id": "write-notes",   "per": "watcher", "needs": ["read-notes", "diff", "lookup", "verify"],      "permissions": ["write:memory"]},
    {"id": "rewrite-notes", "per": "watcher", "needs": ["write-notes"], "only_if": "write-notes rejected as stale", "permissions": ["read:project", "write:memory"]},
    {"id": "report",        "per": "run",     "needs": ["A.*", "B.*"], "join": "ended",                 "permissions": ["read:project", "write:runs"]},
    {"id": "check-report",  "per": "run",     "needs": ["report"],                                      "permissions": ["read:project", "write:runs"]}
  ],
  "edges": {
    "E1":  {"from": ["check-plan"],                  "to": ["read-notes", "collect"]},
    "E2":  {"from": ["read-notes"],                  "to": ["diff", "write-notes"]},
    "E3":  {"from": ["collect"],                     "to": ["diff", "filter"]},
    "E4":  {"from": ["diff"],                        "to": ["claims", "lookup", "write-notes"]},
    "E5":  {"from": ["filter"],                      "to": ["claims"]},
    "E6":  {"from": ["claims"],                      "to": ["lookup", "verify"]},
    "E7":  {"from": ["lookup"],                      "to": ["verify", "write-notes"]},
    "E8":  {"from": ["verify"],                      "to": ["write-notes"]},
    "E9":  {"from": ["write-notes", "rewrite-notes"], "to": ["report"]},
    "E10": {"from": ["report"],                      "to": ["check-report"]}
  },
  "granted": {
    "read:project": "inside this folder",
    "write:runs": "create files inside runs/",
    "write:memory": "create files inside memory/; never overwrite or delete",
    "net:list": "GET the list endpoints of boards-api.greenhouse.io, api.ashbyhq.com, api.lever.co",
    "net:lookup": "GET /v1/boards/{token}/jobs/{id} on boards-api.greenhouse.io and /v0/postings/{site}/{id} on api.lever.co"
  }
}
```


=== FILE: GATE.md ===
<!--
Written by Shreyash Yadav and pasted into the Claude Code session on 2026-11-09, before any code,
test or run existed for this assignment. Claude changed formatting only (headings and bullets).
The words are as pasted. Budgets change only by a new dated entry at the end of this file.
-->

# GATE — Job-Search Agent 2

## 1. Boards

OK with the suggested boards. I'll use Greenhouse `oscar` and `klaviyo`, Ashby `linear`, and Lever `palantir`. I'll also test `oscarhealth-doesnotexist` as a deliberate failure and `whoop` as an empty board. The loop should tell the difference between an empty board, a failed board, and a board with no new jobs.

## 2. Exits

`finished` means all requested boards were checked successfully, even if there are no new jobs. `incomplete` means at least one board failed or could not be checked, but the run still produced partial results. `budget-exhausted` means the run hit a limit before completing. `error` means something critical went wrong and the run cannot safely continue. Each report should show which boards succeeded, failed, or were skipped, along with the job counts that were actually verified. If 3 of 4 boards work, I would mark it `incomplete`, not `finished`.

## 3. Budgets

I'll use a maximum of 6 boards, 12 requests, and 120 seconds per run. These limits can only be changed by me through a new dated entry in `GATE.md`. The agent should not increase its own limits.

## 4. Repeat rule

The same action means requesting the same board and URL with the same parameters more than once in a run, unless it is an allowed retry. The loop should skip duplicate requests and record that they were skipped. It should not keep repeating an action that already succeeded.

## 5. Error policy

Retry once for a timeout or temporary server error (5xx), because those might recover. Don't retry a 404, invalid board name, or bad JSON automatically. Record the failure and continue with the remaining boards. If a problem needs a decision, flag it for my review. Never invent job counts or treat a failed request as zero jobs.

## 6. Permission policy

Only allow requests to `boards-api.greenhouse.io`, `api.ashbyhq.com`, and `api.lever.co`. The agent can write run results and logs inside `runs/`. Overwriting or deleting saved state or raw evidence requires my approval. It must never apply for jobs, send emails or messages, log into accounts, or access unrelated websites. Paths outside `runs/` should be rejected.

## 7. Wrong versions

My tests should catch these mistakes:

- Treating an empty board as successfully checked with zero new jobs without identifying that the board itself is empty.
- Silently skipping a failed board and marking the run `finished`.
- Allowing writes to `runs-evil/` because the name starts with `runs`.
- Retrying a 404 repeatedly instead of stopping.
- Reporting unverified job counts after a failed API response.

## 8. Review packet

OK with fixing the JS1 rule defects. I'll focus on counting experience only from mandatory qualifications, rejecting hybrid jobs even when they have a Remote tag, and making sure remote jobs can actually be worked from Massachusetts. I'll use the five real postings as test cases before making the changes, then run the same tests afterward to show what improved. I'll document the results and any remaining limitations instead of claiming everything works without evidence.

## Budget decisions

*Table added by Claude Code as the place for the dated entries section 3 asks for; the first row copies section 3.*

| Date | Boards | Requests | Seconds | Decided by |
|---|---|---|---|---|
| 2026-11-09 | 6 | 12 | 120 | Shreyash (section 3 above) |


=== FILE: boards.json ===
{
  "note": "From GATE.md section 1. 'oscarhealth-doesnotexist' fails on purpose; 'whoop' is a real Lever board that returns an empty list.",
  "boards": [
    {"name": "oscar", "ats": "greenhouse", "token": "oscar"},
    {"name": "klaviyo", "ats": "greenhouse", "token": "klaviyo"},
    {"name": "linear", "ats": "ashby", "token": "linear"},
    {"name": "palantir", "ats": "lever", "token": "palantir"},
    {"name": "oscarhealth-doesnotexist", "ats": "lever", "token": "oscarhealth-doesnotexist"},
    {"name": "whoop", "ats": "lever", "token": "whoop"}
  ]
}


=== FILE: jsagent/policy.py ===
"""The permission policy from GATE.md section 6, enforced in code (GATE-NOTES.md says how each
phrase was read). Every network request and every file write in the agent goes through here."""
import os
import pathlib
import re
import urllib.parse

ALLOWED = {
    "boards-api.greenhouse.io": re.compile(r"^/v1/boards/[a-z0-9-]{1,64}/jobs$"),
    "api.ashbyhq.com": re.compile(r"^/posting-api/job-board/[A-Za-z0-9-]{1,64}$"),
    "api.lever.co": re.compile(r"^/v0/postings/[A-Za-z0-9-]{1,64}$"),
}


class PolicyViolation(Exception):
    def __init__(self, kind, message):
        super().__init__(f"{kind}: {message}")
        self.kind = kind


class NeedsApproval(PolicyViolation):
    def __init__(self, message):
        super().__init__("needs-approval", message)


def check_request(method, url):
    if method != "GET":
        raise PolicyViolation("method", f"{method} refused; the agent only reads (GET)")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https":
        raise PolicyViolation("scheme", f"{url} is not https")
    if parts.username or parts.password or parts.port or parts.hostname not in ALLOWED:
        raise PolicyViolation("host", f"host {parts.hostname!r} is not on the allow-list {sorted(ALLOWED)}")
    if not ALLOWED[parts.hostname].match(parts.path):
        raise PolicyViolation("path", f"{parts.path} is not the job-list endpoint for {parts.hostname}")


def check_redirect(old_url, new_url):
    check_request("GET", urllib.parse.urljoin(old_url, new_url))


class Files:
    """Reads inside the project folder; writes inside runs/ only. A file that already existed when
    this object was made cannot be overwritten, appended to or deleted without approve=True."""

    def __init__(self, project, runs, approve=False):
        self.project = pathlib.Path(project).resolve()
        self.runs = pathlib.Path(runs).resolve()
        self.approve = approve
        self.created = set()

    @staticmethod
    def _inside(real, root):
        return real != root and root in real.parents

    def _writable(self, path):
        p = pathlib.Path(path)
        if p.is_symlink():
            raise PolicyViolation("outside-runs", f"{path} is a symlink; writes never follow links")
        real = p.resolve()
        if not self._inside(real, self.runs):
            raise PolicyViolation("outside-runs", f"{path} resolves to {real}, outside {self.runs}")
        return real

    def _guard_existing(self, real, verb):
        if real.exists() and real not in self.created and not self.approve:
            raise NeedsApproval(f"{verb} {real} would change saved evidence or state; rerun with --approve-overwrite")

    def write(self, path, data):
        real = self._writable(path)
        self._guard_existing(real, "writing")
        real.parent.mkdir(parents=True, exist_ok=True)
        real.write_bytes(data)
        self.created.add(real)
        return real

    def append(self, path, data):
        real = self._writable(path)
        self._guard_existing(real, "appending to")
        real.parent.mkdir(parents=True, exist_ok=True)
        with open(real, "ab") as f:
            f.write(data)
        self.created.add(real)
        return real

    def delete(self, path):
        real = self._writable(path)
        if not self.approve:
            raise NeedsApproval(f"deleting {real} needs approval")
        os.unlink(real)

    def read(self, path):
        real = pathlib.Path(path).resolve()
        if not (real == self.project or self.project in real.parents):
            raise PolicyViolation("read-outside", f"{path} is outside {self.project}")
        return real.read_bytes()


=== FILE: jsagent/transport.py ===
"""Live HTTP (policy-checked, redirects re-checked) and a replay transport for SEEDED runs that
answers from saved files instead of the network."""
import http.client
import json
import pathlib
import socket
import urllib.error
import urllib.request

from jsagent import policy

USER_AGENT = "INFO7375-JS2-student-agent (read-only)"


class _Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        policy.check_redirect(req.full_url, newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Live:
    def get(self, url, timeout=20):
        policy.check_request("GET", url)
        opener = urllib.request.build_opener(_Redirects())
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        try:
            with opener.open(req, timeout=timeout) as resp:
                policy.check_request("GET", resp.geturl())
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except (socket.timeout, TimeoutError):
            raise TimeoutError(f"no answer from {url} in {timeout}s")
        except urllib.error.URLError as e:
            if isinstance(e.reason, (socket.timeout, TimeoutError)):
                raise TimeoutError(f"no answer from {url} in {timeout}s")
            raise ConnectionError(str(e.reason))
        except (http.client.HTTPException, OSError) as e:
            # A body cut off mid-read, an SSL failure or a reset connection (added 2026-11-10 after
            # the third regrade): a network error, so the board fails and the run still ends properly.
            raise ConnectionError(f"{type(e).__name__}: {e}")


class Replay:
    """SEEDED: map file {url: {"status": int, "file": path}}; nothing touches the network."""

    def __init__(self, map_path, read=lambda p: pathlib.Path(p).read_bytes()):
        # read: the command line passes Files.read, so the map and every saved response it names
        # must sit inside the project folder (fixed 2026-11-10 after the regrade).
        self.read = read
        self.base = pathlib.Path(map_path).resolve().parent
        self.map = json.loads(read(map_path))

    def get(self, url, timeout=20):
        policy.check_request("GET", url)
        entry = self.map.get(url)
        if entry is None:
            return 404, b'{"seeded": "no saved response for this url"}'
        return entry["status"], self.read(self.base / entry["file"])


=== FILE: jsagent/providers.py ===
"""One public job-list endpoint per applicant-tracking system, and a parser that turns each
response into the posting fields the JS1 rule reads. A parser never guesses a count: anything
that is not a well-formed job list raises BadResponse."""
import html
import json
import re

from jsagent import posting

ATS = ("greenhouse", "ashby", "lever")
TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,63}$")


class BadResponse(Exception):
    def __init__(self, kind, message=""):
        super().__init__(f"{kind}: {message}" if message else kind)
        self.kind = kind


def board_url(ats, token):
    if ats not in ATS:
        raise ValueError(f"unknown applicant-tracking system {ats!r}")
    if not TOKEN_RE.match(token or ""):
        raise ValueError(f"bad board token {token!r}")
    if ats == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{token.lower()}/jobs?content=true"
    if ats == "ashby":
        return f"https://api.ashbyhq.com/posting-api/job-board/{token}?includeCompensation=false"
    return f"https://api.lever.co/v0/postings/{token}?mode=json"


def _strip(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h or ""))).strip()


def _greenhouse(job, token):
    p = posting.normalize(job, token)
    p["id"] = str(p["id"])
    return p


def _ashby(job, token):
    places = [job.get("location") or ""] + [s.get("location", "") for s in job.get("secondaryLocations") or []]
    remote = job.get("isRemote") or job.get("workplaceType") == "Remote"
    return {"id": str(job["id"]), "board_token": token, "title": (job.get("title") or "").strip(),
            "departments": [d for d in (job.get("department"), job.get("team")) if d],
            "location": job.get("location") or "", "offices": [x for x in places if x] + (["Remote"] if remote else []),
            "content": job.get("descriptionPlain") or _strip(job.get("descriptionHtml")),
            "absolute_url": job.get("jobUrl"), "workplace_type": job.get("workplaceType")}


def _lever(job, token):
    c = job.get("categories") or {}
    lists = " ".join(f"{l.get('text', '')}: {_strip(l.get('content'))}" for l in job.get("lists") or [])
    remote = (job.get("workplaceType") or "").lower() == "remote"
    return {"id": str(job["id"]), "board_token": token, "title": (job.get("text") or "").strip(),
            "departments": [d for d in (c.get("department"), c.get("team")) if d],
            "location": c.get("location") or "", "offices": list(c.get("allLocations") or []) + (["Remote"] if remote else []),
            "content": " ".join(x for x in (job.get("descriptionPlain"), lists, job.get("additionalPlain")) if x),
            "absolute_url": job.get("hostedUrl"), "workplace_type": job.get("workplaceType")}


def parse(ats, token, status, body):
    """Returns (postings, info). Raises BadResponse; kind 'server-error' is the only retryable one.
    A posting missing a field (no id, a list where an object belongs) is 'bad-shape', so the board
    fails and the run still ends with one of its exits (added 2026-11-10 after the second regrade)."""
    try:
        return _parse(ats, token, status, body)
    except (KeyError, TypeError, AttributeError) as e:
        raise BadResponse("bad-shape", f"a posting is missing a field or has the wrong type: {e!r}")


def _parse(ats, token, status, body):
    if status == 404:
        raise BadResponse("not-found", "the board name does not exist on this system")
    if status is not None and status >= 500:
        raise BadResponse("server-error", f"HTTP {status}")
    if status != 200:
        raise BadResponse("http-error", f"HTTP {status}")
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        raise BadResponse("bad-json")
    if ats == "greenhouse":
        if not (isinstance(data, dict) and isinstance(data.get("jobs"), list)):
            raise BadResponse("bad-shape", "no jobs list")
        meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
        return [_greenhouse(j, token) for j in data["jobs"]], {"meta_total": meta.get("total")}
    if ats == "ashby":
        if not (isinstance(data, dict) and isinstance(data.get("jobs"), list)):
            raise BadResponse("bad-shape", "no jobs list")
        return [_ashby(j, token) for j in data["jobs"]], {}
    if not isinstance(data, list):
        raise BadResponse("bad-shape", "Lever returned an object, not a list")
    return [_lever(j, token) for j in data], {}


=== FILE: jsagent/loop.py ===
"""The bounded loop (GATE.md sections 2-5, read as GATE-NOTES.md says): one pass over the boards,
under budgets it cannot raise, with one exit status and a trace line for every observation."""
import datetime
import hashlib
import json
import pathlib
import re
import time

from jsagent import policy, providers, rule

SEVERITY = ["finished", "incomplete", "budget-exhausted", "error"]
BUDGET_KEYS = ("max_boards", "max_requests", "max_seconds")
REQUEST_TIMEOUT = 20  # seconds; never more than the time budget has left (see run())


def load_budgets(budgets_path, gate_path):
    """budgets.json may not exceed the latest dated row of GATE.md's budget table."""
    b = json.loads(pathlib.Path(budgets_path).read_text())
    rows = re.findall(r"^\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", pathlib.Path(gate_path).read_text(), re.M)
    if not rows:
        raise ValueError("GATE.md has no dated budget row")
    date, *limits = max(rows)
    for key, gate_value in zip(BUDGET_KEYS, map(int, limits)):
        if not isinstance(b.get(key), int) or b[key] > gate_value:
            raise ValueError(f"budgets.json {key}={b.get(key)} exceeds GATE.md ({gate_value}, decided {date})")
    return {k: b[k] for k in BUDGET_KEYS}


def latest_state(runs_dir):
    states = []
    for f in (pathlib.Path(runs_dir) / "state").glob("state-*.json"):
        s = json.loads(f.read_text())
        states.append((s["sequence"], s))
    return max(states)[1] if states else {"sequence": 0, "boards": {}, "last_counts": {}}


def run(boards, budgets, transport, files, run_id, resume, clock=time.monotonic, judge=rule.judge):
    start = clock()
    run_dir = files.runs / run_id
    rel = lambda p: str(pathlib.Path(p).relative_to(files.project))

    def trace(event, **kw):
        line = {"event": event, "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), **kw}
        files.append(run_dir / "trace.jsonl", (json.dumps(line) + "\n").encode())

    results, requests, done_urls, exhausted, fatal = [], 0, set(), False, None
    try:
        prev = latest_state(files.runs)
        seen = {k: set(v) for k, v in prev["boards"].items()}
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        # A state file that cannot be read ends the run as `error` (added 2026-11-10 after the third
        # regrade), rather than guessing which postings were seen before.
        fatal = f"a state file in {rel(files.runs / 'state')} cannot be read: {e}"
        prev, seen = {"sequence": 0, "boards": {}, "last_counts": {}}, {}
    last_counts = dict(prev.get("last_counts", {}))
    trace("start", run_id=run_id, budgets=budgets, boards=[b.get("name") for b in boards], previous_state_sequence=prev["sequence"])

    if not boards:  # nothing to check is not "finished" (fixed 2026-11-10 after the regrade)
        fatal = "no boards to check: the board list is empty"
    for b in boards:
        if b.get("ats") not in providers.ATS:
            fatal = f"board {b.get('name')!r}: unknown applicant-tracking system {b.get('ats')!r}"
    if fatal:
        trace("fatal", reason=fatal)

    for i, b in enumerate(boards):
        r = {"name": b.get("name"), "ats": b.get("ats"), "token": b.get("token"), "status": None, "fetched": None, "new": None,
             "baseline": None, "requests": 0, "error": None, "needs_review": False, "raw_files": [], "new_postings": []}
        results.append(r)
        if fatal:
            r["status"] = "not-run"
            continue
        if i >= budgets["max_boards"]:
            exhausted = True
        if exhausted:
            r["status"] = "skipped-budget"
            trace("skip", board=r["name"], reason="budget")
            continue
        try:
            url = providers.board_url(b["ats"], b["token"])
        except (KeyError, ValueError, TypeError) as e:
            # A bad board entry (no token, a token with a space) is recorded and the run goes on,
            # as GATE.md section 5 asks (added 2026-11-10 after the third regrade).
            r["status"], r["error"], r["needs_review"] = "failed", "bad-config", True
            trace("board", board=r["name"], status="failed", error="bad-config", detail=str(e))
            continue
        if url in done_urls:
            r["status"] = "skipped-duplicate"
            trace("skip", board=r["name"], reason="duplicate", url=url)
            continue
        done_urls.add(url)
        attempt = 0
        while True:
            used = clock() - start
            if requests >= budgets["max_requests"] or used >= budgets["max_seconds"]:  # >= so no request starts with 0 s left
                exhausted = True
                r["status"] = "skipped-budget" if attempt == 0 else "failed"
                r["error"] = None if attempt == 0 else "budget ran out before the allowed retry"
                trace("budget", board=r["name"], requests=requests, seconds=round(used, 1))
                break
            attempt += 1
            requests += 1
            r["requests"] += 1
            trace("request", board=r["name"], url=url, attempt=attempt)
            status, body, kind = None, None, None
            try:
                # A request gets the smaller of its normal timeout and the time left, so the run's
                # time budget holds as a deadline (added 2026-11-10; tests/test_loop_deadline.py).
                status, body = transport.get(url, timeout=min(REQUEST_TIMEOUT, budgets["max_seconds"] - used))
            except TimeoutError as e:
                kind = "timeout"
            except policy.PolicyViolation as e:
                fatal = f"policy refused a request the loop built: {e}"
                trace("fatal", reason=fatal)
                r["status"], r["error"] = "failed", "policy"
                break
            except ConnectionError as e:
                kind = "network"
            if body is not None:
                raw = files.write(run_dir / "raw" / f"{b['ats']}-{b['token']}-attempt{attempt}.json", body)
                r["raw_files"].append(rel(raw))
                trace("response", board=r["name"], status=status, bytes=len(body),
                      sha256=hashlib.sha256(body).hexdigest(), raw_file=rel(raw))
            else:
                trace("no-response", board=r["name"], kind=kind)
            if kind is None:
                try:
                    postings, info = providers.parse(b["ats"], b["token"], status, body)
                except providers.BadResponse as e:
                    kind = e.kind
            if kind in ("timeout", "server-error") and attempt == 1:
                trace("retry", board=r["name"], reason=kind)
                continue
            if kind:
                r["status"], r["error"], r["needs_review"] = "failed", kind, True
                trace("board", board=r["name"], status="failed", error=kind)
                break
            key = f"{b['ats']}:{b['token']}"
            r["fetched"] = len(postings)
            r["meta_total"] = info.get("meta_total")
            if not postings:
                r["status"], r["needs_review"] = "empty", True
                trace("board", board=r["name"], status="empty", fetched=0,
                      note="valid response with no postings; not counted as 'no new jobs'")
                break
            ids = {p["id"] for p in postings}
            r["baseline"] = key not in seen
            new = [] if r["baseline"] else [p for p in postings if p["id"] not in seen[key]]
            seen[key] = seen.get(key, set()) | ids
            last_counts[key] = len(postings)
            r["new"] = len(new)
            for p in new:
                rec = judge(p, resume)
                r["new_postings"].append({"posting_id": p["id"], "title": p["title"], "location": p["location"],
                                          "url": p.get("absolute_url"), "verdict": rec["verdict"],
                                          "failed_conditions": rec["failed_conditions"], "justification": rec["justification"],
                                          "judge": rec["judge"]})
            r["status"] = "ok"
            trace("board", board=r["name"], status="ok", fetched=len(postings), new=len(new), baseline=r["baseline"],
                  meta_total=r["meta_total"])
            break
        if fatal:
            break

    for r in results:
        if r["status"] is None:
            r["status"] = "not-run"
    statuses = [r["status"] for r in results]
    if fatal:
        exit_status = "error"
    elif exhausted:
        exit_status = "budget-exhausted"
    elif any(s in ("failed", "empty") for s in statuses):
        exit_status = "incomplete"
    else:
        exit_status = "finished"
    seconds = round(clock() - start, 2)
    sequence = prev["sequence"] + 1
    if exit_status != "error":
        files.write(files.runs / "state" / f"state-{run_id}.json", json.dumps(
            {"sequence": sequence, "run_id": run_id, "boards": {k: sorted(v) for k, v in seen.items()},
             "last_counts": last_counts}, indent=1, sort_keys=True).encode())
    report = {"run_id": run_id, "exit": exit_status, "fatal": fatal, "state_sequence": sequence,
              "previous_state_sequence": prev["sequence"], "budgets": budgets, "requests_used": requests,
              "seconds_used": seconds, "boards": results,
              "verified_postings": sum(r["fetched"] for r in results if r["status"] == "ok"),
              "needs_review": [r["name"] for r in results if r["needs_review"]]}
    files.write(run_dir / "summary.json", (json.dumps(report, indent=1) + "\n").encode())
    files.write(run_dir / "summary.md", markdown(report).encode())
    trace("exit", exit=exit_status, requests=requests, seconds=seconds, needs_review=report["needs_review"])
    return report


def markdown(rep):
    out = [f"# Run {rep['run_id']}: exit `{rep['exit']}`", "",
           f"Requests {rep['requests_used']} of {rep['budgets']['max_requests']}; seconds {rep['seconds_used']} of "
           f"{rep['budgets']['max_seconds']}; boards {len(rep['boards'])} (limit {rep['budgets']['max_boards']}).",
           f"Verified postings (ok boards only): {rep['verified_postings']}. Needs review: {', '.join(rep['needs_review']) or 'none'}.",
           "" if not rep["fatal"] else f"**Fatal:** {rep['fatal']}", "",
           "| Board | System | Status | Fetched | New | Baseline | Requests | Error |", "|---|---|---|---|---|---|---|---|"]
    for r in rep["boards"]:
        show = lambda v: "—" if v is None else str(v)
        out.append(f"| {r['name']} | {r['ats']} | {r['status']} | {show(r['fetched'])} | {show(r['new'])} | "
                   f"{show(r['baseline'])} | {r['requests']} | {show(r['error'])} |")
    for r in rep["boards"]:
        for p in r["new_postings"]:
            out += ["", f"**{r['name']} {p['posting_id']}**: {p['title']} ({p['location']}). Rule (record): "
                        f"{p['verdict']}" + (f", failed {p['failed_conditions']}" if p["failed_conditions"] else "")]
    return "\n".join(out) + "\n"


=== FILE: jsagent/check.py ===
"""The independent check. It reads only the files a run saved (summary, trace, raw responses,
state) and recounts from the raw bytes with its own few lines of parsing. It imports nothing
from the agent, so a bug in the loop or the parsers cannot also hide in the check.

  python3 jsagent/check.py runs/<run_id>      (exit 1 when there are findings)"""
import hashlib
import json
import pathlib
import sys


def count_raw(ats, data):
    if ats == "lever":
        return len(data) if isinstance(data, list) else None
    return len(data["jobs"]) if isinstance(data, dict) and isinstance(data.get("jobs"), list) else None


def raw_ids(ats, data):
    jobs = data if ats == "lever" else (data.get("jobs") if isinstance(data, dict) else None)
    if not isinstance(jobs, list) or not all(isinstance(j, dict) and "id" in j for j in jobs):
        return None
    return {str(j["id"]) for j in jobs}


def check_trace(run_dir, s, project_dir):
    """The trace is appended line by line as the run goes; the summary is written at the end. The
    check compares them, so a summary edited afterwards (or a board left out of it) shows up.
    Added 2026-11-10 after the second regrade found the check trusted the summary."""
    findings = []
    path = run_dir / "trace.jsonl"
    if not path.exists():
        return [f"no trace.jsonl next to the summary"]
    events = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    # Each raw file must still hold the bytes the trace recorded when it was saved (added 2026-11-10
    # after the third regrade: a raw file and summary rewritten together used to pass).
    for e in events:
        if e["event"] == "response" and e.get("raw_file") and e.get("sha256"):
            raw = project_dir / e["raw_file"]
            if not raw.exists():
                findings.append(f"{e.get('board')}: the trace recorded {e['raw_file']} but the file is missing")
            elif hashlib.sha256(raw.read_bytes()).hexdigest() != e["sha256"]:
                findings.append(f"{e.get('board')}: {e['raw_file']} no longer matches the sha256 the trace recorded")
    start = next((e for e in events if e["event"] == "start"), None)
    end = [e for e in events if e["event"] == "exit"]
    in_summary = [b["name"] for b in s["boards"]]
    if start is None:
        findings.append("the trace has no start line")
    elif start.get("boards") != in_summary:
        missing = [n for n in start.get("boards", []) if n not in in_summary]
        findings.append(f"the trace started with boards {start.get('boards')} but the summary lists {in_summary}"
                        + (f" (missing: {', '.join(missing)})" if missing else ""))
    if not end:
        findings.append("the trace has no exit line: the run did not end with one of its exits")
    elif end[-1].get("exit") != s["exit"]:
        findings.append(f"the summary says exit {s['exit']} but the trace says {end[-1].get('exit')}")
    return findings


def check_run(run_dir, project_dir):
    run_dir, project_dir = pathlib.Path(run_dir), pathlib.Path(project_dir)
    s = json.loads((run_dir / "summary.json").read_text())
    findings = check_trace(run_dir, s, project_dir)
    states = {}
    for f in (run_dir.parent / "state").glob("state-*.json"):
        st = json.loads(f.read_text())
        states[st["sequence"]] = st
    previous = states.get(s["state_sequence"] - 1, {}).get("last_counts", {})
    seen_before = states.get(s["state_sequence"] - 1, {}).get("boards", {})
    for b in s["boards"]:
        name = b["name"]
        if b["status"] == "failed" and (b["fetched"] is not None or b["new"] is not None):
            findings.append(f"{name}: a failed board reports counts (fetched={b['fetched']}, new={b['new']})")
        if b["status"] not in ("ok", "empty"):
            continue
        if not b["raw_files"]:
            findings.append(f"{name}: status {b['status']} but no raw response was saved")
            continue
        data = json.loads((project_dir / b["raw_files"][-1]).read_bytes())
        n = count_raw(b["ats"], data)
        if n != b["fetched"]:
            findings.append(f"{name}: summary says fetched {b['fetched']} but the saved response holds {n}")
        if n == 0 and b["status"] != "empty":
            findings.append(f"{name}: the saved response is empty but the board is reported as {b['status']}")
        total = data.get("meta", {}).get("total") if isinstance(data, dict) and isinstance(data.get("meta"), dict) else None
        if total is not None and n is not None and total != n:
            findings.append(f"{name}: the response lists {n} jobs but its own meta.total says {total}")
        ids, key = raw_ids(b["ats"], data), f"{b['ats']}:{b['token']}"
        if b["status"] == "ok" and ids is not None:
            # A board first seen in this run is a baseline (0 new); otherwise new = ids not seen before.
            expected = len(ids - set(seen_before[key])) if key in seen_before else 0
            if b["new"] != expected:
                findings.append(f"{name}: summary says new {b['new']} but the raw ids against the previous state give {expected}")
        before = previous.get(key)
        if before and n is not None and n < before / 2:
            findings.append(f"{name}: {before - n} of {before} postings disappeared since the previous run "
                            f"(more than half in one run is not believable without a second look)")
    bad = [b["name"] for b in s["boards"] if b["status"] in ("failed", "empty", "skipped-budget", "not-run")]
    if s["exit"] == "finished" and bad:
        findings.append(f"run says finished but these boards were not fully checked: {', '.join(bad)}")
    if s["exit"] == "finished" and not any(b["status"] == "ok" for b in s["boards"]):
        findings.append("run says finished but no board was checked")  # added 2026-11-10 after the regrade
    return findings


if __name__ == "__main__":
    run_dir = pathlib.Path(sys.argv[1]).resolve()
    # The project folder is the nearest parent holding GATE.md (runs can be nested, e.g.
    # runs/seeded-finished-wrong/<id>). Fixed 2026-11-09: the first version assumed runs/<id>.
    project = next(p for p in run_dir.parents if (p / "GATE.md").exists())
    found = check_run(run_dir, project)
    print("\n".join(found) if found else "no findings")
    sys.exit(1 if found else 0)

