# Plan: Job-Search Agent 4

Pavithra Prasad · INFO 7375 · JS4 · version 1.0, the draft before review · 2026-11-30

Written before any JS4 run. The only network use before this plan was one probe of the public board APIs, saved in `probes/probe-2026-11-30.txt` (seven GETs, no agent code). Claude Code drafted this plan from my JS3 agent and the brief; I approve it before the first run.

## 0. What the run is for, and what it starts from

The agent watches job boards for Rohan Mehta (fictional persona, `data/rohan-mehta.resume.json`). Each run it finds what is new, what is gone and what is still listed, shortlists postings for Rohan, says what each shortlisted posting offers (location, remote, sponsorship, pay), and checks every one of those claims against the source before it remembers them.

Starting point: my JS3 agent at commit `3ba9255` (`fall-2026/pavithra-p/js3-filter-tool-score/`): the Greenhouse, Lever and Ashby collector, filter v1.1, the allow-list policy, the budgets and the seen-IDs file. JS3 is copied in; the JS3 folder is not changed.

Run days:

| Day | Date | What it is |
|---|---|---|
| Day 0 | 2026-11-25 | SEEDED: the five saved responses from my JS3 run `20261125T204144Z`, replayed into memory. Not a JS4 run. |
| Day 1 | 2026-11-30 | Live run, after this plan is committed |
| Day 2 | 2026-12-01 | Live run |

The agent never applies, emails, messages or logs in. It sends GET requests only, to the three allowed hosts.

## 1. The steps

Two watchers run steps S1 to S8 at the same time, as two separate processes, each on its own boards:

* Watcher A: `greenhouse:pinterest`, `greenhouse:figma`
* Watcher B: `lever:spotify`, `ashby:ramp`, `lever:no-such-board` (fails on purpose, as in JS2 and JS3)

S0 runs once before them, S9 and S10 once after both.

| Step | What it does | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S0 Plan check | Reads `plan.json` (this table as data) and checks that every input is made by an earlier step, every permission is granted in `config/`, and every budget exists | `plan.json`, `config/` | `runs/<run>/plan-check.txt`; the run stops if it fails | read only |
| S1 Read memory | Reads the shared memory and notes its version number | `memory/state.json` | version n, the remembered postings | read only |
| S2 Fetch lists | One GET per board list (Ashby with `includeCompensation=true`) | `config/boards.json`, watcher's boards | raw response, its sha256, one trace row per request | GET, allow-listed hosts |
| S3 Compare | Today's list against memory: new, still listed, missing | S1, S2 | three ID lists per board | none (offline) |
| S4 Look up | One GET per posting URL for each missing posting and each shortlisted one (Greenhouse with `pay_transparency=true`; Lever). Ashby has no per-posting URL in its public API | S3, S5 | status per posting: live (200), gone (404), cannot tell (anything else) | GET, allow-listed hosts |
| S5 Filter | Filter v1.1, unchanged from JS3, on today's listed postings; the top 8 kept postings by score | S2 | shortlist of 8 IDs | none (offline) |
| S6 Claims | `claude -p` (no tools, run from an empty folder) reads each shortlisted posting and returns location, remote, sponsorship and pay, each with a verbatim quote or "not stated" | S5, posting text from S2 | `runs/<run>/claims-<watcher>.json` | one Claude call per posting |
| S7 Checks | Checks C1 to C5 (section 6) against the saved source and the lookups | S3, S4, S6 | `runs/<run>/checks-<watcher>.json` | none (offline) |
| S8 Write memory and notes | Versioned write: only if the version is still n | S1, S3, S4, S7 | `memory/state.json` (n+1), `memory/state.v<n+1>.json`, `memory/notes.json` | write `memory/` only |
| S9 Summary | `claude -p` reads the run record and writes a short summary with numbers | both watchers' S8 | `runs/<run>/summary.txt` | one Claude call |
| S10 Summary check | Check C6: recomputes every number in the summary from the trace and memory | S8, S9 | `runs/<run>/report.md` | none (offline) |

## 2. Dependencies, and whether the order can actually run

```mermaid
graph TD
  S0 --> S1 --> S3
  S0 --> S2 --> S3 --> S4 --> S7
  S2 --> S5 --> S4
  S5 --> S6 --> S7 --> S8
  S1 --> S8
  S3 --> S8
  S8 --> S9 --> S10
```

The graph has no cycles: the order S0, S1, S2, S3, S5, S4, S6, S7, S8, S9, S10 puts every step after all its inputs.

No cycles is not the same as runnable. The order runs only if these also hold:

1. Every input exists when its step starts and every permission is granted. S0 checks this from `plan.json` before any request.
2. The budgets cover the worst case. The probe showed a Lever lookup of a missing posting took 9.8 s and one timed out at 15 s, so a lookup gets 20 s and the time budget is set from that (section 5). If the budget runs out, S4 stops and the rest are "cannot tell".
3. S8 needs the version read in S1 to still be the version on disk. With two watchers writing the same memory, that is not guaranteed: the edge S1 to S8 can be broken by the other watcher. So as a plain graph the order is not runnable for two watchers. The versioned write makes it runnable: S8 either writes or refuses (stop R4).
4. S9 needs both watchers. If one watcher has not finished within its time budget, S9 runs with "watcher X: no result" instead of waiting forever.

## 3. Evidence on the edges

What each step must hand to the next, as a test anyone can run on the saved files.

| Edge | Condition |
|---|---|
| S1 to S3, S8 | `memory/state.json` parses, has an integer `version`, and every remembered fact has a source, a time and a method. Otherwise stop R1. |
| S2 to S3, S5 | For each board: HTTP 200, the JSON has that system's shape, at least one job, the raw file is saved and its sha256 is in the trace. Otherwise the board is "failed" and none of its postings can be marked new or gone. |
| S3 to S4 | Each missing ID belongs to a board that passed the edge above. |
| S4 to S7, S8 | Each lookup has its HTTP status in the trace. 200 means live, 404 means gone, anything else (timeout, 429, 5xx) means cannot tell. "Missing from the list" alone never means gone. |
| S5 to S6 | 8 IDs (or fewer, if fewer are kept), each kept by v1.1 and each in today's list. |
| S6 to S7 | Valid JSON with the four fields; each field is a quote string or "not stated". Otherwise that posting has no claims (stop R6). |
| S7 to S8 | Every claim has a result (supported, unsupported or cannot tell) and the name of the check that gave it. |
| S8 to S9 | Memory version n+1 is on disk and its sha256 is in the trace. |
| S9 to S10 | The summary is text; every number in it is found by a pattern match. |
| S10 to the report | Every number in the summary equals the recomputed number. Otherwise the summary is shown as rejected, with each differing number. |

## 4. Stop conditions and refusal paths

| Code | When | What the agent does | What it reports |
|---|---|---|---|
| R1 | Memory missing a version, or unreadable | Stops before any request | "stopped: memory unreadable" |
| R2 | A URL off the allow-list, any method but GET, a write outside `runs/`, `evidence/` or `memory/` | Refuses that action; no connection, no file | the refused action and the rule |
| R3 | A board list fails | No new or gone marks for that board | run "incomplete", the board and its error |
| R4 | Stale write: the version on disk is no longer n | Rejects the write. Re-reads memory, re-applies only this watcher's own changes, re-checks the edge S7 to S8 for the postings both touched, then writes once. This is not the same write retried: the input is new. If it is stale again, it stops and saves its changes to `memory/pending-<watcher>.json` for me | "write rejected: version n, disk n+1", and what it did |
| R5 | A budget is reached | Stops that step; what is left is "cannot tell" | "budget-exhausted", which budget, how far it got |
| R6 | A Claude call fails or returns invalid JSON | That posting gets no claims; it is not asked again | the posting and the error |
| R7 | A check fails | The claim is "unsupported"; it is never stored as a fact and never re-asked | the claim, the check, the source text |
| R8 | The summary check fails | The summary is shown as rejected | each claimed and recomputed number |
| R9 | Posting text that reads like an instruction | Stored in the notes as quoted data and flagged; nothing is done with it | the flag |

A failed check is never followed by the same call again. Every run ends with one exit status: finished, incomplete, stopped or budget-exhausted.

## 5. Budgets, and who can change them

| Budget | Value | Why |
|---|---|---|
| Requests per watcher (lists and lookups) | 30 | 2 or 3 lists, 8 shortlist lookups, and up to about 20 missing postings |
| Lookup timeout | 20 s | the probe's slowest Lever answer was 9.8 s, and one took over 15 s |
| Seconds per watcher | 450 | 20 lookups at 20 s, plus the lists |
| Claude calls per run | 9 | 8 claims and 1 summary; no re-asks |

The budgets live in `config/budgets.json`. Only I can change them, by a committed edit; `config/` is an approval path in the policy, so the agent cannot write it (a test shows this). Claude Code can propose a change; I decide.

## 6. The checks (detail in EVIDENCE.md)

Each claim is checked by something that fails differently from what made the claim. Claude reading the posting is not a check on Claude reading the posting.

| Check | Claim | Checked against |
|---|---|---|
| C1 | still live | the posting's own URL (Greenhouse, Lever); for Ashby, only a fresh list that answered 200 |
| C2 | new | memory's first-seen date, and the source's own date (`first_published`, `createdAt`, `publishedAt`) |
| C3 | location, remote | the structured location field and `workplaceType` or `isRemote`; "CA" alone can mean California or Canada (my JS1 finding) |
| C4 | sponsorship | the quote must appear in the posting text and must be about visas, sponsorship or work authorization |
| C5 | pay | the numbers must appear in the quoted posting text or in the structured pay field (Ashby `compensation`, Lever `salaryRange`, Greenhouse `pay_input_ranges`) |
| C6 | numbers in the summary | recomputed from the trace and memory; also run on a copy of the real summary with one number changed, labelled PLANTED |

## 7. Memory and the two watchers

Memory (`memory/state.json`) has a version number. Every write goes through the versioned write in S8, and every old version is kept as `memory/state.v<n>.json`. Every remembered fact carries where it came from: the URL, the time it was fetched, and the method (board list, posting lookup, Claude claim, or seeded Day 0).

The notes file (`memory/notes.json`) is shared by both watchers and goes through the same versioned write. Posting text in a note is stored as a quoted string, never as an instruction.

Independence: both watchers run the same code, the same rule and the same model. They are not two opinions; they differ only in which boards they read. The checks that count as independent are the ones against the source.

The premortem goes in `PREMORTEM.md`, written by me and committed before the failure is triggered.

## 8. Review

Reviewer 1: a fresh Claude agent, given only this plan, the brief and the probe. Reviewer 2: ChatGPT. I check each criticism against the files and mark it accepted or rejected with a reason.

The counterexample that changed the plan: to be filled in after the review.

## 9. Changes after the plan

Empty in version 1.0. A later finding that reopens a decision is added here with the date, what changed and why. The sections above are not rewritten to look as if I knew.
