# Sources (JS5)
*Facts, written by Claude Code.*

## What I started from (mine, from earlier assignments)
| From | Used as | Changed? |
|---|---|---|
| JS4 `js4/` (policy, fetcher, parsers, filter, liveness, memory, recount, run) | `js4/` | no |
| JS4 `boards.json`, `budgets.json`, `filters/`, `persona/`, `prompts/`, `fixtures/` | same names | no (`fixtures/` was copied late, see `logs/run_dec13_STOPPED_AT_S11.txt`) |
| JS4 `state/seen.json` v3 (2026-11-30) | the memory the 2026-12-13 run read; `state/versions/seen.v0003.json` | no |
| JS4 `tools/recount_files.py` | `tools/recount_files.py` | yes: writes go through `js5/io.py` |

I did not use the Reallocation Engine or Madison.

## External services (public, read-only, behind the allow-list)
- **Greenhouse Job Board API and Lever Postings API:** GET only, no account, key or login.
- **Requests on 2026-12-13/14:**
  - 5 board lists and 40 direct GETs in the live run;
  - 3 + 1 direct GETs at my two approvals.

## Claude: what it contributed, and every call
- **Claude Code (Opus 5.5), in my own session on 2026-12-14 (IST), at my request:**
  - set up the folder, ran the live collection, and wrote:
    - the gate (`js5/gate.py`) from my APPROVAL.md;
    - the tests, from my expected answers (`eval/gate_scenarios.md`);
    - the deliberate wrong versions;
    - the evaluation, approval, report, claim-check, trigger, recovery and link-check code;
    - the 7 factual packet documents (02–08);
    - the facts columns of REGISTER.md;
    - the questions in my templates;
    - this file and README.md.
  - **Its mistakes, recorded:**
    - it did not copy `fixtures/`, so the live run stopped at S11;
    - JS5 code first wrote files without the policy check;
    - a "pay changed" demo case changed nothing, because that posting shows no pay; it was replaced before I ran it;
    - its first description of Nadia in `eval/candidates.md` was wrong and was corrected before I labelled.
- **Written by me, not by Claude:**
  - my labels;
  - APPROVAL.md;
  - my scenario answers;
  - REGISTER.md (my columns and §2–5);
  - FAILURE_PREDICTION.md;
  - FRICTIONAL.md;
  - my parts of the audit note;
  - the brief, the decision and transfer reflection, and the sign-off.
- **Headless `claude -p` calls:**

| When (IST) | What | Model | Cost | Saved in |
|---|---|---|---|---|
| 2026-12-14 03:32 | the review of my packet, Claude as reviewer | opus | $0.393 | `review/prompt.txt`, `review/claude-review-2026-12-14.{md,json}` |

No `claude -p` call was made by the agent itself in JS5 (the live run used `--no-claude`).

## Ideas from the course
Chapters 13–15: approval bound to an exact proposal, an evaluation set that can embarrass the proposal, the AI-use register, the controlled failure, claim-to-evidence, the ten-document packet, and the Gap Account.
