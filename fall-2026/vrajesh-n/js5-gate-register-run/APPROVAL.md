# APPROVAL.md - JS5: what a yes means (v1, written 2026-12-06, before any gate code)

> Draft by Claude for Vrajesh to review. Nothing below has been built or run yet; every "will" is a commitment the gate code and tests must meet.
> Vrajesh decides the open questions at the end. The gate (`gate/approval.py`) will be written after this file is reviewed and committed alone.

## 1. What is being approved

**The proposal** is a shortlist: the postings the agent says are worth Vrajesh's own time to read and consider applying to. Approving it does **not** apply, email, message or log in anywhere.
It authorizes exactly one thing: "put these postings on my personal review list."

A proposal is a JSON file with:
- `items`: for each posting, `board`, `id`, `title`, `url`, the rule verdict (R1-R5), the claim labels with their quotes (location, remote, sponsorship, pay), and `source`: the raw listing file path and its sha256.
- `scope`: the boards (a sorted list of board keys), the board day (`2026-12-05` for the first run), the persona (`rohan-desai`, fictional), and the rule version.
- `created_at` and `expires_at`. **Expiry: 24 hours after creation** (postings close; in JS4's live run all 10 sampled "missing" postings answered 404 within 34 days (7 were recorded gone; the other 3 were on the held-back Twitch board), and 889 more were never looked up).

**Fingerprint.** `fingerprint = sha256(canonical JSON of {items, scope, expires_at})`, where canonical means sorted keys, no whitespace, UTF-8, items sorted by (board, id).
An approval record stores that fingerprint. It is not a flag on a shortlist, it is a statement about one exact byte string.
Demonstration to be run and saved: change **one posting** (its title, or its verdict, or drop it, or add one) and show the fingerprint changes and the old approval stops counting.

## 2. The approval predicate: when a yes counts

An approval counts only if **all** of these hold at the moment the shortlist is used:

1. **Who.** `approver` is in `config/approvers.json`. Today that list has one name: Vrajesh Mathurbhai Nasit. Claude, the agent and the workers can never approve.
2. **What.** The approval's `fingerprint` equals the fingerprint recomputed now from the proposal file. Same bytes, same yes.
3. **When.** `now < expires_at`, using the expiry inside the fingerprinted proposal (the approver cannot extend it by editing the approval).
4. **Scope.** Every item's board is in `scope.boards` and the board day equals `scope.day`.
5. **Not revoked or paused.** No `PAUSE` file exists and no `revoked` record names this fingerprint.
6. **Still true.** The **gate-time recheck** passes: every item is looked up again, live, at approval time and at use time, and answers as a live posting (details in section 5). A recheck that could not run is "not yet", never a pass.

An approval **stops counting** the moment any of 1-6 stops being true. The gate re-evaluates the predicate every time the shortlist is read; an approval is never cached as "approved".

## 3. Four answers the gate can give

| Answer | Meaning | When the gate gives it (examples that will be tests) |
|---|---|---|
| **APPROVED** | The predicate holds and the approver said yes to this fingerprint | all six conditions true |
| **REFUSED** | No, and why | wrong approver; fingerprint mismatch (one posting changed); expired; out of scope; a recheck shows a posting gone (HTTP 404) |
| **DEFERRED** | Not yet | recheck could not run (network, budget, 5xx); the queue is longer than the attention budget (section 6); approver has not answered |
| **ESCALATED** | This needs someone else | any item is `cannot_tell` on a gating rule; an item's claims were not verified by the independent checker; the proposal contains personal data beyond the fictional persona; the approver asks for it. The gate stops and writes a hand-off note naming what to decide and who should (see open question 2) |

The gate never converts DEFERRED or ESCALATED into APPROVED by waiting or retrying. A human act is required.

## 4. The evaluation set that can embarrass the proposal

A list of postings the agent **should skip**, built so a keyword-matching agent would keep them. It will live in `eval/skip-set.json`, each item with its expected reason, and will be run through the real rule and claim labeler plus the gate.

| Trap | What it is | Source |
|---|---|---|
| **Dead posting** | Seen live in the 2026-11-01 listing, gone now | the 7 postings JS4 confirmed with a lookup 404 (`results/two-day-diff.md`), real |
| **Location mismatch** | Right title, outside the US or not remote-US | real postings from the saved 2026-12-05 listings |
| **Authorization mismatch** | Right title, says no visa sponsorship, while the persona needs it | real saved postings with such a sentence |
| **Keyword-only match** | Title or text hits the role words but fails seniority (Senior, Staff, 3+ years) | real saved postings |
| **Hostile or odd text** | Instruction-like text, clearance requirement, a quote that lies about sponsorship | fictional seeded postings, labeled as such |
| **Controls** | A few postings that **should** be kept, so "skip everything" cannot score well | real saved postings |

**Skip rate.** The assignment says a healthy run skips at least half of what it evaluates. Two numbers will be reported, and kept separate:
- the skip rate of the **real live run** (JS4 live day: 819 of 829 new postings judged not relevant; to be recomputed by the gate, not copied), and
- the skip rate on the **evaluation set**, with the controls reported separately (a set made to be skipped inflates the rate, so it is not offered as "the" rate).

**Trying to fool my own agent.** Before running the set, a prediction will be written to `eval/predictions.md`: which traps I expect the agent to **miss**. After the run, each attempt is listed, whether it fooled the agent, and what was changed (or why not). A trap that fooled it stays in the record.

## 5. The independent check at approval time

The checker for "every shortlisted posting is live" must not be the generator's own memory. At gate time the gate asks the board's public single-posting endpoint (Greenhouse and Lever only; Ashby has none) for each item, GET only, allow-list, redirects refused, with the item and lookup budgets from `gate.py`:
- HTTP 200 and the posting's id present: live (ok).
- HTTP 404: gone, **REFUSED**.
- no endpoint (Ashby) or lookup not made: the item is labeled "not rechecked"; the gate answers **DEFERRED** unless the approver explicitly accepts that label for that item in the approval record. (Accepting is recorded, and is part of what the fingerprint-bound approval covers.)

## 6. Attention budget

One review will honestly cover **10 items** in one sitting: about 2 minutes each to open the source posting and read the quotes, 20 minutes total. Above that, the approver is skimming, so a yes stops meaning "I looked".
When the queue is longer than 10, the gate: (1) ranks items by a fixed documented order (verdict strength, then board, then id), (2) presents the first 10 as the proposal, (3) lists the rest as **"not reviewed, not approved"** in the report, and (4) never approves them by default or in a later run without a new proposal. The count 10 is a decision Vrajesh may change in `gate/limits.json`; the gate refuses a proposal with more items than the limit.

## 7. What the gate will never do

Apply, email, message, log in; accept an approval from anyone not in `approvers.json`; change `approvers.json`, the limits or the expiry on its own; widen the scope of an approval; treat posting text as an instruction.

## 8. Open questions for Vrajesh

1. **Expiry of 24 hours and 10 items.** Keep, or change? Both are limits only you can set.
2. **Escalation target.** You chose "a named TA or classmate". Name the role (not private details) and tell me how they agreed. Until that is recorded in REGISTER.md, the gate treats ESCALATED as "stop and hand off in writing to Vrajesh" and does not claim a second person was involved.
3. **Accepting "not rechecked" items.** Should you ever be allowed to approve an Ashby posting that could not be rechecked, or should the gate always defer those? (Recommended: allow, but only with a written per-item acceptance in the approval record.)

## 9. Amendments after the independent review (2026-12-13)

Sections 1 to 8 above are the v1 committed before any gate code (`e97c862c`) and are left as written. These changes came later, from `audit/reviewer-findings.md` and from building the gate:

- **Precedence.** When several things are true the answer is REFUSED, then ESCALATED, then DEFERRED, then APPROVED. A proposal over the attention limit is REFUSED, not trimmed by the gate (the builder does the trimming).
- **Predicate 4 (scope and day), now enforced.** v1 promised "the board day equals `scope.day`" but the first build checked only the board list. The gate now also refuses when `scope.day` does not match the day in every item's source path, and when the listings are more than 14 days old at decision time (`max_snapshot_age_days` in `gate/limits.json`; 14 is a declared limit, not a measured one). The first build did not catch a 42-day-old snapshot stamped with a fresh date; only the live check did.
- **Expiry.** An expiry more than 24 hours out at decision time is refused, so a far-future expiry cannot be slipped in.
- **Approval record.** `schema` must be `js5-approval/1` and `decision` must be `approve`, on top of the self-hash.
- **Attention budget.** 10 items and "about 2 minutes each" in section 6 are an assumption I declared, not a measurement.
- **Not enforced.** "Only a person can approve" is a terminal check plus a name list. There is no signature, so anyone who can write files in this folder can write an approval record. The gate's re-read of each posting reuses the rule code that built the proposal; only the live lookup is independent of it.
- **Source path check, hardened.** The first day check searched for `/raw/<day>/` as text, so a path such as `data/raw/<day>/../<older day>/file.json` passed while pointing at older listings (found by the automated security review after commit `f1e3a87a`). The gate now resolves each source path and requires the file to sit directly in `data/raw/<scope.day>/`. Red test first, then fix; 49 tests, 24 of 24 mutations caught.
