# SOURCES.md: Job-Search Agent 5

## What I started from

- **My JS4** (`../js4-plan-evidence-memory/`, final commit `3a9fbd7`), copied unchanged as `97c620e`. Through it, my JS1–JS3: the contract, the loop and permission policy, FILTER.md v1.2 (now v1.4, changed by me on Dec 16), the tool server, the plan, the versioned notes and the evidence checks. The JS4 sources are in that folder's SOURCES.md.
- **My JS3 hand labels** (`../js3-filter-tool-score/audit/labels*.csv`, `x1-labels.csv`, Nov 22–23, 2026): the keyword-only class of the eval set.
- **Course:** INFO 7375 Chapters 13–15 (approval gates, governance, the supervised capstone), and the JS5 assignment text.
- **Not used:** the Reallocation Engine (nothing new beyond what JS3 credits) and Madison (its link was never confirmed).

## Data

- **Greenhouse job-board API** (Anthropic) and **Ashby posting API** (Notion, Perplexity): public endpoints, GET only, read on Dec 16, 2026 at 12:04 PM EST. At release time, each Greenhouse job endpoint and each Ashby full listing were read again.
- **Priya Nair** is a fictional persona (`persona/`).

## What Claude contributed

| What | Who | Record |
|---|---|---|
| APPROVAL.md (draft, with defaults D1–D6), REGISTER.md, CONTROLLED-FAILURE.md, the packet, README, this file, and FRICTIONAL.md sections 1–5 | **Claude Code (Opus 5.5)**, drafted. The decisions in them are mine and are quoted (see below) | commits from `bd20b87` on (this folder's history) |
| `js5/gate.py`, `js5/cli.py`, `js5/evalset.py`, `js5/failures.py`, `js5/packet.py`, the JS5 tests, and the FILTER v1.3/v1.4 code in `js3/` | Claude Code, written and run | same |
| The 7 SEEDED fool attempts and their predictions; the list of possible failures H1–H4 were picked from | Claude Code | `js5/evalset.py` (`SEEDED`), `CONTROLLED-FAILURE.md` §3 |
| The review of the gate | **a fresh `claude -p` session**, `claude-sonnet-5-5`, Dec 16, 2026, 12:21 PM EST, no tools | `review/js5-review-prompt.md`, `review/claude-review-js5.json` |
| Claims inside the live run (JS4's S6 step) | `claude -p`, `claude-sonnet-5-5` | `runs-js4/2026-12-16T120454-live-js5-live/report.json` |

## What I accepted, changed or rejected from Claude

**Changed (my own decisions, quoted verbatim in the records):**
- **D1–D6:** "D1 keep, D2 keep, D3 15 per review, D4 any us location passes, D5 need F1-OPT sponsorship, D6 relevance is any AI Engineer role", then "D5 keep as is, D6 judge at review myself". The budget went from 10 to 15 (APPROVAL.md §10).
- **The lists:**
  - I dropped 5 of Claude's first 10 ("4+ years").
  - I dropped 2 of the 5 new v1.4 postings ("3+ years").
  - I kept #1 GTM Engineer and #4 Business Systems Engineer, which Claude had called keyword-only matches.
- **The filter:**
  - R17 rejects 4+ years: "reject 4+ years, I don't have that much experience".
  - "AppliedAI" and the Microsoft stack: "we should definitely catch it … we should catch it for sure".
- **The failures:** I took all four of Claude's examples as H1–H4 by pasting them back, and added H5–H6 in my own words.

**Accepted:**
- Claude's dead-posting prediction and its SEEDED demo ("approve cb7dd8eb, approve 12dc7534").
- The recovery list ("approve ef432942").
- The four review verdicts I judged myself. They match Claude's recommendations, but I gave them only after triggering H2 and H4 ("F2 real, F4 real, F8 real, F9 false alarm").
- Before the JS4 grade, I also accepted Claude's defaults ("agree, narrow, defaults"). Those were later replaced by my own answers.

**Rejected:**
- Fixing H2 now, the approval that names me but is written by Claude: "leave the signature limit, fix all the others".
- Claude's "keyword-only" call on two postings: I kept them.

**Not answered:** Question 13 of FRICTIONAL (what I'd accept or reject, what I still don't understand, and why it was late). I chose to submit instead.
