# REGISTER.md — AI-use register for my job-search agent

Varnika M · INFO 7375 · Job-Search Agent 5 · 2026-12-13

*Drafted by Claude Code from the files in this folder and in JS1–JS4. Varnika's confirmation is recorded in section 7.*

This register says what data the agent touches, who decides, what it may never do, which people are involved, and
when it must stop and ask a person. Data labels follow the course's real policy: **public**, **synthetic**, or
**personal**, and never the label most likely to pass.

## 1. Data

| Source or file | Label | Where it is stored | How long it is kept | How it is deleted |
|---|---|---|---|---|
| Job-board responses, today: `jobs/raw/2026-12-14T004551Z--*.body.gz` (Greenhouse `anthropic`, Lever `palantir`, Ashby `linear`) | **public** (published for applicants, no login) | this folder, and so the class GitHub repo | until the course grade is final, then removed from my folder | a commit that deletes `jobs/raw/`. **Git history keeps old commits**, and I will not rewrite the shared class repo's history, so in practice the bodies stay in history |
| Job-board responses, 2026-12-06: `data/js4-day2/*.body.gz` (copied from JS4) | **public** | same | same | same |
| What the agent made from them: `runs/`, `eval/must-skip.json`, `eval/results.json`, `approved/` | **public** (derived from public postings) | same | same | same |
| Persona `persona/aarav-patel.resume.example.json` (Aarav Patel, `@example.com`, a 555 phone) | **synthetic** (fictional, from the Reallocation Engine's examples) | same | kept with the code | delete the file; the agent then refuses to run (`agent/resume.py`) |
| CONSTRUCTED postings `eval/constructed.json` | **synthetic** (written by Claude Code to fool the agent) | same | same | same |
| My decisions `runs/*/decision-*.json`, `state/gate-log.jsonl`, `state/used/` | **personal**, low sensitivity: my name "Varnika M", the times I decided, my one-line reasons | same, by my choice: they are the evidence of who cleared the gate | until the course grade is final | same as the board data (history keeps them) |
| Claude's review of this packet (`review/`) | model output (about public and synthetic data only) | same | same | same |
| My Claude Code conversation transcripts | **personal** | **my machine only**, never committed | I have not set a retention period | I can delete them from my machine; nothing in the repo depends on them |
| My real résumé, contacts, job tracker | **personal** | **not in this project at all** | — | — |

**What the board responses may contain about other people:** a posting's text can name an employee, a team, or a
recruiting contact. The agent stores the whole response as evidence, but it never extracts, ranks, or uses a person's
name, and nothing it writes is about a person.

## 2. Owners

| Role | Who | What they can do |
|---|---|---|
| Owner and only approver | **Varnika M** | decides what the agent may do (APPROVAL.md, JS2's GATE.md and POLICY.md); the only one who may approve, refuse, defer, escalate, revoke, or resume |
| Pause | **anyone with the folder**, including the instructor, a TA, or Claude Code if a check fails | `python3 -m js5.gate pause` writes `state/PAUSED`; then nothing can be decided or applied (A8). Only Varnika can resume, at a real terminal |
| Course staff | instructor and TAs | can ask me to pause or stop, and to explain any part. They do not approve shortlists |
| Claude Code | the assistant | drafts, builds, runs checks I approved, and shows me proposals. It may **not** approve or decide anything (A1) |

## 3. Never

The agent may never do these things. The right column says honestly whether code enforces it, or only my rule does.

| Never | Enforced by |
|---|---|
| apply for a job, fill in a form, or submit anything | **code:** the only network call is a GET (`agent/tools.py`, `method="GET"`), and the policy refuses anything else (`agent/policy.py check_fetch`). No code anywhere writes to an employer |
| email, message, or contact anyone | **code**, by absence: there is no mail, chat, or messaging code. **Rule:** I will not add any |
| log in anywhere | **code:** the allow-list has only the three public job-board API paths, with no credentials (`agent/policy.py ALLOWED_PATHS`) |
| fetch beyond the allow-list | **code:** `ALLOWED_PATHS` exact hosts and paths; JS2's tests check refusals |
| store another person's data, or my real résumé | **code:** the persona must have an `@example.com` email and a 555 phone, or the agent refuses (`agent/resume.py`). **Rule:** I never put a real person's file in this folder |
| approve on my behalf | **only partly code:** `gate decide` needs a real terminal and my name (A1), a speed bump that does not authenticate me. **`gate apply` does not re-check A1:** it trusts the decision file's `decided_by` and `terminal` fields, so anyone who can write files in this folder could forge a decision without `decide` (review finding 6). In practice: **rule** |
| send a draft | **rule and by absence:** the agent writes no drafts at all in JS5. I did not use Madison |

## 4. People

| Person | How their data touches the project | Consent | How they could contest a result |
|---|---|---|---|
| **Aarav Patel** (the candidate) | the whole agent judges postings against his résumé | **None, and none is possible: he is fictional.** A simulated person is not consent. The project makes no claim about any real candidate | — (no real person). For a real candidate, every skip comes with the rule that failed, so they could read the reason and override it |
| **Me, Varnika M** | my name and reasons in the decision records | **mine**, given by choosing to sign them | I can revoke an approval (`gate revoke`) |
| **Employers** (Anthropic, Palantir, Linear) | their public postings are fetched, stored, and judged | none asked. They publish the postings for applicants. **I did not read Greenhouse's, Lever's, or Ashby's terms of use** (as in JS1 and JS2) | they could ask me, through the course repo, to remove their postings from my folder. A skip is not a statement about the employer |
| **People named inside a posting** | possibly a name in a description | none | same as employers; the agent never uses their names |

Nobody real was evaluated, ranked, or contacted by this agent.

## 5. Deferral: when the right output is "stop and ask a person"

**The case:** a posting requires something about the candidate that the agent cannot know: US citizenship, a security
clearance, "U.S. Person" status, or no visa sponsorship. The persona file says nothing about work authorization.

**What the agent does:** it marks the item `escalate: needs the candidate (work authorization unknown)`, quotes the
words that triggered it, and the gate refuses an **approve** on it (A6). In the real proposal of 2026-12-13, **7 of
the 10** items in my review were escalated this way (`runs/2026-12-14T004551Z/review-sheet.md`).

**Why a person:** whether to share citizenship or clearance status, and whether to apply at all, is the candidate's own
decision. Aarav is fictional, so these items stay open. No one can answer for him, and the agent must not guess.

Other stops already in the code: a persona that looks real (`agent/resume.py`), a board outside the allow-list
(`agent/policy.py`), a changed copy of JS2's code (JS4 preflight), a pause (A8).

## 6. What this register does not show

It does not show that the employers' terms allow this use (not read). It does not show that deletion from my folder
deletes the data (Git history keeps it). And it does not show that a real candidate would consent, because there is none.

## 7. Confirmation

I confirm sections 1–5. They describe the data, ownership, limits, people, and situations where the agent must stop and ask me.
