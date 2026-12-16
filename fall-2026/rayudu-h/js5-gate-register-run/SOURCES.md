# SOURCES.md: Job-Search Agent 5

## What I started from

- **My JS4** (`../js4-plan-evidence-memory/`, final commit `3a9fbd7`), copied unchanged as `97c620e`. Through it, my JS1–JS3: the contract, the loop and permission policy, FILTER.md v1.2, the tool server, the plan, the versioned notes and the evidence checks. The JS4 sources are in that folder's SOURCES.md.
- **My JS3 hand labels** (`../js3-filter-tool-score/audit/labels*.csv`, `x1-labels.csv`, Nov 22–23, 2026): the keyword-only class of the eval set.
- **Course:** INFO 7375 Chapters 13–15 (approval gates, governance, the supervised capstone), and the JS5 assignment text.
- **Not used:** the Reallocation Engine (nothing new beyond what JS3 credits) and Madison (its link was never confirmed).

## Data

- **Greenhouse job-board API** (Anthropic) and **Ashby posting API** (Notion, Perplexity): public endpoints, GET only, read on Dec 16, 2026 at 12:04 PM EST. At release time, each Greenhouse job endpoint and each Ashby full listing were read again.
- **Priya Nair** is a fictional persona (`persona/`).

## What Claude contributed

| What | Who | Record |
|---|---|---|
| APPROVAL.md (all of it, with defaults D1–D6), REGISTER.md, CONTROLLED-FAILURE.md, the packet, README, this file, FRICTIONAL.md | **Claude Code (Opus 5.5)**, drafted. Hemanth accepted D1–D6, made every approval, judged the review, chose the decision | commits `bd20b87` … (this folder's history) |
| `js5/gate.py`, `js5/cli.py`, `js5/evalset.py`, `js5/packet.py`, `tests/test_js5.py` | Claude Code, written and run | same |
| The 7 SEEDED fool attempts and their predictions | Claude Code | `js5/evalset.py` (`SEEDED`) |
| The review of the gate | **a fresh `claude -p` session**, `claude-sonnet-5-5`, Dec 16, 2026, 12:21 PM EST, no tools | `review/js5-review-prompt.md`, `review/claude-review-js5.json` |
| The verdict recommendation for each finding | Claude Code; Hemanth: "agree" | `packet/audit-note.md` |
| Claims inside the live run (JS4's S6 step) | `claude -p`, `claude-sonnet-5-5` | `runs-js4/2026-12-16T120454-live-js5-live/report.json` |

**What I accepted, modified or rejected from Claude:**
- **Accepted:** D1–D6 as written; the review verdicts; the narrow decision and the transfer defaults.
- **Not modified:** the proposed list. I approved it as proposed, including two items that look like keyword-only matches.
- **Rejected:** nothing.

That is a lot of acceptance. FRICTIONAL.md says why.
