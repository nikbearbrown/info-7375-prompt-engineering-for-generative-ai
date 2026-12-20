# SOURCES — Job-Search Agent 5

| Source | What I used | Where |
|---|---|---|
| My JS4 folder (`../js4-plan-evidence-memory`, signed at `391432db`) | all agent code, tests, config, PLAN/FILTER/GATE, persona, memory and runs, copied unchanged | commit `130e959` |
| My JS1 folder | one real Claude reply (2026-10-30), copied byte-for-byte as a test fixture | `tests/data/`, commit `73d98d3` |
| Public job-board feeds (Greenhouse, Ashby, Lever) for Databricks, Anthropic, Notion, OpenAI, Palantir, Zoox | the 2026-12-13 live run and the controlled-failure recovery GET | `runs/2026-12-13T202124Z-live/`, `out/controlled-failure/` |
| Course text, Chapter 15 (`chapters/15-supervised-capstone.md`) and `lessons/15-supervised-capstone/` | what each of the ten packet documents must contain; the validator's file names | `packet/` |
| JS5 brief (`assignments/assignment-js5-the-gate-the-register-and-the-supervised-run.md`) | the requirements | everything |

## What Claude contributed (Claude Code, Claude Opus 5.5, 2026-12-10 to 2026-12-13)

_Written by Claude; I read and approved this wording on 2026-12-13._

- **Code and tests:** Claude wrote `agent/approval.py`, `agent/propose.py`, `agent/evalset.py`, `agent/claimgraph.py`, `agent/linkcheck.py`, `demos/controlled_failure.py`, the Ashby `workplaceType` check in `agent/checks.py`, and their tests, implementing the rules in my APPROVAL.md. Rule mappings APPROVAL.md left open (wrong approver and closed posting → no; missing information → not yet; phrases searched in the full description) were Claude's choices; they are listed in commit `4c24a5b`.
- **Runs:** Claude ran the live day, the workers, the checks, the evaluation set and the controlled-failure trigger and recovery from my session; worker B and the claims step called Claude (`claude -p`) on my NEU login.
- **Made-up text:** the ten evaluation postings' texts (from my one-line descriptions and labels in APPROVAL.md §5) and the seeded "We will sponsor." line in the controlled failure.
- **Index pages and records:** the packet's ten index pages, `claims/claims.json`, the README, CONTROLLED-FAILURE.md §2 (factual record of the trigger), this file's first table.
- **Checks on my writing:** Claude pointed out conflicts and factual errors in my drafts of APPROVAL.md and REGISTER.md (wrong boards, wrong paths, privacy, an unchanged prediction label, contradictory rules); I wrote every fix myself.
- **Review and fixes:** a fresh Claude subagent did the independent review (`packet/review/review-2026-12-13.md`); after I judged all 10 findings genuine, Claude fixed the code (`adf49d9`) and its own README and packet text (`8eaeeb6`, `3a82746`).
- **Corrections in my documents, at my request:** “approved” → “shortlisted” in `packet/transfer-reflection.md`, the finding-6 correction in CONTROLLED-FAILURE.md, and the finding-10 corrections in REGISTER.md; each is labelled where it appears.
- **Formatting only:** headings, bold labels, blank lines in APPROVAL.md, REGISTER.md and CONTROLLED-FAILURE.md.

## What is mine

APPROVAL.md, REGISTER.md, CONTROLLED-FAILURE.md §1, §3 and §4, the evaluation labels and both predictions, the hand checks (the live posting at 4:01 PM ET; the email-address check), the decision to decline today’s shortlist, the audit prediction and my judgments of the review findings, the Gap Account, the decision and transfer reflection, the sign-off and FRICTIONAL.md.
