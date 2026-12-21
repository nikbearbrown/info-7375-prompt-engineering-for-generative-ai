# Final Project — co-op job-search agent with a sponsor check

Arundhati K · INFO 7375 · due 2026-12-20 · persona: fictional (Rohan Desai, see SOURCES.md)

An agent that collects software-engineering postings from three public job boards, filters and triages them, checks
each employer against a public H-1B sponsorship dataset with a **read-only `check_sponsor` tool**, and puts a short,
fingerprinted proposal in front of me. Nothing happens until I approve it at a terminal. `act` then re-checks the
sponsor result (G8), re-checks every posting live (G5–G7), and **prints the URLs for me to open myself**. It never
applies, emails, messages or logs in.

**Changed since the October pitch:** the pitch was the co-op sponsor check on its own (`final-project-film/`,
`1dcd25c`); it is now the `check_sponsor` tool inside the JS5 job-search agent, with a permission policy, a G8
recheck and a G9 signed approval gate. How and why, in my words: [packet/brief.md §7](packet/brief.md#7-how-has-the-project-changed-since-the-october-pitch).

> README written by Claude Code 2026-12-19 from the commits and run records listed below. The packet documents,
> labels, predictions, rules and decisions are mine (see SOURCES.md for who wrote what).

## Where the agentic parts live

*Code inspection by Claude Code, 2026-12-20, at `61ba9584`. The demo recording shows the loop, the tools and the gate.*

| Part | Where (file:line) | What it does |
|---|---|---|
| **Loop** | `run.py:101` `cmd_propose` | observe (seeded or live postings) → filter and triage → `check_sponsor` per employer → build a fingerprinted proposal → write the review sheet, then stop |
| **Budget** | `finalagent/sponsor_tool.py:27` (`LOOKUP_BUDGET = 25`), `:125` `check_all`; `jsagent4/collect.py:26` `Budget` (`run.py:96`: one request per board, 3 max) | past the budget an employer is marked `not checked (budget)`, never guessed; a request over the limit raises before it is sent |
| **Tools + permission policy** | `finalagent/policy.py:15` `TOOLS` (4 tools, read/write limits, `send` false for all), `:44` `require` | `require` is enforced only inside `check_sponsor` (`sponsor_tool.py:67`, `:69`) — reviewer finding #2, see Known limits |
| **State** | `out/proposals/<fp8>.json` and `.md`; `approvals/approvals.jsonl` (signed, `finalagent/approvals.py:45`); `out/acts/`; `data/raw/` snapshots | each run is written to disk; approvals are bound to the proposal's fingerprint and expire |
| **Stop condition** | `sponsor_tool.py:125` and `run.py:101` | the loop ends when the posting list ends or the lookup budget is used up — no model decides it is done (there is no model in the loop) |
| **Human gate** | `run.py:126` `cmd_decide` (real terminal + typed fingerprint prefix); `finalagent/agent.py:60` `authorize` (G9 signed approval, G8 sponsor recheck); `jsagent5/gate.py:164` (G1–G7) | approve / refuse / defer by me only, bound to the fingerprint of the sheet I saw; `act` prints URLs for me to open and sends nothing |

## Toolchain

- Python 3 standard library only — no `pip install`. Tested on **Python 3.15.2** and on macOS's **/usr/bin/python3 3.9.6**.
- macOS, git. Offline except `run.py collect` and `run.py act`/`eval` live checks (allow-listed hosts only).
- Run every command **from this folder** (`fall-2026/arundhati-k/final-project/`).

## Commands

```bash
# 1. All tests (offline): 64 from JS5 + 40 final-project tests
python3 -m unittest discover -s tests -t .

# 2. Sponsor evaluation (offline): held-out H1–H5 on the real dataset + D1–D5 on the SYNTHETIC fixture
python3 eval/run_sponsor_eval.py --tag mine          # writes evidence/eval/sponsor-eval-<date>-mine.md/.json

# 3. Build a proposal from a SEEDED snapshot (offline; saved data from 2026-12-11)
python3 run.py propose --date 2026-12-11 --seeded    # writes out/proposals/<fp8>.json and .md (the review sheet)

# 4. Review it, decide (only the owner, at a real terminal, typing the fingerprint prefix), then act
python3 run.py show out/proposals/<fp8>.json
python3 run.py decide out/proposals/<fp8>.json --decision approve --as arundhati-k
python3 run.py act out/proposals/<fp8>.json          # G9 signed approval, G8 sponsor recheck, G1–G4, then LIVE C-LIVE

# 5. LIVE collection of the three allow-listed boards (network; 3 requests max)
python3 run.py collect --date YYYY-MM-DD
```

**Reading the sponsor evaluation (step 2)** *(added by Claude Code 2026-12-19 after the stranger run's feedback; definitions from
`eval/run_sponsor_eval.py` lines 10–11)*

- The report is saved in `evidence/eval/` as `sponsor-eval-<date>-<tag>.md` (readable) and `.json`. `<date>` is the
  **UTC** date, so a run in the evening EST is named with the next day's date. The command prints the path when it finishes.
- **Entity precision** = automatic `record found` results whose legal entity equals the label in `eval/HOLDOUT.md` ÷ all automatic results.
  It answers "when the agent decides by itself, is it right?" Expected: **1/1**.
- **Dataset coverage** = rows that got an automatic `record found` ÷ all held-out rows. It answers "how often can it
  decide by itself at all?" Expected: **1/5**. The other rows go to a person (1) or are `unknown` (3). `unknown` means
  "not found in this dataset", not "does not sponsor".
- **Wrong automatic matches** should be **0**. The D1–D5 table (synthetic cases) should show **pass** on every row.
- Precision and coverage are reported separately on purpose: a cautious matcher can have high precision and low coverage.

`decide` refuses unless stdin is a terminal and the approver is `arundhati-k`, and signs the approval with a key kept
outside the repo (`~/.config/info7375-final/approval.key`, mode 600, created on first use); `act` ignores any approval
line that is not signed with it (G9), so editing `approvals/approvals.jsonl` cannot create or extend an approval. A stranger can run 1–3 and `show`; 4–5
need me or the network.

## What is where

| Path | What |
|---|---|
| `packet/` | the ten Chapter 15 documents (brief, data-boundary, action-surface-map, plan, gates, pre-mortem, evidence, artifact, audit-note, transfer-reflection) |
| `finalagent/` | the final-project code: `policy.py` (permission policy), `sponsor_tool.py` (check_sponsor), `agent.py` (wiring, G8) |
| `jsagent3/ jsagent4/ jsagent5/ filter/ persona/` | JS5 code copied unchanged from `e0bbe33e` (PROVENANCE.md) |
| `sponsor/` | the November sponsor matcher, copied unchanged (PROVENANCE.md) |
| `data/sponsor/` | 6 columns of the public 80 Days to Stay CSV (MIT), personal columns dropped |
| `eval/` | HOLDOUT.md (my labels, frozen `f7e979c2`), reference-sheet.csv (mine), fixtures (SYNTHETIC), run_sponsor_eval.py |
| `evidence/` | logs (tests before/after code) and evaluation runs |
| `PREDICTIONS.md`, `FRICTIONAL.md`, `SOURCES.md`, `STRANGER-RUN.md`, `SIGNOFF.md` | mine |

## What ran (past tense = it ran; who ran it)

| Run | Who | Result | Record |
|---|---|---|---|
| Final tests before any code | Claude Code | 25 errors, 2 pass (expected) | `evidence/logs/02-final-tests-before-code.txt` |
| Tests after the build, Python 3.15.2 and 3.9.6 | Claude Code | 91 OK | `evidence/logs/03-final-tests-after-code.txt` (`5fb3aa8b`) |
| `run.py propose --date 2026-12-11 --seeded` | Claude Code | proposal 54ff582f: 0 shortlist, 2 deferred (no pay), 2 held (Notion: needs a person) | `out/proposals/54ff582f.md` |
| Sponsor eval, first run | me | holdout scored; D cases unscored (reference sheet empty) | `evidence/eval/sponsor-eval-2026-12-19.md` (`41f37193`) |
| Sponsor eval, scored | me | holdout precision 1/1, coverage 1/5; **D1, D2 FAIL** (controlled failure caught) | `…-scored.md` (`31db7cab`) |
| Recovery tests before / after my rule | Claude Code | 3 fail → 95 OK on both Pythons | `evidence/logs/04-…`, `05-…` (`08dee783`) |
| Sponsor eval, recovery | me | D1–D5 all pass; holdout unchanged | `…-recovery.md` (`99085d7d`) |
| Reviewer critique (fresh subagent, clean clone at `f36683f6`) | Claude Code subagent | 8 findings; #1 approvals log could be forged | `evidence/review/critique-2026-12-19.md` |
| Signed-approval tests before / after (my chosen improvement for finding #1) | Claude Code | 11 errors → 104 OK on both Pythons; the reviewer's forged line now blocked before any live call | `evidence/logs/07-…`, `08-approval-gate-tests-after-code.txt` |
| Fresh clone of the local repo at `0082aae3`: tests (both Pythons), eval, seeded propose | Claude Code | 95 OK ×2; eval identical to recovery; propose same counts | `evidence/logs/06-fresh-clone-test.txt` (not the stranger run) |
| Stranger run: a classmate cloned the pushed repo at `f4a63960` on their own Mac (macOS 26.7.3, Python 3.15.2) | classmate | 104 OK; eval identical to recovery (precision 1/1, coverage 1/5, 0 wrong, D1–D5 pass); no stuck points | `STRANGER-RUN.md`, `evidence/stranger/eval-output-pasted-via-teams-2026-12-19.md` (`322bf852`) |

## Demo recording

- **File:** `Kandelkar_Arundhati_INFO7375_FinalProject_demo.mp4` (4:54; in the Canvas zip, not in GitHub)
- **SHA-256:** `ce5702e7126e3e5c6a9f514dbc9493f850efb41a5d7ef806d277983e84f31e6f`
- **Link:** [OneDrive (Northeastern sign-in)](https://northeastern-my.sharepoint.com/:v:/g/personal/kandelkar_a_northeastern_edu/IQB479z8STYqRLMbP88fajIWAWgnYHftSZivouTkXlZxFvU?e=nFUrqG)

## What did not run (yet)

- `run.py collect` (live) in this folder — the postings are SEEDED snapshots collected during JS5.
- `run.py decide` / `act` in this folder — no approval has been recorded for a final-project proposal; `approvals/`
  and `out/acts/` do not exist yet.

## Known limits

- The sponsor dataset lacks many large employers (APPLE INC, AKAMAI, META PLATFORMS, APPLE HOSPITALITY REIT); `unknown`
  means "not in this dataset", never "does not sponsor".
- My related-record rule sends any exact match that shares a first word with another row to a person: 12,283 of
  30,369 rows (~40%). I accepted that trade-off (packet/pre-mortem.md §4).
- The holdout is five rows; it cannot show the matcher works for employers in general (eval/HOLDOUT.md).
- *+ Added by Claude Code 2026-12-19:* from the reviewer critique (`evidence/review/critique-2026-12-19.md`), judged in `packet/audit-note.md`: the permission
  policy is enforced only inside `check_sponsor` (#2, reproduced by Arundhati); no final-project proposal has gone through
  `decide`/`act` (#3); the D-case check compares only the result word (#5); over-budget postings skip the sponsor
  recheck at `act`, untested (#7). Only #1 (forgeable approvals log) was fixed (`41f008c1`).
- `sponsor/tests` `FullRun` errors on the fork's repo layout; left unfixed on purpose (`evidence/logs/00-copied-code-tests.txt`).
