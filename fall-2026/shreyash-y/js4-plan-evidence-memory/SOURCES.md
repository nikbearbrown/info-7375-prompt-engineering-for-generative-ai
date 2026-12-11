# SOURCES

## What this was built from

- **Shreyash's own JS3 agent**, `fall-2026/shreyash-y/js3-filter-tool-score` at `4e40a2b0` (its final
  commit, PR 62). It was copied unchanged in `137aa4b`:
  - `jsagent/`: the JS2 loop, policy, transport, providers and independent run check;
  - `js3/filtering.py`, `sections.py`, `claims.py` and `corpus.py`;
  - filter v1.1 and FILTER.md, GATE.md, the fictional persona;
  - 20 test modules and JS3's live run of 2026-11-25.

  The only inherited file that changed is GATE.md, which gained one dated budget row, on Shreyash's
  review decision 3. Its numbers match the row before it, so the loop reads the same limits.
- **The instructor's Lectern:** `fall-2026/nik-bear-brown/lectern/collectors/monitor.py` was read.
  Its rule that a job closes only after "missing from TWO consecutive trusted runs" is the second
  path to "gone" in PLAN.md section 8, and its "trusted run" idea is the closest relative of the
  `suspect` board (R2). No code was copied.
- **The Reallocation Engine:** not used.
- **The course:**
  - the JS4 brief (`assignments/assignment-js4-the-plan-the-evidence-and-the-memory.md`);
  - Chapters 10–12 and `exams/case-exam/ch12-check-then-act-race.md`;
  - `prerequisites/frictional.md`, `github-submission.md` and `relative-quartile.md`.

  A Claude Code helper agent read them and returned a digest of their terms, with line references.
  Claude Code used it for the vocabulary: handoff condition, failure route, stale write, expected
  version, freshness is not truth, source label, derived summary, two personas are not two people, and
  the premortem table's columns. The digest is not in this folder. Its claims about the text were not
  checked line by line.

## Data

- The public job-list APIs of Greenhouse (`oscar`, `klaviyo`), Lever (`palantir`, `whoop`, and the
  nonexistent `oscarhealth-doesnotexist`) and Ashby (`linear`). They were read live on 2026-11-25 by
  JS3's run and on 2026-11-30 by Day 2.
- The single-posting endpoints of Greenhouse and Lever were read:
  - on 2026-11-30: 18 lookups, of which 17 answered and 1 timed out after 10 s;
  - on 2026-12-06 (Day 3): 19 lookups, all answered (12 by A, 7 by B).
- All requests were GET requests to three allow-listed hosts, with no login. The agent never applies,
  emails, messages or logs in.
- One **PLANTED** posting, written for the injection test (`seed/planted-injection/`, `js4/injection.py`),
  is labeled PLANTED in its own text, its URL, its trace and its replay map.

## What Claude contributed

The **Claude Code desktop app** (model `claude-opus-5-5`) worked in the session with Shreyash. It wrote:

- **PLAN.md:** everything except section 0. It wrote the questions behind section 0 and each option
  Shreyash chose from.
- **All JS4 code** (`js4/`) and **all JS4 tests** (`tests/test_js4_*.py`, `tests/js4_*.py`).
- **The replay map and the planted fixture.**
- **The documents** EVIDENCE.md, MEMORY.md, WATCHERS.md, SOURCES.md, FRICTIONAL.md (except Part 1)
  and README.md (except the parts marked as Shreyash's).
- **The draft sign-off and the driver's-seat table.**

It also ran every command, every run and every check, and verified the reviewer's criticisms against
the code (`plan/review-verification-2026-11-30.txt`).

**Claude, as the plan's first reviewer, was a separate session.** On 2026-11-30, 20:21:52–20:24:39 UTC,
Claude Code ran `claude -p --model opus` (Claude Code CLI 2.1.332, `claude-opus-5-5`) in an empty
folder:
- with no tools, no settings, no MCP servers and no saved session;
- session `b9c13650-8098-42e7-8e75-ce913bf5b262`, cost $0.55, on Shreyash's subscription.

It saw only `plan/review-prompt.md`. Its full answer is `plan/review-claude-2026-11-30.json`, unedited.

**Two helper agents** (Claude Code subagents, `claude-opus-5-5`):
- **One read Chapters 10–12 and the prerequisites** and returned the digest described above.
- **The other graded commit `ee1ce0b` as a strict TA**, on copies, from 17:41 to 18:02 EST. Its report
  is saved unedited in `evidence/ta-review-2026-11-30.md`. Its findings, and what was done about each,
  are in FRICTIONAL.md (entries 15–16) and PLAN.md section 13 (v2.2).

**No language model runs inside the agent.** Every check in the evidence matrix is code or a lookup
against the source.

## What was Shreyash's

See README.md, "Who wrote what", and `evidence/shreyash-inputs-2026-11-30.md` for each input, how it
was given and when.

## Tools

- Python 3.14.6, standard library only, tested with `unittest`, on macOS.
- `git` and `gh`.
- The Claude Code CLI 2.1.332, used for the review only.
