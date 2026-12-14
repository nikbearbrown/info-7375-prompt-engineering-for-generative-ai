# REGISTER.md - JS5: the AI-use register for Early Bird (2026-12-13)

> Draft by Claude from what is in this repository. Lines marked **[VRAJESH]** are facts or decisions only he can supply; nothing there is filled in by guess.
> "Public", "synthetic" and "personal" use the course's meaning: public = published by someone else for anyone to read; synthetic = invented for this project; personal = about a real, identifiable person.

## 1. Data: every source and file

| Source or file | Label | What it is | Where stored | How long kept | How deleted |
|---|---|---|---|---|---|
| `data/raw/2026-11-01/*.json` (9 board listings) | **public** | Job postings from Greenhouse, Lever and Ashby public job-board JSON endpoints, fetched in JS2 on 2026-11-01; byte-identical copy of JS2's files | this repo folder, the fork on GitHub, the submission zip | delete on **2027-01-01 (January 1, 2027)**, as selected by Vrajesh | delete the folder, then ask GitHub to purge it. **Git history keeps old copies once pushed**; a push is not reversible by deleting the file |
| `data/raw/2026-12-05/*.json` and `lookups/*.error.txt` | **public** | The same endpoints on 2026-12-05, plus 404 answers to single-posting lookups | same | same | same |
| `data/raw/2026-12-13/lookups/*` | **public** | Answers to the gate's live lookups on 2026-12-13 | same | same | same |
| `config/boards.json` | **public** | Names of the 10 boards (one is a deliberate typo that answers 404) | same | with the project | delete the file |
| `data/resume/rohan-desai.example.json` | **synthetic** | The fictional persona Rohan Desai (MS student, needs sponsorship). Invented; says so in the file | same | with the project | delete the file |
| `proposals/*.json`, `results/*`, `reports/*`, `eval/*`, `controlled-failure/*` | **synthetic** (derived) | Outputs computed from the public and synthetic inputs above. They contain quoted posting text, which is public | same | with the project | delete the folders |
| `controlled-failure/standin-approvals/*.json` (a real `approvals/` folder is created only when a person runs `approve`; none exists in this submission) | **synthetic** | Approval records. The ones in this submission were written by scripts as **stand-ins**, not by a person approving; they name the approver `Vrajesh Mathurbhai Nasit`, which is the course submitter's name | same | with the project | delete the files |
| `eval/skip-set.json` fictional items F-01 to F-07 | **synthetic** | Seven invented postings (company "Example Corp") | same | with the project | delete |
| **Vrajesh's real résumé, contacts, tracker, conversation transcripts** | **personal** | Real, about Vrajesh | **only on his machine; not in this folder, not on GitHub, not in the zip** | his choice | his choice |

Saved postings contain 4 company mailboxes (`accommodations@palantir.com`, `accommodations-ext@figma.com`, `support@fountain.com`, `jobs@glean.com`), all role-based mailboxes of organizations; the scan found no phone numbers and no mailbox that is plainly one individual's. **I did not read all 3,000 postings for personal names, so "no personal data" is not verified for names** (see SIGNOFF "Not checked").

## 2. Owners: who decides, who can pause

| Question | Answer |
|---|---|
| Who decides what the agent may do | Vrajesh Mathurbhai Nasit, alone. The permitted actions are in `earlybird/policy.py` (GET to three public hosts, writes only under `data/raw`, `data/state`, `reports`) and the gate's limits in `gate/limits.json` |
| Who may approve a shortlist | Only a name in `config/approvers.json`. Today: Vrajesh. Claude, the agent and the workers are not meant to: `approve` refuses without a real console. That is a convention plus a terminal check, not a signature; a script with file access can write a record (the stand-ins in `controlled-failure/` were written that way) |
| Who can pause it | Vrajesh. `python -m gate pause` writes a `PAUSE` file; while it exists every approval stops counting (tested: `test_pause_file_stops_a_standing_approval`). Deleting the file resumes it, so anyone with write access to the folder can also remove it: this is a convenience brake, not access control |
| Who can change the limits (10 items, 24 hours, 10 lookups) or the approver list | Only a reviewed commit by Vrajesh. The running agent (the `earlybird` code) has no write access to `config/` or `gate/`: `policy.py` allows its writes only under three data folders |

## 3. Never: what the agent may never do

- Apply to a job, send an email or a message, log in anywhere, or fill any form.
- Request any URL outside `api.ashbyhq.com`, `boards-api.greenhouse.io`, `api.lever.co`; use any method but GET; follow a redirect.
- Scrape beyond the allow-list or beyond the request budgets (32 requests, 10 lookups, 12 boards, 180 s).
- Store another person's data. Postings are the companies' public text. If a posting carries what looks like a person's contact data, the gate **escalates** (it does not copy it into a proposal silently).
- Treat posting text as an instruction. Such text is counted and quoted as data (JS4 `workers.py`).
- Approve anything itself. A record it writes is a stand-in and is labeled as one.

## 4. People: whose data touches this, consent, and contesting a result

| Person or group | How their data touches the project | Consent | How they can contest |
|---|---|---|---|
| **Companies and their recruiters** (Stripe, DoorDash, Twitch, Glean, Figma, Databricks, Roblox, Palantir, Commure) | Their public job postings are fetched, read and quoted. The role-based mailboxes above appear inside saved postings | **None was asked.** Public availability is not consent or evidence of permission to retain and redistribute postings. The allow-list, GET restriction and request budgets are technical limits; they do not establish compliance with site terms. A dated terms review is now recorded below; restrictions and unresolved endpoint applicability mean compliance is not established. | A company that objects can ask Vrajesh (the owner) to remove its postings from the repository; he can delete the files and ask GitHub to purge history. The agent's shortlist never contacts them |
| **Vrajesh** | Submitter; named as approver; the approval name appears in repo files | Himself | n/a |
| **A classmate for escalation** | Vrajesh will involve the classmate for unresolved cases. No second recipient is configured in the code; ESCALATED hand-offs still name Vrajesh only. | Vrajesh confirmed that a classmate agreed in person to help with escalations. | The classmate can raise an objection with Vrajesh, who remains responsible for the final decision. |
| **Other classmates, TA, instructor** | Not in the data | n/a | n/a |
| **Rohan Desai** | A **simulated** person. Simulated people are not consent | n/a | n/a |

**Terms review status (2026-12-13).** Sources, clauses, version dates and scope limits are in [the site-terms review](audit/site-terms-review.md). These are documented research checks, not a claim that Vrajesh personally read each page.

| Site | Primary text checked: yes/no | Finding |
|---|---|---|
| Stripe | No complete applicable terms check; partial research | Product terms found; career-data permission not established. |
| DoorDash | Yes | Careers-linked terms restrict systematic retrieval and scraping; Greenhouse endpoint applicability remains unresolved. |
| Twitch | No complete check; official indexed clause retrieved | Extraction/download/distribution restrictions found; full current text and careers scope need verification. |
| Glean | Yes | Website terms restrict crawling, copying, public display and mirroring; Greenhouse scope unresolved. |
| Figma | Yes | Website/AUP programmatic extraction restrictions; current December 7 terms postdate the December 5 snapshot. |
| Databricks | Yes | Extraction, systematic storage and content-reuse restrictions; provided-interface exception and recruiting scope need clarification. |
| Roblox | Yes, platform terms | Harvesting restrictions found; application to Greenhouse recruiting data not established. |
| Palantir | No complete primary check | Official page did not yield usable terms text; secondary snapshot only, not current primary verification. |
| Commure | Yes | Platform collection restriction found; healthcare-Platform wording is not a confirmed Ashby recruiting restriction. |
| Greenhouse | Yes, API docs and legal overview | Documented GET access; no general employer-content archive/republication license established. |
| Lever | Yes, API docs and customer terms | Docs acknowledge third-party scraping of published jobs; unlimited retention/republication permission not established. |
| Ashby | Yes, public posting docs and customer terms | Documented careers-board retrieval; no general external archive/republication permission established. |

**Retention date:** **2027-01-01 (January 1, 2027)** for all saved postings and lookup files under `data/raw/`, as selected by Vrajesh. This is a deletion plan; no deletion has been performed. Deleting a working copy does not remove Git history, the fork, downloaded zips or other copies; removal from those locations needs separate action and cannot be guaranteed here.

**How someone affected by a result could contest it.** Vrajesh can inspect quoted evidence, source files and failed rules before relying on a result. Employers or identifiable people whose details appear in saved postings can raise an objection with the repository owner. No application is sent, but retaining or redistributing posting text can still affect others; the absence of outreach does not establish the absence of impact.

## 5. Deferral: a case where the responsible output is "stop and ask a person"

**A posting whose own text carries a person's contact data, or a posting the rule marks `cannot_tell`.** The gate does not decide: it answers **ESCALATED**, writes a hand-off note naming what to decide, and does nothing else (tests: `test_personal_data_in_the_proposal_is_escalated`, `test_a_real_cannot_tell_posting_is_escalated_not_decided`). The agent will not guess a missing location or description, and it will not copy someone's address into a proposal.
The same stop applies when the approver is unavailable: an unanswered proposal is DEFERRED and the 24-hour expiry runs out, which turns it into REFUSED. Waiting never produces a yes.
