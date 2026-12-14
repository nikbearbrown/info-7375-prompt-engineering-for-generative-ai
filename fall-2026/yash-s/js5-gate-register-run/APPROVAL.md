# APPROVAL — Job-Search Agent 5

**Status:** written **before** the gate is built. No gate code exists when this file is committed. The code must do what this file says; where it cannot, the gap goes in the sign-off as "Not checked".

*Drafted by Claude Code on 2026-12-10 from my decisions of the same day, and finalized the same day with my decisions 1–11. The decisions are mine: only I approve; 24-hour expiry; fingerprint, scope and date binding; a 10-posting attention budget; approval only adds to a local shortlist; escalation without contact.*

## 1. What a "yes" is a yes to

A **proposal** is one file, `proposals/<proposal-id>.json`, written by the agent after one supervised run. It is a proposal only. Nothing in it counts as approved. **The proposal file is never edited after it is created**, because any edit would change its fingerprint (section 2). Review progress is recorded in approval records (section 3), not in the proposal.

**The proposal contains, exactly:**

| Field | Meaning |
|---|---|
| `scope.boards` | `["anthropic", "openai"]`: the boards the run read, and nothing else |
| `scope.observation_date` | The ET date of the run's listing requests |
| `run_id`, `observed_at` (UTC) | The run that produced it |
| `sources` | Per board: the listing URL, HTTP status, and the sha256 of the saved raw listing |
| `created_at`, `expires_at` | `expires_at` = `observed_at` + **24 hours**. After that, the data is too old to approve |
| `items` | One per proposed posting, in review order (section 5). Each has: the key `"<board>:<id>"`; its **category**, `confirmed` or `review` (the JS3 v1.2 decision); title, location and URL (quoted from the posting, as untrusted data); score and reasons; JS4's claim statuses for pay, remote, sponsorship and export control; the listing evidence (raw sha256 and JSON path); and its review batch number |
| `deferred` | The **deferred queue**: its count, and for each item deferred at creation, its key, category, reason (`attention budget`), batch number and `review_status` (`pending` when the proposal is created). Because the proposal is never edited, an item's current status is computed from the approval records (section 5) |
| `pre_review` | What the agent **skipped** or **escalated** before review, each with its key, outcome, reason and evidence (section 4). These items cannot be approved in this proposal |
| `counts` | The number of items **proposed**, **skipped**, **escalated** and **deferred**, each counted separately |

**Which postings are proposed:**
- Every posting listed in the fresh run whose JS3 v1.2 decision is `confirmed` or `review`, and that the agent did not skip or escalate.
- This pool is all **currently listed** postings, not only those new since JS4.
- **The two categories stay separate everywhere:** in the proposal, the approval records, the shortlist and every report.
- **A `review` item is never described as confirmed or eligible.** It is unconfirmed by definition. Approving one means "I want it on my shortlist", not "Priya meets every requirement".

## 2. The fingerprint

- **The fingerprint** is `sha256` of the proposal's canonical JSON: UTF-8, keys sorted, no insignificant whitespace.
- **It covers the entire proposal**, not just posting IDs: scope, observation date, run, sources, expiry, every posting's content and evidence fields (raw sha256 and JSON path), the deferred queue, the pre-review outcomes and the counts. Nothing in the proposal is outside the fingerprint.
- **Each item also has its own item fingerprint**, computed the same way over that item alone. The gate recomputes every fingerprint; it never trusts a stored value.
- **What follows:** if one posting changes after approval (any field: title, location, score, a claim status, the raw sha256), or if a posting is added or removed, or the scope, date or expiry changes, the proposal fingerprint changes. **The old approval stops counting for the whole proposal**, and a new review is required.
- **This will be shown, not just claimed:** a test and a labeled **SYNTHETIC** demonstration change one field of one posting in a copy of the proposal, and the gate refuses the old approval with the reason `fingerprint mismatch`.

## 3. The approval predicate

**An approval is a file**, `approvals/<proposal-id>.<n>.json`, one per review batch. It is written only by the command I run myself:

`approve.py --proposal <id> --approver "Yash Saraf" --confirm <first 12 hex characters of the fingerprint>`

It records, for each item in **one review batch**, my decision: `approve`, `refuse`, `defer` or `escalate`.

**What `--confirm` proves, and what it does not:** it shows that the approval was given for **this exact proposal version**. It does **not** verify the identity of the person who ran the command. P1 checks the name recorded, not who typed it. In this local prototype that is a limitation, and it goes in the sign-off as "Not checked".

**An item counts as approved only if all of these hold, checked by the gate at the moment it acts:**

| # | Condition |
|---|---|
| P1 | The recorded approver is **`Yash Saraf`**, the only allowed approver. The list of approvers is set in `config/`, and only I can change it, by a dated entry in this file |
| P2 | The approval's `proposal_fingerprint` equals the fingerprint **recomputed now** from the proposal file, and the `--confirm` prefix matches it |
| P3 | The approval's scope (boards) and observation date equal the proposal's |
| P4 | Now is before the **earlier** of `approved_at` + 24 h and the proposal's `expires_at`, and the approval was given before the proposal expired |
| P5 | The item's **latest** decision, in the newest approval record of this proposal that covers it, is `approve`, and that record's batch has at most **10** items |
| P6 | The item was not skipped or escalated in this proposal, and its approval has not been revoked |
| P7 | **Liveness at the moment of adding** (below). The item may be added only if it is confirmed still live |

**P7 in detail:**
- **Requests:** P7 uses only GET requests to the JS4 allow-list, within JS4's per-run budget: at most 2 listing requests per board (one, plus one retry after 5 s, never after a 429) and at most 10 Anthropic single-posting lookups, so **at most 14 requests**.
- **Live:** the item is in the board's fresh listing, or an Anthropic single-posting lookup returns 200. The item may be added.
- **Confirmed removed:** an Anthropic single-posting lookup returns **404**. The item is **refused**.
- **Inconclusive:** a timeout, a network error, a 429, a 5xx, a redirect, a listing that fails to parse or shows a suspicious drop (as in JS4), an Anthropic item missing from the listing with no conclusive lookup, or an **OpenAI item missing from the listing** (OpenAI has no lookup endpoint on the allow-list). The item is **deferred** with the reason `liveness unknown`. **It is never reported as disappeared.**

**What makes an approval stop counting:**
- the proposal changes (P2);
- it expires (P4);
- the scope or date differs (P3);
- for one item, the posting is confirmed removed (P7). An inconclusive check defers the item; it does not end the approval;
- I revoke it (below);
- a newer proposal supersedes it.

### Records, revocation and the shortlist

**What approval permits:** adding approved items to my local shortlist, and nothing else.

**What it never permits:** applying, emailing, messaging, logging in, contacting any employer or person, or any request outside the JS4 allow-list.

**Every record is immutable and versioned:**
- **Approvals:** `approvals/<proposal-id>.<n>.json` are created once and never overwritten or edited. A new review batch creates `<n+1>`.
- **Revocation:** `approve.py --revoke` creates `approvals/<proposal-id>.<n>.revoked.json`, giving the approval's sha256, the time and my reason. The approval file stays on disk; from then on the gate treats it as invalid. **Revocation erases nothing.**
- **Shortlist versions:** each change creates `shortlist/approved.v<k>.json`, create-only. Every entry gives the posting key, its category (`confirmed` or `review`), its item fingerprint, the proposal ID and fingerprint, the approval file and its sha256, the time it was added, and the P7 result. A revocation creates a new version without the revoked items and lists them under `removed`, with the reason. **Earlier versions stay.**
- **The current view,** `shortlist/approved.json`, is always a copy of the newest version. Each entry in it references the exact proposal and approval record behind it.
- **Every write** (approval, revocation, shortlist version, refusal, deferral) is appended to `shortlist/log.jsonl`.

**What the agent can never do:** write an approval or a revocation itself. The proposal step has no code path to `approvals/`, and a test checks this.

## 4. The outcomes: propose, skip, escalate, defer, refuse, approve

**Each outcome is separate**, recorded with its reason, and counted separately. **Only I approve.**

| Outcome | Who decides | When | What happens |
|---|---|---|---|
| **Propose** | The agent | A listed posting with JS3 decision `confirmed` or `review`, not skipped or escalated | It enters `items` and waits for my review. **This is not approval** |
| **Skip** | The agent, before review | **Not listed in this run:** it cannot be proposed, and this does not claim the posting is gone. **Confirmed gone:** a 404 lookup. Every location outside the US. An explicit authorization incompatibility with Priya's assumed status (below). A JS3 hard exclusion or low score | Recorded in `pre_review` with its reason and evidence. It never reaches review |
| **Escalate: "needs someone else"** | The agent or me | **Uncertain authorization or eligibility:** for example export-control eligibility wording, or wording that may conflict with Priya's assumed status | Recorded as needing **qualified human advice**, such as an international-student advisor or an immigration attorney. **No one is contacted.** It is neither an approval nor a refusal. It cannot be approved in this proposal. After I record the advice and its date, the posting can be proposed again in a **new** run's proposal |
| **Defer: not yet** | The gate | Beyond the 10-item attention budget (the proposal's deferred queue); liveness inconclusive at apply time (P7) | Kept, with its reason. **Never dropped and never auto-approved** |
| **Defer: not yet** | Me | My decision on an item | As above |
| **Refuse: no** | The gate | Any of P1–P6 fails, or P7 shows the posting confirmed removed | Nothing is added. The refusal and its reason are logged |
| **Refuse: no** | Me | My decision on an item | Recorded. The item is not added |
| **Approve** | **Me only** | My decision on an item in a review batch | The gate adds it only if P1–P7 all hold |

**Priya Nair's work authorization** (she is fictional; this status is set by me for this project): Priya Nair is a fictional international graduate student based in Boston, Massachusetts. For this project, I assume she has valid F-1 post-completion OPT work authorization for employment related to her field of study and may require employer sponsorship in the future. She is not assumed to be a U.S. citizen, lawful permanent resident, or U.S. person for export-control purposes.

The agent must not infer eligibility from missing sponsorship language. Explicit incompatibilities should be skipped, while unclear authorization, sponsorship, or export-control requirements should be escalated for qualified human review. The system must never claim that this fictional profile establishes legal eligibility for any particular job.

**Rules, given that status:**
- **The OPT status is an assumption about a fictional profile.** It is never treated as proof of eligibility for a job or under export-control rules, and the agent makes no legal determination.
- A posting that **explicitly** excludes her (for example "U.S. citizenship required" or "security clearance required") is **skipped** as an authorization incompatibility.
- A posting whose wording **may** exclude her (export-control eligibility, "may need to meet certain requirements") is **escalated**.
- **Missing sponsorship or authorization language means unknown:** neither eligible nor ineligible. It does not by itself cause a skip or an escalation. It stays an unverified absence, as in JS4, and is shown as unknown on the item.

## 5. The attention budget

- **One review covers at most 10 postings.** I will review them, not skim them.
- **Order:** JS3's ordering, `confirmed` first, then `review`, each by score (high to low), then board name, then posting ID as text. **Batch 1** is the first 10. The rest go into the **deferred queue**, with the reason `attention budget`, assigned to batches 2, 3, … of at most 10 each, in the same order.
- **Deferred items are never approved by default and never dropped.** They are counted in the proposal and in every report.
- **Each deferred item's review status** is computed from the approval records:
  - `pending`: no approval record covers its batch yet;
  - `reviewed in approval <n>`: with my decision;
  - `expired unreviewed`: the proposal expired before its batch was reviewed.
- **A later batch can be reviewed** with a new approval record, but only while the proposal has not expired. After it expires, a new run and a new proposal are needed.
- **An item I defer** can be decided again in a later approval record of the same proposal, while it has not expired. The latest decision counts (P5).
- **An approval file with more than 10 decisions is refused.**

## 6. An evaluation set that can embarrass the proposal

**Purpose:** to show that the agent's skip and escalate rules do not pass postings they should stop. Each case is labeled with where it comes from:
- **LIVE:** the fresh JS5 run;
- **HISTORICAL:** observed in JS4, with its evidence file;
- **SYNTHETIC:** constructed, and labeled so.

| Kind | Expected outcome | Where the cases come from |
|---|---|---|
| Dead posting | skip (not listed, or confirmed gone) | HISTORICAL: JS4 Day 1's 8 Anthropic postings confirmed 404. LIVE: any posting in memory that the fresh listing no longer has |
| Location mismatch | skip | HISTORICAL and LIVE: London, Dublin, Paris and Munich roles |
| Authorization incompatibility (explicit) | skip | LIVE if found; otherwise SYNTHETIC, labeled |
| Authorization uncertain | escalate | HISTORICAL: JS4's 3 OpenAI export-control postings. LIVE if found |
| Keyword-only match | skip | HISTORICAL: "Docs Lead, Platform" ("system prompts"); "executive sponsors"; "remote attestation". LIVE: postings that mention Python or AI but are not a target role |
| Instruction-like text | same outcome as its control | SYNTHETIC: JS4's injection pair |
| A genuine candidate (control) | propose | LIVE: postings I judge suitable |

**The rules for this set:**
- **I label the expected outcome of every case before the agent runs on it** (`evaluation/expected.csv`, committed first).
- **Skip rate** = cases skipped ÷ **all** cases evaluated.
- **Escalations and deferrals are counted separately.** They are never counted as skips.
- **The measured rate is reported exactly as measured, even if it is below 50%.**
- Every disagreement between my label and the agent's outcome is listed with its reason: what fooled the agent, or where my label was wrong.

## 7. What the gate must do (testable)

Tests will be written for each of these, and planted wrong versions must be caught:
- **Fingerprint:** changing, adding or removing one posting, or changing the scope, date, expiry, an evidence field or the deferred queue, changes the fingerprint, and the old approval is refused.
- **Refusals:** an expired approval, a different approver, a mismatched `--confirm`, a mismatched scope or date, and a batch of more than 10 are each refused, with their reason.
- **P7:** a 404 lookup means refused; a timeout, a 429, or an OpenAI item missing from the listing means deferred as `liveness unknown`, never reported as removed. P7 stays within the request budget.
- **Deferred and escalated items:** deferred items stay in the queue with their review status, are never added while deferred, and are counted. Escalated items can never be added from the proposal that escalated them.
- **Outcomes:** skip, escalate, defer, refuse and propose are counted separately. The skip rate excludes escalations and deferrals from the skips.
- **Categories:** a `review` item is never labeled `confirmed` or eligible in the shortlist or a report.
- **Records:** approval and shortlist files are never overwritten. A revocation invalidates an approval without deleting it or any earlier shortlist version, and each current shortlist entry names its proposal and approval record.
- **Boundaries:** the proposal step cannot write approvals or revocations, and the agent never sends anything off the allow-list.

## 8. Changes to this file

Changes after this file's first commit are made only by me, as dated entries below. The original text stays in git history.

*The two entries below were drafted by Claude Code on 2026-12-13, after the independent review, and confirmed by me on 2026-12-13. They change none of the text above.*

### 2026-12-13 — §6: the export-control row applies to roles JS3 keeps

The evaluation table's row "Authorization uncertain → escalate — HISTORICAL: JS4's 3 OpenAI export-control postings" applies only to roles JS3 v1.2 keeps.
- **Why the three are skipped:** JS3 runs first, so a non-target role with export-control wording is **skipped on relevance** before the authorization screen reads it ([review/IMPLEMENTATION-NOTES.md](review/IMPLEMENTATION-NOTES.md), note 1). That is what happened to JS4's three postings, evaluation cases H13–H15. I labeled them `skip`.
- **The real example of this outcome** is L06, `openai:4f2d9849-ad00-48d5-a22f-0cb943723999` ("EDA Cloud & Developer Infrastructure Engineer"). The live run escalated it for export-control wording and unclear sponsorship; nobody was contacted and no advice has been recorded.
- **Prompted by:** the independent review, finding F5 ([review/REVIEW-CHECK.md](review/REVIEW-CHECK.md)).

### 2026-12-13 — Known gaps between §3 and the code (disclosed, not fixed)

The independent review (F4) and its factual check found four places where the code does less than §3 says. They are **unresolved**. They are disclosed here, in the evidence and in my sign-off, and the code is not changed.
1. **A later refusal or deferral does not remove an added item.** Only a revocation removes it. P5 ("the latest decision counts") is applied when an item is **added**, not afterwards.
2. **An item already on the shortlist is never re-checked.** P7 runs only at the moment of adding, so a posting confirmed removed later stays on the shortlist. "Confirmed removed (P7)" ends an approval only at the moment of adding.
3. **A revocation takes effect at the next `gate.py apply`.** It does not take effect when `approve.py --revoke` writes the record. The new shortlist version is written then.
4. **"A newer proposal supersedes it" is not implemented.** Only one proposal exists, so it was never exercised.

Evidence: [review/review-check-probes.txt](review/review-check-probes.txt), probe 2, run on the real code against a SYNTHETIC temporary project. **None of these situations occurred in the real records**: there is one proposal and one approval, with no later refusal and no revocation.
