# APPROVAL — the human approval gate

**Status: v1.4, 2026-12-06.**
- **Written before any gate code.** Every rule comes from Atharva's 22 answers on 2026-12-06. Claude wrote them up.
- **What Claude added:** the implementation details in section 8, plus two questions in section 9.
- **Section 9 is decided:** Atharva accepted both recommendations ("Accept both").
- **Section 8 is decided (v1.2):** Atharva accepted, changed, or expanded each of the seven details. Every section is now decided, so gate code can be written.

## 1. The proposal
- **What is proposed:** the shortlist from a **fresh JS5 collection**, i.e. the postings that filter v1.2 keeps in that run.
- **JS4's nine keeps from 2026-11-30 are not proposals.** They become historical evaluation cases (section 6). Even the 72-hour window first suggested for them has long passed.
- **What approval means:** an approved posting goes into a local tracker for Riley to read in full.
  - It does **not** mean Riley should apply, qualifies for sponsorship, or has an offer.
  - The agent never applies to, emails, messages, or contacts anyone.
- **Scope:**
  - the 14 configured boards (`config/boards.json`)
  - **one named JS5 collection run,** including its collection time
  - An approval never carries over to another run.
- **Expiry:** at most **24 hours from the posting's board's successful fetch**.
  - This is an upper limit. It doesn't promise the posting stays open for 24 hours.
  - A later successful response that lacks the posting invalidates the approval sooner.

## 2. The approval predicate
- **Who decides:** only **Atharva** can make a real approve, refuse, or defer decision, and only in the interactive gate.
  - Test fixtures may simulate decisions. They are never recorded as Atharva's.
- **How a decision is recorded:**
  1. The gate shows the complete item and its fingerprint in an interactive terminal.
  2. Atharva types a name and the displayed fingerprint (see question Q1 in section 9).
  3. The gate itself appends the decision, timestamp, run id, item id, and fingerprint to `state/approvals.jsonl`.
- **A hand-edited log is not authority to act.** Adding a posting to the tracker happens in **the same gate process**, right after the interactive decision.
- **A typed name is local self-attestation.** It is not strong identity authentication.
- **One decision per posting:** approve, refuse, or defer.
  - The batch review is complete only when every item has a decision.
  - Only approved items enter the tracker. Deferred and unreviewed items do not.
- **An approval stops authorizing action** on any of these:
  - expiry
  - a material change in the fingerprint
  - a change in the filter version or the gate-rule version
  - a later successful response that lacks the posting
  - Atharva revoking it
- **A failed board fetch suspends action pending verification.** It doesn't prove the posting is gone.

## 3. The fingerprint
- **What each item's fingerprint covers:** a SHA-256 of a canonical representation of everything material shown for the posting:
  - the board and the posting id
  - the title and the location
  - the normalized full description
  - the verdict and the score
  - the evidence and uncertainty labels
  - the filter version and the gate version
  - the run id, the board scope, and the expiry
- **The proposal's fingerprint:** a SHA-256 of the ordered item fingerprints plus the scope.
- **The raw file's SHA-256** is stored alongside each approval, as provenance, but **outside** the fingerprint. Otherwise an unrelated change elsewhere on a large board would invalidate this item.
- **Cosmetic changes don't invalidate an approval:** a whitespace or HTML-tag change that leaves the normalized, displayed text identical is not material.
  - **The normalization:** JS3's `text.py` (checked on 2026-12-06). It strips tags, decodes entities, and collapses whitespace. It keeps every word, number, punctuation mark, negation, and letter case.
  - **What still counts as a change:** a tag change that moves a line break, e.g. from a block tag to an inline one, changes the displayed text, so it *does* change the fingerprint.
  - The raw source hash still records that the source bytes changed.
- **The one-posting demonstration:**
  - **The setup:** a **clearly labeled constructed copy** of a saved Stripe posting, with its US location changed to a non-US location. The historical raw file stays untouched.
  - **What it must show:** neither the old item fingerprint nor the old proposal fingerprint authorizes the changed proposal.

## 4. Refuse, defer, escalate
**Automatic refusal.** The gate doesn't offer an item for approval when:
- the posting is absent from a successful current response
- its board's snapshot is suspect
- an identity check or a required evidence check fails
- the text explicitly rules out the sponsorship Riley needs (the stricter gate rule, section 6)

Every refusal is recorded and shown with its reason. No item is silently discarded. A missing quote can't support a claim, and if that claim is essential, the item is deferred.

**Deferral** happens when:
- a US location can't be established
- the sponsorship wording is ambiguous, or conflicts with another line
- material evidence is missing

Two things never cause a deferral or an approval on their own:
- **Pay not stated** is recorded as "not stated". It doesn't block adding a posting to a reading tracker.
- **Silence about sponsorship** is "unknown", never "will sponsor".

**Escalation.** Whether a particular status or work authorization covers Riley's situation goes to a qualified person:
- a DSO for student-status questions
- an immigration attorney for visa advice

The agent gives no legal conclusion, and the gate gives no approval, on that question.

## 5. Attention budget
- **The limit:** at most **10 full posting reviews per sitting,** allowing about 3 minutes each to read the evidence and the source, not just the title.
- **It's a planned limit.** Actual review time is recorded. It is never assumed.
- **When the queue is longer:**
  - **What's shown:** up to 10 eligible items, ordered by score, then the newest collection time, then the posting id.
  - **The rest stay unreviewed,** never approved.
  - **A later sitting** may continue only while the same proposal and its expiry are still valid. Otherwise there is a new proposal.

## 6. The evaluation set, and the skip rate
**The cases.** Real saved examples where their evidence supports the label, plus clearly marked constructed cases for the gaps. It covers:
- **absent:** a posting absent from a later board response
- **explicit no-sponsorship wording**
- **a non-US location**
- **a keyword-only false match,** such as Datadog's FP&A Analyst
- **JS4's historical false friends:** the $0 health plan, the $100 stipend, and "company-sponsored social events"
- **the injection posting**
- **plausible positives, and ambiguous cases**
- **a clean defer case** (added in v1.3): C07, a constructed copy of an otherwise suitable posting with no established US worksite
- **a dead posting,** as a verified unavailable link or a **constructed 404**
  - JS4's Zoox and Stripe absences are **not** "confirmed closed". They were only absent from one response.

**The clock (v1.3).** The labels assume a historical replay clock at the saved fetch, 2026-11-30T15:48:18Z (the start of JS4's day-3 run), so `evaluate.py` judges each case at that time by default.
- **At today's date,** every case's 24-hour window has passed, so no case could be offered. `evaluate.py --today` reports that separately.
- **R15** was fetched on 2026-11-20, so it is past its window even at the replay clock.

**The labels are Atharva's.**
- Atharva reads each case's full text and **freezes its expected result** (offer, refuse, or defer; section 8, item 3) before the gate evaluation runs.
- Claude may suggest cases. Its suggestions are not Atharva's labels.

**The R4 gap.**
- **The new rule:** a stricter gate rule for explicit refusal phrases such as "do not sponsor". The measured JS4 filter stays unchanged.
- **What it does:** clear negatives are refused, and ambiguous wording is deferred.
- **"12 of 59"** is reported only as the historical JS4 finding, never as a JS5 result.

**The skip rate is reported as separate numbers,** each with its exact numerator and denominator:
- **the filter:** rejected / evaluated, for the fresh collection
- **the gate:** refused / evaluated, for the fresh shortlist, and separately for the frozen evaluation set
- **Deferrals and unreviewed items** are reported on their own, never counted as skips.
- **JS4's historical filter rate** (about 99.8%) can't stand in for the gate's rate.
- **If the gate misses the half-skip target,** the observed rate is reported anyway.

**What the gate does not judge (v1.4, after the evaluation).**
- **The gate checks evidence and eligibility.** That means presence, board health, quotes, sponsorship wording, and a US location.
- **It does not judge role fit:** whether the work, the required skills, or an internship's graduation window suit Riley.
- **Role fit is Atharva's decision in the sitting.** That is what the human "approve" is for, and why the attention budget allows about 3 minutes of reading per item.
- **The 4 role-fit misses stay as measured results** (R05, R06, R07, R09; `eval/FINDINGS.md`). They aren't fixed with new rules, for two reasons:
  - rules written after seeing those four cases would be fitted to them, and would make the frozen evaluation pass without showing anything new
  - the labels are frozen
- **Any role-fit rule** would be a new gate version, measured on cases it was not written from.

## 7. Related decisions (for REGISTER.md and SOURCES.md)
- **The policy cited:** the course privacy rule, for public job-board data, synthetic Riley data, and personal approval records.
  - No Northeastern classification policy is cited without its actual text or link.
  - **REGISTER.md must record,** for each category: where it lives, how long it's kept, and how it's deleted.
  - Real résumés and contacts stay out of the repository.
- **Madison: not used.** Its repository link is unconfirmed, and this project needs no verified claims about Atharva's real résumé or identity.

## 8. Implementation details (proposed by Claude, decided by Atharva in v1.2)
Claude proposed seven details beyond the 22 answers. Atharva accepted four of them, two with additions, changed two, and expanded one. Each rule below is the decided version.
1. **No interactive terminal, no decision.** *(Changed by Atharva.)* The gate records nothing without an interactive terminal.
   - **What a terminal does not prove:** software can create a terminal, so a TTY doesn't prove who typed. The gate requires the local interactive session plus Atharva's self-attestation (the typed name and fingerprint), and that is all it can check. It isn't identity authentication.
   - **Only Atharva's actual review counts as Atharva's decision.**
2. **Fixture decisions are kept apart.** *(Accepted.)*
   - **Where they go:** fixture decisions are written only to temporary test directories, never to `state/approvals.jsonl`.
   - **What provides the isolation:** the separate path, plus tests that check no fixture line reaches the real log.
   - **The `"source"` field** (`"fixture"` or `"interactive"`) is kept for audit. On its own it is not proof of authenticity.
3. **Expected evaluation labels are offer, refuse, or defer.** *(Changed by Atharva.)* These match the gate's own outputs.
   - "Approve" is reserved for Atharva's later human decision on a posting the gate offered.
   - The gate never approves anything itself.
4. **Absolute UTC fetch times, kept as separate facts.** *(Accepted, with a distinction.)*
   - **What's recorded:** each successful board fetch gets an absolute UTC timestamp. JS4's trace only had times relative to the run start.
   - **Two separate facts:** the original proposal's fetch time and a sitting's later verification fetch time are stored separately. Expiry is computed only from the proposal's fetch.
   - **What a re-fetch can't do:** extend the original proposal's expiry, or carry an approval over to a new proposal.
5. **Canonical form, and a fixed normalization version.** *(Accepted.)*
   - **The hash:** JSON with sorted keys, UTF-8 encoding, fixed separators, then SHA-256.
   - **The normalization:** its version (JS3's `text.py`, as copied) is fixed and recorded in the fingerprint rules.
   - **Tested:** the same proposal hashes identically on repeated runs.
6. **Checks before acting on a decision.** *(Expanded by Atharva.)* Before any decision leads to action, the gate rechecks:
   - the full item fingerprint and the proposal fingerprint
   - the original scope and run
   - the expiry
   - the filter and gate versions
   - whether Atharva revoked the approval
   - a **successful, non-suspect sitting-start verification** that still contains the posting and passes the required evidence checks

   **If the content changed,** the gate presents a new proposal. The old decision doesn't count.
7. **The constructed 404 is a labeled saved fixture.** *(Accepted.)* No new live endpoint is called for that demonstration, and the fixture is never presented as a real closed posting.

## 9. Questions for Atharva (both decided in v1.1)
**Q1. How much of the fingerprint must be typed?**
- **The problem:** a full SHA-256 is 64 hex characters, which is impractical to type for every one of 10 items.
- **Rec:** show the full hash, require the **first 12 characters** typed, and record the full hash. Twelve characters still make an accidental match negligible (1 in 2⁴⁸).
- **Decided (v1.1, Atharva): accepted.**

**Q2. Should the gate check liveness when a sitting starts?**
- **The problem:** the expiry and the "later response lacks it" rule both assume someone re-checks, but nothing in the answers says when.
- **Rec:** at the start of each sitting, re-fetch the boards in scope with the same allow-listed, read-only list endpoints.
  - absent from a successful response → refused
  - a failed fetch → suspended
  - a changed item → a new fingerprint, so the old approval no longer counts
- **Decided (v1.1, Atharva): accepted.**

## Version history
| Version | Date | What changed | Decided by |
|---|---|---|---|
| v1.0 | 2026-12-06 | First draft, from 22 answers | Atharva (answers); Claude (write-up, section 8 details, section 9 questions) |
| v1.1 | 2026-12-06 | Q1 (type the first 12 characters) and Q2 (re-fetch the boards in scope at the start of each sitting) adopted | Atharva ("Accept both") |
| v1.2 | 2026-12-06 | Section 8 decided: items 2, 4, 5, and 7 accepted (4 with separate proposal and verification fetch times, 5 with a fixed normalization version); 1 and 3 changed (a terminal doesn't prove who typed; labels are offer, refuse, or defer); 6 expanded (adds the scope and run, plus a successful non-suspect sitting-start verification) | Atharva |
| v1.3 | 2026-12-06 | Evaluation set: a historical replay clock (the saved 2026-11-30 fetch), and a clean constructed defer case (C07) | Atharva |
| v1.4 | 2026-12-06 | Section 6 states that the gate does not judge role fit, after the evaluation's 4 role-fit misses. The misses are recorded, not fixed with rules written after seeing them. No gate code changed. | Atharva ("do the recommended thing") |
