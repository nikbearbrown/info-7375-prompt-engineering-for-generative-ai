# REGISTER — AI use in Job-Search Agent 5 (nishant-u)

Written by Nishant U on 2026-12-12. Drafted with Claude (claude.ai); reviewed and approved by me.

## Owner and purpose
- **Owner:** Nishant U. Purpose: a supervised agent that proposes a shortlist of public job postings for one fictional job seeker, Priya Nair, for INFO 7375. It never acts on the shortlist.
- **Approver:** Nishant U only (APPROVAL.md). Claude, Claude Code and automation never approve.
- **Who can pause it:** Nishant U. A file named PAUSE in this folder makes every run and every approval refuse until it is removed. The course instructor or a TA can ask me to pause it or to remove content.
- **Incident contact:** Nishant U, through an issue on my fork (github.com/Nishant2681/info-7375-prompt-engineering-for-generative-ai).

## Data
| Source or file | Class | Where it's stored | Kept how long | How it's deleted |
|---|---|---|---|---|
| Board responses (Greenhouse faire and instacart, Ashby poshmark), saved verbatim: runs/**/raw, out/**/raw, runs/2026-10-2*/raw.json | public | my laptop and my GitHub fork | until my final course grade is posted (expected January 2027) | delete the run folders, the branch on my fork and my local clone |
| A Faire employee's accommodations-contact email, inside Faire's own posting text in those raw bodies | public, but another person's data | inside the verbatim raw bodies only | as above | as above. It is never extracted, indexed, copied into memory or notes, or used |
| Derived files: memory/memory.json, notes/notes.jsonl, snapshots, diffs, claims, verify, reports, out3/ | public-derived | laptop and fork | as above | as above |
| Priya Nair's résumé (data/resume.example.json and its copies) | synthetic (from the Reallocation Engine's example persona) | laptop and fork | as above | as above |
| Constructed fixtures, seeded and planted runs (tests/fixtures, runs/*-r3-seeded, runs/*-r4-planted, seeded/) | synthetic, labeled constructed / seeded / planted | laptop and fork | as above | as above |
| My judgments and notes (audit/audit.csv, experiment/labeling/labels.csv, FRICTIONAL.md, SOURCES.md, decisions) | personal (mine), published by my choice | laptop and fork | as above | as above |
| Claude outputs (review replies, judge replies, MCP transcripts), redacted of local paths | model output | laptop and fork; unredacted originals on my laptop only, git-ignored | as above | as above; the unredacted originals are deleted at the same time |
| My real résumé, contacts, job tracker and conversation transcripts | personal | my laptop only, never in this folder | my choice | never committed |

## Never
The agent never: applies, emails, messages or logs in anywhere; sends any POST; fetches anything outside the allow-list in PLAN.md (JS4); follows a redirect; writes outside memory/, notes/, runs/<run_id>/ and approved/; stores another person's data beyond the verbatim public responses (no extracting names or emails); uses a real résumé; sends any draft; approves its own proposal.

## People
- **Priya Nair** is fictional. Simulated people are not consent, so no claim here rests on her agreement; she stands in for a real job seeker only to test the agent.
- **Employers (Faire, Instacart, Poshmark)** published the postings publicly through their board APIs; I respect their public endpoints and don't log in or scrape beyond them. They did not consent to this project.
- **The Faire contact named in posting text** did not consent. Their address stays only where Faire published it (the verbatim bodies) and is never used.
- **No other real person's data** is in this project.
- **Contest:** anyone affected (an employer, the named contact, a reviewer) can open an issue on my fork. I will answer within 7 days, explain what the agent did with their data, remove or redact the data if they ask (recording in FRICTIONAL.md that the recorded sha256 values for those files no longer match), and update every copy in this folder. If they're not satisfied, they can appeal to the course instructor.

## Deferral case: stop and ask a person
If a posting's text restricts work authorization (e.g. "must be authorized to work in the US without sponsorship"), the agent does not decide whether that rules out a student on F-1 OPT. It skips the posting from the shortlist and records an escalation: "ask a school international-student adviser (DSO)". Evaluation case E5 (CONSTRUCTED) tests this.

## Amendments
Added 2026-12-12 after the first audit review ([packet/audit-note.md](packet/audit-note.md)), on Nishant U's verdicts. The text above is unchanged.
- **A5, where the Faire contact's address is:** "Their address stays only where Faire published it" was not accurate. The address is in verbatim raw responses that are committed to this folder and published on my GitHub fork, which is a second place of publication. As checked on 2026-12-12, it is in 10 raw files: `out/demo/runs/2026-11-10-1`, `out/demo/runs/2026-11-10-2`, `out/demo-postpatch/runs/2026-11-10-1`, `out/full/runs/2026-11-10-1`, `out/full/runs/2026-11-10-2` (each `raw/01-greenhouse-faire.body`); `runs/2026-10-29-1/raw.json`, `runs/2026-10-30-1/raw.json`, `seeded/runs/2026-10-30-1/raw.json`, `seeded/rev1/runs/2026-10-30-1/raw.json`; and `runs/2026-11-29-r0-replay/W-GH/raw/01-greenhouse-faire.body`. It is in no non-raw file, including notes and memory. Since commit 2544fb32, notes store posting text with every email address replaced by "[email removed]" (audit A4). The raw bodies stay verbatim and are deleted as the Data table says.
- **B7, what PAUSE stops (matching the code):** a PAUSE file stops `run`, `propose`, `evaluate` and `apply`. `approve` can still record a decision while PAUSE exists, but `apply` then refuses it with reason `paused`, so no approved file is written. `review`, `refuse`, `defer`, `escalate` and `revoke` are not stopped. "Every approval refuses" means that no approval takes effect.
