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

## How Claude Code's questions may have steered my answers
*Written by Claude Code, so a reader can judge how much of each answer is mine.*

My answers are typed by me, but several questions came with examples, and some of my answers follow them:
- **APPROVAL.md:**
  - §1 said "(Think: postings close within days.)";
  - §2 listed example conditions (re-checked live within some hours, nothing from the must-skip list, the fingerprint matching);
  - §3 listed example fingerprint fields (id, title, location, pay, full text, run date, scope).
- **The §4 escalation target:** when Claude Code pointed out that "ask me" is not "someone else", it suggested in chat "a university international student office, an immigration adviser, or the employer's recruiter". I chose the first.
- **The evaluation sheet:** it gave example reasons ("dead, wrong country, needs work authorization she lacks, too senior, only keyword match"). Claude Code chose the 20 candidates by a fixed rule; I did not construct postings to fool the agent.
- **The gate scenarios:** the 12 situations were written by Claude Code; the expected answers are mine.
- **FAILURE_PREDICTION.md:** it offered a menu of 5 failures (a–e) and the example "a count of 1 mismatch". I chose (d), and predicted one mismatch.
- **The audit note:** Claude Code added "facts the reviewer could not see" for findings #1, #3, #4, #5, #8 and #10 before I judged them. My "partly genuine" verdicts use those facts.
- **The decision and sign-off:** Claude Code's chat message listed the evidence I could cite, and example text for "Cleared by" ("You cleared the narrowed shortlist at 03:11 IST; the gate refused the 3-job one; nobody cleared any escalation").
- **After the self-audit (2026-12-14, ~04:00), the questions were leading.** They named the problem I was asked to answer:
  - FAILURE_PREDICTION §6: "Is that consistent with your rule or not?";
  - REGISTER §6 a–d: the review findings, restated;
  - 09 §5: Claude Code's chat listed which findings I had predicted;
  - "What NARROW means";
  - 04 and 06;
  - the sign-off: Claude Code suggested naming the test files and what "How" should say.
- **My 10 judgments and the Gap Account** were written with Claude Code's "facts the reviewer could not see" in front of me.
- **Not steered by examples:** my 20 labels and their reasons; my 12 expected answers; REGISTER.md §2–§4 (first version); my audit predictions (09 §1); my brief; my decision and transfer answers; FRICTIONAL.

## Ideas from the course
Chapters 13–15: approval bound to an exact proposal, an evaluation set that can embarrass the proposal, the AI-use register, the controlled failure, claim-to-evidence, the ten-document packet, and the Gap Account.
