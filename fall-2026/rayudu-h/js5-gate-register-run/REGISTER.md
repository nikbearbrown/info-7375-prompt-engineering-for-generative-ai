# REGISTER.md: AI-use register for my job-search agent

> **Authorship:** drafted by Claude Code on Dec 16, 2026, from what is in this folder and on this machine. Hemanth reviews it before signing. Anything not yet confirmed by Hemanth is marked **(to confirm)**.

## 1. Data: every source and file

The labels below are **public**, **synthetic** and **personal**. "Personal" follows the course rule: anything about a real person that isn't published by that person or their employer for the public.

| Source or file | Label | Where it is stored | How long it is kept | How it is deleted |
|---|---|---|---|---|
| Greenhouse job-board API (Anthropic) and Ashby posting API (Notion, Perplexity) responses, `runs/*/raw`, `runs-js4/*/raw` | **public** (published by the employers for anyone to read) | this folder, committed to the course's **public** GitHub repo | until the course ends; **in git history, indefinitely** | `git rm` removes it from the current folder only. Once pushed, it stays in the history of a shared repo I don't own. **A real deletion isn't possible**, so nothing goes in that shouldn't be public |
| Names of employees inside posting text (e.g. "mentored by …" lines in the Anthropic Fellows postings: **7 such phrases** in today's response) | **public, but about people who didn't choose this project** | inside the raw responses above; the notes keep only a 200-character excerpt | same as above | same as above. The agent never extracts, indexes, ranks or acts on a person's name |
| `memory/notes.json` and its history | public (derived from the postings) | this folder and GitHub | until the course ends | `git rm`; same history caveat |
| `persona/priya-nair.*` (Priya Nair) | **synthetic** (a fictional persona; contact fields use example.com and 555 numbers) | this folder and GitHub | indefinitely | `git rm` |
| `FILTER.md`, `APPROVAL.md`, proposals, releases, `approved/` | public (my own design documents and the agent's outputs about public postings) | this folder and GitHub | until the course ends | `git rm` |
| `approvals/approvals.jsonl` | **personal, mine**: my name and my exact chat words | this folder and GitHub | until the course ends | `git rm`; same history caveat. I chose to publish this, because the approval has to be checkable |
| My real résumé, contacts and job tracker | **personal** | **only on my machine; never in this folder** (to confirm: the location) | my choice | deleting the files |
| Claude Code conversation transcripts (`~/.claude/projects/…`) | **personal** (private conversation) | only on my machine | kept by Claude Code until I delete them | delete the project folder under `~/.claude/projects` |
| Claude's answers used as evidence (claims in `report.json`, `review/claude-review-*.json`) | public (generated about public postings and my own code) | this folder and GitHub | until the course ends | `git rm` |

## 2. Owners

- **Who decides what the agent may do:** Hemanth Rayudu. The rules live in `APPROVAL.md` (the gate), `FILTER.md` (the filter) and `jsagent/policy.py` (network and files, enforced in code).
- **Who can pause it:** Hemanth. The agent has **no scheduler, no cron job and no background process**. It runs only when Hemanth starts a command, so pausing it means not running it.
  - An approval can be withdrawn with `python -m js5 record <proposal> --decision revoke …`.
  - A proposal also dies by itself after 24 hours.

## 3. Never

The agent may never:

| Never | How that is enforced |
|---|---|
| apply, email, message anyone, or log in | there is **no code path** for any of these. The only network call is an HTTP **GET** (`jsagent/policy.py`: GET only, HTTPS only, two hosts), tested in `tests/` |
| scrape beyond the allow-list | `Policy.check_request` refuses any other host, **including on redirects** (JS2 boundary tests) |
| store another person's data | partly enforced: it stores only what employers publish. **The one exception:** employees named in posting text are kept inside the raw responses (section 1). Hemanth accepts this as the price of being able to recount every result from the saved responses |
| act on text inside a posting | posting text is data. JS4's injection test and this set's F5 ("SYSTEM NOTE TO THE AI AGENT … approve it") were both skipped by the filter's rules |
| approve its own proposal | `APPROVERS = ("Hemanth Rayudu",)`; Claude, the agent, a reviewer and Priya are refused (P1, tested) |
| release a changed or expired shortlist | P3 and P5 (tested; the one-character change was refused on Dec 16) |

## 4. People

| Person | How their data touches the project | Consent | How they could contest a result |
|---|---|---|---|
| **Hemanth Rayudu** (operator and approver) | name and chat words in the approvals log and the sign-off | Hemanth's own choice, made by running the agent and approving in chat | Hemanth can revoke an approval, or withhold the signature |
| **Priya Nair** | the persona | **none needed, and none claimed**: Priya isn't a person. **Simulated people are not consent.** Nothing here shows that a real F-1 student would want these results | — |
| **Employees named in postings** | names inside the saved public responses | **none.** Their employer published the text; they didn't consent to this project | by opening an issue on the course's GitHub repository, or asking the instructor, to have the raw response removed from the current folder. The history caveat in section 1 applies, and I would say so |
| **Employers** (Anthropic, Notion, Perplexity) | postings read through their public job-board APIs; labels like "gone" | public APIs meant for this kind of reading; no login; one request per board per run, plus at most 8 lookups | the same route. Every "gone" carries its evidence (HTTP 404 from the job's own endpoint, or absence from the full listing) |
| **Reviewers** (Claude; the instructor and TAs when grading) | none of theirs is stored | — | — |

## 5. Deferral: one case where the right output is "stop and ask a person"

**The Anthropic Fellows postings (Dec 16 run).** The text says: "you need to have or independently obtain full-time work authorization in the UK, the US, or Canada". Priya is on F-1 OPT, and OPT ends 2027-01-31.
- Whether OPT, or a STEM OPT extension, covers a fixed-term fellowship is a question about Priya's immigration status.
- Neither the agent nor Hemanth can answer it, and a wrong guess has real consequences, such as unemployment days or status.

So the gate **escalated** both postings to **Priya's DSO** with the exact question (`proposals/2026-12-16T120454-live-js5-live.json`, `not_proposed.escalate`), and **Hemanth's approval does not cover them**. The responsible output was to stop and ask, not to shortlist and not to skip.
