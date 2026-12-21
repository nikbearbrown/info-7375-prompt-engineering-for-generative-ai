# Contract issues found while building the gate backend

Prepared by Claude Code on 2026-12-16, after building the gate backend against the signed [CONTRACT.md](CONTRACT.md) (commit `7c1e2cd2`). **This file changes no rule.** Each item lists the rules involved, what the code does now, the evidence, and a recommendation. **The decisions are Yash's.** Any change to the contract is made only by Yash, as a dated entry in CONTRACT.md §15. No code will be changed for these items without his approval.

> **Decided on 2026-12-17.** Yash decided all 15 items. His decisions are transcribed under each item, and recorded as amendments AM1–AM15 in [CONTRACT.md §15](CONTRACT.md). The code was changed only where a decision required it: items 1, 7, 9, 12 and 15. **Item 16 was found on 2026-12-17, after these decisions. Yash decided it on 2026-12-18 (AM16); the code changed for it. On the same day he confirmed the existing-entry reading under item 16 and accepted the T4 behavior; neither changed a rule or the code.**

Evidence key:

- **G/Y:** his tests G01–G10 and Y01–Y03, which all passed on 2026-12-16.
- **Probe:** an ad-hoc check run once on 2026-12-16 without the test harness. Probes were not saved as tests.
- **GAP:** an entry in the `KNOWN_GAPS` list in [wrong_versions.py](wrong_versions.py).

Summary:

| # | Issue | Conflicts with the signed text? | Blocks the next component? |
|---|---|---|---|
| 1 | `card_changed` hides `proposal_changed` | No: it follows the signed text, but makes A3's code nearly unreachable | No |
| 2 | Showing a card (GET) saves a card file | **Yes: the literal C11.2 text and the §11 web-UI row** | **Yes: the web UI** |
| 3 | Result words that §14 does not define | No: §14 is silent | Before the UI shows results |
| 4 | Content changed at the moment of adding | No: silent | No |
| 5 | No reason code for A7's `needs_re_review` part | No: silent | No |
| 6 | Where `text_unavailable` sits in the C6.4 order | No: silent | No |
| 7 | The same card approved twice | No: silent | No |
| 8 | Deciding batch 2 before batch 1 is finished | Possibly: C4.4 "deferred" | No |
| 9 | `defer` or `needs_advice` on an item already listed | Possibly: N7, P4 | No |
| 10 | Boundaries: exactly 24 hours; exactly 7 days | No: wording is open | No |
| 11 | The 7-day clock's start is not in the contract | No: recorded only in a test file | No |
| 12 | Who may pause | No: silent | No |
| 13 | `shortlist/current.json` is replaced | Possibly: N10 | No |
| 14 | Refused submissions are logged, not stored as decisions | No: silent | No |
| 15 | A3's "observation date" | No: wording is open | No |
| 16 | Refusing or deferring a card whose text is unavailable (found 2026-12-17, **decided 2026-12-18**) | No: C2.2 is silent | No |

---

## 1. `card_changed` versus `proposal_changed`

**Rules:** C2.1 (the card includes "the proposal ID and the proposal fingerprint"), C3.2 (everything in C2.1 is inside the hash), C3.4 (`card_changed`), C3.6 and A3 (`proposal_changed`), C6.4 (A2 is reported before A3).

**Current behavior.** The card payload contains the proposal fingerprint ([review_card.py:198](review_card.py)). The fingerprint covers the whole proposal. So **any** change to the proposal changes **every** card's hash, and A2 (`card_changed`, [gate.py:256](gate.py)) is reported before A3 (`proposal_changed`, [gate.py:271](gate.py)). The gate still logs both.

| Situation | Reported | Also logged | Evidence |
|---|---|---|---|
| Card 1's text changes on disk | `card_changed` | — | G01 |
| Card 1's score changes (the score is stored in the proposal) | `card_changed` | `proposal_changed` | G02 |
| **Another** item in the same proposal changes | `card_changed` | `proposal_changed` | Probe (checklist T14) |
| The card is intact, but the form names a different proposal fingerprint | `proposal_changed` | — | Probe |
| The proposal file cannot be read | `card_changed` | `proposal_changed` | Code path |

**What this means.**

- `proposal_changed` is reported first only when a submitted form disagrees with its own card. A change to the proposal itself always shows up as `card_changed`.
- G02 cannot show, on its own, that the score is inside the card hash (GAP14). Changing the score also changes the proposal fingerprint, which is already in the card.
- Checklist row T14 cites A3. As the contract is signed, T14's situation is reported as `card_changed`.

**Options.**

- **A. Keep it as signed.** Document that `card_changed` covers every proposal change, and that `proposal_changed` means "the form names a different fingerprint from its card". T14 would expect `card_changed`.
- **B. Remove the proposal fingerprint from the card (C2.1, with a §15 entry).** Keep the proposal ID on the card. The decision still names the fingerprint (C3.6), and A3 still checks it.
  - `card_changed` would then mean "what I was shown changed".
  - `proposal_changed` would mean "something else in the proposal changed".
  - G01 and G02 still report `card_changed`, because the text and the score are both on the card.
  - T14 would report `proposal_changed`, and GAP14 could be tested.
  - Cost: the card hash alone no longer pins the whole proposal. That binding moves to the decision record, which A3 checks.

**Recommendation:** B. It gives the two codes distinct meanings without changing any of Yash's expected outcomes. Either option needs his decision; B also needs a §15 entry.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **Option B.** The proposal fingerprint is separated from the card hash, and A3 verification is kept. Amendment **AM1**.

## 2. Saving a review card on GET, and C11.2

**Rules:**

- C3.5: "Each card shown is saved once, create-only".
- C11.2: "Viewing a page (GET) never changes anything".
- §11 table: the web UI "May write: Nothing directly"; the card step writes `proposals/` and `cards/`.

**Current behavior.** `GET /card` ([app.py:60-63](app.py)) calls the card step's `show_card`. For a card not shown before, that writes `cards/<proposal-id>/<card-hash>.json`, create-only ([review_card.py:246](review_card.py)).

A probe of repeated GETs found:

- one new file in `cards/`, for the newly shown card;
- no modified file;
- no decision, revocation, shortlist version, status change, pause or log line.

**Does it comply with C11.2?**

- **Not with the literal text.** A GET can create one file. The web-UI row of the §11 table says the UI writes nothing directly, and this write happens during a UI request.
- **It does comply with C3.5**, and with what C11.2 seems meant to prevent: a GET never records or changes any decision, entry or status.

**Options.**

- **A. A §15 clarification.** C11.2's "changes anything" means decisions, revocations, shortlist versions, entry statuses, the pause and the gate log. A GET may write the create-only card snapshot that C3.5 requires, through the card step, and nothing else. No code change.
- **B. Save at POST instead.** GET writes nothing. On `POST /decide`, the card step saves the card if the rebuilt hash equals the submitted hash.
  - Cost: the saved file no longer shows the card was displayed *before* the decision. The session token is per session, not per card. So a decision could name a card the page never displayed, as long as its hash matched.
  - Because a GET would no longer save the card, C3.5's "each card shown" would also need a §15 change.

**Recommendation:** A. The saved file is what makes "the card I was shown" checkable. Either way, Yash needs to decide **before the web UI is built**, because the page code depends on it.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **Option A.** A GET may create only the immutable card snapshot, and never modifies decision or shortlist state. Amendment **AM2**.

## 3. Result words that §14 does not define

**Rules:** §14 (Gate results: `recorded` is defined as "my refusal, deferral or `needs_advice`, stored"; `marked` as "an entry's status changed"), C8.1, C10.6, C11.4.

**Current behavior** (G07 and probes):

| Operation and finding | Result | Reason code | Shortlist effect | Code |
|---|---|---|---|---|
| Verification: content unchanged, entry already `approved` (no status change) | `recorded` | none | unchanged | [gate.py:511](gate.py) |
| Verification: content unchanged, entry was `stale` | `marked` | none | `restored` | [gate.py:511](gate.py) |
| Verification: content changed | `marked` | `posting_changed` | `needs_re_review` | [gate.py:515](gate.py) |
| Verification: content changed, entry already `needs_re_review` | `recorded` | `posting_changed` | unchanged | [gate.py:515](gate.py) |
| Verification: Anthropic 404 | `removed` | `liveness_removed` | `removed` | P9 |
| Verification: inconclusive | `deferred` | `liveness_unknown` | unchanged | [gate.py:492](gate.py) |
| Verification of a SIMULATED entry (never verifies, P7) | `deferred` | `liveness_unknown` | unchanged | [gate.py:482](gate.py) |
| Liveness budget used up, at adding or at verification | `deferred` | `liveness_unknown` (the detail says "request budget used up") | unchanged | C8.1 pairs inconclusive with `liveness_unknown`; `budget_exhausted` is left for the agent loop's run budget |
| A logged resume that succeeds | `recorded` | none | unchanged | harness `resume()` |

**Recommendation:** a §15 entry that adopts this table, or replaces any word in it. A different word is a small code change.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **The proposed vocabulary is accepted.** Amendment **AM3** (with item 7's change).

## 4. The posting's content changed at the moment of adding

**Rules:** A9, C10.1, C10.5, C9.3.

**Current behavior:**

- The live check finds the posting, but its content differs from the card I approved.
- The approval is refused with `posting_changed` ([gate.py:401](gate.py)).
- My decision record stays, as a valid record. No entry is added.

**Recommendation:** confirm. The alternative, adding the item and immediately marking it `needs_re_review`, would put content on my shortlist that I never saw.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **The current behavior is confirmed.** Amendment **AM4**.

## 5. A7's "entry is not `needs_re_review`" has no reason code

**Rules:** A7, §14.

**Current behavior:**

- I approve the **old** card for an entry that is `needs_re_review`. The approval is refused with `posting_changed` ([gate.py:325](gate.py)).
- A card from a new run that shows the changed content can be approved (P1).

**Recommendation:** confirm `posting_changed` for this case.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **`posting_changed` is confirmed.** Amendment **AM5**.

## 6. Where `text_unavailable` sits in the C6.4 order

**Rules:** C2.2, N6, C6.4 (which lists `paused`, `bad_*`, then A1–A9; `text_unavailable` is not an A condition).

**Current behavior:**

- `text_unavailable` is reported immediately after the A2 card checks ([gate.py:260](gate.py)).
- That puts it after `card_changed` and before A3.
- Probe: a card with empty text was refused with `text_unavailable`.

**Recommendation:** confirm. It is a fact about the card, like A2.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **The current ordering is confirmed.** Amendment **AM6**.

## 7. The same card approved twice

**Rules:** C4.5 ("the newest valid decision counts"), §14. Checklist T16.

**Current behavior** (probe):

- The second approval passes every check and runs a new live check.
- It writes a new shortlist version in which the entry points to the newer decision.
- The result is `added`, but the shortlist effect is `unchanged` (the status stays `approved`).

**Options:** keep `added`, or report `recorded` when a re-approval changes no status.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **Use `recorded`** for a duplicate approval that creates no new active entry. Amendment **AM7**.

*Implementation note (Claude Code), for checking:* "duplicate" is implemented as an approval of a posting that already has an `approved` entry with the same content and the same mode (real or SIMULATED). No live check is made and no shortlist version is written; the decision record is kept. An approval that turns a `stale` or `needs_re_review` entry back into an active one is not a duplicate: it is `added`.

## 8. Deciding batch 2 before batch 1 is finished

**Rules:** C4.4 ("At most 10 cards in one review batch. Cards beyond 10 are deferred with `attention_budget`"), C8.3, A5. Checklist T17.

**Current behavior:**

- The proposal puts cards 11 and beyond into batch 2 and lists them as deferred (`attention_budget`, `pending`).
- The gate checks only that a card's batch has at most 10 cards ([gate.py:299](gate.py)).
- Probe: a batch-2 card was approved at once, before any batch-1 decision.

**Options:**

- **A.** Keep: "deferred" means "not in the first review batch", and C8.3 allows a later decision at any time before expiry.
- **B.** Refuse a batch-n card with `attention_budget` until every batch n−1 card has a decision.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **Option A.** Later batches may be decided within their expiry period. Amendment **AM8**.

## 9. `defer` or `needs_advice` on an item already on my shortlist

**Rules:** C6.3 (only a refusal is said to remove), C4.6, P4, N7 ("never approve an item marked `needs_advice` in that proposal").

**Current behavior:**

- `defer` and `needs_advice` are recorded, and the existing entry is left as it is.
- So an entry approved from a proposal stays `approved` even after I mark the same card `needs_advice`.
- Only `refuse`, a revocation or a confirmed removal takes an entry off the list.

**Recommendation:** decide whether `needs_advice` should also remove the entry (as a refusal does) or mark it `needs_re_review`. N7 suggests it should not stay counted as approved.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **`needs_advice` on an already-approved entry marks it `needs_re_review`. A normal `defer` leaves the existing entry unchanged.** Amendment **AM9**.

*Implementation notes (Claude Code), for checking:*

- "Already-approved" covers an entry that is `approved` or `stale`. An entry that is already `needs_re_review` is left as it is.
- The result is `marked`, with reason code `needs_advice`; the shortlist effect is `needs_re_review`.
- A verification does **not** restore an entry marked this way, even if the content is unchanged. The mark is about advice, not content, so only a new decision clears it.
- A card for the posting from a **new** run's proposal can be approved (P4). A card from the same proposal is refused with `needs_advice` (C4.6).

## 10. Boundaries: exactly 24 hours, exactly 7 days

**Rules:** C7.1 ("only until 24 hours after"), C7.3 ("after 7 days"). Checklist T25 asks for the "exactly at" case.

**Current behavior:**

- **24 hours:** an approval at exactly the expiry time counts as **expired** (`now >= deadline`, [gate.py:289](gate.py)). This is JS5's rule.
- **7 days:** an entry becomes stale only **after more than** 7 days (`> 7 days`, [gate.py:534](gate.py)).

**Recommendation:** confirm both, so T25's "exactly at" case has a defined answer.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **Both exact boundary rules are confirmed.** Amendment **AM10**.

## 11. The 7-day clock's start is not in the contract

**Rules:** C7.3, C10.5.

**Current behavior:**

- The clock starts at the later of the initial successful live check (A9, when the entry was added) and the latest successful verification.
- Yash confirmed this on 2026-12-16, but it is recorded only in [tests/gate_test_support.py](tests/gate_test_support.py) (line 42).
- In the code, `last_live_check_at` is set at adding and at each verification that finds the content unchanged.

**Recommendation:** record it in CONTRACT.md §15.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **Record the previously confirmed seven-day clock definition.** Amendment **AM11**.

## 12. Who may pause

**Rules:** C11.4, P2.

**Current behavior:**

- Anyone may pause, from the page or the command line; the name is recorded, not verified ([pause.py:112](pause.py)).
- Resuming needs a name on the approver list and a valid reason ([pause.py:127-128](pause.py)).
- JS5 allowed only the owner to pause.

**Recommendation:** confirm. A fail-closed switch should not need permission.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **An authorized approver is required to pause or resume the system.** Amendment **AM12**.

*Implementation note (Claude Code), for checking:* if `config/approvers.json` cannot be read, no one can pause. In that state every decision is already refused (A1), but a running agent loop cannot be paused from the page or the command line until the file is fixed.

## 13. `shortlist/current.json` is replaced

**Rules:** N10 (never overwrite a shortlist version), §14 (lists `shortlist/current.json` as a record).

**Current behavior:**

- `current.json` is a pointer to the newest version, replaced atomically ([gate.py:210](gate.py)).
- The gate reads the newest version file itself, not the pointer.
- Probe: after a revocation, an approval and a refusal, `current.json` was the only existing file whose bytes changed. Logs were only appended to.

**Recommendation:** confirm that `current.json` is a pointer, not a record covered by N10.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **`current.json` is confirmed as a replaceable pointer.** Amendment **AM13**.

## 14. Refused submissions are logged, not stored as decisions

**Rules:** C4.5, C6.1, N5, N6.

**Current behavior:**

- A submission that fails any condition is written only to the gate log, with every failing condition.
- A decision record is created only for a valid decision ([gate.py:367](gate.py) and above).
- Probes: no decision file after refused requests.

**Recommendation:** confirm.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **Refusals are confirmed as recorded in the gate log, with all failure conditions.** Amendment **AM14**.

## 15. A3's "observation date"

**Rules:** A3 ("the scope and the observation date match").

**Current behavior:**

- The card's `observed_at` must equal the proposal's `observed_at`, otherwise the result is `scope_mismatch` ([gate.py:280](gate.py)).
- The scope's own `observation_date` field is not compared with `observed_at`.

**Recommendation:** confirm.

**Yash's decision:** *(2026-12-17, transcribed by Claude Code)* **Add a check that `scope.observation_date` matches the UTC date of `observed_at`.** Amendment **AM15**.

---

## 16. Refusing or deferring a card whose text is unavailable (found 2026-12-17, decided 2026-12-18)

**Rules:** C2.2, C4.1, C6.2, C8.3, AM6.

**Found by:** a regression test written by Claude Code on 2026-12-17. The test's first version expected a `defer` on such a card to be recorded. That expectation was Claude Code's inference, not a signed rule, so it was removed. The test now checks only what C2.2 says.

**Current behavior:**

- C2.2 says a card whose text is unavailable "cannot be approved".
- The gate refuses **every** decision on such a card with `text_unavailable`: approve, refuse, defer and needs_advice ([gate.py:264](gate.py)). The check does not look at the decision.
- So I cannot record a refusal of such a posting (C6.2), and it cannot be deferred (C8.3). Nothing is written except the refusal line in the gate log (AM14).

**Options:**

- **A.** Refuse only `approve` with `text_unavailable`. Allow refuse, defer and needs_advice, so I can record my judgment of a posting whose text failed to convert.
- **B.** Keep the current behavior. Any decision needs the full text in front of me.

**Recommendation:** A. C2.2 forbids only approval, and C6.2 expects refusals to be recorded. Under A, a refusal of a text-unavailable card is still bound to the card hash, so the record shows the text was unavailable.

**Yash's decision (2026-12-18), as he wrote it:** "when posting text is unavailable, approval must be refused with text_unavailable. Refusal, deferral, and needs_advice decisions may still be recorded if they contain a valid written reason, but none may add the posting to the shortlist." Recorded as **AM16** in [CONTRACT.md §15](CONTRACT.md). This is option A.

**What changed (2026-12-18):**

- [gate.py](gate.py): the `text_unavailable` check now applies only when the decision is `approve`. Refuse, defer and needs_advice pass through the usual checks, including the reason check (C4.3). A submission that fails those checks is still refused and logged, with no decision record (AM14).
- [pages.py](pages.py): a card whose text is unavailable no longer offers `approve`, and it says that the other three decisions can still be recorded.
- Tests, written by Claude Code: three AM16 tests in [tests/test_gate_regressions.py](tests/test_gate_regressions.py), and the card-page test in [tests/test_pages.py](tests/test_pages.py). Planted wrong versions WV81 and WV82 check them.

**Claude Code's reading of an existing entry (confirmed by Yash on 2026-12-18; see below):**

- The decision says that none of these decisions may **add** the posting. It does not say what they do to an entry that is already on the shortlist from an earlier proposal.
- The code leaves the earlier rules in force:
  - a recorded refusal still removes the entry (C6.3);
  - `needs_advice` still marks it `needs_re_review` (AM9);
  - a `defer` changes nothing (AM9).
- None of these adds anything. The test `test_am16_with_c63_and_am9_an_existing_entry_is_removed_or_marked_never_added` fixes this reading. If Yash wants such decisions to leave an existing entry untouched instead, that test and the code change together.
- **N6** says the system must never "count a decision ... whose text was unavailable". Under AM16 such a decision is recorded, and under the reading above it can remove or mark an existing entry. It can never make an entry count as approved.

**Yash's confirmation (2026-12-18), as he wrote it:** "I confirm the current Issue 16 behavior for previously approved shortlist entries: Refuse removes the entry. needs_advice marks it needs_re_review. Defer leaves it unchanged." No rule and no code changed: this confirms the reading above, which follows C6.3 and AM9.

## Behavior Yash accepted on 2026-12-18 (no rule changed)

**T4, a change only in whitespace.** The test `test_t4_only_whitespace_in_the_text_changes` in [tests/test_gate_regressions.py](tests/test_gate_regressions.py) shows that a change to the raw posting file that leaves the converted text identical (spaces the conversion removes) still changes the card's `raw_sha256`, so the card hash changes and an approval of the old card is refused with `card_changed` (C2.1, C3.2, C3.4). **Yash's acceptance (2026-12-18), as he wrote it:** "I also accept the T4 behavior where a raw-file byte change invalidates the review card, even if normalized visible text is identical." No rule and no code changed.

## Signed rules not yet implemented on 2026-12-16, and their status on 2026-12-17

These are not interpretations. They are parts of the signed contract that the gate backend did not cover on 2026-12-16. The first three columns are as written then. The last column was added on 2026-12-17, after the agent loop, the review pages and the labeling tool were built. The tests it names were written by Claude Code.

| Rule | What was missing (2026-12-16) | Component | Status on 2026-12-17 |
|---|---|---|---|
| C9.3 | A **later run** that finds a posting's content changed must mark its entry `needs_re_review` | Agent loop | **Implemented:** `Gate.mark_changed`, called by `agent.py` after each run. Tested in `tests/test_agent.py` (`LaterRun`). A run marks; it never verifies or re-approves |
| C8.2 | Deferred items counted on every page and report, with `pending`, `decided` or `expired_unreviewed` | Web UI, reports | **Implemented on every page** (`pages.layout`), tested in `tests/test_pages.py` (`Deferred`, `EveryPage`). No report exists yet, so the report half is still open |
| C11.1 | The server binding to 127.0.0.1 (the Host check exists) | Web UI | **Implemented:** `server.make_server` refuses any other host (`tests/test_pages.py`, `Server`) |
| C2.3, C11.3, C3.3, C10.4 | Escaped text, the URL as text, nothing loaded from outside, the 12-character hash, the SIMULATED banner. The card data carries all of these; no page shows them yet | Web UI | **Implemented** in `pages.py`, served with a Content-Security-Policy that allows only this server. Tested in `tests/test_pages.py` (`CardPage`, `Posting`, `EveryPage`) |
| C11.4 | A pause button on the page (the POST handler exists) | Web UI | **Implemented:** a pause form on every page while running. Pausing needs an approver name (AM12) |
| C10.1–C10.3 | The real network client (`liveness.live_get`) is written but has **never run** against the real boards | Live run | **Still open.** `live_get` and `agent.py --live` have never run. Every run so far used saved listings or a fake board. `--live` is refused until the held-out labels are unsealed and the run is approved in `config/live-approval.json` |
| §11 | The blind labeling tool | Evaluation | **Built:** `evaluation/label.py` and `evaluation/seal.py`, tested on synthetic cases only (`tests/test_evaluation_tools.py`). **Not used yet:** the sample has not been drawn, and Yash does the draw and the labeling |
