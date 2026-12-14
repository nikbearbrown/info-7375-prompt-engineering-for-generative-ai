# REGISTER — AI-use register for Job-Search Agent 5

**Owner:** Aditya Hasija · **Written:** 2026-12-13 · **Register version:** v1 · drafted by Claude Code; **approved by Aditya:** in chat ("Approved"), 2026-12-13

## 1. Data: every source and file

The labels follow the course privacy policy: **public** = published by its owner for anyone; **synthetic** = invented for this project; **personal** = about a real, identifiable person.

| data | label | where it's stored | how long it's kept | how it's deleted |
|---|---|---|---|---|
| Job postings: raw API responses from Greenhouse, Ashby, Lever (`runs/*/raw/*.json`, plus JS3/JS4's) | **public**. They may contain incidental personal data: a recruiter's name or a team contact. The only email address found in the saved raw files is a company address (`accommodations@palantir.com`, from a scan of the JS4 raw files on 2026-12-13). | this repo (GitHub), course folders | until the end of the course (Dec 2026), then removed | `git rm` the run folders. **Git history keeps them**, so true deletion needs a history rewrite by the repo owner (the instructor). Stated plainly, not hidden. |
| Persona résumé, Maya Sehgal (`personas/maya-sehgal.resume.json`) | **synthetic** (`@example.com`, 555 numbers; from the Reallocation Engine's examples) | repo | course duration | `git rm` |
| Agent memory (`memory/state.json`, inherited from JS4), proposals, approvals, traces | **public-derived**, plus **personal (minimal)**: approval records carry my name as approver | repo | course duration | `git rm` (the same history caveat applies) |
| Claude replies (claim extraction, reviews) | generated text **about public postings** | repo (`reports.json`, review files) | course duration | `git rm` |
| **My real résumé** | **personal** | **my machine only**: never in the repo, never sent to Claude in this project | my choice | I delete it locally. `.gitignore` blocks `resume.json`, and the persona guard refuses any résumé without `@example.com` / 555. |
| **Claude Code chat transcripts** | **personal** | my machine only (course rule) | my choice | local deletion |
| Credentials | — | **none used**: public endpoints only; no API keys in the repo | — | — |

## 2. Owners

| role | who | how |
|---|---|---|
| decides what the agent may do (boards, filter, gate rules, budgets) | **Aditya** | only by a dated edit to `APPROVAL.md`, `FILTER.md` (JS3), `GATE.md` (JS2) or `PLAN.md` (JS4) |
| approves a shortlist | **Aditya only** (APPROVAL.md §2) | `approvals/<fingerprint>.json`, from the chat or the CLI |
| **can pause it** | **Aditya** | create the file **`PAUSE`** in this folder. While it exists, `agent5.py` refuses to collect, propose or act (`tests/test_gate.py::Pause`). Delete it to resume. |
| course oversight | the instructor and TAs | they can ask me to stop, explain or delete |

## 3. Never

The agent may **never**:
- **apply** to a job, fill in an application, or upload a résumé;
- **email, message, call, or post** to anyone (including recruiters), and never send a draft without me;
- **log in** anywhere, or use credentials or cookies;
- **fetch beyond the allow-list** (`boards-api.greenhouse.io`, `api.ashbyhq.com`, `api.lever.co`; GET only; enforced in code since JS2);
- **store another person's data** beyond the incidental text inside public postings. It never builds profiles of recruiters or employees, and never collects contact details;
- **approve its own proposal**, or treat a code-written record as a human approval;
- **act on a posting after its approval stops counting** (APPROVAL.md §2).

## 4. People

| person | how their data touches the project | consent | how they could contest a result |
|---|---|---|---|
| **Maya Sehgal** | the persona résumé the agent scores against | **none, and none needed: Maya isn't a real person.** A simulated person can't consent, and a simulation is **not** evidence that any real person would consent to being scored this way. | not applicable. Before scoring **any real person**, that person must give explicit consent, and the persona guard would have to be changed on purpose. |
| **Aditya (me)** | name on approvals, commits and sign-offs | my own choice to submit | I'm the owner |
| **Recruiters and employees named inside postings** | their names may appear in public posting text saved as raw files | **not asked.** It's public employer content, but they didn't consent to this project storing it. | email me (course contact on GitHub / Canvas). I'd delete the run files that contain it and say that git history needs the repo owner. The agent never uses their data as anything but text. |
| **Employers** (Stripe, Anthropic, OpenAI, Notion, Palantir) | public postings are collected and judged | public APIs used within the allow-list; I didn't review each site's terms in detail (see "Not checked") | they can ask for removal as above. A "skip" verdict is a rule's output, not a statement about the employer. |

## 5. Deferral: when the responsible output is "stop and ask a person"

**The case: a shortlisted posting doesn't say whether it sponsors visas** (common: 6 of the 7 claim extractions in JS4 found "not stated").
- **Why the agent can't decide:** Maya needs an H-1B transfer. Whether it's worth applying is an **employer-and-immigration question**: does this company transfer H-1Bs, and is there time in the cap and portability rules? The posting can't answer it, and neither can a rule.
- **What the agent outputs:** `escalate: ask the employer's recruiter / an immigration advisor before acting` (APPROVAL.md §3).
- **The agent stops there.** It doesn't email the recruiter (that's on the Never list), and it doesn't guess.
