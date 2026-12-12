# FINAL REPORT — Job-Search Agent 5 (nishant-u)

Written 2026-12-12 by Claude from the committed records, for Nishant U to review. Each claim is tagged
`[C#]`; [CLAIMS.md](CLAIMS.md) gives the mechanism, evidence, decision owner and residual gap for every one.

## What the agent does
The agent reads three public job boards (Greenhouse faire and instacart, Ashby poshmark) by GET only, and
proposes postings for one fictional job seeker. It never applies, emails, messages or logs in. [C1]
Every proposal goes through a gate. An approval counts only under the name "Nishant U", with the first
12 characters of the batch fingerprint typed, and `apply` writes the approved shortlist only if a batch
rebuilt from current memory still has that fingerprint. The name is typed, not authenticated: anyone at
this keyboard, Claude Code included, could type it. [C2]

## Evaluation set
On the 12 cases locked in APPROVAL.md before running, the agent skipped 7 (58.3%) where 8 (67%) were
expected. [C3] It kept E7, a known false accept, which should have been skipped, and it kept E9 and E10,
which should have been deferred. [C4] The only case that needed the new authorization check (E5) is
constructed. FILTER v2 accepted it, and only the authorization check stopped it, escalating the wording
question to a DSO. [C5]

## The refusal
Before any approval, Nishant U refused `greenhouse:faire:8623235002` (E10): never audited, and its pay
claim contradicted. Every later proposal excludes it and says why. [C6] The contradiction comes from the
producer, not the checker. The pay pattern needs "$" on both amounts, so "$164,000 - 225,500" was reported
as "not stated", and the checker then found a "$" in the text. This is not fixed. [C7]

## The controlled failure
Nishant U approved the first review batch (decision d-2026-12-12-01, 8 postings, memory v6) and then
ran the agent live (run r7, memory v6 → v8). One approved posting, `greenhouse:faire:8610263002`,
had left faire's list, and its own job URL returned 404. [C8] At `apply` the gate refused with reason
`fingerprint`, and no approved file was written. The prediction held, but the refusal by itself proves
little: every other entry's `last_seen` had also changed. [C9] The rebuilt batch had also gained a posting
Nishant U had never reviewed. The gate has no check for new entries; the fingerprint mismatch refused it. [C10] The refusal was printed but not
logged. `apply` now logs every outcome, but d-01's refusal is not backfilled. [C11]

## The approved shortlist
After reviewing a new proposal from r7, Nishant U approved d-2026-12-12-02, and `apply` wrote
`approved/d-2026-12-12-02.md` at 15:40:25Z. [C12] Nishant U states that the new posting's full
description was read before approving; no file records that. [C12a] It lists 8 postings:
3 at faire, 3 at instacart and 2 at poshmark. [C13] Every one was on its board's published list in
run r7 (2026-12-12, 15:31Z). None of the 8 has had a per-job check in any run, so whether each is still
open now is unchecked. [C14] All three faire entries carry a sponsorship claim of "offered" that the
checker contradicted, because the "sponsor" in their text is a retirement plan. [C15]

## Duplicate titles
Two shortlisted faire postings, 8618124002 and 8660923002, have the same title ("Senior Applied ML/AI
Scientist - Search"), the same requisition id (1433) and the same locations, but different description
text. The agent counts them as two postings and cannot tell whether they are one opening. A third
posting with that title (8618151002, Canada) was rejected by the filter. [C16]

## What stayed unchecked
- 57 of the 63 Greenhouse postings that left a list in r7 got no per-job check, so memory marks them
  `unconfirmed`, and the run exited `incomplete`. [C17]
- Ashby has no per-job check, so a poshmark posting can only be "absent from the list", never gone. [C18]
- The weaknesses behind E7, E9 and E10 (management duties, "familiarity with" skills, unaudited
  postings) are not checked by any rule, and E9 and E7 are still in memory as `accept`. [C19]
- `apply` takes `body_sha256` from the decision's run, so every entry of a batch rebuilt after a later run
  carries the older list hash (all 8 in the d-01 rebuild). This is documented, not fixed. [C20]

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [packet/audit-note.md](packet/audit-note.md). Each entry gives the text as
first committed (commit 3454c750) and the text now.

- **C2 (audit A10).** Before: "Every proposal goes through a gate: only Nishant U can approve, by typing the first 12 characters of the batch fingerprint, and `apply` writes the approved shortlist only if a batch rebuilt from current memory still has that fingerprint. [C2]" Now: as above. The name is a typed
  string, so the stronger wording overstated what the gate enforces.
- **C10 (audit A8).** Before: "...Nishant U had never reviewed, and the gate blocked that as well." Now: the
  gate has no check for new entries; the fingerprint mismatch refused the batch, and the `last_seen`
  changes alone were enough to cause that.
- **C12 (audit A9).** Before: "After reviewing a new proposal from r7 and reading the new posting in full,
  Nishant U approved…". The reading is now a separate claim, C12a, attributed to Nishant U. CLAIMS.md
  marks it UNSUPPORTED because no file records it.
- **C20 (audit A7).** Before: "a rebuilt batch can pair a newer posting with an older list hash". Now: every
  entry of the d-01 rebuild carried the r6 hash.
