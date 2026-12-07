# SOURCES — Job-Search Agent 4

## What this started from

| Source | What was used | How |
|---|---|---|
| **My JS3** (`../js3-filter-tool-score/`, commit `21330654` on `main`) | `js3/__init__.py`, `textutil.py`, `scorer.py`, `js3/js2/*.py` (JS2's `ats`, `transport`, `policy`, `rule`, `persona`), `filter/filter-v1.6.json` + `CURRENT`, `persona/aarav-patel.example.json`, `config/sources.json` | **Copied byte-identical**. `cmp` printed "identical" for 9 files on 2026-11-28 16:38 UTC (`evidence/TIMELINE.md`). Not edited. |
| JS3's saved board responses of **2026-11-17 06:16:31 UTC** | `seed/2026-11-17T06-16-31Z/*.json.gz` + `sources.json` (JS3 `data/raw/…`, `data/runs/…`) | Day 1 (**SEEDED**). The bytes re-hash to JS3's recorded sha256 (`python3 -m js4.verify`, "seed"). |
| My JS1 | the fictional persona (through JS3) | unchanged |
| **The Reallocation Engine** (github.com/nikbearbrown/the-reallocation-engine) | the *idea* that a run should re-check whether a posting is still live ("liveness check") | No code copied. JS4's per-posting lookup (`js4/collect.py`) was written for this assignment against the public Greenhouse and Lever per-posting endpoints. |
| The instructor's **Lectern** | — | not used |
| Course **Chapters 10–12** (repo `chapters/`) | vocabulary and tests, among them:<br>• the eight fields, and acyclic ≠ executable;<br>• evidence tiers on edges, and the stop/halt/defer exits;<br>• checks that "fail differently", and agreement conditions;<br>• version + compare inside the lock, and "fresh is not true";<br>• source labels, and the premortem rows;<br>• the re-engagement table and the role contract | A Claude subagent read the chapters and returned a summary (2026-11-28, ~16:32 UTC; not saved verbatim). The plan reviewer read Chapters 10 and 12 itself. |
| The JS4 assignment text | requirements and the grading rubric | Canvas text, pasted by Omkar, and `assignments/assignment-js4-…md` in the course repo |

**Public data:** the board APIs of Klaviyo, HubSpot, Toast, Datadog, Webflow (Greenhouse); Linear, Webflow (Ashby); and Spotify (Lever). These are read-only GETs to the three allow-listed API hosts, with no login, under each ATS's public job-board API. Posting text is stored only as the raw public bytes under `runs/` and `seed/`.

## What Claude contributed

**Claude Code** (CLI 2.1.292, model **claude-opus-5-5**), in one session on 2026-11-28, wrote:
- every JS4 file in this folder: the plan, the code in `js4/`, the tests and the mutants, the docs, and the end-to-end script;
- ran every run, review, check and trigger listed in README "What ran".

Omkar typed one request: do the assignment, test it end to end, fix bugs until it is right, grade it as a TA, and don't commit or submit until he says. His own parts are marked **[Omkar]**.

| Claude, in what role | What it did | Where it is | Independence |
|---|---|---|---|
| Claude Code (author) | wrote and ran everything above | this folder | — |
| Claude subagent (first **reviewer** of PLAN v0) | 10 criticisms + the counterexample that changed the plan | `review/REVIEW-v0-claude.md` (verbatim) | same model family as the author: **not** a second person. Each criticism was checked against the code (`review/VERIFY-v0.md`) |
| Claude subagent (chapter summary) | summarized Chapters 10–12 and the 3 grading docs | not saved | — |
| **claude-sonnet-5-5** through `claude -p` (the agent's own generator) | the posting summaries (S7), the run narratives (S10), the probes (S1), and the premortem's P3 call (made twice: the trigger and its re-run) | every call is saved with prompt, reply, date and cost under `runs/<run>/**/claude/` | it is the **generator**. `js4/checks.py` checks it, and never calls a model |
| Claude subagent (TA-style **grader**) | graded the folder against the rubric | FRICTIONAL Part 2 | same model family; its findings were checked before acting on them |

**Cost of the run-time calls:** 43 Claude calls (33 on 2026-11-28; 10 on day 4, 2026-12-06), $0.855 in total. This is the sum of `cost_usd` in every saved reply, including the halted run's probe and narrative, and the premortem.

**Who ran what:**
- **Claude Code ran everything in "What ran"**, except the rows marked as Omkar's: day 3 (LIVE, 18:34 UTC), his test/mutant/verify runs, and his blind hand check (10 cards, his verdicts).
- **Omkar:** What I ran today (with approximate times):
  - Tests, wrong-versions check, and verify run (around 13:30 EST)
  - The day-3 live run (around 13:34 EST)
  - The 10 hand-checked cards
  - Today's counterexample test and the proposals command
