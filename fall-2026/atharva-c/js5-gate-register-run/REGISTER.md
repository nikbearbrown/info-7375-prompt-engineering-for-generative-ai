# REGISTER.md — AI-use register for my job-search agent (JS5)

*Drafted by Claude (Opus 5.5) on 2026-12-07 from the files actually in this folder. Labels follow the course privacy rule: **public** = published by someone else for anyone to read; **synthetic** = made up, and says so; **personal** = about a real person, me included.*

## 1. Data

| Source / file | Label | Where it is stored | How long it is kept | How it is deleted |
| :--- | :--- | :--- | :--- | :--- |
| Board lists from the Greenhouse and Lever public APIs: `out/<run>/raw/`, `seed/…/raw/` | **public** (posted by Affirm, Robinhood, Wealthfront for applicants) | This folder; committed to the course repository | Until the course is graded, as evidence. The raw files are what every claim is checked against | `git rm` the run folder. It stays in git history unless the history is rewritten, so treat anything committed as kept |
| Derived files: `postings.jsonl`, `diff.json`, `claims.json`, `verify.json`, `reverify-v1.4.json`, `proposal.json`, `recheck-*.jsonl`, `gate-decisions.jsonl`, `summary.md` | **public** (derived only from the above) | Same | Same | Same |
| Memory and notes: `state/`, `notes/` | **public**-derived facts with sources, plus the agent's keep/skip per posting | Same | Same. Memory is versioned and never edited in place (`../js4-plan-evidence-memory/MEMORY.md`) | Delete `state/` and `notes/` together (`../js4-plan-evidence-memory/README.md`, "Re-running changes state") |
| Persona `examples/persona.example.json` (Sam Rivera) | **synthetic** | Same | Same | `git rm` |
| Synthetic posting `evalset/synthetic/adv-001.json`; seeded demo `out/gate-demo/` (one planted edit); simulated approvals `out/controlled-failure/approvals-simulated.jsonl` | **synthetic**, labeled inside each file | Same | Same | `git rm` |
| My hand labels `labels/dev.csv`, `labels/heldout.csv` and the evaluation set `evalset/should_skip.csv` | **personal**: my own judgments of public postings. No data about anyone else | Same | Same | `git rm` |
| Approvals `approvals/approvals.jsonl`, revocations, `owners.json`, sign-offs | **personal**: my first name and the time I approved | Same, once I approve | Same | `git rm` |
| My real résumé, contacts, application tracker | **personal** | **Not in this folder or repository.** `.gitignore` blocks `resume.json` | n/a | n/a |
| My Claude Code conversation transcripts | **personal** | Only on my machine (the Claude desktop app). Quoted only where `SOURCES.md` says so, with dates | My choice | Delete the session in the app |
| Claude reviewer output `review/` | Produced for this project. It contains no personal data beyond file paths | This folder | Same as the rest | `git rm` |

**People in the public data:** I scanned the posting texts of all three saved runs (Nov 23, Nov 30, Dec 7) for email addresses and found none. I did **not** scan for personal names, for example a named hiring manager (`SIGNOFF.md` > Not checked).

## 2. Owners

- **Who decides what the agent may do:** me (Atharva). The allow-list (`agent/policy.py`), the boards (`boards.json`), the budgets (`budget.json`), the plan (`plan.json`) and the approvers (`owners.json`) are changed only by a committed edit I make or accept. `boards.json`, `budget.json` and `plan.json` are protected files the agent cannot write without `--approve`.
- **Who may approve a shortlist:** people listed in `owners.json` → `approvers`. Today only `atharva`. Claude may not (`APPROVAL.md` section 2).
- **Who can pause it:** `owners.json` → `can_pause`, today only me. Pausing means creating a file named `PAUSE` in this folder: `agent.run` refuses to start (exit 7), `agent.propose` and `agent.recheck` refuse, `agent.gate --recheck` skips its network step, and the gate refuses every batch (P7). (Before reviewer finding 5 the recheck still ran while paused; fixed in gate v1.2.) Tests: `tests/test_js5.py::Boundaries::test_run_refuses_to_start_when_paused`, `tests/test_gate.py::Gate::test_revoked_and_paused`. **Honest limit:** anyone with write access to this folder can create or delete `PAUSE`. The rule says who *may*; nothing checks who *did*.
- **Who can stop a single yes:** the approver, with `python3 -m agent.approve --revoke <fingerprint>`.

## 3. Never

The agent never:

1. **Applies** to a job, fills in an application form, or uploads a résumé.
2. **Emails, messages or contacts** anyone, recruiters included. It has no code that sends anything.
3. **Logs in** anywhere, or holds a credential. The allow-list rejects URLs with a user or password (`policy.check_request`).
4. **Fetches beyond the allow-list:** `GET` only, `https` only, exact host match on `boards-api.greenhouse.io` and `api.lever.co`. No scraping of company career pages, LinkedIn or anything else. Budgets cap each run (`budget.json`): at most 15 board requests (3 were used per run), at most 20 liveness GETs, and at most 8 recheck GETs per batch (`agent/recheck.py`).
5. **Stores another person's data on purpose.** It stores posting text, which is about jobs. If a posting named a private individual, that name would be stored inside the public text. I have not checked for this (see People).
6. **Approves anything itself,** or writes to `approvals/` (`tests/test_js5.py::Boundaries::test_agent_cannot_write_approvals_but_can_write_approved`).
7. **Decides someone's eligibility to work.** It escalates instead (section 5).
8. **Follows instructions found in posting text** (`tests/test_gate.py::Screen::test_injection_text_is_not_an_instruction`, the synthetic posting in the evaluation set).

Code enforces 1–4 and 8. Rule 6 is only **partly** enforced (reviewer finding 6): the agent's Policy cannot write `approvals/`, but `agent/approve.py` is an ordinary script that any process with a shell, Claude included, could run and feed the fingerprint prefix. Agent code may write `approved/`, and the gate trusts a re-verification file by its name. "Claude may not approve" is a rule I keep, not a lock. Rules 5 and 7 are enforced by design and stated limits, not by a check that could catch a violation.

## 4. People

| Person | How their data touches the project | Consent | How they could contest a result |
| :--- | :--- | :--- | :--- |
| **Me** (Atharva) | Hand labels, approvals, sign-offs, my first name in commits and documents | Mine, by doing the work | I own every file |
| **Sam Rivera** | Persona the agent screens for | **None needed, and none given: Sam does not exist.** A simulated person is not consent from anyone. Nothing here was checked against a real applicant's situation | n/a |
| **Employers** (Affirm, Robinhood, Wealthfront) | Their public postings, and the agent's claims about them (pay tiers, "not stated" sponsorship, location, live/gone) | They published the postings for job-seekers. I use the public APIs as published and only for reading. I have not read each company's API terms in full (`SIGNOFF.md` > Not checked) | Each claim cites a quote and a raw file (`claims.json`, `verify.json`). An employer who disputes a claim, for example "this pay is wrong", can be answered by opening that file. The fix is a new run, never an edit to the old record. I am the contact: the repository owner on GitHub |
| **Classmate / TA reviewer** (if one reviews) | Their findings in `AUDIT_NOTE.md` | Asked in person, named only if they agree | They can ask me to change or remove the attribution |
| **Claude** (a reviewer subagent) | Its findings, quoted with the date | Not a person | n/a |

## 5. Deferral: "stop and ask a person"

**Case:** a shortlisted posting says "**This position is restricted to US citizens or lawful permanent residents**" (`robinhood:8385931`, `robinhood:8355577`, on both Nov 30 and Dec 7). The persona's `work_authorization` is `not stated`.

**The responsible output is not a guess.** Whether someone may hold this job is a legal fact about that person, and for a student on a visa it can depend on status details that only they (and their international student office, or an immigration attorney) know. JS4 got this wrong: it called sponsorship "not stated" and put both postings on the shortlist. JS5's screen (`agent/screen.py`) holds them as `ESCALATED` with the quote. The proposal says who to ask. The gate re-screens at decision time, so the posting cannot reach an `APPROVED` batch by being slipped into one (`tests/test_gate.py::Gate::test_escalated_item_smuggled_into_a_batch`).

**What the agent does next:** nothing. A person answers. If the answer is "US citizen", the persona file changes and the next run's proposal includes the posting. If it is "needs sponsorship", the screen skips it.


**Why it stays mine (my words, 2026-12-11):** Only I decide whether I can apply to a posting restricted to US citizens or specific work authorizations, because the agent only sees a generic persona config ("not stated") and does not know my real legal status, visa terms, or current eligibility. Getting work authorization wrong has real legal and career consequences that a regex screen cannot evaluate, especially when eligibility depends on program rules or exceptions. When a posting's requirements are unclear, I check the official application form directly and consult my university's international student advising office or an immigration attorney rather than relying on an automated filter.