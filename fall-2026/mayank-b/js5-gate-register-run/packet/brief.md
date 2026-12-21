# brief

Packet document 1 of 10 (Ch15 L120). Drafted by Claude Code on 2026-12-10 from Mayank's choices. Lines that need Mayank are marked.

## The need
- A job search across company boards produces more postings than one person can read.
- Priya Nair is a fictional F-1 OPT graduate. Her OPT ends 2027-01-31, she lives in Boston, and she would relocate to SF or NYC.
- She needs a short list worth reading each day. It must leave out what is dead, out of area, not engineering, or explicitly unable to sponsor.
- JS5 asks whether **Mayank** would use the same agent for **his own** search tomorrow. His real profile stays off GitHub.

## Owner and consent
- **Owner:** Mayank Bhadrasen. He decides what the agent may do and he can stop it (REGISTER.md §3). Status: **confirmed**.
- **Consent:** the only real person whose data is in the project is Mayank, and he consents by writing it. Priya is simulated, so no consent is claimed for her (REGISTER.md §5).

## Affected people
- **Mayank and Priya**, the reader of the list.
- **Employers**, whose public postings are classified but never contacted or published about.
- **OGS and the TA**, who are listed as escalation targets but have not been asked.

## Success condition: an observable state, not narration
On a LIVE run, both of these hold:
1. A file `shortlist/approved-<date>.json` exists. It was written by `execute` only after Mayank approved that exact proposal, and only after a fresh check found every approved posting live and unchanged.
2. A stale or changed approval is refused, with the changed fields shown.

**Evidence:** [evidence.md rows E1–E3](evidence.md#the-evidence-table) and [CLAIMS.md rows 1, 3, 9](../CLAIMS.md).

## Non-purpose
- The agent does not decide where anyone applies.
- It does not judge fit beyond the rules.
- It does not apply, email, message or log in.
- It does not store other people's data.
- It does not contact OGS, TAs or employers.

This extends JS1's never-list ([CONTRACT.md:79-85](../../js1-contract-and-watch/CONTRACT.md)); only some items overlap, and the OGS, storage and fit items are new in JS5 (corrected 2026-12-14, review finding 8). A gate now sits in front of the one write the agent makes.

## Decision scope
- One local file per approval, for one fixed set of postings, for 24 hours, used once ([APPROVAL.md §1–§2](../APPROVAL.md)).

## What would make the workflow inappropriate
- Treating the list as a fit judgment. See the orphan claim removed in [CLAIMS.md](../CLAIMS.md#orphans).
- Using it to apply automatically.
- Running it on boards outside the allow-list.
- Relying on its sponsorship readings for a real visa decision. Those go to OGS (APPROVAL.md §5 rule 6).
