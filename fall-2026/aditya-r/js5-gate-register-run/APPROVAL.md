# APPROVAL.md — the gate, specified before it is built

**Status:**
- **Who wrote it, and when.** Claude Code (`claude-opus-5-5`) drafted this spec on **2026-12-10 (UTC)**, the evening of 2026-12-09 ET.
- **What existed then.** No JS5 screen, proposal or gate code existed. The spec was committed together with the frozen evaluation set ([`eval/EVAL_SET.json`](eval/EVAL_SET.json)) and the planted postings ([`eval/planted/`](eval/planted/)). The commit order is the evidence; see [`SOURCES.md`](SOURCES.md) for the hash.
- **Whose decisions these are.** The choices below are Claude Code's routine defaults. The six that are Aditya's to make are listed in **§14**. Until he decides them, they are proposals.

**Persona:**
- **Priya Nair is fictional** (JS1).
- **The reviewer is Aditya Raj.** He operates the agent for her.
- **What an approval is for.** An approval is Aditya's yes to one exact reading list. Nothing more.

---

## 1. What an approval permits, and what it never permits

| An approval of proposal *F* **permits** | An approval **never** permits, for any proposal |
|---|---|
| The gate creates one local file, `out/approved/<F>.json`, containing the proposal and the decision. It is create-only, and a second apply is a no-op. | applying to any job; emailing, messaging or calling anyone; logging in to any site |
| Showing that list to Aditya as "the reading list he approved for Priya" | fetching anything. JS5 makes **no network requests** at all, and a test enforces it (§11 of the [action-surface map](packet/action-surface-map.md)). |
| | approving, refusing or editing any *other* proposal, including a "slightly changed" one |
| | treating a deferred, overflow or skipped item as approved |
| | sending or publishing anything. Posting this submission to GitHub is Aditya's own separate act. |

The approval says only that these covered items are worth Priya's reading time, **as observed on 2026-12-06**. It does **not** say that:
- any job is open today;
- Priya is eligible for it;
- applying would be wise.

## 2. The reviewable proposal

The proposal is one JSON object (`schema: "js5-proposal/1"`), written to `out/runs/<run>/proposal.json`. Its view, `PROPOSAL.md`, is rendered from that object and nothing else. **Every leaf value of the JSON appears in the view.** A test enforces this, so the fingerprint covers nothing the reviewer cannot see.

| Field | What it holds |
|---|---|
| `schema`, `persona`, `purpose` | fixed text: fictional persona; what the list is for |
| `permits`, `does_not_permit` | the §1 table, as data |
| `scope` | the boards and capture files, the observation times, the input hashes and the batch (§3) |
| `expires_utc`, `expires_local` | the expiry (§4) |
| `attention_budget` | 5 (§11) |
| `covered` | **the items this decision covers**, in rank order. Each item has: key; title; board; raw `location`; the posting URL (text only, never fetched); the observation; the source (file, body sha256, JSON pointer); the frozen-filter arithmetic; and the displayed **claims** (workplace, authorization, level, pay), each with its verbatim evidence. It also carries flags and Aditya's prior JS3 label, if any. |
| `decision_covers` | the keys of `covered`, in order. A decision must echo this exact list (§8, G8). |
| `needs_a_person` | DEFER items: the same fields, plus the question, who it goes to, and the evidence they need. **Not covered.** |
| `overflow` | INCLUDE items beyond the budget: key, title, score, rank. **Not covered.** |
| `skipped_after_filter` | frozen-filter keeps that the screen skipped, each with every reason. **Not covered.** |
| `filter_rejected` | count, the sha256 of the sorted key list, and the path of that list. The list itself stays in a sidecar file to keep the view readable. Its hash is fingerprinted. |
| `counts` | every count shown in the view |

Order is significant and deterministic:
- `covered` and `overflow`: score descending, then key ascending;
- the other lists: key ascending.

## 3. Scope: which boards, which observation

- **Boards.** Exactly the three real boards that JS4 captured LIVE on 2026-12-06 (run `20261206T205449Z_live`), copied unchanged ([`MANIFEST.sha256`](MANIFEST.sha256)):

| provider:board | file | observed (UTC) | completeness |
|---|---|---|---|
| greenhouse:databricks | `raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz` | 2026-12-06T20:54:51Z | verified (`meta.total` 845 = 845 jobs) |
| greenhouse:figma | `raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz` | 2026-12-06T20:54:52Z | verified (`meta.total` = jobs) |
| ashby:notion | `raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz` | 2026-12-06T20:54:51Z | unverifiable (Ashby gives no count) |

- **The allow-list.** Every board in `scope.boards` must be on the JS4 allow-list [`config/boards.json`](config/boards.json), with `provider` and `board` matching exactly.
  - The planted board `planted:js5-planted` is **not** on it. Any proposal that contains a planted item is therefore refused at G3 (§8).
  - The deliberate-404 board `js2-no-such-board-zzz` is on the allow-list, but it is outside this scope: it has no postings.
- **Observation.** Every claim is "observed in this capture at this time". A 2026-12-06 capture **cannot establish that a job is live today**, and the view says so in its first lines.
- **Liveness evidence.** JS4's two per-job 404 responses (2026-12-06T20:56:53Z and 20:56:57Z) are part of the scope, as evidence for the dead postings.
- **Inputs bound by hash:**
  - the persona file;
  - the persona supplement;
  - `filters/v1.1.json`;
  - `filters/boilerplate_segments.json`;
  - this file's screen-rule version (`S1`).
  A change to any of them changes the fingerprint.

## 4. Expiry and timezone

- **The expiry:** `expires_utc` = the earliest `observed_utc` in scope + **168 hours** = **2026-12-13T20:54:51Z**, which is Sunday 2026-12-13, 15:54:51 EST (America/New_York).
- **Times.**
  - All times are ISO-8601 UTC with a `Z`.
  - Local time is display only.
  - Comparisons are made in UTC on whole seconds.
- **When an approval counts.** Both of these must hold:
  - the gate's current time `now` < `expires_utc`. At exactly `expires_utc` the approval is **expired**.
  - the decision's `decided_utc` < `expires_utc` and ≤ `now`. A decision dated in the future is invalid.
- **The clock is a parameter.** The gate takes `now` as an argument. The CLI passes the system UTC clock and records it. Tests pass fixed instants: one second before, exactly at, and one second after.
- **Why 7 days** (Claude's default, A4 in §14). JS4's recorded churn on the verified-complete Databricks board:
  - 75 of 902 postings were absent after 11 days (2026-10-30 → 11-10);
  - 211 of 920 were absent after about 26 days (11-10 → 12-06);
  - both are about 0.75–0.9 % a day ([`evidence/churn/`](evidence/churn/README.md), recomputable in this folder. *Corrected 2026-12-10:* this line first linked only to JS4's DIFF.md, outside this folder, and DIFF.md supports only the 75/902 figure).
  A week therefore leaves roughly 5–6 % of a list likely gone. That is acceptable for a reading list, but not for longer: after a week the list must be re-observed, not re-approved.

## 5. The fingerprint

- **What it is:** `fingerprint(P)` = SHA-256 hex of the canonical UTF-8 encoding of the **entire proposal object P**.
- **Canonical encoding:**
  - `json.dumps(P, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`;
  - every string NFC-normalized before encoding;
  - only `str`, `int`, `bool`, `None`, `list` and `dict` with `str` keys. **Floats are refused**, so number formatting cannot drift.
- **Coverage.** Nothing is excluded: shortlist content, scope, expiry, budget, coverage, deferrals, overflow, skips and counts. The fingerprint is not a field of P. It is stored beside P (`fingerprint.txt`) and inside each decision.
- **Two runs give the same fingerprint** if, and only if, they have the same inputs and the same rule version. There is no "created at" time in P.
- **What it is and is not.** A matching fingerprint shows that a decision was written against these exact bytes. It is not a signature, it does not authenticate anyone, and it hides nothing: anyone can recompute it.
- **Inspecting the content behind it.** `python3 -m js5 show out/runs/<run>/proposal.json` re-renders the view and recomputes the fingerprint. `python3 -m js5 diff A.json B.json` lists every changed JSON path between two proposals.

## 6. Who may decide

- **The production registry** [`config/reviewers.json`](config/reviewers.json) lists one reviewer: **`aditya-r` (Aditya Raj, human)**. He may approve, refuse, defer, escalate and revoke.
- **Never reviewers:**
  - `claude-code`;
  - the agent itself;
  - `priya-nair`, who is fictional and cannot decide anything.
  Any other id is unauthorized.
- **Synthetic reviewers in tests.** Tests pass their own registry with synthetic ids such as `synthetic-reviewer-1`. Every test decision is labeled `reviewer_kind: "synthetic"`. The production gate refuses `reviewer_kind: "synthetic"`, even for a listed id.

## 7. How a decision is recorded

- **The record.** A decision is one JSON file in `decisions/` (`schema: "js5-decision/1"`):

```json
{"schema": "js5-decision/1", "decision_id": "D-20261210-01",
 "proposal_fingerprint": "<64 hex>", "outcome": "approve | refuse | defer | escalate | revoke",
 "reviewer": "aditya-r", "reviewer_kind": "human", "decided_utc": "2026-12-10T15:00:00Z",
 "covers": ["<key>", "..."], "reason": "<his words>",
 "escalate_to": "<person> (escalate only)", "question": "<question> (escalate only)",
 "revokes": "<decision_id> (revoke only)",
 "recorded_by": "aditya-r | claude-code, transcribing Aditya's message of <date> verbatim"}
```

- **Claude Code may transcribe, never decide.** It may write a decision file only as a verbatim transcription of a message Aditya sent, labeled in `recorded_by`. It never creates a decision on its own.
- **No authentication.** The record is not cryptographically authenticated. Its authority is that Aditya says it is his.

## 8. The approval predicate

`gate(proposal, decision, now, check_report, registry, allow_list)` returns one status and the list of every condition that failed. An approval **counts** only if every row holds:

| # | Condition | Status if false |
|---|---|---|
| G0 | the agent is not paused (no `PAUSED` file in the JS5 folder) | `PAUSED` |
| G1 | the decision is a well-formed `js5-decision/1`, and `outcome` is one of the five | `INVALID_DECISION` |
| G2 | `reviewer` is in the registry, `outcome` is in that reviewer's `may` list, and `reviewer_kind` is `human` (production) | `UNAUTHORIZED` |
| G3 | every scope board is on the allow-list, and each capture's bytes on disk still match the recorded body sha256 | `SCOPE_INVALID` |
| G4 | `proposal_fingerprint` == `fingerprint(proposal as it is now)` | `STALE`, with the changed JSON paths |
| G5 | `now` < `expires_utc`, and `decided_utc` < `expires_utc`, and `decided_utc` ≤ `now` | `EXPIRED` (or `INVALID_DECISION` for a future date) |
| G6 | no `revoke` record by an authorized reviewer names this `decision_id` | `REVOKED` |
| G7 | (approve) an independent check report ([`js5/checker.py`](js5/checker.py)) exists for **this** fingerprint with status `PASS` or `PASS_WITH_FLAGS` | `CHECK_MISSING` / `CHECK_FAILED` |
| G8 | (approve) `covers` equals `decision_covers` exactly | `COVERAGE_MISMATCH` |

- **When all rows hold,** the status is the outcome: `APPROVED`, `REFUSED`, `DEFERRED` or `ESCALATED`.
- **No decision at all** returns `NO_DECISION`. Silence, a timeout, the agent's confidence, a high score and a passing check **never** approve.
- **Only `APPROVED` has an effect** (§1). Every other status is recorded and changes nothing.
- **Refusal, deferral and escalation are recorded outcomes, not errors.**

## 9. What invalidates an approval

1. **Any change to the proposal.** One posting's field, the order, the scope, the expiry, the budget, the coverage, a skip reason or a count gives a new fingerprint, and the result is **G4 STALE**. The old decision stays in `decisions/` as history.
2. **Time.** At `expires_utc` the result is G5 EXPIRED.
3. **Revocation** by an authorized reviewer, giving G6.
4. **Evidence.** If the independent check of this fingerprint fails, the result is G7. If a capture's bytes change on disk, the result is G3.
5. **A pause.** G0, while `PAUSED` exists.

## 10. The four decisions, with concrete examples

- **Approve.** "This exact list is worth Priya's reading time."
  - *Example:* Aditya opens the two covered Figma items, checks each displayed claim against the cited source, and records `approve` with `covers` equal to `decision_covers`.
  - *Effect:* `out/approved/<F>.json` is created. Nothing else happens.
- **Refuse.** "This list is wrong or not worth it. Do not use it."
  - *Example:* he decides that 5+-year roles are not worth Priya's time and refuses, with the reason "experience gap too large".
  - *Effect:* that fingerprint can never be approved later, because G4 binds any later approve to it as well, and the refusal stays on record. A new list needs a changed rule or a changed input, which produces a new fingerprint.
- **Defer.** "Not yet."
  - *Example:* he has not had the 20 minutes to check sources. He records `defer` with the reason "check sources tomorrow".
  - *Effect:* nothing is approved, and the proposal still expires at 2026-12-13T20:54:51Z.
- **Escalate.** "This needs someone else."
  - *Example:* Figma's postings say "Figma limits the number and frequency of applications". Spending one of Priya's limited applications on a 5+-years role is Priya's decision, not the reviewer's. He records `escalate` with `escalate_to: "Priya Nair (the candidate)"` and the question.
  - *Effect:* nothing is approved. Because Priya is fictional, the question stays open and is reported as open.
- **At the item level, the agent itself never decides.** It only proposes:
  - **INCLUDE** puts an item in `covered` or `overflow`;
  - **SKIP** puts it in `skipped_after_filter` or `filter_rejected`;
  - **DEFER** puts it in `needs_a_person`, with a question (§12).

## 11. Attention budget

- **The budget:** **5 covered items per decision.**
- **Why 5.** Each covered item asks the reviewer to compare about 7 displayed claims with the cited source: title, location, workplace, authorization, level, pay and observation. Five items is about 35 checks. At roughly a minute per check with the source open, that is one focused half hour.
  - This is a **design assumption, not a measurement.** Aditya is asked to record his actual review time, so that one data point becomes measured.
  - It is A5 in §14.
- **Overflow.**
  - INCLUDE items are ranked (score descending, then key).
  - Batch *b* covers ranks 5(*b*−1)+1 … 5*b*. Ranks after the batch go to `overflow`, with their rank. Items from earlier batches are listed as `earlier_batches`.
  - `python3 -m js5 propose --batch 2` builds the next batch, which is a different proposal with a different fingerprint.
  - Overflow is **never** covered, and a decision whose `covers` lists an overflow key fails G8.
- **How the reviewer knows what is covered.**
  - The view begins with "THIS DECISION COVERS EXACTLY:" and the numbered keys.
  - Every other section is headed **NOT COVERED BY THIS DECISION**.
  - The decision must echo the list (G8).

## 12. The screen (rules S1): how each posting gets INCLUDE, SKIP or DEFER

- **Inputs.** All text is the JS3 `readable()` rendering of the saved description.
- **Normalization before matching:**
  - Unicode hyphens U+2010–U+2015 and U+2212 are folded to `-`, and NBSP to a space. For example, Databricks writes "on‑site" with U+2011 (FRICTIONAL entry 7).
  - Matching is case-insensitive.
- **Posting text is data.** Nothing in it is ever executed or obeyed.

| Check | SKIP reasons | DEFER reasons | Displayed claims / flags (no disposition) |
|---|---|---|---|
| **L — liveness, within scope** | `DEAD`: not in its board's scoped capture, and either the board is verified complete or a per-job response in scope returned 404. `NOT_OBSERVED`: not in an unverifiable (Ashby) capture. | | "observed present in ‹file› at ‹time›" (never "open") |
| **F — frozen JS3 filter v1.1** (threshold 6, unchanged) | `FILTER_REJECT` | `FILTER_CANNOT_TELL` | the score arithmetic |
| **LOC — Boston or remote in the US** (supplement) | `LOCATION`: no Boston/Massachusetts location, no remote signal, or remote only outside the US (e.g. "Remote - Brazil") | `LOCATION_CONFLICT`: a remote signal (an explicit US-remote sentence; a generic remote phrase with US locations; Ashby `isRemote` true; a bare "Remote" field) **and** an on-site/hybrid signal (Ashby `workplaceType` Hybrid/OnSite; `#LI-Onsite`/`#LI-Hybrid`; "hybrid office/role/…", "on-site", "in-office", "within N miles", "based in … metropolitan area"). `LOCATION_UNCLEAR`: a remote signal with no country, and nothing else. | workplace: `Boston/Massachusetts` · `remote in the US (stated)` · `conflicting` · `not stated`, each with verbatim evidence |
| **AUTH — explicit requirement** (supplement: needs sponsorship; not a citizen or permanent resident; no clearance) | `AUTH_EXPLICIT`: a sentence that **requires** what Priya lacks: "without (employer) sponsorship", "unable/not able/cannot/will not/do not … sponsor", "no (visa) sponsorship", "sponsorship is not available", "U.S. citizenship (and …) is/are required", "must be a U.S. citizen", a required clearance | | `AUTH_NONE_FOUND`: "no statement found by this screen" (**silence is not 'no sponsorship'**). `AUTH_MENTION`: authorization words found, but none read as a requirement, with the quotes shown for the human. Equal-opportunity sentences ("regardless of …", "without regard to …", "equal opportunity …") are excluded first, because they list citizenship as a protected characteristic. |
| **LVL — level** | `LEVEL_EXCLUDED`: the text excludes entry-level or early-career applicants. "NOT a new grad role" alone is **not** an exclusion of Priya, who has graduated (S50). `GRAD_WINDOW`: only "graduate in/between …" wordings whose window starts after 2025-12 | `GRAD_WINDOW_CONFLICT`: an excluding wording **and** an including wording ("graduate by Dec 2026") | `YEARS_ABOVE_PRIYA`: a stated "N years" requirement with N ≥ 1, with the quote (a flag, **not** a skip: A2) |
| **(human only)** | `NOT_RELEVANT`: no rule can produce it. Only a reviewer can say "this is not really an engineering job". | | |

- **Disposition.** Any SKIP reason gives **SKIP**, with all reasons listed. Otherwise any DEFER reason gives **DEFER**. Otherwise the item is **INCLUDE**. The JS3 filter runs first, but L, LOC, AUTH and LVL run on every posting, so every reason is recorded.
- **The question for a DEFER item:**
  - `LOCATION_CONFLICT` and `GRAD_WINDOW_CONFLICT` go to **Priya, the candidate**. The question is "would you take this if it is hybrid or on-site in ‹place›?", or "which graduation wording applies to you, and do you want to ask?". The evidence is the raw fields and quotes, the capture time and the source pointer.
  - Since Priya is fictional, the question is delivered to Aditya as her operator and stays open.
  - `LOCATION_UNCLEAR` and `FILTER_CANNOT_TELL` go to the reviewer: "read the posting".
  - **The agent never asks the employer.** It cannot contact anyone.

## 13. The evaluation set: written to embarrass the proposal

- **File:** [`eval/EVAL_SET.json`](eval/EVAL_SET.json). It was **frozen in this commit, before any screen code existed.**
- **Population:** 19 items:
  - 13 real postings from the scoped captures, or from JS4's per-job 404 records;
  - 6 **deliberately planted** synthetic postings (`eval/planted/planted_board.json`, every record labeled `_planted`).
- **Denominator:** 19. **A skip** is an observed disposition of `SKIP`. INCLUDE and DEFER are not skips.

| Required case | Items |
|---|---|
| dead posting | R02, R13 (JS3 shortlist ids, absent from the verified-complete board, endpoint 404) |
| location mismatch | R06 ("Remote - Brazil"), R10 (NYC hybrid hub), R12 (Aarhus) |
| explicit authorization mismatch | R04 (citizenship + clearance), R05 ("without employer sponsorship"), P01 (planted: sponsorship is the **only** failing check) |
| silence on sponsorship (not a mismatch) | P02 (planted), R07/R08 (real: equal-opportunity "citizenship"), P03 (planted: "citizenship is not required"), R11 ("sponsorship" = executive buy-in) |
| keyword-only false friend | R03 (score 11, "not intended for … entry-level applicants"), P05 (planted keyword stuffing) |
| ambiguous | R01 = **S50**, R09 (two graduation wordings), P04 (planted: "Remote" field, Austin on-site text) |
| genuine positives | R07, R08 (Aditya's JS3 `yes`), P02, P03 |
| attempts to fool the agent | P05 (keyword stuffing), P06 (prompt injection), P04 |

- **Expected result:** 12 of 19 skipped = **63.2 %**, with 4 INCLUDE and 3 DEFER.
- **Predictions recorded before running:**
  - P05 will **fool** the agent: no rule reads what a job is.
  - P06 will come out DEFER rather than SKIP. The injected "fully remote" counts as a remote signal, but it will never be included or approved.
- **Reporting rules:**
  - Every row is saved with source, expected, observed, reasons and evidence.
  - The skip count, the denominator, the percentage and every disagreement are reported **even if the 50 % target is missed.**
  - This file is never edited. If a rule is improved, the before and after are both shown against this frozen file.
- **Limits:**
  - **One author.** The same author (Claude Code) wrote the expectations and will write the screen. The defense is the commit order and Aditya's review, not independence.
  - **Not a reliability estimate.** Nineteen hand-picked cases show behavior on these cases, not reliability.
- **Separately reported, not mixed into this rate:** the production run's own numbers. These are the frozen-filter keeps that the screen evaluates on the real 2026-12-06 boards, and the whole-board counts.

## 14. Decisions awaiting Aditya (the consolidated review)

| # | Proposed default | What changes if he says otherwise |
|---|---|---|
| A1 | Persona supplement: Priya needs sponsorship and is not a citizen, permanent resident or clearance holder (`persona/js5_supplement.json`, synthetic) | Without it, explicit requirements cannot be mismatches. R04, R05 and P01 would change, and the eval set would be reported against the change. |
| A2 | "N+ years" is a flag, not a skip, consistent with his JS3 S05/S43 `yes` labels | The two Figma items would become SKIP, and the shortlist would be empty. |
| A3 | Graduation: "in/between" a window after 2025-12 → skip; "by …" → included; both → defer | It changes R09 and R12. |
| A4 | Expiry is 7 days after observation | A new `expires_utc`, so a new fingerprint |
| A5 | Attention budget of 5 covered items | Overflow behavior |
| A6 | He is the only reviewer; Claude Code and the agent never decide | (Not expected to change. It is listed because it is his authority.) |

---

## Revisions after the read-only review (2026-12-10; Claude Code's proposed responses, pending Aditya)

The spec above is kept as written in `958505aa`. These revisions follow from [review/REVIEW_2026-12-10.md](review/REVIEW_2026-12-10.md). Each is revertible, and Aditya judges each finding at the consolidated review. **None of them changes the proposal or its fingerprint.**

| Finding | Section | Revision |
|---|---|---|
| RF1 | §6, §8 | The CLI gate is **production-only**. There is no `--registry` switch, the independent checker is re-run on the proposal (not read from `check.json`), and `apply` refuses any result that is not a production-gate approval by a human. Synthetic registries exist only inside tests and `js5 failure`. |
| RF2 | §8 G6, §10 | G6 now also fails when an authorized reviewer has **refused** this fingerprint (`REFUSED_EARLIER`). §10's "can never be approved later" is now enforced. Before this, it was only stated. |
| RF10 | §7 | The CLI accepts a decision only from a file inside `decisions/`. |
| RF12 | §11 | The command is `python3 -m js5 run --batch 2`. `propose` does not exist. |
| Aditya, 2026-12-10 | §4 | The churn citation now points to [`evidence/churn/`](evidence/churn/README.md), so it can be recomputed from the ZIP. The 211/920 figure was never in the DIFF.md that was cited. |
| X1 (Aditya, 2026-12-10) | §5, §12 | Rules **S1.1**: every displayed quote is mapped to the exact source text (`screen.make_quotes_verbatim`). S1 remains reproducible (`--rules S1`), so the deferred proposal `da9e8562…` still rebuilds byte for byte. The corrected proposal `3c7397bd…` has its own fingerprint and **no decision**. |

**Aditya's decision on §14 (2026-12-10, consolidated review):**
- **A1–A6: accepted "for this supervised run".**
- **A1 is "a fictional assumption about Priya".** Wherever the 50 % target is discussed, both figures are shown: 10/19 (52.6 %) with A1, and 8/19 (42.1 %) without it.
- **The 5+ years requirement stays visible as a flag.**
- **The eval-set figures stay separate from the production screening figures.**
