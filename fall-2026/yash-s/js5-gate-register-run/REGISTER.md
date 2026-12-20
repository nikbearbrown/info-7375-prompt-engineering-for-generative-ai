# REGISTER — AI-use register for Job-Search Agent 5

*Written before the gate is built. Drafted by Claude Code on 2026-12-10 from my committed decisions ([APPROVAL.md](APPROVAL.md), [FRICTIONAL.md](FRICTIONAL.md)). My governance decisions of 2026-12-12 are recorded below; where a route is not yet established, it is labeled **incomplete** or **unresolved** rather than implied. The per-file data inventory is [packet/data-boundary.md](packet/data-boundary.md), which is authoritative; this register summarizes it.*

**Scope:** a classroom register for one person's job-search agent. **It is not legal clearance.**

## The register fields (Chapter 14)

| Field | Entry |
|---|---|
| **owner** | Yash Saraf: accountable for the agent as a continuing system, not only its code |
| **purpose** | To propose job postings from two public boards (Anthropic on Greenhouse, OpenAI on Ashby) for **my** review, and to keep only the items I approve in a local shortlist. Non-purposes: [packet/brief.md](packet/brief.md) |
| **data_classes** | public (board listings and everything derived from them), synthetic (Priya Nair, test cases), personal (only my own name and decisions in the repository; my real résumé, tracker and transcripts stay off it). See data-boundary D1–D15 |
| **retention_days** | Public and derived data: kept for the course; **it cannot be fully deleted from git history**. **Records I control** (local Claude Code session records and memory, earlier local-only logs): kept through the course, then reviewed, and project-specific copies no longer needed are deleted by **2026-12-31**. Temporary scratch copies: deleted by **2026-12-31**, after keeping the minimum evidence the assignment needs. **Records I do not control** (the model provider's storage and retention): governed by its own policies, which I cannot verify. See data-boundary D9–D13 |
| **approver** | Yash Saraf only ([APPROVAL.md §3](APPROVAL.md), P1) |
| **evaluation** | The evaluation set, labeled by me before the agent runs ([APPROVAL.md §6](APPROVAL.md)); S12's independent checks, carried over from JS4 ([JS4 EVIDENCE-MATRIX.md](../js4-plan-evidence-memory/EVIDENCE-MATRIX.md)); tests with planted wrong versions; the claim-to-evidence graph |
| **incident_contact** | **Me (Yash Saraf), privately, through a contact route I will provide explicitly later. Until then, the external contact route is incomplete** (see "Contest" below). No personal contact details are published here |

## Data

Each source, with its class, storage, retention and deletion, is in [packet/data-boundary.md](packet/data-boundary.md). In summary:
- **Public:**
  - the Anthropic and OpenAI listings, fetched only by allow-listed GET (D1);
  - JS2's saved listings (D4);
  - everything derived from them (D2).
- **Synthetic:**
  - Priya Nair's résumé (D5);
  - her **assumed** F-1 OPT status (D6), which is never treated as proof of eligibility;
  - the constructed test and evaluation cases (D7).
- **Personal, mine:**
  - in the repository: only my approval records and sign-off (D3);
  - off it: my real résumé, contacts and tracker (D8, **excluded and never read**), and my Claude Code sessions and memory (D9, D10). Anthropic processes those as the model provider (*listed*, not verified).
- **Other people's personal data: none stored.** The 1,551 saved JS4 Day 2 postings contain no email addresses or phone numbers. Names inside free-text descriptions were not checked; that goes in the sign-off.
- **Unknown:** backups of my machine (D15).

## Owners: who decides, and who can pause

| Role | Who | Authority |
|---|---|---|
| Owner, operator, approver | **Yash Saraf** | Decides what the agent may do (APPROVAL.md and this register); approves, refuses, defers, escalates and revokes items; commits and pushes |
| Pause and resume | **Yash Saraf, the sole owner** | **Fail-closed:** while `config/PAUSED` exists, or if the pause state cannot be read, supervised runs, approval processing and shortlist changes all refuse to run and report `paused`. Each pause and each resumption I authorize is appended to `config/pause-log.jsonl`, with who, when and why. Resuming needs my recorded authorization; removing the file alone is not a recorded resume. *Correction (2026-12-13, after review finding F10): the code does not enforce this. Deleting `config/PAUSED` by hand resumes everything, without a log entry. The log is an audit trail, not a lock ([review/REVIEW-CHECK.md](review/REVIEW-CHECK.md)).* |
| Claude Code (development) | Not an owner | Drafts and runs commands only after my approval; **never** approves, signs or pushes |

**Chapter 14 warns against giving every role to one person.** Here one person holds them all, because it is a personal tool. The intended external check, the second route in "Contest" below, is **unresolved**.

## Never

The agent may **never**:
- **apply** for a job, fill in an application, or click "apply";
- **email, message, or contact** any employer, recruiter or person, including for escalations: an escalation is a record only;
- **log in** anywhere, or use credentials;
- **request anything outside the allow-list:** only `boards-api.greenhouse.io` and `api.ashbyhq.com`, by GET, on the exact paths in [pins.py](../js4-plan-evidence-memory/pins.py); no scraping beyond it;
- **store another person's personal data;**
- **read, store or publish my real résumé**, tracker, contacts or private transcripts;
- **call a language model during a run**, or let posting text act as an instruction;
- **approve, revoke or sign** on my behalf, or treat a proposal as approved;
- **describe a `review` item as confirmed or eligible**, or make a legal or immigration determination.

## People

| Person | How their data touches the project | Consent | How they could contest a result |
|---|---|---|---|
| **Me** | My name, decisions and signature | Mine, given by running the commands and signing | I revoke an approval (APPROVAL §3) |
| **Employers and their staff** (Anthropic, OpenAI) | Their public postings are read and described; no personal data of staff is stored (above) | **Not asked.** The data is public; I rely on the boards publishing these endpoints for listings, and **I did not re-read their terms in JS5** | See "Contest" below |
| **Priya Nair** | None: she is **fictional** | **Simulated people are not consent.** No consent exists or is claimed | — |
| **Course staff** | They grade; no data of theirs is used | — | — |

**Consultation:** none with real affected people (employers or recruiters) has taken place, and none is claimed. If the agent were used beyond my own search, that consultation would be required first.

### Contest: the recourse path

| Step | Entry |
|---|---|
| Channel | **Private, to me, through a route I will provide explicitly later. Until it exists, external contestability is INCOMPLETE.** No public channel is offered for reports, and nobody is asked to post sensitive information in a public GitHub issue |
| What helps | The posting key (`<board>:<id>`), the run ID, and what is wrong (for example "this posting is described as remote, but it is not"). No personal data is needed |
| Acknowledgment and triage | Me. **No response time is promised** for this classroom prototype. That is a limitation, not a service commitment |
| Correction | The contested output and its evidence are preserved. A correction is a new, dated record, and a wrong item is removed from the shortlist by a new version; nothing is erased |
| Second route, beyond the owner | **UNRESOLVED.** A course instructor or TA is a possible independent escalation route, because I cannot impartially review a complaint about my own decision. **None has accepted that responsibility, and none is implied** |
| Urgent stop | I pause the agent (above) on any report of personal data being stored or of contact being made |

## Deferral: when the responsible output is "stop and ask a person"

**The case:** JS4 found three real OpenAI postings saying "To comply with U.S. export control laws and regulations, candidates for this role may need to meet certain …" requirements ([KNOWN-ERRORS](../js4-plan-evidence-memory/checks/day1-2026-12-05-KNOWN-ERRORS.md)).
- Under Priya's **assumed** status, whether such a role is open to her is a legal question. Neither the agent nor I can settle it.
- **The responsible output is to escalate:** record the posting as needing qualified human advice (an international-student advisor or an immigration attorney), contact nobody, and do not approve it in that proposal ([APPROVAL.md §4](APPROVAL.md)).

*Correction (2026-12-13, after review finding F5): those three JS4 postings are not escalated by the agent. JS3 runs first and skips them as non-target roles (evaluation cases H13–H15), so their export-control wording is never read ([APPROVAL.md §8](APPROVAL.md), entry of 2026-12-13).*
- **The case where the system actually stopped and asked:** the live run escalated **`openai:4f2d9849-ad00-48d5-a22f-0cb943723999`** ("EDA Cloud & Developer Infrastructure Engineer", evaluation case L06). Its reason: "needs qualified human advice: export-control eligibility wording; sponsorship unclear".
- **What happened to it:** it was recorded and nobody was contacted, and it cannot be approved in this proposal. No advice has been recorded, so it stays unresolved.

**At the level of this register, I would defer or stop the agent itself if:**
- it ever needed another person's personal data;
- it ever needed an action outside the never-list;
- the record could no longer show who approved what.

## Failure patterns checked against this register (Chapter 14)

| Pattern | Present here? |
|---|---|
| A complete form, but no responsibility | No: one named owner with stated authority. The cost is that all roles sit with one person (above) |
| A mitigation that does not match the harm | Checked: privacy harms are matched by exclusion and the final audit's search, not by evaluation |
| A threshold nobody can observe | Each gate has an observable record ([packet/gates.md](packet/gates.md)) |
| Consent by simulation | Avoided: Priya's "consent" is not claimed |
| Compliance theater | Stated: a classroom register, not legal clearance |
| A pilot that never ends | **Review date: 2026-12-31.** That is a review point, **not permission to run indefinitely**. Until then, the agent stays within its documented classroom scope ([packet/brief.md](packet/brief.md)) |
