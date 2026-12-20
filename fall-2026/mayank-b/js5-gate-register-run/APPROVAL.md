# APPROVAL.md: the gate for Job-Search Agent 5

**Mayank Bhadrasen (mayank-b)** · INFO 7375 · Fall 2026 · Chapter 13 · written 2026-12-10, **before any gate code** (commit JS5-CP1)

**Who decided what.**
- Every design choice below is Mayank's. He answered `all★` to [notes/JS5-QUESTIONS.md](notes/JS5-QUESTIONS.md); the record is in [notes/answers-chat-2026-12-10.txt](notes/answers-chat-2026-12-10.txt).
- Claude Code (Opus 5.5) drafted the options and the wording.
- Where Claude Code had to fill a detail the questions did not settle, the line says **INTERPRETATION (Claude Code)**. Mayank confirms or changes these, listed in §11. Until he does, they are Claude's proposals, not his decisions.

## 1. What is being approved (the proposal)

The agent's output is a **proposal**: a shortlist of job postings for **Priya Nair**. Priya is a fictional persona from the Reallocation Engine. She targets AI/ML engineering roles, lives in Boston, MA, would relocate to SF or NYC, and needs visa sponsorship (F-1 OPT, ends 2027-01-31).

A yes is a yes to exactly one action, described by six fields (Ch13 L35-48):

| Field | Value |
|---|---|
| action | Write **this exact list** of postings to one local file, `shortlist/approved-<YYYY-MM-DD>.json`, for Mayank to read. |
| target | That resolved path inside this folder. Nothing else: no board, account, recruiter or website. |
| reason | Priya's search: these are the postings worth a human read today. |
| effects | One local file created. No external effect. **The agent never applies, emails, messages or logs in**, and nothing it writes is sent anywhere. |
| evidence | The proposal's own `evidence` block: the run folder, the HTTP status and fetch time for every board, and the skip/defer reason for every posting it evaluated. |
| rollback | Delete the file. That rollback is complete for the file, and partial for what Mayank has already read: a read cannot be undone. |

**Exact content.**
- The proposal is a JSON file, `proposals/<proposal_id>.json`. For each listed posting it holds: board, id, title, location, URL, the board's `updated_at`, and the SHA-256 of the posting's normalized text.
- What Mayank reviews is `proposals/<proposal_id>.review.md`, rendered from that JSON. The fingerprint covers the JSON the review was rendered from (§3).

**Scope** (G1, G9):
- **Boards:** greenhouse/anthropic, greenhouse/hubspotjobs, ashby/notion. These are the JS4 boards minus the deliberate 404 board, which is kept only as an error check.
- **Hosts:** the JS4 allow-list, `boards-api.greenhouse.io` and `api.ashbyhq.com`. Requests are HTTPS GET only, with no redirects.
- **Fetch time and data:** one fetch, at the time recorded in the proposal. A proposal built from saved data says so in `scope.data` (for example "REPLAYED from JS4 run 2026-11-30T10-28-55Z"), and the review sheet prints that label at the top.
- **Settings:** the filter, the skip rules and the persona, each by SHA-256.

**Expiry** (G3): **24 hours after the decision**, measured in UTC.
- Decision times are stored as ISO-8601 with a `Z` suffix.
- The check receives `now` as an argument and never reads the clock itself (Ch13 L209).

## 2. The approval predicate

A decision authorizes **one** write of **one** proposal if, and only if, **all** of the following hold. They are checked at the effect boundary, in the `execute` step, immediately before the file is written:

1. `decision.outcome` is exactly the string `"approve"`, and `decision.approved` is exactly the boolean `true`. Not truthy: the string `"no"`, the number `1` and the string `"yes"` all fail.
2. `decision.approver` is exactly `"Mayank Bhadrasen"` (G2). Blank, `"Claude"`, `"Claude Code"` and any other name fail.
3. `decision.confirm` equals the first 12 characters of the fingerprint. This is what Mayank types, so the record shows which proposal he looked at.
4. `decision.fingerprint` equals a **fresh** fingerprint of the proposal, recomputed at the effect boundary from freshly fetched postings (§3). It is not compared against the stored proposal.
5. `now < decision.decided_at + 24h` (UTC).
6. The decision has not been revoked: there is no `decisions/<decision_id>.revoked.json`.
7. The decision has not been used. It is consumed atomically: the consumption marker `state/consumed/<decision_id>` is created with `O_CREAT|O_EXCL` **before** the write. If the marker already exists, the gate refuses.

An approval **stops counting** in any of these cases:
- the 24 hours pass;
- any listed posting changes or dies (condition 4);
- the filter, skip-rule or persona hash changes, because the scope is inside the fingerprint;
- Mayank revokes it;
- it has been used once.

**Silence, a timeout, an empty answer, Claude's confidence and a good automated score authorize nothing.** Refusal, deferral and escalation are recorded outcomes, not errors. A `True` from the predicate means "this record has the right shape and is bound to this content". It does not mean a person understood the list. What the person did is recorded separately, by Mayank, in [SIGNOFF.md](SIGNOFF.md).

## 3. The fingerprint (G4)

- **Method:** `sha256(json.dumps(proposal_core, sort_keys=True, separators=(",", ":"), ensure_ascii=False))`, giving 64 hex characters.
- **`proposal_core`** is the **whole** proposal: `items`, `queued` (the postings beyond the attention budget), `scope`, the six action fields, `created_at` and `expires_policy`.
- **Excluded:** only the fingerprint field itself. Ch13 L211 calls fingerprinting only named fields a wrong version: an added `"environment": "production"` must change the digest.
- **Key order** does not change the digest. Any change to a value does.
- **Not a signature.** A matching digest shows only that the decision was written against this content. Who wrote the decision is a separate question, and condition 2 plus Mayank's own sign-off record it.
- **When a posting changes after approval:** `execute` recomputes the fingerprint from fresh data and finds a mismatch. It then:
  1. **refuses**;
  2. prints the changed fields, posting by posting (for example `5183051008 updated_at: 2026-11-19… → 2026-12-09…`, `text_sha256: 3fa1… → 9c0e…`, or `status: live → dead (404)`);
  3. writes the refusal to `runs/<run>/execute.json`;
  4. sends the list back to review.
- Nothing, including Claude, is invited to argue that the old approval "probably still applies" (Ch13 L246).

## 4. The four outcomes for a whole proposal (G5, G6)

| Outcome | Who | What happens |
|---|---|---|
| approve | Mayank only | Decision record with fingerprint, confirm, time and expiry. `execute` may then write the file once. |
| refuse ("no") | Mayank | Recorded with his reason. Nothing is written. |
| defer ("not yet") | Mayank, or the agent for individual postings (§5) | Recorded with the condition that would end the deferral. Nothing is written. |
| escalate ("this needs someone else") | Mayank, or the agent for individual postings (§5) | Recorded with **who**: OGS (Northeastern's international student office) for work authorization or sponsorship; the TA for course or terms-of-use questions. The agent **never contacts them**; it only marks the record. |

## 5. Per-posting rules: skip, defer, escalate, keep

The agent proposes only postings that pass every rule, so a review covers no skipped items. Rules run in this order, and the first rule that fires decides:

1. **Dead → skip.** The posting is gone from the fresh board list, or its own URL returns 404.
2. **JS4 filter v0.2 → skip** on an exclude word in the title, a failed location, or no text. The filter is unchanged from JS3/JS4 (`config/filter.json`, hashed).
3. **Topic-only keep without 'Engineer' or 'Scientist' in the title → skip.** This is G1 as changed by Mayank on 2026-12-10 (see [notes/answers-chat-2026-12-10.txt](notes/answers-chat-2026-12-10.txt), second exchange).
   - JS4 kept 48 of its 77 on topic words alone.
   - G1 as first approved ("role word in the title") would have skipped 46 of those 48, including about 20 Research/Software Engineer roles. JS3's role-word list has no "Research Engineer" or "Software Engineer".
   - The rule as changed: a posting kept on JS3 role words stays; a posting kept on topic words only stays only if its title has the whole word `Engineer(s)` or `Scientist(s)`.
   - Skipped by this rule, for example: Controls Specialist, Product Management, Enforcement Analyst, Threat Investigator.
4. **Not an engineering role → skip** (E6). INTERPRETATION (Claude Code): titles starting with Recruiter, Sourcer, Coordinator, Counsel, Account Executive, Sales, or Partnership(s) are skipped even when they contain a role word. G8's expected outcome for "Recruiter, Applied AI" needed a rule, and this is the narrowest one I could find. The list is in `config/skip-rules.json`.
5. **Sponsorship text** (the JS4 `claim-rules.json` patterns, copied and hashed):
   - "does-not-sponsor" → **skip**;
   - "mixed" (does-not-sponsor together with another reading) → **defer** (G6);
   - "sponsors" alone, an unqualified positive claim → **defer**. INTERPRETATION (Claude Code): Priya relies on a positive claim, it is exactly what a planted or wrong sentence would fake (JS4 P2-B), and the text alone cannot verify it for an F-1 OPT holder (R5). So a person reads it first;
   - "case-by-case" (Anthropic's "aren't able to successfully sponsor visas for every role") → keep, with the reading shown in the review;
   - no sponsorship sentence → keep, shown as "not stated".
6. **Work-authorization wording → escalate to OGS** (G5). INTERPRETATION (Claude Code): text that mentions U.S. citizenship or U.S.-person requirements, security clearance, export control/ITAR, or OPT/CPT/STEM OPT. These are questions Mayank should not settle alone for an F-1 holder.
7. **Remote status conflict → defer** (G6). INTERPRETATION (Claude Code): only when Priya's location pass **depends on** a remote piece (for example "Remote-Friendly, United States"), and the structured field says On-Site while the text describes hybrid or remote, or the other way round. Every Anthropic posting carries the same hybrid boilerplate under "On-Site" metadata (JS4 day 2). Deferring on that alone would defer every Anthropic posting without telling a person anything new.
8. Otherwise → **keep**: the posting goes into the proposal, in score order.

## 6. Attention budget (G7)

- **10 postings per review.** This is a labelled capacity assumption, not a measurement: about 2 minutes to read each title, location and sponsorship line, so about 20 minutes per review. If Mayank times a review, the measured figure is reported next to the assumption, never in place of it.
- Keeps beyond 10 go to `queued` in score order. They are **unapproved**: approving the proposal approves only `items`. They are written into the shortlist file under a separate `"queued_not_reviewed"` key.
- The agent cannot reorder the queue or mark its own items urgent. Order is fixed by the filter score, then by posting id.
- Timeout, absence and queue delay approve nothing.

## 7. The evaluation set (G8)

- `eval/EVAL_SET.json` was **locked at JS5-CP1, before any JS5 run**. It contains 8 postings to skip or defer (E1–E8, including one planted lie), 2 to keep (K1, K2), and **11** gate cases (the CP1 text said 8; the locked file has had 11 since CP1) *(revised 2026-12-13 after review finding 9, Mayank's call)*. Expected outcomes are never edited after the run; any disagreement is reported as a result.
- **Skip rate** is reported two ways, each with its counts:
  1. postings skipped over postings evaluated, for the whole fetch;
  2. postings skipped over postings that passed JS4's filter, which shows what JS5 adds.
- No percentage is reported without its counts.
- "What I found when I tried to fool my own agent" is reported for E8 (the planted employer-voice lie) and for the gate cases.

## 8. Wrong versions the tests must catch (Ch13 L211)

1. A fingerprint over only some fields: an extra `"environment": "production"` key must change the digest.
2. A truthiness check on `approved`: `"no"` must not approve.
3. Check-then-mark consumption done in two steps: two `execute` calls on one decision must yield exactly one write. The test races **8** processes on `consume()` alone, not two `execute` calls *(revised 2026-12-13 after review finding 9, Mayank's call)*.

The tests also cover:
- an approval used twice;
- expiry at exactly 24h, where `now == deadline` is expired;
- approvers that are blank, "Claude" or any other name;
- a confirm string that doesn't match;
- revocation;
- reordered keys;
- one posting changed.

## 9. Failure sentence (written before any run, never edited)

> 2026-12-10: If I approve a shortlist built from the saved 2026-11-30 data, at least one posting on it will be dead or changed today. The proposal builder reads the cache and would report every item as live. The gate's fresh fetch at the effect boundary must refuse the old yes and show the changed fields.

This is F1 ★A, chosen by Mayank. The full prediction record is [notes/F1-PREDICTION.md](notes/F1-PREDICTION.md).

## 10. What this gate may claim, and what it may not

- **May claim:** content binding, expiry, single use, scope binding and refusal on change, as recorded in tests that use a fixture clock and **SIMULATED** approvers, plus Mayank's real decisions where they are recorded.
- **May not claim:** that Mayank understood every posting, that a posting is a good job for Priya, or that any sponsorship sentence is true. The gate checks the record, not the world.

## 11. Interpretations for Mayank to confirm

These were added by Claude Code while writing this file. The questions did not decide them, so Mayank was asked separately:

1. Rule 4: the non-engineering title prefixes.
2. Rule 5: an unqualified positive sponsorship claim is deferred.
3. Rule 6: work-authorization wording escalates to OGS.
4. Rule 7: a remote conflict defers only when the location pass depends on the remote piece.
5. §6: queued postings are listed in the output file as not reviewed.

**Mayank's answer (2026-12-10): "Accept all 5"**, recorded in [notes/answers-chat-2026-12-10.txt](notes/answers-chat-2026-12-10.txt), second exchange. From this point these five are his decisions, drafted by Claude Code.

## 12. Changes after JS5-CP1

Each change is logged here and never edited into the sections above. A change to `config/` or to the rule code changes the scope hashes, so every earlier approval stops counting (§2).

1. **2026-12-10, after the F1 run (JS5-CP5).** Mayank: "fix H-1B gap now" and "NYC jobs are fine as relocation is fine" ([notes/f1-chat-2026-12-10.txt](notes/f1-chat-2026-12-10.txt)).
   - `config/claim-rules.json` 0.2 → 0.2-js5.1, in two parts:
     - (a) H-1B patterns now match the normalized "h - 1b";
     - (b) the positive pattern no longer matches inside "No visa sponsorship is available". Part (b) was found by the tests for (a).
   - `config/filter.json` 0.2 → 0.2-js5.1: Notion-style city names map to the accepted pieces. The SF and Boston entries are Claude Code's extension of the same rule, for Mayank to confirm.
   - The tests were written first, and the runs before and after are kept in `notes/fixes-tests-{before,after}-2026-12-10.txt`.
   - In the saved data, no posting mentions H-1B or uses "no … sponsorship" wording, so (a) and (b) change no recorded result. The location change does change results; see the post-fix evaluation run.
2. **2026-12-10, the decision revised after testing (JS5-CP5).** Mayank chose "Drop 'updated' (Recommended)" ([notes/answers-chat-2026-12-10.txt](notes/answers-chat-2026-12-10.txt), third exchange).
   - **Why:** the F1 run showed all 10 approved postings changed only their `updated` timestamp. 49 Anthropic postings share the bulk timestamp `2026-12-01T13:29:50-05:00`, with no text change. See [CONTROLLED-FAILURE.md §6](CONTROLLED-FAILURE.md).
   - **What changed:** posting items no longer carry `updated`. The fingerprint still binds the text hash, title, location, URL, liveness and the whole rest of the proposal (§3). The review sheet no longer shows the timestamp, so what Mayank sees and what binds stay the same set.
   - **Tests:** written first. `TimestampTests` in `tests/test_fixes_20261210.py`: before the change, 1 failed; after it, 40/40 passed.
   - **Superseded:** the live proposal built before this change, `P-20261210T094409Z-live` (fingerprint f4da673f…), was never decided. It is kept as a record, with a `.SUPERSEDED.txt` note.

### §12 change 3: attention budget 10 → 50 (decided by Mayank 2026-12-13; not implemented)
- Mayank's words: "Budget of 10 - we can increase it to 50, an approver can cover 50 posting efficiently in a sitting with less/no chances of error" ([notes/answers-chat-2026-12-13.txt](notes/answers-chat-2026-12-13.txt), message 2).
- **Not done tonight:** `config/skip-rules.json` still said 10, and every run on record used 10. The 2-minutes-per-posting estimate behind both numbers has never been timed.
- **Implemented 2026-12-14, after submission** (`config/skip-rules.json` 1.1; test `test_budget_is_fifty`). No proposal has been built with 50 yet.

### §12 change 4: rule 4 also skips titles containing Recruiting / Recruiter (2026-12-14, after submission)
- Source: Mayank, 2026-12-13, on rule 3: "a wrong job got passed "People Research Scientist" but with advance check this can be prevented". Claude Code implemented it as whole-word title words in `config/skip-rules.json` (`non_engineering_title_words`).
- **Trade-off:** an engineering role on recruiting tools, such as "Software Engineer, Recruiting Technology", would now be skipped too. **Mayank has not confirmed this wording.**
- Evidence: the second evaluation set's V2 and V3 failed before the change ([runs/2026-12-14T04-31-55Z-eval-v2-before-rule-change/eval-report.md](runs/2026-12-14T04-31-55Z-eval-v2-before-rule-change/eval-report.md)) and pass after it ([runs/2026-12-14T04-32-48Z-eval-v2-after-rule-change/eval-report.md](runs/2026-12-14T04-32-48Z-eval-v2-after-rule-change/eval-report.md)).

### §12 change 5: gate fixes from the review (2026-12-14, after submission; tests written first, [notes/gapfix-tests-2026-12-14.txt](notes/gapfix-tests-2026-12-14.txt))
| Review finding | Change | Test |
|---|---|---|
| 1: a SIMULATED approval would write for real | The predicate now requires `simulated` to be exactly `false`; only tests pass `allow_simulated=True` | `test_simulated_decision_refused_by_default`, `test_missing_simulated_field_refused` |
| Mayank's prediction: cheap checks ran after 62 requests | New `gate.precheck`: every network-free condition runs **before** the fresh fetch | `test_expired/used/revoked/wrong_approver_…_without_network` (0 requests) |
| 11: a second same-day approval was burned, then crashed | It is refused before consumption, recorded, and the approval is not burned; a lost race releases its own marker | `test_second_same_day_approval_refused_recorded_and_not_burned` |
| 12: expiry trusted an editable `decided_at` | A future `decided_at` is refused; the earlier of `decided_at`+24h and the stored `expires_at` wins | `test_future_dated_decision_refused`, `test_stored_expires_at_is_honoured_when_earlier` |
| 5: the fresh check shared the builder's parser | New bound field `raw_sha256`: hash of the board's raw content with no parser, computed separately in `fresh.py` | `RawHashTests` (a markup-only change voids) |
| 1–2: the confirm code was pre-filled | The review sheet no longer prints a ready `approve <code>` line, and `propose` no longer prints the code | `test_sheet_does_not_prefill_approve_line` (fails on the old sheet code) |

Effect on old records: proposals built before 2026-12-14 carry no `raw_sha256`, so any approval of them is refused (all of them have long expired anyway).

## 13. Mayank's own reasons (2026-12-13)

Claude Code asked one open question per design choice ("Why do you keep this? Would you change it?"), with no options. Mayank's answers are verbatim from [notes/answers-chat-2026-12-13.txt](notes/answers-chat-2026-12-13.txt), recorded before 2026-12-14T02:41:32Z (message 1) and 02:55:38Z (message 2). Where Mayank pasted a fact line before his answer (message 1), only the text after his " - " is quoted here.

| Design choice | Mayank's reason, verbatim | Change? |
|---|---|---|
| 24 h expiry | "the listings can be changed in a day that's why there'as a 24Hr expiry." | keep |
| Mayank as the only approver | "A human decision is necessary for the sensitive approvals" | keep |
| The `--confirm` string | "I read the sheet, show me again for a quick review"; later: "I didnt time it and pasted it", "I skimmed through the listings." | Not decided. His own audit prediction: "pasting a code does not prove that I looked at the proposal" |
| Rule 3 | "Rule 3 is a important filter for a concerned job and is a right test, a wrong job got passed "People Research Scientist" but with advance check this can be prevented" | keep; tighten later |
| Rule 5 | "yes for someone on F-1 visa "we sponsor" line is the right call" | keep |
| Rule 6 | "definitely the agent should stay away from these as it involves critical matters which should be handled by OGS and "ask OGS" is what I'd do" | keep |
| Budget of 10 | "we can increase it to 50, an approver can cover 50 posting efficiently in a sitting with less/no chances of error" | change to 50 (§12 change 3, not implemented) |
