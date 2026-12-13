# REGISTER.md: the AI-use register for my job-search agent

**Author:** Ashwin Thankachan. R1–R5 are my own words, typed by me in the Claude Code chat on 2026-12-13 shortly
before 14:10 ET and pasted verbatim by Claude Code (the commit time of this file is the record). The headings, and
the file list Claude Code gave me to classify, are Claude Code's. Written before the supervised run.

## R1. Data

| Source                                      | Classification | Storage, retention and deletion                                           |
| ------------------------------------------- | -------------- | ------------------------------------------------------------------------- |
| `runs/*/raw/*.json`                         | Public         | Project repository; retained as assignment evidence.                      |
| `state/memory.json`                         | Public-derived | Project repository; retained for historical comparisons.                  |
| `historical/`                               | Public         | Project repository; retained as baseline evidence.                        |
| `shared/notes.json`                         | Public-derived | Project directory; updated during runs and deleted when no longer needed. |
| `config/filter.json`                        | Synthetic      | Fictional persona preferences; retained with the project.                 |
| `approvals/gate-log.jsonl`                  | Personal       | Project repository; retained for accountability.                          |
| `LABELS.md`, `MY-WORDS.md`, `FRICTIONAL.md` | Personal       | Project repository; retained as academic evidence.                        |
| Claude Code transcripts                     | Personal       | Stored locally on my Mac until grading is complete, then deleted.         |

I would retain assignment evidence through grading and review. Repository files can be removed through Git, although deleting a file does not remove historical commits or external copies.

## R2. Owners

I decide the agent's permissions and remain its only approver. I can pause execution, revoke approval or refuse release. The agent must also stop automatically when required checks fail.

## R3. Never

The agent must never apply for jobs, send emails or messages, log into accounts, collect private applicant data, access unauthorized boards or release an unapproved shortlist.

## R4. People

The project uses my own decisions, public employer postings and the fictional persona Supriya Sharma. I consent to including my assignment decisions. Supriya is fictional, so no real consent exists. Public availability does not imply employer consent. Anyone affected can raise a concern with me, and I would review, correct or remove the disputed result.

## R5. Deferral

If Klaviyo's sponsorship information is insufficient, the agent must not assume eligibility. It should refer the question to a recruiter for confirmation and leave any contact decision to a person.
