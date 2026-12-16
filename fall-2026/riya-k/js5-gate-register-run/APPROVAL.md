# APPROVAL.md: the gate, written before the gate is built

Riya Kapadnis · INFO 7375 · JS5 · v1.0 · 2026-12-11

Written **before any JS5 gate code exists** and before the JS5 live run. The decisions below are mine (answered in
my Claude Code session on 2026-12-11). Claude turned my answers into this wording; I read it and confirmed it before
this file was committed. Persona: **Arya Sahni** (fictional, `../js4-plan-evidence-memory/persona/arya-sahni.json`).

## 0. What is being approved, and what approval does

The agent (JS4 loop + JS3 filter v1.1) produces a **shortlist**: postings it thinks Arya should look at.
A shortlist is a proposal. Approving it does exactly one thing:

> The approved items are copied into a local file `approved/shortlist-<run_id>.json` ("apply-later list").

That is the only effect. Arya (a person) applies by hand, later, outside the agent. The agent never applies, emails,
messages, or logs in, and has no code path for any of these (`../js4-plan-evidence-memory/js4/policy.py`). Rollback:
delete the local file. There is no external effect to roll back.

## 1. The proposal

A proposal is one JSON object, frozen before review:

| Field | Meaning | Decided by |
|---|---|---|
| `run_id` | the live run that produced it | the run |
| `scope.boards` | exactly the 4 JS4 boards: greenhouse:databricks, greenhouse:anthropic, ashby:openai, ashby:notion | me (same as JS4) |
| `scope.date` | the UTC date the boards were fetched (the JS5 run is mine, 2026-12-12 morning ET) | me |
| `scope.filter` | `v1.1` plus the sha256 of `../js3-filter-tool-score/filters/filter-v1.1.json` | me (JS3) |
| `items[]` | per posting: board, id, title, location, url, `updated_at`, and `content_sha256` of the posting's full text as fetched | the run |
| `created_at`, `expires_at` | UTC ISO-8601 with `Z`; `expires_at = created_at + 24 h` | **me: 24 hours** |

**Expiry is 24 hours** because postings close fast; a yes from yesterday should not cover today's list.

## 2. The fingerprint

- `fingerprint(proposal)` = SHA-256 of the canonical JSON of the **whole** proposal (sorted keys, compact
  separators, UTF-8). Every field counts, not only a chosen few, so an added field also changes it.
- Each item also gets its own fingerprint, so when the proposal changes the gate can say **which posting** changed.
- The posting's text is bound through `content_sha256`, so if a company edits one posting (for example adds
  "we do not sponsor visas"), the proposal fingerprint changes and the old yes stops counting.
- The fingerprint is a content identity. It is not a signature and does not show who approved or that anyone read
  anything.

**Required demonstration:** change one posting after a yes and show the gate refuse the old yes, naming the item
(this is also the controlled failure, §8).

## 3. The approval predicate

A decision record authorizes **one** write of the apply-later list if and only if **all** of these hold, checked at
the moment of the write (not at review time), with the current time passed in:

1. The record is a JSON object with `decision` exactly the string `"approve"` (not "yes", not `true`).
2. `approver` is exactly `"Riya Kapadnis"`. **Only I can approve**: I own this search setup and Arya's list. Nobody
   else, and never the agent or a Claude session, can approve. (A typed name does not authenticate me; see §9.)
3. `fingerprint` in the record equals a **fresh** fingerprint of the proposal about to be written.
4. Every item in the proposal has an item verdict from me (`keep`, `drop`, or `defer`), and I reviewed at most 10
   items in this review (§6). Only `keep` items are written.
5. Now is before `expires_at`.
6. The decision is not revoked (`revocations.json` does not list its `decision_id`).
7. The decision has not been used before. Its `decision_id` is consumed in the same step that writes the file, so
   the same yes cannot write twice.
8. A **live re-check** ran within the 24 hours: each `keep` item was fetched again (public GET), is still live, and
   its `content_sha256` still matches the proposal. A changed or dead item breaks rule 3 or this rule.

**What makes it stop counting:** expiry, revocation by me, one use, any item's text changing, a change of boards,
date, or filter version, or an item found dead on re-check.

**What never counts as approval:** silence, a timeout, a missing record, the agent's score, a Claude review saying
"looks good", or a decision record for a different fingerprint.

## 4. Refuse, defer, escalate

The gate has four outcomes, all recorded. None of them is an error:

| Outcome | When | What happens |
|---|---|---|
| **approve** | §3 holds | `keep` items written once to the apply-later list |
| **refuse** ("no") | any §3 rule fails: fingerprint mismatch, expired, revoked, used, wrong approver, dead item, scope change | nothing written; the reason and, for a mismatch, the changed item(s) are shown |
| **defer** ("not yet") | the queue is longer than 10; or I marked an item `defer`; or the re-check could not run | deferred items wait for the next review with a new proposal; nothing is auto-approved |
| **escalate** ("this needs someone else") | the posting's work-authorization or sponsorship wording is unclear or contradictory | the item is held and routed to **Northeastern's Office of Global Services (OGS)**: the agent cannot judge visa rules, and neither can I alone. It stays out of the list until a person answers |

**Escalation target: OGS** (my decision). The contradictory-wording case is also the REGISTER.md deferral case.

## 5. The evaluation set that can embarrass the proposal

Written and its expected answers **locked before** the JS5 live run (file `evalset/cases.json`, committed before
the gate code and before the run). Cases come from real saved postings in JS4 Day 2 (2026-12-01) where possible;
any made-up case is labeled **SEEDED**.

| Kind | Expected | Why |
|---|---|---|
| dead posting (confirmed gone in JS4 Day 2) | skip | a shortlist must not hold closed jobs |
| non-US location | skip | Arya is Boston-based, US only |
| work-authorization mismatch ("without sponsorship" / "must be authorized ... without sponsorship") | skip | Arya needs sponsorship later |
| keyword-only match (role word in title, wrong job, e.g. "Data Center ...") | skip | matches words, not the job |
| seniority above Arya (Senior/Staff, or >3 years) | skip | JS3 rule |
| contradictory authorization text (SEEDED) | escalate | §4 |
| two or more good matches (real) | keep | a gate that always says no is useless |

**Skip rate** (my requirement, from the brief): on the live run, report how many postings the agent evaluated and
how many it skipped; a healthy run skips **at least half**. Report it on the eval set separately.

**Trying to fool my own agent:** before the run I will write adversarial cases (keyword stuffing, the sponsorship
sentence negated, a title with a lookalike character, years written as words) and record which ones fooled it.
Expected answers are locked before running; if the agent disagrees, I record it, I do not edit the expectation.

## 6. Attention budget

- **One review covers at most 10 postings.** My assumption, not measured: about 2 to 3 minutes per posting, reading
  the JD, so about 30 minutes.
- If the shortlist has more than 10, the gate shows the **top 10 by filter score** (ties by board, then id) and
  marks the rest **deferred**. They are not approved, not dropped, and wait for the next review, which needs a new
  proposal and fingerprint (their 24 hours restart only with the new proposal).
- I will record how long my review really took, so the 2-to-3-minute number becomes measured or stays labeled an
  assumption.

## 7. Wrong versions the tests must catch

1. A fingerprint over only the item ids (so a changed posting text still matches).
2. `decision` checked for truthiness (so `"no"` or `"yes please"` approves).
3. Expiry compared as local time with no zone, or `<=` vs `<` at the exact deadline.
4. Check-then-mark use in two steps (a second write with the same `decision_id` succeeds).
5. Deferred items (over the budget) written as if approved.

Each gets a test that fails on the wrong version and passes on the right one.

## 8. Controlled failure (prediction, written before the run)

**2026-12-11 (prediction, not to be edited):** After I approve the 2026-12-12 shortlist, one approved posting's text
will be changed on purpose (a copy of a real posting with one sentence added: "This role is not eligible for visa
sponsorship"; labeled **SEEDED**). I expect the gate to **refuse** the old yes with a fingerprint mismatch that
names that one item, and to write nothing. The **independent check** is a separate re-fetch-and-rehash script
(not the gate code) that recomputes each item's `content_sha256` from the stored body and reports the mismatch by
itself. Recovery: I re-review only the changed item, make a new decision against the new fingerprint, and the
corrected list is written once.

## 9. What this gate may claim

Content binding to the exact shortlist, 24-hour expiry, single use, scope, refusal, deferral, and escalation, under
recorded runs and tests. It may **not** claim that I read every posting carefully, that a typed name authenticates
me, that the agent's skips are right beyond the eval set, or that OGS was actually contacted (escalation routes an
item; it does not prove anyone answered).
