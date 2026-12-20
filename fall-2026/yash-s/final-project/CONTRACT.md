
# CONTRACT — The Evidence-Bound Human Gate

> **Status: approved as written on 2026-12-14 (§16).**
> Prepared by Claude Code on 2026-12-14, from my decisions of 2026-12-14. No gate code may be written until I have approved and signed this file, written the expected outcomes of the ten essential tests ([tests/my-cases/README.md](tests/my-cases/README.md)), and committed both.

**Where each rule comes from.** Every rule carries one or more tags:

- **[Y1]–[Y12]:** one of my twelve decisions of 2026-12-14, transcribed into this file by Claude Code.
- **[P6]:** my later decision on point P6 (2026-12-14), transcribed into this file by Claude Code.
- **[D]:** Claude Code's recommended default, adopted at my instruction for the choices I did not make myself. Once I sign, I answer for these rules as my own.
- **[JS5]:** carried over from JS5's [APPROVAL.md](../js5-gate-register-run/APPROVAL.md) (folder commit `df734589`).
- **F4, F6, F8, F10:** a defect disclosed in the [JS5 audit note](../js5-gate-register-run/packet/audit-note.md) that the rule fixes.

To find what I still have to complete: `grep -n "\[YASH" CONTRACT.md`

---

## 0. Points to check before I sign

These are the places where my decisions met an earlier default or needed an interpretation. **I record my own answer in the last column:** `accept`, or `change: …`. The decisions below were confirmed by me on 2026-12-14 and recorded in this table.

| # | The point | Rules | My decision |
|---|---|---|---|
| P1 | **A changed posting (Y10).** The entry stays visible, becomes `needs_re_review`, and does not count as currently approved until I decide on a new card. A change found by a later run or by a verification check both count. This replaced Claude Code's earlier default, "stays listed and marked". | C9.3, C10.6 | accept |
| P2 | **Pausing (Y7).** Card decisions and revocations go through the review page only. Pausing also works from the command line, so that it works even when the web server is broken. Resuming needs a logged command with a reason. | A10, C11.4 | accept |
| P3 | **SIMULATED offline mode (Y11).** It writes only to `simulated/`, never to the real shortlist, and every page shows a SIMULATED banner. | C10.4 | accept |
| P4 | **What `needs_advice` does (Y5).** The item is not added and cannot be approved from this proposal. It can return in a new run after I record the advice and its date. A later decision on the same card cannot override it. | C4.5, C4.6 | accept |
| P5 | **Reasons (Y6).** The 20-character reason applies to every human decision: card decisions, revocations, and resuming after a pause. | C4.3, C9.1, C11.4 | accept |
| P6 | **Stale entries: my decision of 2026-12-14, transcribed by Claude Code.** A stale entry (7 days without verification) stays visible but **does not count as currently approved** until it is reverified. | C7.3, C7.4, C10.6 | accept |
| P7 | **Verification (Y9, Y11).** Only a live check verifies. A fixture check never does, so a SIMULATED entry is never verified. | C10.5 | accept |
| P8 | **New, found while reviewing P6: what "the posting changed" means.** It means the posting's **content** changed: its title, company, location(s), URL or full text. Run-specific card fields (the observation and expiry times, the raw file, the JSON path, the batch, the proposal ID) differ on every run, so they do not count. Neither does a change in the agent's own score, reasons or category. Without this rule, every new run would mark every entry `needs_re_review`, and no stale entry could ever be reverified. | C9.3, C10.5 | accept |
| P9 | **New, found while reviewing P6: what a verification does to an entry already on the shortlist.** If the content is unchanged, the entry becomes `approved` (a stale entry is restored without a new decision, because its content is identical to the card I approved). If the content changed, it becomes `needs_re_review`. If the posting is confirmed removed (an Anthropic 404), the entry is removed from the shortlist in a new version, with `liveness_removed`. If the check is inconclusive, nothing changes, and the 7-day clock keeps running. | C10.6 | accept |
| P10 | **New, found while reviewing P6: what the 24-hour expiry limits.** It limits when an approval can **add** an item. It does not end an entry already on the shortlist. That entry's standing is governed by staleness (C7.3, C7.4), changes (C9.3) and revocation (C9.1). Without this, every entry would stop counting 24 hours after I approved it, which contradicts P6. | C7.1 | accept |

---

## 1. Who decides, and what a "yes" means

- **C1.1** [D][JS5] The only approver is **Yash Saraf**. The approver list is `config/approvers.json`, changed only by a dated entry in §15.
- **C1.2** [D] Scope: postings from the **Anthropic and OpenAI** boards, for the fictional persona **Priya Nair**.
- **C1.3** [D][JS5] A "yes" permits **one entry in my local shortlist, and nothing else.** It never permits applying, emailing, messaging, logging in or contacting anyone.
- **C1.4** [D][JS5] Priya's assumed work authorization is carried over unchanged from JS5 APPROVAL §4: a fictional F-1 OPT student who may need sponsorship later and is not a U.S. person for export-control purposes. It is an assumption about a fictional profile, **never proof of eligibility**.

## 2. The review card: what I am shown

- **C2.1** [Y2] **Every card shows the score and the source evidence**, together with:
  - the card schema version, the proposal ID and the proposal fingerprint, and the posting key;
  - the title, company and location(s), and the posting URL (as text);
  - **the full posting text**, with its SHA-256 and its length in characters;
  - the raw file, its SHA-256, and the JSON path the text came from;
  - the agent's outcome and reasons, and the JS3 category;
  - the authorization notes: the matched sentences, or "no authorization language found: unknown";
  - the evidence excerpts, the observation and expiry times, and the batch number.
- **C2.2** [Y1] **The full job description, never shortened.** It is produced from the raw posting by one fixed conversion function. If the conversion fails or gives empty text, the card is marked `text_unavailable` and **cannot be approved**.
- **C2.3** [Y3] **The posting URL is shown as text, not as a link.** Links inside the posting text are not clickable either. Posting text is shown escaped, **never as HTML**, and instruction-like text in a posting changes nothing.
- **C2.4** [D] Every page that shows a card builds it from the **same card data**, so what is shown is what is hashed.
- **C2.5** [D] **No "approve all".** Each decision covers one card.

## 3. The card fingerprint

- **C3.1** [Y1][D] `card_hash` = **SHA-256 of the card's canonical JSON**: UTF-8, keys sorted, no extra whitespace, no NaN. This is the same canonical form as JS5's `fingerprint.py`.
- **C3.2** [D] **Everything in C2.1 is inside the hash.** Outside it: page layout and styling, the time the page was rendered, and the session token.
- **C3.3** [D] The card shows the first 12 hex characters of its hash. Submitting a decision sends the full hash of the card that was shown.
- **C3.4** [Y1] **The gate never trusts a hash it is given.** When I submit a decision, and again when it adds the item, the gate rebuilds the card from the files on disk and recomputes the hash. If the hash differs from the one I was shown, the decision is **refused with `card_changed`**, nothing is added, and the card goes back for review.
- **C3.5** [Y4] **Each card shown is saved once, create-only,** as `cards/<proposal-id>/<card-hash>.json`. A decision refers to that file by its path and its SHA-256, and the gate checks the file's SHA-256 before relying on it. **No duplicate copies.**
- **C3.6** [D][JS5] A decision names both the card hash and the proposal fingerprint.

## 4. The decisions I can make

- **C4.1** [Y5] **`approve`, `refuse`, `defer` or `needs_advice`.**
- **C4.2** [Y1][Y6] **Every decision needs a reason that I write.** The reason box starts empty. **The system never prefills, suggests or generates a reason.** The reason is stored exactly as typed. (This addresses part of JS5 F6, "approval independence unrecorded". A written reason records my judgment; it does not prove the judgment was independent of Claude.)
- **C4.3** [Y6][D] **A reason is valid if it has at least 20 characters** after trimming spaces at both ends, and [D] is not identical to the agent's own reason text. This applies to **every human decision**: card decisions, revocations, and resuming after a pause (P5).
- **C4.4** [Y1][JS5] **At most 10 cards in one review batch.** Cards beyond 10 are deferred with `attention_budget`.
- **C4.5** [D] **Decisions are create-only records,** never edited or deleted. If I decide the same card again, the newest valid decision counts, except as C4.6 says.
- **C4.6** [Y5][D][JS5] **`needs_advice`:** the item is recorded and not added, and it **cannot be approved from this proposal.** It can be proposed again in a new run's proposal after I record the advice and its date (P4).

## 5. When an approval counts

**An item is added to the shortlist only if all of these hold, checked by the gate at the moment it adds the item:**

- **A1** [D] The recorded approver is on the approver list (C1.1).
- **A2** [Y1] The card hash **recomputed now** equals the hash in my decision (C3.4).
- **A3** [D][JS5] The proposal fingerprint recomputed now equals the one in my decision, and the scope and the observation date match.
- **A4** [Y8] The approval has not expired (§7).
- **A5** [Y1][JS5] My newest decision on this card is `approve`, and its batch has at most 10 cards.
- **A6** [Y6] The decision has a valid reason (C4.3).
- **A7** [D][JS5] The item was proposed (not skipped or escalated, and not marked `needs_advice`). Its approval has not been revoked or superseded, and its entry is not `needs_re_review`.
- **A8** [Y12] The system is not paused (C11.4).
- **A9** [D][JS5] The posting is confirmed live by a live check (§10). In offline mode, C10.4 applies instead.
- **A10** [Y7] **The decision came through the local review page**, with a valid session token, an allowed `Origin` and an allowed `Host` (C11.1, C11.2).

## 6. Refusal

- **C6.1** [D] **When any condition in §5 fails,** the gate refuses: nothing is added, and the refusal is logged with one reason code from §14.
- **C6.2** [D] **When I refuse an item,** my refusal and my reason are recorded, and the item is not added.
- **C6.3** [D] **A later refusal removes an earlier approval.** If the item is already on my shortlist, my refusal creates a new shortlist version without it. (Fixes JS5 F4.)
- **C6.4** [D] **When several conditions fail at once,** the reported code is the first in this order: `paused`; then `bad_host`, `bad_origin`, `bad_token`; then A1 to A9 in order. Every failing condition is still written to the log.

## 7. Expiry and staleness

- **C7.1** [Y8][JS5][D] **An approval can add its item only until 24 hours after I give it, or until the proposal's expiry (24 hours after the listings were observed), whichever comes first.** An approval given after the proposal expired never counts. This limit applies to **adding**. It does not end an entry already on the shortlist, which is governed by C7.3, C7.4 and §9 (P10).
- **C7.2** [D] **An expired approval is refused with `expired`.** The item needs a new run and a new card.
- **C7.3** [Y9][P6] **A shortlist entry is marked `stale` after 7 days without a verification** (C10.5). **A stale entry stays visible but does not count as currently approved until it is reverified** (C10.6).
- **C7.4** [P6][D] **"Currently approved" means an entry whose status is `approved`.** Entries that are `stale` or `needs_re_review` are still shown, but every page, count and report lists them separately, never as currently approved.

## 8. Deferral

- **C8.1** [D][JS5] **The gate defers** an item beyond the batch limit (`attention_budget`) or with an inconclusive liveness check (`liveness_unknown`). **I can defer** any card, with a reason.
- **C8.2** [D][JS5] **A deferred item is never dropped and never approved by default.** It is counted on every page and in every report, with its status: `pending`, `decided` or `expired_unreviewed`.
- **C8.3** [D] **A deferred card can be decided later** while the proposal has not expired, but only if its card hash still matches.

## 9. Revocation and changed postings

- **C9.1** [Y12][D] **Revoking** creates a create-only revocation record. It names the decision file and its SHA-256, with the time and my reason (at least 20 characters, C4.3). **Nothing is erased.**
- **C9.2** [Y12] **A revocation takes effect at once:** it creates a new shortlist version without the item. (Fixes JS5 F4.)
- **C9.3** [Y10][D] **When a posting's content changes**, a new shortlist version marks its entry **`needs_re_review`**.
  - **Content** means the title, company, location(s), URL and full text (P8). A change counts whether a later run finds it or a verification check does.
  - **Not a change:** the run-specific card fields (the observation and expiry times, the raw file, the JSON path, the batch, the proposal ID), and the agent's own score, reasons or category.
  - **The entry stays visible but does not count as currently approved** until I decide on a new card for it. A decision on the old card never counts for the new one (P1).

## 10. Liveness and verification

- **C10.1** [D][JS5] **Live:** the posting is in a fresh listing, or an Anthropic lookup returns 200, so the item may be added. **Removed:** an Anthropic lookup returns 404, so the item is refused with `liveness_removed`. **Inconclusive:** a timeout, an error, a 429, a 5xx, a redirect, or an OpenAI posting missing from the listing. The item is deferred with `liveness_unknown` and **never reported as removed**.
- **C10.2** [Y12][JS5] **At most 14 GET requests per check**, to the two allow-listed hosts only.
- **C10.3** [D] **The raw response of each check is saved** with its SHA-256, and the shortlist entry points to it. (Fixes JS5 F8.)
- **C10.4** [Y11] **Offline mode is SIMULATED:**
  - liveness comes from saved fixtures and is **never treated as verified live availability**;
  - additions are recorded with `liveness: simulated` and written only to `simulated/` (P3);
  - every page shows a SIMULATED banner;
  - nothing simulated appears in the real shortlist or counts in real results.
- **C10.5** [Y9][Y10] **A verification is a live check that finds the posting present with its content unchanged** (P8): the same title, company, location(s) and URL, and the same text SHA-256. A fixture check never verifies (P7).
- **C10.6** [P6][D] **What a verification does to an entry already on the shortlist** (P9). Each result is a new shortlist version and a log line, within the C10.2 budget:
  - **content unchanged:** the entry becomes `approved`. A stale entry is restored without a new decision, because its content is identical to the card I approved;
  - **content changed:** `needs_re_review` (C9.3), with `posting_changed`;
  - **confirmed removed** (an Anthropic 404): the entry is removed from the shortlist, with `liveness_removed`;
  - **inconclusive:** nothing changes, and the 7-day clock keeps running.

## 11. Permissions, enforced in code

| Component | May read | May write | May send |
|---|---|---|---|
| The agent loop | config, rules, persona, fixtures, memory, its own runs | `runs/`, `memory/`, `proposals/` (create-only) | HTTPS GET to the two board hosts, within the budget |
| The proposal and card step | the run, rules, persona | `proposals/` and `cards/` only. **No code path to `decisions/`** (a test checks this) | Nothing |
| The gate | proposals, cards, decisions, config | `decisions/`, `revocations/`, `shortlist/`, `liveness/`, the gate log (all create-only) | GET for liveness and verification only (§10) |
| The web UI | everything above, read-only | Nothing directly: decisions go through the gate | Nothing beyond 127.0.0.1 |
| The blind labeling tool | the blind case file only | my label file only | Nothing |
| Offline (SIMULATED) mode | as above, plus fixtures | `simulated/` only | Nothing |

- **C11.1** [Y12] **The web server binds to 127.0.0.1 only,** and refuses a request whose `Host` header is not `127.0.0.1:<port>` or `localhost:<port>` (`bad_host`).
- **C11.2** [Y12][Y7] **Decisions are POST only,** with a random per-session token in the form (`bad_token`) and an `Origin` check (`bad_origin`). **Viewing a page (GET) never changes anything.**
- **C11.3** [Y12] **The pages load nothing from outside:** no scripts, fonts or images from other sites.
- **C11.4** [Y12] **Pause is fail-closed.** While paused, nothing runs, and every decision is refused with `paused`. Pausing works from the review page or the command line (P2). **Resuming needs a logged command with my reason** of at least 20 characters. If the pause log says "paused" but the `PAUSED` file is missing, the system **stays paused** and reports it. (Fixes JS5 F10.)
- **C11.5** [Y12] **The network restrictions are enforced in code:** HTTPS GET to the two allow-listed hosts only, no redirects to another host, and the request budget. The tests run with the network blocked.

## 12. Refusal conditions: what the system must never do

The system refuses to:

- **N1** [D] apply for a job, send an email or message, log in anywhere, or contact any employer or person (JS1 §3);
- **N2** [Y12][D] send any request other than an HTTPS GET to the two allow-listed hosts, follow a redirect to another host, or go over the request budget (JS1 §3, JS2);
- **N3** [D] call any model API at runtime;
- **N4** [D] read, show or publish a real résumé or real personal data (JS1 §3);
- **N5** [D][JS5] write a decision or a revocation without my submission, or approve anything by itself;
- **N6** [Y1] count a decision whose card hash differs, whose text was unavailable, or that has no valid reason;
- **N7** [D][JS5] approve an item that was skipped, escalated, or marked `needs_advice` in that proposal;
- **N8** [D][JS5] treat missing sponsorship or authorization language as eligibility, or make any legal determination;
- **N9** [Y3] show posting text as HTML, or act on instructions inside a posting;
- **N10** [Y12] overwrite or delete any card, decision, revocation or shortlist version;
- **N11** [Y12] run, decide or add anything while paused;
- **N12** none

## 13. What the gate cannot know (these go in the sign-off as "Not checked")

- **Who typed the decision.** The approver name is recorded, not verified.
- **Whether I read the full text.** Showing it does not prove I read it.
- **Whether my reason is true or careful.** The gate checks only its length and that it is not a copy.
- **Whether a posting means what it says.** The card shows the employer's text; the gate cannot check it against reality.
- none

## 14. Vocabulary (my tests and the code use these words)

| Term | Values |
|---|---|
| My decisions | `approve`, `refuse`, `defer`, `needs_advice` |
| Agent outcomes | `propose`, `skip`, `escalate` |
| Gate results | `added`, `refused`, `deferred`, `recorded` (my refusal, deferral or `needs_advice`, stored), `removed` (taken off the shortlist), `marked` (an entry's status changed: to `stale`, to `needs_re_review`, or back to `approved` after reverification) |
| Shortlist entry statuses | `approved` (the only status that counts as currently approved, C7.4), `stale`, `needs_re_review`; removed entries are listed under `removed` |
| Shortlist effects (for tests) | `unchanged`, `added`, `added_simulated`, `removed`, `needs_re_review`, `stale`, `restored` (a stale entry back to `approved` after reverification) |
| Posting content | title, company, location(s), URL, full text (P8) |
| Reason codes | `card_changed`, `text_unavailable`, `reason_missing`, `reason_too_short`, `reason_copied`, `approver_not_allowed`, `proposal_changed`, `scope_mismatch`, `expired`, `batch_over_limit`, `attention_budget`, `item_skipped`, `item_escalated`, `needs_advice`, `revoked`, `superseded`, `posting_changed`, `paused`, `liveness_removed`, `liveness_unknown`, `bad_token`, `bad_origin`, `bad_host`, `budget_exhausted`, or `none` |
| Data labels | `SIMULATED` (offline-mode state, C10.4); `SYNTHETIC` (constructed test data); `HISTORICAL` (saved from an earlier run); `LIVE` (from a live run) |
| Records | `cards/<proposal-id>/<card-hash>.json`; `decisions/<proposal-id>/<n>.json`; `revocations/<decision-file>.revoked.json`; `shortlist/shortlist.v<k>.json`; `shortlist/current.json`; `liveness/<check-id>/`; `logs/gate-log.jsonl`; `config/PAUSED`; `config/pause-log.jsonl`; `simulated/` (offline mode's own copies of all of these) |

## 15. Changes to this file

After I approve and commit this file, I change it only by adding dated entries here. The original text stays in git history. A change to the scenario of an essential test (G01–G10) is also recorded here, with its date and my approval.

### Amendments of 2026-12-17

These are my decisions of 2026-12-17 on [CONTRACT-ISSUES.md](CONTRACT-ISSUES.md), transcribed here by Claude Code at my request.

- **The original text above is unchanged.** Where an amendment changes a rule, the amendment governs.
- **No essential-test scenario (G01–G10) and no expected outcome changed.**
- Each amendment names its issue number in CONTRACT-ISSUES.md.

- **AM1 (issue 1): C2.1, C3.2, C3.6, A2, A3.**
  - **The card no longer contains the proposal fingerprint.** It keeps the proposal ID.
  - The fingerprint is shown beside the card and sent with my decision, outside the card hash.
  - A3 is unchanged: the gate recomputes the proposal fingerprint and compares it with the one in my decision.
  - So `card_changed` means the card I was shown changed. `proposal_changed` means the proposal changed elsewhere, or my decision names a different fingerprint.
- **AM2 (issue 2): C11.2 and the web-UI row of the §11 table.**
  - **A GET may create only the immutable, create-only card snapshot that C3.5 requires,** written by the card step.
  - A GET never creates or changes a decision, a revocation, a shortlist version, an entry's status, the pause state or the gate log.
- **AM3 (issues 3 and 7): §14 gate results.** Results that §14 did not define:

  | Operation and finding | Result | Reason code |
  |---|---|---|
  | Verification: content unchanged, entry already `approved` | `recorded` | none |
  | Verification: content unchanged, entry was `stale` | `marked` (shortlist effect `restored`) | none |
  | Verification: content changed | `marked` (`recorded` if the entry was already `needs_re_review`) | `posting_changed` |
  | Verification: an Anthropic 404 | `removed` | `liveness_removed` |
  | Verification: inconclusive, a SIMULATED entry, or the request budget used up | `deferred` | `liveness_unknown` |
  | A logged resume that succeeds | `recorded` | none |
  | A duplicate approval that creates no new active entry (AM7) | `recorded` | none |
- **AM4 (issue 4): A9.** The live check may find the posting with content different from the card I approved. Then the approval is refused with `posting_changed`, my decision record stays, and nothing is added.
- **AM5 (issue 5): A7.** An approval of an old card, for an entry that is `needs_re_review`, is refused with `posting_changed`.
- **AM6 (issue 6): C6.4.** `text_unavailable` is reported immediately after the A2 card checks, before A3.
- **AM7 (issue 7): C4.5.** A duplicate approval that creates no new active entry is `recorded`. The shortlist does not change.
- **AM8 (issue 8): C4.4, C8.3.** A card in a later batch may be decided at any time before the proposal expires. A later batch does not wait for an earlier one.
- **AM9 (issue 9): C4.6, C6.3.** `needs_advice` on a posting that already has an approved entry marks that entry `needs_re_review`. The entry stays visible and stops counting as currently approved. A `defer` leaves an existing entry unchanged.
- **AM10 (issue 10): C7.1, C7.3.**
  - An approval made exactly at the expiry time has expired.
  - An entry becomes stale only after **more than** 7 days (7 × 24 hours) without a verification.
- **AM11 (issue 11): C7.3.** The seven-day clock begins at the later of two times: the initial successful live check (A9, when the entry was added) and the latest successful verification (C10.5). I confirmed this on 2026-12-16; it is recorded here.
- **AM12 (issue 12): C11.4, P2.** **Pausing, like resuming, needs a name on the approver list (C1.1),** from the review page or the command line.
- **AM13 (issue 13): N10, §14.** `shortlist/current.json` is a replaceable pointer to the newest shortlist version, not a record covered by N10. Readers use the newest version file itself.
- **AM14 (issue 14): C6.1, C4.5.** A refused submission is recorded in the gate log with every failing condition. It creates no decision record.
- **AM15 (issue 15): A3.** The scope's `observation_date` must equal the UTC date of `observed_at`. Otherwise the gate refuses with `scope_mismatch`.

### Amendment of 2026-12-18

My decision of 2026-12-18 on issue 16 in [CONTRACT-ISSUES.md](CONTRACT-ISSUES.md), transcribed here by Claude Code at my request.

- **The original text above and the amendments of 2026-12-17 are unchanged.**
- **No essential-test scenario (G01–G10) and no expected outcome changed.**

- **AM16 (issue 16): C2.2, C4.1, C6.2, N6.**
  - When the posting text is unavailable, an approval is refused with `text_unavailable`.
  - A refusal, a deferral or a `needs_advice` decision may still be recorded if it contains a valid written reason (C4.3).
  - None of them may add the posting to the shortlist.

---

## 16. My approval

*I reviewed and completed this approval section on 2026-12-14.*

- I have read every rule above, including those marked [D], and recorded my decision on P1–P10 in §0.
- Decision: approved as written
- Changes, if any: none
- Name: Yash Saraf
- Date: 2026-12-14
- Signature: Yash Saraf
