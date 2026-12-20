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
