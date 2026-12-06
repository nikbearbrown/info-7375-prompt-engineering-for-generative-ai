# REGISTER — Job-Search Agent 5 (AI-use register)

**Name:** Swathi Baba Eswarappa
**Date:** December 3, 2026
**Authorship:** I reviewed and made the decisions for this register. Claude Chat helped organize and draft the document, and Claude Code performed the read-only inspection of the existing files and course policies on December 2, 2026.

**Labels:** I use Chapter 15's five labels: public, synthetic, internal, personal and unknown. Data labelled personal or unknown is held for human review; it is never automatically approved for storage or publication.

**Status markers:** **FACT** = verified in the read-only inspection on December 2, 2026. **RULE** = planned, not yet carried out or tested. **UNRESOLVED** = needs a decision I have not made yet, or a person's guidance.

---

## 1. Data

| Source or file | Label | Where it is stored | How long it is kept | How it is deleted | Status |
|---|---|---|---|---|---|
| Greenhouse public job board API (Databricks, Stripe) | public | Not stored by JS5. JS5 makes no new requests | — | — | FACT: the only live access was one run on November 28 (8 GET requests), under JS4's TERMS-GATE.md |
| November 28 raw responses (8 files) | **personal**: the Databricks listing contains 17 recruiter-name mentions (2 people); Stripe and the other files contain none | Local only: `js4-plan-evidence-memory/evidence/live-raw/c7-live-2026-11-28/`. Never committed; ignored by git | At most 30 days from November 28, 2026 | Planned deletion by **December 28, 2026**. **Not deleted yet** | FACT (contents). Documented exception: used only for the offline JS5 historical evaluation; not published or copied into JS5 |
| JS4 committed derived evidence (state, notes, run reports, test logs) | internal | GitHub: JS4 branch and PR #65 | As submitted coursework | No deletion planned | FACT: 0 names, 0 emails, 0 phone numbers |
| JS4 fixtures (SEEDED and PLANTED) | synthetic | GitHub: JS4 branch | As submitted coursework | No deletion planned | FACT |
| JS5 derived evidence and demonstration audit records | internal | GitHub: JS5 branch | As submitted coursework | No deletion planned | RULE: only demonstration and fictional-persona records are committed; personal approval decisions for a real search stay local |
| Priya Nair persona (JS1–JS3) | synthetic | GitHub: JS1–JS3 folders | As submitted coursework | No deletion planned | FACT: fictional, from the Reallocation Engine (`search/examples/priya-nair/`), marked "FICTIONAL EXAMPLE PERSONA"; example.com email and 555 phone number |
| JS3 committed raw responses (`runs/` for November 17 and 19) | **personal**: two Databricks files name recruiters (8 and 11 mentions); the Plaid files contain a company role address, not a person's | GitHub: public in JS3's history on my fork and in PR #48 | Indefinitely, in Git history | Cannot follow the 30-day rule | **UNRESOLVED**: committed before JS4's "not redistributed" rule; no guidance was requested: I decided not to request it, and the issue remains unresolved (section 5) |
| My name | personal | Project documents in JS1–JS5 | As submitted coursework | — | FACT: included by my choice |
| My Mac home path | personal | 25 committed log files: 1 in JS3, 24 in my final-project-film and week-01-video folders on the course repository's main branch | Indefinitely, in Git history | — | **UNRESOLVED**: no guidance was requested: I decided not to request it, and the issue remains unresolved (section 5). RULE: future evidence must not record local home paths |
| My real résumé, contacts, tracker and private conversations | personal | Outside JS5 entirely | — | — | FACT: never used or committed in JS5 |
| Temporary copies made by tools (e.g. Claude Code scratch folders) | unknown | Local temporary folders | Unknown | Checked at deletion time | RULE |

### Hashes and the fingerprint

For the November 28 historical proposal, the fingerprint uses the **original response hashes already recorded in JS4's committed report**. These remain valid after the raw files are deleted, because the fingerprint uses the hash values, not the files.

RULE for future runs: third-party personal information is removed before data is saved. The fingerprint uses the SHA-256 hash of the sanitized file actually stored, not the original HTTP response. If the original hash is needed to verify the redaction, it stays in memory only. If safe removal cannot be verified, the response is not stored and the run defers for human review. **JS5 makes no new live run, so this rule is designed but not tested.**

### Deletion process (RULE, planned for December 28, 2026)

1. Before deleting, confirm that the derived evidence, source hashes and test results needed for JS5 are saved without personal information.
2. Inspect the exact local paths, and delete only the intended raw-response folder.
3. Verify the files are gone by searching for their file names and their recorded SHA-256 values.
4. Check Downloads and temporary folders for other copies.
5. Record the date, paths, hashes and verification results in a dated deletion log.
6. Record any copy I cannot verify or delete, including possible backups (e.g. Time Machine), instead of claiming everything has been erased.

Deleting the working files does not remove copies already committed to Git history.

---

## 2. Owners

- **I decide** what the agent may do. Only I can approve a proposal (APPROVAL.md section 2.2).
- **Pausing (tested in `tests/test_pause.py` (`gate.s0_check`); not called by any run script):** if a local `PAUSED` file exists, the agent refuses to start at S0, processes no postings, and returns the status `paused_by_owner` (nothing is written). Only I authorize removing the file and restarting the agent.
- The agent stops before any further collection or processing if I identify a privacy issue or revoke permission; I do this by creating the `PAUSED` file.
- **My instructor or TA** can require me to stop or correct something for the course, but cannot approve job recommendations on my behalf.

---

## 3. Never

The agent must never:

- apply for jobs;
- email or message anyone;
- log into any account;
- request anything outside the approved allow-list;
- store new third-party personal information;
- publish raw responses containing personal information;
- use my real résumé anywhere in this project.

The existing JS3 and JS4 raw data are documented exceptions requiring review, not permission to keep collecting personal information.

---

## 4. People

| Person or group | How their data touches the project | Consent | How they could contest |
|---|---|---|---|
| Two recruiters | Their names appear in public Databricks job descriptions, in the November 28 raw files (local) and in JS3's committed raw files (public) | No documented consent. I have no evidence they agreed to my storing or redistributing their names. A publicly listed name is not permission to reuse it | Through course staff. While a concern is reviewed, the affected data is removed from active use; any correction or deletion is recorded |
| Employers (Databricks, Stripe) | Their public postings are evaluated; nothing is sent to them | Not applicable: public postings, no contact | Through course staff, as above |
| Priya Nair | Fictional persona | A simulated person is not consent from anyone | — |
| Me | My name, and my home path in older logs | My own; not consent from anyone else | — |

**Contact channel:** course staff. GitHub Issues on my fork is used only if I confirm it is enabled.

**When I disagree with a filter result:** I flag the posting ID, review the evidence, and record a corrected decision separately. The original verdict is preserved, never silently changed.

---

## 5. Deferral: "stop and ask a person"

**Case:** the recruiter names in JS3's committed raw responses, and my home path in 25 committed log files, are public in work I have already submitted. Removing the files from the current version would require a new commit, but the information would still remain in Git history. Removing it from history would require rewriting commits, so I am leaving the historical files unchanged and recording this as an unresolved issue.

**Responsible output:** stop and ask a person before changing anything.

**Human review status:** I identified the historical privacy issues but have not requested external guidance. I have decided to leave the previously submitted files and Git history unchanged during JS5.

**Unresolved:** The recruiter information and my home paths remain in historical Git records. I am documenting these issues rather than claiming they are resolved.

**For this JS5 submission**: I make no history rewrite and no change to submitted work, and JS5 does not copy, link or reuse those files.

Other deferral rules, from APPROVAL.md: conflicting authorization wording escalates to a qualified human, and data labelled personal or unknown is held for human review.

---

## 6. Unresolved and not checked

- **UNRESOLVED:** the recruiter names in JS3's committed raw responses (section 5).
- **UNRESOLVED:** my home path in 25 committed log files (section 5).
- **Not done yet:** deletion of the November 28 raw files (planned by December 28, 2026).
- **Not checked:** the future redaction rule (no new live run in JS5).
- **Not checked:** whether backups or other tools hold further copies of the raw files.
- **Not checked:** whether the recruiters gave any consent beyond the public job posting; no consent for this project is documented.

---

## Corrections (Dec 5, 2026)

Reason for all four: the independent review of December 4, 2026 (`evidence/review/REVIEW-2026-12-04.md`), finding 5 (corrections 1 and 2) and finding 7 (corrections 3 and 4). Nothing else in this register was changed.

1. **Section 1, JS3 committed raw responses, Status.** Old: "awaiting guidance (section 5)". New: "no guidance was requested: I decided not to request it, and the issue remains unresolved (section 5)". Reason: no guidance was requested, as section 5 already states; no one was contacted.
2. **Section 1, My Mac home path, Status.** Old: "awaiting guidance (section 5)". New: "no guidance was requested: I decided not to request it, and the issue remains unresolved (section 5)". Reason: as correction 1.
3. **Section 2, Pausing.** Old: "Pausing (RULE, to be tested)". New: "Pausing (tested in `tests/test_pause.py` (`gate.s0_check`); not called by any run script)". Reason: the pause check has tests that pass, but neither committed run script calls it.
4. **Section 2, Pausing.** Old: "and records `paused_by_owner`". New: "and returns the status `paused_by_owner` (nothing is written)". Reason: s0_check returns the status but writes no record (found while making correction 3).
