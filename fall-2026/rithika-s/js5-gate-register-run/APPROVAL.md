# APPROVAL.md: Job-Search Agent 5 approval gate

Written 2026-12-08, before any gate code. Persona: Priya Nair (FICTIONAL, from the
course Reallocation Engine). Operator and only approver: Rithika Sankar Rajeswari.

## 1. What a "yes" approves

A yes approves exactly this sentence: **"These specific postings, as they read in this
snapshot, are worth the operator's time to open and read in full before deciding by hand
whether to apply."** It never approves applying, emailing, messaging, logging in, or
sending anything. Those actions do not exist in the agent (see REGISTER.md, Never).

### The proposal

A proposal is one file, `out/js5/proposals/<proposal_id>.json`, written by the agent and
never edited by hand. It contains:

| Field | Meaning |
|---|---|
| `items` | Every posting the filter kept, each with `id`, `title`, `location`, `updated_at`, `absolute_url`, `content_sha256`, filter `score` and `fired` rules, and the gate's pre-screen result (section 4) |
| `scope` | `board: scaleai` (Greenhouse, the only allow-listed board for JS5); `source_raw` path and its SHA-256; `fetched_at`; `filter_version: 1.1`; `persona: priya-nair (fictional)` |
| `created_at` | When the proposal was built (UTC) |
| `expires_at` | `created_at` + 48 hours. Postings change daily, and an older yes describes a board that no longer exists |
| `fingerprint` | See section 2 |

First real proposal: built from `out/raw/20261206T213058Z-live_scaleai.json`. 7 of 160
postings kept by filter v1.1 (evidence/js5/board-scores-20261206.txt).

## 2. Fingerprint

`fingerprint = SHA-256` of the proposal serialized as canonical JSON (keys sorted,
separators `,` and `:`, UTF-8), with the `fingerprint` field itself left out.

Because every item carries `content_sha256` and `updated_at`, **changing one word of one
posting, its location, its update time, the scope, or the expiry changes the fingerprint.**
An approval stores the fingerprint it was given for. The gate recomputes the fingerprint
from the proposal file every time and compares. A mismatch means the approval does not
count (`STALE_FINGERPRINT`). A changed shortlist cannot ride on an old yes.

Demonstration (Step 3 controlled failure): a SEEDED day-3 snapshot in which one approved
posting's text and `updated_at` change. The old approval must be refused.

## 3. The approval predicate

An approval record (`out/js5/approvals/<fingerprint>.json`) holds: `fingerprint`,
`approver`, `approved_at`, per-item `decisions`, `reviewed_ids`, and a one-line `reason`
for every non-approve decision.

**An approval counts only if ALL of these hold when it is checked:**

1. `approver` is listed in `config/owners.json` under `approvers`.
2. The recorded `fingerprint` equals the fingerprint recomputed from the proposal file now.
3. Now is before the proposal's `expires_at`.
4. No revocation record exists for that fingerprint (`out/js5/revocations/`).
5. The pause file `config/PAUSE` does not exist.
6. Every item marked `approve` is in `reviewed_ids`, and `reviewed_ids` has at most
   5 entries (section 6).
7. Every item marked `approve` had pre-screen result `pass` (section 4). The gate refuses
   a human approve on an item whose pre-screen failed, unless the item is re-screened in a
   new proposal.

**It stops counting** when any of these becomes false: the proposal changes, it expires,
the approver revokes it, the pause file is created, or the approver is removed from
`config/owners.json`.

**Who may approve:** only `rithika-s`. Claude, the agent, Claude Code, and the tests can
never write an approval record for real use. Tests write approval records only inside
temporary folders.

## 4. Pre-screen: the gate's own checks before a human sees an item

| Check | Rule | Outcome if it fails |
|---|---|---|
| G1 live | The id is present in the scope's raw snapshot. When a live re-fetch is allowed, it is also present in a fresh board list from the allow-listed host | **REFUSE** (dead posting). If the live check could not run: **DEFER** |
| G2 location | Priya's profile (`data/profile.example.yml` lines 28-29: `current_location: Boston, MA`, `open_to_remote: true`). If any `;`-separated part of `location` contains "Boston, MA" or "Remote": pass. Otherwise, if any part is in the US (ends with a US state code or names "United States"): **ESCALATE**, because the profile does not say whether she would relocate and that is the candidate's decision. Otherwise: **REFUSE** | as stated in the rule |
| G3 authorization | Text contains "clearance" (the same word as filter rule R3, checked again here so the gate does not depend on the filter having run) | **REFUSE**. Priya's profile excludes clearance roles |
| G4 sponsorship | Profile line 11: `needs_sponsorship: true`. If the text says sponsorship is unavailable ("unable to sponsor", "not able to sponsor", "cannot sponsor", "will not sponsor", "no sponsorship", "without sponsorship"): **REFUSE**. If it mentions "sponsor", "visa" or "work authorization" any other way: **ESCALATE**. If it is silent: pass, but the item carries the flag `sponsorship_unstated` and the reviewer sees it | as stated in the rule |

**Changed before any code (2026-12-08):** the first draft of G3 also matched "citizenship". The probe (`evidence/js5/eval-candidates-20261206.txt`) found that word in all 15 candidates, including all 7 kept postings, and `evidence/js5/eeo-citizenship-context.txt` shows why: it comes from the employer's equal-opportunity sentence, not a requirement. That rule would have refused the whole shortlist, so it was removed. The same probe found 0 Boston, Massachusetts or remote postings on the Dec 6 Scale AI board, which is why the location rule had to be decided explicitly (see the correction below).

**Correction (2026-12-08, commit after dd8eeda7):** commit dd8eeda7 described G2 as an operator assumption and said the profile "states no location preference". That was wrong. The patch ran in the same paste as the profile fetch, before the profile was read. The profile (`evidence/js5/priya-location-prefs.txt`) states Boston, MA plus remote, and `needs_sponsorship: true`. G2 and G4 above now follow the profile. Consequence on the Dec 6 Scale AI proposal: all 7 kept postings are outside Boston and not remote, so all 7 ESCALATE and none can be approved.

**What the pre-screen does not check:** seniority or role level. The Dec 6 probe found
that filter v1.1 keeps "Machine Learning Research Intern (Summer 2027)" (4735665005) on
title keywords alone. No gate rule catches it. Catching it is left to the human review,
which is the point of having one. This gap is recorded in the evaluation set (section 7).

## 5. The four outcomes

| Outcome | Meaning | Who can produce it |
|---|---|---|
| **APPROVE** | Worth reading in full (section 1 sentence) | The approver only, and only on pre-screen `pass` items |
| **REFUSE** | No. A rule failed (dead, wrong location, clearance) or the reviewer judged it a non-fit | Pre-screen or approver |
| **DEFER** | Not yet: the live check could not run, or the item is over the attention budget. It moves to the next proposal, with a new fingerprint | Pre-screen, budget rule, or approver |
| **ESCALATE** | Needs someone other than the operator: a sponsorship or visa question for the candidate. Because Priya is fictional, an escalation is recorded and stops. It never becomes an approval | Pre-screen or approver |

## 6. Attention budget

**One review covers at most 5 postings.** That's a sitting in which each posting is
opened and read, not skimmed by title. Items are ordered by filter score (high first),
then `updated_at` (newest first), then id. Items 6 and beyond are marked **DEFER: over
attention budget** before the reviewer sees them, and the gate rejects any approval that
lists them. On the Dec 6 proposal (7 items), this defers 2 items.

## 7. Evaluation set (built to embarrass the proposal)

`eval/EVAL_SET.json` holds real postings from the Nov 10 and Dec 6 raw files, each with an
expected outcome **decided by Rithika** after reading the posting
(`evidence/js5/eval-candidates-20261206.txt` holds the facts each decision rests on).
It contains at least: one dead posting (4609736005), clearance-required roles (the
"Public Sector" ML roles), location mismatches (London and Kuwait roles), a fellowship,
a manager title, a sales role, the intern posting the filter wrongly kept, and genuine
fits. The run reports:

- **Skip rate** = (refuse + defer + escalate) / evaluated. The target is at least 50%.
  Full-board probe: 153/160 = 95.6% skipped by the filter alone.
- **Agreement:** for each item, the agent's outcome compared with Rithika's expected
  outcome. Every disagreement is listed by id, not just counted.

## 8. Tests written before the gate code (named)

T1 same proposal gives the same fingerprint · T2 one changed field per item gives a
different fingerprint · T3 an expired proposal refuses · T4 an approver not in owners
refuses · T5 the pause file refuses · T6 a revoked fingerprint refuses · T7 items past the
budget are DEFER and cannot be approved · T8 a dead posting is REFUSE · T9 a clearance
posting is REFUSE · T10 a sponsorship posting is ESCALATE · T11 approving an unreviewed
item refuses · T12 the independent verifier imports nothing from the gate package.

## 9. What this gate does not prove

It does not prove a posting is a good fit, that the employer is hiring, or that the
approver read carefully. It proves only that a yes was bound to one exact proposal, by a
listed person, within its time window, after rule checks that are recorded.

## 10. Interpretations fixed before code (2026-12-08)

Claude Code asked four questions before writing tests; these answers were decided by Rithika and
committed before any gate code.

1. **Budget and predicate 6.** Predicate 6 means: `reviewed_ids` is a subset of the in-budget items
   (the first 5 in section 6 order), and every item marked `approve` is in `reviewed_ids`. An
   approval that reviews or approves an over-budget item fails predicate 6, even if `reviewed_ids`
   has 5 or fewer entries.
2. **What "lists" means in section 6.** An over-budget item may appear in an approval only with
   decision DEFER. Any other decision on it, or its presence in `reviewed_ids`, fails predicate 6.
3. **G2 matching.** `pass_location_terms` and `us_names` match case-insensitively. US state codes
   match exactly, uppercase, as ", XX" at the end of a `;`-separated location part.
4. **G3 and G4 text.** Both search the title plus the body text, with HTML tags removed, entities
   unescaped, and everything lowercased, the same fields filter rule R3 checks.
5. **G2 word boundaries.** `us_names` and `pass_location_terms` match as whole words
   (case-insensitive, word boundaries on both sides), so "USA" does not match inside
   "Jerusalem" and "Remote" does not match inside a longer word.
6. **Reasons.** Predicate 6 also requires a non-empty reason for every refuse, defer and
   escalate decision. The CLI checks this too, but the gate does not rely on the CLI.
7. **Expiry boundary.** "Before expires_at" is strict: a check at exactly 48 h refuses.
8. **Reasons are stripped.** A reason that is empty after removing whitespace counts as
   missing and fails predicate 6.
9. **Malformed decisions.** A decision value other than approve, refuse, defer or escalate,
   or any decision on an id that is not in the proposal, fails predicate 6.
10. **What the CLI counts as reviewed.** `js5.approve` records ids given approve, refuse or
    escalate as `reviewed_ids`. A defer means "not read this sitting" and is not reviewed.
11. **Evaluation runs the whole pipeline.** `tools/run_eval.py` applies filter v1.1 first
    (a filter rejection is REFUSE, stage "filter"), then the pre-screen G1-G4 (stage
    "prescreen"). The first run, which skipped the filter, is kept as
    `evidence/js5/eval-run-*-prescreen-only.txt`.


## 11. Gaps found by the audit (2026-12-13, after the gate was built)

Recorded, not hidden, and not fixed in code before the deadline. Details in AUDIT.md.

1. **The gate trusts the stored proposal file** (finding 1). It checks the fingerprint, but never rebuilds the
   proposal from `source_raw`, so a hand-edited proposal written before approval is not detected.
2. **No live check exists** (finding 5). G1 means "the id is in the scope snapshot", not "the posting is live now",
   and nothing returns DEFER when a live check cannot run, because there is no live check. Section 4's wording
   described a plan that was not built.
3. **Expected outcomes in section 7 are mostly rule outputs** (finding 3). Ten were decided mechanically from
   section 4 and the seven ESCALATEs follow G2. My own judgments are the fit labels (`rithika_read_fit`), which
   the evaluation does not score.
4. **Rule changes do not void approvals** (finding 7). The fingerprint does not include `config/gate.json`.

## 12. What I found when I tried to fool my own agent

1. **A posting that only matches keywords got through the filter.** 4735665005 "Machine Learning Research Intern
   (Summer 2027)" scored 5 on title keywords and was kept (`evidence/js5/eval-candidates-20261206.txt`). Only the
   gate stops it (G2 ESCALATE, and over budget, so DEFER). The filter alone would have shortlisted an internship.
2. **An authorization rule that looks right would have refused everything.** "citizenship" is in all 160 Dec 6
   postings, because it is in the equal-opportunity sentence (`evidence/js5/eeo-citizenship-context.txt`). I dropped
   that rule before writing any code.
3. **A substring match fooled the location rule.** "USA" matches inside "Jerusalem", so a substring G2 would have
   escalated a non-US posting. Now it matches whole words only (section 10 item 5; test_s10_5).
4. **A board field claimed something false.** Ashby marks Hybrid roles `isRemote: true`. Trusting it would have shown
   45 "remote" roles on the OpenAI board; the strict probe found 0 (`evidence/js5/openai-strict-remote-probe-20261208.txt`).
5. **Running the pre-screen without the filter let a fellowship and a manager role through as ESCALATE**
   (`evidence/js5/eval-run-20261208T175309Z-prescreen-only.txt`). The full pipeline refuses them (section 10 item 11).
6. **What I could not make it do:** approve a real posting. The real board had 0 Boston or remote roles, so every
   approval shown is on SIMULATED or CONSTRUCTED data.
