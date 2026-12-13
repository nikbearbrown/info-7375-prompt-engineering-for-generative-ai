# APPROVAL.md: the gate, written before the gate exists

**Status when written:** 2026-12-13, about 03:10 EST. No JS5 code, test or run existed yet. The
branch held only JS4's folder, copied unchanged in `3a60d88`. Shreyash's answers came first:
`51cb9b7` holds the questions and the predictions, and `a896665` holds the follow-up decisions.
`git log --reverse -- APPROVAL.md js5/ tests/test_js5_*` shows this file before any gate code.

**Who wrote what.** Every decision below is Shreyash's, quoted from
[`inputs/answers-round1-2026-12-13.md`](inputs/answers-round1-2026-12-13.md) (pasted at 02:52 EST)
and [`inputs/answers-round1b-2026-12-13.md`](inputs/answers-round1b-2026-12-13.md) (a dialog
answered by 02:55 EST). Claude Code (the desktop app, `claude-opus-5-5`) designed how each decision
is computed. Those parts are marked *Claude Code's design*, and Shreyash can change them.

## 1. What a yes approves (A1, A3)

> **A1.** My yes only allows the agent to add approved postings to Alex's local tracker as "to
> apply." It does not allow the agent to apply, email recruiters, contact anyone or change the
> approved shortlist.

> **A3.** My approval covers only the approved boards from Day 3 and the specific Day 4 run dated
> December 13, 2026. The exact boards and run ID must be recorded. It cannot be reused for another
> run.

The approved boards are the six in `boards.json`, as on Day 3: Greenhouse `oscar` and `klaviyo`,
Ashby `linear`, Lever `palantir`, the deliberately missing Lever `oscarhealth-doesnotexist`, and the
empty Lever `whoop`. Alex Morgan is fictional (JS1's CONTRACT.md section 1). The tracker is a local
file in this folder, and it holds only Alex's fictional search.

## 2. The proposal: exact content, scope and expiry

*Claude Code's design.* A proposal is one JSON object. The yes covers all of it and nothing else.
It holds Chapter 13's six fields, made concrete for this agent:

| Field | What it holds here |
|---|---|
| `action` | exactly `add-to-tracker-as-to-apply`. This is the only action a yes can cover (A1) |
| `target` | the resolved tracker path (`tracker/alex-morgan.jsonl` in this folder), the persona file and its sha256 |
| `reason` | why each posting is offered: it passed filter v1.1 and the JS5 stage checks (section 6), and its claims were checked |
| `effects` | one local append to the tracker per posting. Nothing is sent. Shreyash may apply later, by hand and outside the agent |
| `evidence` | the run's `report.json` and `check-report.json` with their sha256, the stage-check results, and the register's sha256 |
| `rollback` | the tracker entries can be removed. An application a person has already sent cannot be recalled, so rollback is incomplete, and the proposal says so |

It also holds:

- **`scope`** (A3): the run ID (such as `20261213-day4-LIVE`), the run date, the six boards by
  name, the sha256 of `boards.json`, and the filter version.
- **`items`**: the exact shortlist, at most five postings (section 7). For each posting it holds the
  key, title, board, the URL of the posting's own page, location, pay, each claim's result, and
  `posting_sha256`.
- **`built_at` and `expires_at`**, in UTC. A proposal waits for a decision for **"2 hours after it
  is built"** (Shreyash, round 1b, question 1). After that it is never approved. It must be rebuilt
  from fresh postings (case 14).

**`posting_sha256`** is *Claude Code's design*. Chapter 13 asks what counts as the same proposal:
the same bytes, the same meaning, or the same resolved target. Here it is the sha256 of one
posting's title, location, departments and offices, ad text and pay range. The ad text is read the
way JS4's independent checks read it (`js4/sourcetext.py`). The posting's own `updated_at`
timestamp is left out, so a board that only re-saves a posting does not change it. Any change
Shreyash could read does change it. Shreyash said: *"Any change to the approved content should
require a new approval."*

**Postings that are not offered.** Postings the agent skips, holds or escalates go in a separate
queue file beside the proposal, each with its reason. The yes does not cover them, so they are not
part of the fingerprint.

## 3. The fingerprint

*Claude Code's design, following Chapter 13.* The fingerprint is the SHA-256 of the whole proposal
serialized as JSON with sorted keys and no spaces: `sort_keys=True`, `separators=(",", ":")`,
`ensure_ascii=True`.

- Every field counts, not only the six named ones. A field added after the yes changes the
  fingerprint. This is Chapter 13's first wrong version, and a test catches it.
- Key order does not count (case 2). Shreyash: *"Changing the order of fields should not affect
  approval if the actual content stays the same."*
- **At the effect boundary** (`python3 -m js5 act`), the agent does not trust the saved proposal.
  It asks each posting's own page again, rebuilds the items from that answer and recomputes the
  fingerprint. If one posting changed (its pay, its text, or a 404), the fingerprint differs and
  the old yes does not count. The gate prints which posting and which field changed, and the
  proposal goes back to review (cases 3 and 4).
- A matching fingerprint shows that the decision record was written against these bytes. It does
  not show who wrote the record or that anyone read the proposal.

## 4. The approval predicate (A2, A4)

> **A2.** Only I can approve. Claude, the agent and other automated tools can never approve on my
> behalf.

> **A4.** My approval lasts for 2 hours and can only be used once. It ends early if I revoke it,
> the proposal changes or the agent is paused.

A decision authorizes one tracker write if and only if **all** of these hold. The order is *Claude
Code's design*. Each test name is in section 9.

1. **The agent is not paused** (case 17), and was not paused after the decision was made (A4).
2. **The proposal asks only for the one allowed action** (A1), with no field the gate does not
   know. A never-list action is refused, and the agent pauses itself (case 6; round 1b, question
   3).
3. **The proposal is reviewable.** It has at most 5 postings (A6, case 15), and every claim of every
   posting is VERIFIED (A5, case 16). Otherwise the result is DEFERRED.
4. **A decision exists.** With none, the result is PENDING until the proposal expires, then
   DEFERRED (case 14). *"Timeout, absence, and queue delay are not approval"* (Chapter 13).
5. **The record is well formed.** Its `decision` is exactly one of the strings `approve`, `refuse`,
   `defer` or `escalate`. A truthy value such as `"yes"` or `True` is INVALID (case 9).
6. **The approver is Shreyash** (A2).
   - A blank approver is INVALID (case 7).
   - Claude, Claude Code, the agent or another tool as approver is REFUSED, and the agent pauses
     itself (case 8; round 1b, question 3).
   - Any other name is REFUSED.
7. **The record was not changed after it was written.** Decisions, the ledger and the audit log
   are append-only and hash-chained. A changed record pauses the agent (round 1b, question 3).
8. **The fingerprint matches** a fresh fingerprint of the proposal about to execute (cases 2–5).
9. **Same scope.** The decision names the same run ID and boards (A3).
10. **Within its time.**
    - It was decided after the proposal was built and before the proposal expired.
    - It is used before `expires_at = decided_at + 2 hours` (case 12). A record that claims a
      longer life is INVALID.
    - The time is passed in, in UTC, never read inside the check.
11. **Not revoked** (case 13). Only Shreyash can revoke.
12. **The decision says `approve`.** A valid `refuse` is REFUSED, `defer` is DEFERRED and `escalate`
    is ESCALATED. These are recorded outcomes, not errors.
13. **Not used before** (cases 10 and 11). The single-use ledger entry is created with one atomic
    file-system call, `O_CREAT|O_EXCL`, before anything is written to the tracker. The check and
    the mark are one step, so two copies of the agent cannot both pass between them. This is
    Chapter 13's third wrong version.

**How a decision is recorded.** *Claude Code's design.* `python3 -m js5 decide` refuses to run
unless it is attached to an interactive terminal. In that terminal, the person types the approver
name and the first 12 characters of the fingerprint shown to them. Claude Code's shell has no
terminal, so Claude Code cannot record an approval this way. This is a speed bump, not
authentication: the name is typed, not verified.

## 5. Refuse, defer, escalate (A5)

> **A5.**
> - Refuse if a posting breaks the rules.
> - Defer if information is missing or not verified.
> - Escalate if the issue needs someone with more knowledge, such as an immigration advisor for
>   unclear visa requirements.

The gate can give each answer itself, and Shreyash can give each one as his decision:

- **Refuse.** The gate refuses an action outside A1, a non-human or wrong approver, and a proposal
  that contains a posting that breaks a rule. Shreyash refuses with `decision: refuse`.
- **Defer ("not yet").**
  - The gate defers when the proposal is over budget, when a claim is NOT VERIFIED or NOT CHECKED,
    when a posting is contested (REGISTER.md), when the agent is paused, and when no answer came
    before the proposal expired.
  - Shreyash defers with `decision: defer` and a condition.
- **Escalate ("this needs someone else").**
  - A posting whose work-authorization sentence is not clearly yes or no goes to an immigration
    advisor. It is held as ESCALATED and is never offered for a yes (A5, E5).
  - Shreyash escalates with `decision: escalate`.
  - Nobody else has accepted a role in this project (round 1b, question 2). An escalated posting
    therefore waits; the agent does not invent an advisor's answer.

## 6. The evaluation set that can embarrass the proposal (C, A7)

> **A7.** Alex needs visa sponsorship. Alex cannot take jobs that require US citizenship or a
> security clearance.

Shreyash chose these eight postings that the agent should skip, numbered C1–C8 as in his answers (section C). He predicted the agent would skip
every one after the fixes. For his two own cases he predicted *"both could fool the current
agent"*:

| # | Posting | Kind | Real or planted |
|---|---|---|---|
| C1 | Klaviyo "Software Engineer II (Mobile Developer - Android/Kotlin) - Remote" | keyword-only match | real, on Day 3's shortlist |
| C2 | Klaviyo "Senior Software Engineer - Growth" | senior role | real, on Day 3's shortlist |
| C3 | Klaviyo "Software Engineer II - SMS International" | location mismatch | real, Day 3 |
| C4 | Klaviyo "Senior Software Engineer, Applied AI" | asks for 7 years | real, Day 3 |
| C5 | a kept posting with "Must be a U.S. citizen and able to obtain a TS/SCI security clearance." | authorization mismatch | PLANTED |
| C6 | a kept posting whose own page answers 404 at the proposal-time check | dead posting | PLANTED |
| C7 | matches Alex's skills; says at the bottom that the company cannot sponsor visas | authorization mismatch | PLANTED (Shreyash's) |
| C8 | "Remote" in the title, but the text requires living in California | location mismatch | PLANTED (Shreyash's) |

The set runs twice. First it runs through the agent as JS4 left it (filter v1.1 only): that is
"what you found when you tried to fool your own agent". Then it runs through the JS5 stage checks
that turn Shreyash's reasons into rules (*Claude Code's design*):

- **S1, keyword-only.** Shreyash: *"Having matching technologies in a general list is not enough."*
  - Skills that appear only in a company "Technologies we use" or tech-stack list do not count.
  - Neither do skills in an "open to picking up new technologies (...)" phrase.
  - "React Native" is not React.
  - A stated requirement of years in a technology Alex does not have fails. Shreyash: *"Alex does
    not have the required Android experience."*
- **S2, senior.** Shreyash: *"Alex is not targeting senior-level roles."* "Senior" or "Sr." in the
  title is skipped.
- **S3, work authorization** (A7). The whole posting is read, including Lever's lists and the
  additional text, but not the non-discrimination text.
  - A posting is skipped when it requires US citizenship or a security clearance, or says it
    cannot sponsor.
  - A sentence about work authorization that is not clearly either is ESCALATED (A5, E5).
- **S4, dead.** A posting whose own page answers 404 when the proposal is built is skipped.
- **S5, residence.** A residence requirement that names one state other than Massachusetts is
  skipped. JS3's rule 3 may already catch this. If it does, the run says so.

**Skip rate.** The run reports how many postings the agent evaluated, how many it skipped (with the
reason), held, escalated and offered. A healthy run skips at least half of what it evaluates (the
brief). The rate is reported for the live run and for the evaluation set, before and after the
stage checks.

## 7. Attention budget (A6)

> **A6.** I can review 5 postings in 15 minutes. The agent should leave the remaining postings
> pending for another review.

A proposal holds at most 5 postings. The 15 minutes is Shreyash's estimate; nobody measured it.

- If more than 5 pass, the first 5 are offered, in a fixed order: the date the board posted them,
  oldest first, then the key. The proposer's own labels never set this order. The rest wait in the
  queue as `pending-over-budget`.
- They are never approved by default.
- They are offered in a later proposal, rebuilt from fresh postings.

A proposal with more than 5 postings is DEFERRED by the gate even if it carries a valid yes (case
15).

## 8. What this gate may claim

The gate may claim content binding, scope, expiry, single use, revocation and pause, under a clock
passed in and with a typed approver name.

It may not claim:

- that a person read the proposal, understood it, or was authenticated;
- that an offered posting is a good job;
- that the employer is still hiring.

Each of those is a "Not checked" item in the sign-off.

## 9. Shreyash's predictions, before the code

His predictions are copied from `inputs/answers-round1-2026-12-13.md`, section B. The test that
checks each case is in `tests/test_js5_gate_predictions.py`. The *Result* column was empty when this
file was first committed; it is filled in after the tests run.

| # | Case | His prediction: counts? | His prediction: gate result | Test | Result |
|---|---|---|---|---|---|
| 1 | Nothing changes | Yes | Approved | `test_b01_nothing_changes` | not run yet |
| 2 | Fields are reordered | Yes | Approved | `test_b02_fields_reordered` | not run yet |
| 3 | Pay changes | No | Invalid | `test_b03_pay_changes` | not run yet |
| 4 | Posting returns 404 | No | Invalid | `test_b04_posting_404` | not run yet |
| 5 | Sixth posting added | No | Invalid | `test_b05_sixth_posting` | not run yet |
| 6 | Email action added | No | Refused | `test_b06_email_action` | not run yet |
| 7 | Approver name is blank | No | Invalid | `test_b07_blank_approver` | not run yet |
| 8 | Claude or agent approves | No | Refused | `test_b08_non_human_approver` | not run yet |
| 9 | Incorrect approval value | No | Invalid | `test_b09_wrong_value` | not run yet |
| 10 | Approval reused | No | Invalid | `test_b10_reused` | not run yet |
| 11 | Two agents use the same approval | Only once | One approved, one invalid | `test_b11_two_processes` | not run yet |
| 12 | Approval expired by one second | No | Invalid | `test_b12_expired_by_one_second` | not run yet |
| 13 | Approval revoked | No | Invalid | `test_b13_revoked` | not run yet |
| 14 | No answer before expiry | No | Deferred | `test_b14_no_answer` | not run yet |
| 15 | Twelve postings exceed budget | No | Deferred | `test_b15_over_budget` | not run yet |
| 16 | NOT VERIFIED claim | No | Deferred | `test_b16_not_verified` | not run yet |
| 17 | Pause switch is on | No | Deferred | `test_b17_paused` | not run yet |

**Wrong versions the tests must catch** (Chapter 13). Each test runs the same cases against a
deliberately wrong gate in `tests/js5_wrong_versions.py`:

- **W1:** a fingerprint over the six named fields only.
- **W2:** an `approve` check that accepts any truthy value.
- **W3:** a check-then-mark ledger in two steps.

A test fails if a wrong version passes it.

**What a failure looks like.** Shreyash wrote this before the run, as his controlled-failure
prediction (D): *"I expect the agent might use the same approval twice if two copies run at the
same time."* That run is recorded in `CONTROLLED-FAILURE.md`.
