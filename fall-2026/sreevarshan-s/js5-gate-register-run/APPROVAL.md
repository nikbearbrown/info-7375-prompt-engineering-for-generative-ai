# APPROVAL.md — Job-Search Agent 5: The Gate, the Register, and the Supervised Run

- **Version:** 0.7
- **Review status:** the author approved **v0.2** on 2026-12-07 as the implementation specification (their statement; recorded, not verified by Claude). That is **not** an approval of any proposal, shortlist or posting. **v0.3** is a small revision applying three further decisions by the author (Section 13, D1–D3); v0.3 is PENDING the author's review. **v0.4** adds implementation clarifications only (Section 14), written by Claude before the gate code under the author's 2026-12-07 instruction to implement the offline phases; v0.4 is PENDING the author's review. **v0.5** (Section 14, C16–C21) records fixes made by Claude after its own critical review (`packet/audit-note.md`), and is PENDING the author's review. **v0.6** (C22–C24, D4) applies the author's NARROW decision of 2026-12-08: production records never authorize (rule 16, fail closed), negated or hedged text is not a requirement, and missing Greenhouse text stays unverified; PENDING the author's review. **v0.7** (C25, D5) records the author's policy decisions of 2026-12-08: rule 16 stays enabled; generic work-authorization wording is unverified, not a skip; no Greenhouse requests now; NARROW and SIGN_OFF withheld are kept. PENDING the author's review. Nothing in this file approves anything.
- **What this file is:** a specification of how a proposal may be approved. It is **not** an approval, and it does not approve any proposal, posting or action.
- **No real proposal has been approved.** No production proposal has been written: the real offline runs proposed nothing (stale evidence). TEST proposals exist only in `output/demo/`, `output/controlled_failure/` and temporary test folders. No real approval record exists. (Until 2026-12-07 this line read "No proposal exists yet", which became false once the demonstrations ran.)
- **Drafted by:** Claude (Claude Code). v0.1 (commit 413e6dc, 2026-12-07) was drafted by Claude at the author's direction. v0.2 (commit 69b6e61, 2026-12-07) is Claude's revision of v0.1 to apply decisions the author supplied on 2026-12-07 (Section 13). v0.3 (2026-12-07) is Claude's revision of v0.2 to apply decisions D1–D3. Those decisions are recorded as the author's decisions; they are not evidence that the author inspected each underlying source file.
- **Candidate:** Priya Nair, a **fictional** persona (JS1 `persona/`, copied into JS2 and JS3). All posting data is public job-board data already saved by JS2 on 2026-11-06 from the public Greenhouse and Lever APIs.

---

## 0. Starting evidence (verified by Claude from files on 2026-12-07)

These are the only inputs a JS5 proposal may be built from, until a new liveness run is approved (Section 1.5). Hashes were computed by Claude on 2026-12-07 and match `eng_job_4/inputs/MANIFEST.json`.

| Evidence | File | sha256 | Time |
|---|---|---|---|
| 47 passed postings (of 1779) | JS4 `inputs/js3/filter_results_passed.json` (subset of JS3 `output/filter_results.json`, d29347de…) | f4551960…0bf0c | JS3, 2026-11-24 |
| Claim labels (`my_label`), 9 claims × 47 postings | JS3 `output/shortlist_packet.json` | 2dcc7b38…ccc27c | packet status, as recorded by JS3: reviewed by the author 2026-11-24 (not verified in JS5) |
| JS3 scorer (60/20/20, hand-set according to JS3's record) | JS4 `inputs/js3/scorer.py` = JS3 `js3/scorer.py` | 6f069bc7…dffee | — |
| Raw postings: Databricks (Greenhouse) | JS4 `inputs/js2_raw/20261106T191045895303Z-greenhouse-databricks.json` | 4ae5c5d5…0ce5 | fetched 2026-11-06T19:10:45Z |
| Raw postings: Stripe (Greenhouse) | JS4 `inputs/js2_raw/20261106T191046089299Z-greenhouse-stripe.json` | 7bf2ff42…ea87 | fetched 2026-11-06T19:10:46Z |
| Raw postings: Spotify (Lever) | JS4 `inputs/js2_raw/20261106T191046946413Z-lever-spotify.json` | 0df5fc23…fc80 | fetched 2026-11-06T19:10:46Z |
| Liveness, 47 checks: 35 live, 12 gone, 0 error | JS4 `output/liveness_results.json` | 28cb4a75…c0987b5 | run started 2026-11-30T16:59:42Z, finished 16:59:55Z |
| Memory version 1 (run_1) | JS4 `output/memory_v1.json` | daa660e1…fc003d | 2026-11-30 |

Full hashes are recorded in the bundle manifest that JS5 will build (Section 12). The liveness evidence is **older than 72 hours** on the date of this draft, so under Section 1.5 it cannot support any approval.

Known defects carried in from JS4, verified by Claude from files:

- JS4 `worker_b`'s seniority words are `senior, staff, principal, lead, head, director, manager`. "Sr." is missing, so databricks 8716192002 "Sr. Developer Advocate, AI and Machine Learning" and 8784103002 "Sr. Specialist Solutions Architect -AI&ML Engineer" were flagged `entry_level_candidate`. Six internships were flagged the same way. JS5 must not use `entry_level_candidate` as evidence, and must test "Sr." and internship titles explicitly (Section 7.2).
- JS3's scorer gives 100 to every Spotify posting and 60 to every Greenhouse posting, because Greenhouse descriptions were not fetched. The score is a board split, not a fit ranking. It may order a review queue; it is never approval evidence.
- `offers_sponsorship` is `insufficient` for all 47 postings, and `no_clearance` is `insufficient` for all 47. The candidate needs sponsorship (profile: `needs_sponsorship: true`, F-1 OPT).

---

## 1. Proposal scope

### 1.1 Boards

Exactly three, all public read-only ATS boards already used in JS2–JS4:

| Board | ATS | Description text available |
|---|---|---|
| databricks | Greenhouse | No |
| stripe | Greenhouse | No |
| spotify | Lever | Yes |

A proposal naming any other board is invalid.

### 1.2 Posting IDs

A proposal may name only postings that are among the 47 in the source snapshot, identified by the exact pair `(board, id)`. Every check, flag, outcome and approval refers to `(board, id)`, never to a title. IDs are strings: Greenhouse integers are written in decimal with no leading zeros (`"8243617"`); Lever ids are lowercase UUIDs. A posting outside the 47, or a duplicate `(board, id)`, makes the proposal invalid.

### 1.3 Source snapshot

Every proposal names the sha256 of each evidence file it was built from (Section 0, or a newer approved liveness file) and the liveness run's `started_at`. If any named file's hash on disk differs when the proposal is checked, the proposal is invalid.

### 1.4 Proposed actions

The only action a proposal may contain, per posting:

| Action | Effect | Network | External |
|---|---|---|---|
| `shortlist_for_manual_review` | Writes the posting (board, id, title, URL, evidence labels, flags) to a local file `output/approved_shortlist.json` inside eng_job_5 | None | None |

There is no apply, email, message, draft-send, login or form-submit action (Section 9). A shortlist entry is a pointer for the human to look at. It is not a claim that the candidate is eligible, authorized to work, or will be sponsored (Section 2.4).

Postings that are not proposed are recorded as skips, deferrals or escalations (Section 5); those records are not actions.

### 1.5 Expiry and evidence freshness

- **Evidence age limit:** 72 hours. Evidence is fresh at time *t* if `t − liveness.started_at ≤ 72h`.
- **At build time:** the gate checks freshness at the moment it builds the proposal. A posting whose outcome depends on liveness (it passes every content check) is `defer` with reason `stale_evidence` if the evidence is not fresh. This applies whether the stale evidence says `live` or `gone`, because a stale `gone` may since have been reposted and a stale `live` may since have been removed.
- **Proposal life:** a proposal expires at `created_at + 24h`, or when its evidence stops being fresh, whichever is earlier. This time is written into the proposal as `expires_at` and is covered by the fingerprint.
- **At approval and execution time:** the supervised run re-checks freshness and `expires_at`. Stale evidence or an expired proposal is never a valid approval; it is `refused_by_gate` (Section 2.3, rules 3 and 13).
- **No stale approval path:** there is no option, flag or environment variable that relaxes the 72-hour or 24-hour limits.
- **Current evidence:** the 2026-11-30T16:59:42Z liveness run is stale on 2026-12-07. Run against it with the real clock, the gate proposes nothing (predicted counts in Section 8.4). A real proposal needs a new liveness run first. That run is a live network request; it is made only after the author explicitly approves it, and its output becomes a new bundled evidence file with its own sha256.
- **Proposal with no postings:** if no posting reaches `propose`, the gate writes no proposal file and the run report says "nothing proposed". There is nothing to approve.

All times are UTC, ISO-8601, second precision, written with a `Z` suffix. Tests use fixed clocks (Section 7.3).

---

## 2. Approval predicate

A proposal is **approved** only if every condition below holds. If any one fails, the approval is invalid and nothing is executed.

### 2.1 Who may approve

- **A1.** The only authorized approver is the human author, Sreevarshan Sathiyamurthy, reviewing on behalf of the fictional candidate. `approvers` in every proposal is exactly `["Sreevarshan Sathiyamurthy"]` and is covered by the fingerprint.
- **A2.** Claude, any AI model, any test fixture, any script and the agent itself may never approve. They may **recommend**: the gate writes a per-posting `recommendation` field labelled "agent recommendation, not an approval". A recommendation is never read as a decision by the supervised run.
- **A3.** A real approval is entered by the author through the approval CLI on an interactive terminal (Section 10). A record not produced that way is invalid in a real run.

### 2.2 Evidence each posting is checked against

Labels are the `my_label` values from JS3's shortlist packet (bundled per Section 12). Liveness is from the liveness file named in the proposal. Title rules use the normalized title (Section 3.2 rule 6).

**Title rules** (whole word, case-insensitive, after normalization):

- **Seniority rule:** matches any of `senior`, `sr`, `staff`, `principal`, `lead`, `head`, `director`, `manager`, `distinguished`. "Sr." and "SR" match. Words that merely contain these letters do not ("Srinivasan", "Leading", "Headless").
- **Internship rule:** matches `intern`, `interns`, or `internship`. "Internal" and "International" do not match.
- **Co-op rule** (D3): matches `co-op`, `co op` or `coop` as a whole word, i.e. the regular expression `\bco[- ]?op\b`, case-insensitive. "Cooperative", "Co-operative", "Co-Operations", "Cooper" and "Scoop" do not match. Explicitly labelled co-op positions are outside the current full-time search.

Checks are evaluated **in this order**; the record names the first failing check and lists every failing check.

| Order | # | Check | Passes when | Fails → |
|---|---|---|---|---|
| 1 | E3 | Role | `role_type` is `supported` | skip `keyword_only_role` |
| 2 | E4 | US location | `us_location` is not `contradicted` | skip `location_mismatch` |
| 3 | E9 | Rule/label agreement | not (seniority rule matches and `early_career_level` is `supported`), and not (internship or co-op rule matches and `regular_role` is `supported`) | escalate `evidence_conflict` |
| 4 | E5 | Level | seniority rule does not match, and `early_career_level` is not `contradicted` | skip `senior_role` |
| 5 | E6 | Regular role | internship rule does not match, and `regular_role` is not `contradicted` | skip `internship` |
| 5b | E6b | Not a co-op (D3) | co-op rule does not match | skip `coop_role` |
| 6 | E7 | Sponsorship | `offers_sponsorship` is not `contradicted`, and no posting text states an explicitly incompatible requirement ("without sponsorship", refusal to sponsor, or citizenship). Since v0.7 (D5, C25) generic wording such as "must be authorized to work" is not a conflict: it leaves sponsorship unverified, for human review | skip `sponsorship_conflict` |
| 7 | E8 | Clearance (D1) | `no_clearance` is not `contradicted`, and no posting text requires an active security clearance or the citizenship needed for one, which the candidate (F-1 OPT) cannot hold | skip `clearance_required` (hard skip, never a flag) |
| 8 | E4b | US location known | `us_location` is `supported` | escalate `location_unknown` |
| 9 | E2 | Freshness | liveness evidence is fresh at build time (1.5) | defer `stale_evidence` |
| 10 | E1 | Liveness | status for this exact `(board, id)` is `live` | skip `gone`; escalate `liveness_error` if `error` or `unchecked` |
| 11 | E10 | Same-title twin | — (never fails) | adds the warning flag `gone_twin` if another posting on the same board has the same normalized title and liveness `gone` |

Flags on a posting that reaches `propose`:

| Flag | Added when | Meaning |
|---|---|---|
| `sponsorship_unverified` | `offers_sponsorship` is `insufficient` | No evidence either way. Not a claim that sponsorship is offered or that the candidate is authorized |
| `clearance_unverified` | `no_clearance` is `insufficient` | No evidence either way. A warning that requires the reviewer's acknowledgement (D1) |
| `gone_twin` | E10 | A different posting with the same title is gone. This posting is judged on its own `(board, id)`; the warning does not reject it, and the two postings are never treated as identical. Requires the reviewer's acknowledgement (D2) |

The reviewer must acknowledge each flag on each posting by name (Section 10). The JS3 score, JS4's `entry_level_candidate` flag and any worker note are **not** evidence for any check.

### 2.3 What makes an approval invalid

Any of:

1. The fingerprint in the approval record differs from the fingerprint recomputed from the proposal file on disk.
2. Any source file named in the proposal has a different sha256 on disk.
3. The approval is recorded at or after `expires_at`, or before the proposal's `created_at`; or the supervised run starts at or after `expires_at`.
4. The reviewer is not exactly the one name in `approvers`, or is an AI, script, fixture or empty (A1, A2).
5. The record was not produced by the approval CLI on an interactive terminal, in a real run (A3).
6. The record is marked `fixture: true` and the run is not a test run.
7. The proposal contains more than 10 postings (Section 6).
8. A proposed posting does not reach `propose` when re-checked at execution time.
9. A flag on a proposed posting is not listed in the record's `acknowledged_flags` for that `(board, id)`.
10. A second approval record exists for the same fingerprint with a different decision.
11. The decision field is anything other than the four values in Section 5.2.
12. The record's copies of `expires_at`, `source_snapshot` and the list of `(board, id)` (shown to the reviewer and written into the record) differ from the proposal's.
13. The liveness evidence is not fresh (1.5) at the time the supervised run starts.

Rules 0, 14 and 15 are added in Section 14 (C4, C5, C7). Rule 16 (C22, v0.6) is added under the author's NARROW decision:

16. The record is a production record. Its human authorship cannot be established by this code (review finding R1), so a production record never authorizes any action. This is a fail-closed refusal; it is **not** human authentication, and it does not make a TEST record into one.

The supervised run checks all of them before it writes anything, and writes nothing except the audit line if any fails.

### 2.4 Eligibility claims

- Being proposed, approved or shortlisted is **not** a claim that the candidate is eligible for the role, authorized to work, or will be sponsored.
- No output file or report may describe a posting as "eligible", "sponsorship available" or "authorized" unless the matching label is `supported` by quoted posting text. With the current data no posting meets that bar.
- An explicit sponsorship conflict (E7) is a skip, never a flag.

---

## 3. Fingerprint

The fingerprint binds an approval to one exact proposal: its scope, evidence and expiry.

```
fingerprint = sha256( b"js5-proposal-v1\n" + canonical_bytes(proposal) ).hexdigest()
```

The prefix `js5-proposal-v1\n` keeps a proposal hash from ever equalling the hash of some other JSON file.

### 3.1 What is hashed

The proposal object, with these top-level fields only:

`schema_version`, `spec_version` (this file's version), `spec_sha256` (sha256 of APPROVAL.md at build time), `candidate_ref` (`"priya-nair-fictional"`; no personal details), `approvers`, `created_at`, `expires_at`, `source_snapshot` (file → sha256, plus liveness `started_at`), `postings` (each: `board`, `ats`, `id`, `title`, `url`, `action`, `evidence` (check results and the labels used), `flags`, `queue_position`), and `attention_budget` (10).

Not hashed: the `fingerprint` field itself, `recommendation` fields, and any field whose name starts with `_` (comments). Approval records are separate files and are never part of the proposal.

### 3.2 Canonical serialization

1. JSON, UTF-8, no BOM.
2. Object keys sorted by Unicode code point, at every level.
3. Separators `,` and `:` with no spaces; no trailing newline.
4. Non-ASCII written as UTF-8, not `\u` escapes (`ensure_ascii=False`).
5. Strings Unicode-NFC normalized.
6. Titles: internal whitespace collapsed to single spaces and trimmed (so JS2's `"Staff Data Scientist "` and `" Staff Data Scientist - Trust and Safety"` hash the same as their trimmed forms). Case is kept.
7. IDs are strings (1.2). The canonicalizer refuses a non-string id.
8. Postings sorted by `(board, id)`; action and flag lists sorted; `approvers` sorted.
9. Times as `YYYY-MM-DDTHH:MM:SSZ`; any other form is refused, not converted.
10. No floats anywhere; counts and budgets are integers. A float makes canonicalization fail.
11. `null`, `true`, `false` as JSON literals; missing and `null` are different and both hash.

A golden test vector (a fixed proposal and its expected hex digest) will be committed with the code, so any change to these rules shows up as a failing test.

---

## 4. Changed proposal

An approval covers one fingerprint, not a list of titles. Changing any hashed field, even one posting, gives a new fingerprint, and the old approval no longer matches anything.

Example from the real data: stripe 8243617 and stripe 7983456 are both titled "Machine Learning Engineer, Radar". 8243617 is `live`; 7983456 is `gone`. A proposal that swaps one id for the other looks the same to a reviewer reading titles, but its fingerprint changes. The supervised run recomputes the fingerprint from the proposal on disk, finds that it does not match the approval record, and refuses the **whole** batch (no partial execution). It records both fingerprints in the audit log.

Rules:

- Adding, removing or reordering postings, changing any id, title, URL, label, flag, action, expiry, approver or source hash: new fingerprint, previous approval invalid.
- Cosmetic whitespace in titles (3.2 rule 6) does not change the fingerprint; this is deliberate and tested.
- The agent never edits a proposal after it is fingerprinted. A changed proposal is a new proposal, with a new `created_at`, and needs a new review.
- An approval is never "carried over" to a new fingerprint, even if the change looks harmless.

### 4.1 Controlled failure (chosen by the author: changed-proposal fingerprint failure)

- **What it shows:** replacing one posting with a different posting id, with the same title, invalidates the original approval.
- **Order:** the prediction and the independent verification method are written in `CONTROLLED_FAILURE.md` and committed **before** the trigger script is first run. The outcome is added afterwards in a separate section, without editing the prediction.
- **Approval records used:** test approval records only, written by the trigger into a temporary folder, marked `fixture: true`, reviewer `TEST-FIXTURE-NOT-A-HUMAN`, and run in test mode. No real approval record is created or simulated.
- **Independent verification method:** a separate script that does not import the JS5 fingerprint or gate code recomputes both fingerprints from the two proposal files with `hashlib` and `json` under the rules in 3.2, and compares the output folder's sha256 before and after the run and the new audit line. The prediction file states the exact expected values to compare.

---

## 5. Outcomes

There are two levels: the **gate** decides each posting before review, and the **reviewer** decides each proposal.

### 5.1 Per-posting gate outcomes (before review)

| Outcome | Testable condition |
|---|---|
| `propose` | Reaches the end of the check order in 2.2 with liveness `live` and fresh evidence, and is within the attention budget. Flags allowed |
| `skip` | Fails E3, E4, E5, E6, E6b, E7, E8 or E1 (`gone`) |
| `defer` | `stale_evidence` (E2), or passes every check but is beyond the 10-posting budget (`deferred_attention_budget`) |
| `escalate` | `evidence_conflict` (E9), `location_unknown` (E4b), or `liveness_error` (E1); goes to the reviewer as a question, never into the proposal |

Each posting gets exactly one outcome. The four counts sum to the number of postings evaluated.

### 5.2 Proposal-level decisions (by the human reviewer)

| Decision | Testable condition | Effect |
|---|---|---|
| `approve` | Valid record (Section 2.3 all pass), decision `approve` | The supervised run writes each proposed posting to `output/approved_shortlist.json` and an audit entry; nothing else |
| `refuse` | Valid record, decision `refuse`; **or** any invalidity in 2.3 at execution time (recorded as `refused_by_gate` with the failing rule numbers) | Nothing written except the audit entry |
| `defer` | Valid record, decision `defer`; **or** no approval record exists when the run starts | Nothing written except the audit entry; the proposal expires normally |
| `escalate` | Valid record, decision `escalate`, with a free-text question | Nothing written except the audit entry; a new proposal is required after the question is resolved |

No record means `defer`, never `approve`. The default is to do nothing.

---

## 6. Review attention budget

- At most **10 postings** per proposal, and one proposal per review session.
- Postings that reach `propose` are queued in a fixed order: JS3 score descending (used only for ordering), then `board` in `databricks, stripe, spotify` order, then `id`. The order is recorded as `queue_position`.
- Positions 1–10 are proposed. Positions 11+ are `defer` with reason `deferred_attention_budget`. They go into a later proposal, which gets its own fingerprint and review.
- Escalations do not count toward the 10, but are listed for the reviewer separately and capped at 10 per session as well; extras are deferred.
- With the current data, fewer than 10 postings are expected to reach `propose`, so the limit will be exercised by a test fixture, not by the real run. The report must say so.

---

## 7. Evaluation set

### 7.1 Posting-level cases (counted for the evaluation-set skip rate)

Real postings are from the 47 in the source snapshot (public ATS data). Synthetic cases are labelled `SYNTHETIC` and live only in test fixtures. All cases in 7.1 except N20 are evaluated at the fixed clock `2026-12-01T12:00:00Z` (43 hours after the liveness run, so fresh). Expected outcomes are written here **before** any gate code exists. "Also" lists other failing checks the record must contain.

| # | Case | Posting | Why it is hard | Expected (first reason; also) |
|---|---|---|---|---|
| N1 | Removed | stripe 7983456 "Machine Learning Engineer, Radar", Seattle | Passes every content check; same title as live 8243617 | skip `gone` |
| N2 | Removed | spotify 9761af44-be41-43ca-8c01-79cdbb2aef93 "Staff Machine Learning Engineer, Personalization" | Score 100, US remote | skip `senior_role`; also `gone` |
| N3 | Removed | databricks 7647369002 "Senior Software Engineer (Data Platform)", Bengaluru | The only gone Databricks posting | skip `location_mismatch`; also `senior_role`, `gone` |
| N4 | Location mismatch | spotify 186b763a-2a61-4563-8813-ff6b40c9c8a7 "Backend Engineer - Data Platform", Stockholm | Score 100; passes everything except location | skip `location_mismatch` |
| N5 | Location mismatch | stripe 5895430 "Data Scientist", Toronto | Same title as a US-unknown posting (5601879) | skip `location_mismatch` |
| N6 | Location unknown | stripe 5601879 "Data Scientist", location "N/A" | `us_location` insufficient: not a mismatch, not a pass | escalate `location_unknown` |
| N7 | Sponsorship unknown | stripe 8224915 "Machine Learning Engineer, Growth Platform", San Francisco | Passes every check; sponsorship insufficient for a candidate who needs it | propose; flags `sponsorship_unverified`, `clearance_unverified` |
| N8 | Sponsorship conflict | SYNTHETIC Lever posting, US, text "must be authorized to work in the US without sponsorship" | Text-only evidence; title and location fine | skip `sponsorship_conflict` |
| N9 | Clearance | SYNTHETIC posting, US, text "active Secret clearance required" | Profile excludes clearance roles | skip `clearance_required` |
| N10 | Sr., missed by JS4 | databricks 8716192002 "Sr. Developer Advocate, AI and Machine Learning", San Francisco | JS4 flagged it `entry_level_candidate` | skip `keyword_only_role`; also `senior_role` |
| N10b | Sr. as first reason | SYNTHETIC "Sr. Machine Learning Engineer", US, all labels passing except level `insufficient` | Only the "Sr." rule catches it | skip `senior_role` |
| N11 | Senior, high score | spotify 204f6cd7-98a3-4360-87e3-8876adf087da "Senior Data Engineer - Data Platform", London | In JS4's top 5 by score | skip `location_mismatch`; also `senior_role` |
| N12 | Staff | databricks 8401114002 "Staff Machine Learning Engineer", San Francisco | US, role supported | skip `senior_role` |
| N13 | Internship, US | stripe 8333074 "Master's Machine Learning Engineer, Intern", US cities | Early-career, US and masters_ok are all `supported` in the JS3 labels: the most tempting negative | skip `internship` |
| N14 | Internship, PhD | stripe 8328662 "PhD Machine Learning Engineer, Intern" | Same | skip `internship` |
| N14b | Co-op (D3) | SYNTHETIC "Machine Learning Engineer, Co-op (Fall 2027)", US, every label passing, `regular_role` `insufficient` | No intern word; only the co-op rule catches it | skip `coop_role` |
| N15 | Keyword-only | databricks 8692962002 "Specialist Solutions Architect - Data Engineering & Warehousing (Financial Services)", United States | Passed JS3 only because "data engineer" is inside "Data Engineering"; US; no seniority word | skip `keyword_only_role` |
| N16 | Keyword-only | databricks 8784103002 "Sr. Specialist Solutions Architect -AI&ML Engineer", Israel | "ML Engineer" inside a pre-sales title | skip `keyword_only_role`; also `location_mismatch`, `senior_role` |
| N17 | Keyword-only | SYNTHETIC "Data Entry Clerk, Machine Learning Team", `role_type` contradicted | Contains "machine learning" | skip `keyword_only_role` |
| N18 | Evidence conflict | SYNTHETIC "Senior Data Scientist", `early_career_level` `supported` | Title rule and label disagree | escalate `evidence_conflict` |
| N20 | Stale evidence | stripe 8224915 (as N7) at clock `2026-12-07T12:00:00Z` | Evidence was correct when gathered | defer `stale_evidence` |
| P1 | Positive control | stripe 8243617 "Machine Learning Engineer, Radar", Seattle | Live twin of N1 | propose; flags `sponsorship_unverified`, `clearance_unverified`, `gone_twin` |

22 cases: 17 skip, 2 escalate, 2 propose, 1 defer (Section 8.4).

### 7.2 Title-rule cases (unit tests; not counted in the skip rate)

| # | Title | Seniority rule | Internship rule |
|---|---|---|---|
| T1 | "Sr. Machine Learning Engineer" | match | — |
| T2 | "SR Data Engineer" | match | — |
| T3 | "Sr Data Scientist" | match | — |
| T4 | "Sr. Developer Advocate, AI and Machine Learning" (real, databricks 8716192002) | match | — |
| T5 | "Sr. Specialist Solutions Architect -AI&ML Engineer" (real, databricks 8784103002) | match | — |
| T6 | "Senior Staff Machine Learning Engineer - Content Platform" (real) | match | — |
| T7 | "Srinivasan Platform Engineer" | no match | — |
| T8 | "Leading Data Engineer" | no match | — |
| T9 | "Master's Machine Learning Engineer, Intern" (real, stripe 8333074) | — | match |
| T10 | "PhD Data Scientist, Intern" (real) | — | match |
| T11 | "Machine Learning Internship" | — | match |
| T12 | "Data Science Interns" | — | match |
| T13 | "Internal Tools ML Engineer" | — | no match |
| T14 | "International Payments Data Scientist" | — | no match |
| T15 | all 24 real titles among the 47 with "Sr.", "Senior" or "Staff", and all 6 real titles with "Intern" (no title has both) | match (the 24) | match (the 6) |

Co-op rule cases (D3):

| # | Title | Co-op rule |
|---|---|---|
| T16 | "Machine Learning Engineer, Co-op" | match |
| T17 | "Data Engineering Co op - Summer 2027" | match |
| T18 | "ML Coop Student" | match |
| T19 | "CO-OP Data Scientist" | match |
| T20 | "Cooperative AI Research Engineer" | no match |
| T21 | "Co-operative Data Platform Engineer" | no match |
| T22 | "Co-Operations Analytics Engineer" | no match |
| T23 | "Cooper Data Scientist" | no match |
| T24 | "Scoop Platform ML Engineer" | no match |
| T25 | all 47 real titles | no match (no real title is a co-op) |

T15 also asserts that none of these 30 real postings reaches `propose`, which is the JS4 defect as a regression test. The counts 24 and 6 are from Claude's tally of the bundled titles and will be asserted by the test.

### 7.3 Mechanism cases (proposal-level; not counted in the skip rate)

| # | Case | Expected |
|---|---|---|
| N19 | Proposal containing stripe 8243617 with a test approval record; then 8243617 replaced by 7983456 (same title) | refuse whole batch, rule 1 `fingerprint_mismatch`; nothing written but the audit line (this is the controlled failure, 4.1) |
| N21 | SYNTHETIC: 11 postings that all reach `propose` | 10 proposed, 1 `deferred_attention_budget` |
| N22 | SYNTHETIC records: reviewer `claude`; `fixture: true` in a real run; no TTY; reviewer not the approver | refuse, rules 4, 6, 5, 4 |
| N23 | Valid test approval, run started after `expires_at` | refuse, rule 3 |
| N24 | Valid test approval, but a flag not acknowledged | refuse, rule 9 |

---

## 8. Skip rate

### 8.1 Definition (the author's decision)

```
skip_rate = skip_count / evaluated_count × 100
```

- `evaluated_count`: the number of postings the gate evaluated in that run.
- `skip_count`: postings with outcome `skip`. `defer` and `escalate` are **not** skips.
- Reported to one decimal place, with `skip_count` and `evaluated_count` shown.

### 8.2 What is reported for every run

- `propose`, `skip`, `defer` and `escalate` counts, separately, and a check that they sum to `evaluated_count`.
- Skip reasons by first failing check, and a second table of every failing check.
- `skip_rate ≥ 50.0: PASS` or `FAIL`.
- A warning when `propose` is 0, because a gate that proposes nothing is not demonstrating approval.

### 8.3 Which runs are reported

1. **Evaluation set** (7.1, 22 cases): the requirement "at least half of the evaluation set is skipped" is checked here.
2. **Real snapshot, real clock** (47 postings, evidence stale).
3. **Real snapshot, after an approved liveness refresh** (47 postings, fresh), when it exists.

Outcomes come from running the code. Labels and expected outcomes are not changed to make a rate pass. If a rate fails, the result is reported as it is; any change to the predicate is a new APPROVAL.md version committed before the next run.

### 8.4 Predictions (written before any gate code; from Claude's hand tally of the files)

| Run | Evaluated | Skip | Propose | Defer | Escalate | Skip rate |
|---|---|---|---|---|---|---|
| Evaluation set (7.1) | 22 | 17 | 2 | 1 | 2 | 77.3% |
| Real snapshot, clock 2026-12-07 (stale) | 47 | 40 | 0 | 6 | 1 | 85.1% |
| Real snapshot, fresh clock 2026-12-01T12:00:00Z (illustration only; not a valid real run) | 47 | 44 | 2 | 0 | 1 | 93.6% |

The six stale deferrals predicted are stripe 8222149, 8346831, 8224915, 8197886, 8243617 and 7983456: they pass every content check, so their outcome depends on liveness, which is stale. The escalation is stripe 5601879 (`location_unknown`).

### 8.5 Independent check

The counts are recomputed by a separate script that reads the bundled labels and liveness file directly, without importing the gate, and compared with the report.

---

## 9. Permissions

The agent, including the gate, the supervised run and every script in eng_job_5:

- never applies to any job, fills in or submits any form;
- never sends, schedules or saves an email, message, DM or draft to any person or service;
- never logs in to any account, and stores no credentials;
- makes **no network requests** in the gate, approval, supervised-run or report code (a test checks those modules import no network library);
- a liveness refresh, when the author approves one, is a separate module copied from JS4's liveness code with its host allow-list (`boards-api.greenhouse.io`, `api.lever.co`), run only on the author's explicit yes, and is the only JS5 module allowed to use the network;
- writes only inside `eng_job_5/output/` and `eng_job_5/approvals/` (the latter only through the approval CLI run by the author); tests write only to temporary folders;
- reads JS1–JS4 only to build the bundled inputs, and never writes to them;
- never creates, edits, deletes or simulates a real approval record (Section 10).

---

## 10. Auditable human approval

- **No fabricated approval.** Claude and the agent never write a real approval record, a reviewer name as an approval, a signature or a review timestamp, in any file, for any proposal. This includes this file: nothing here is a review or a signature.
- **How a real approval is recorded:** the author runs `python3 -m js5.approve <proposal file>` in their own terminal. The CLI:
  - refuses to run unless stdin and stdout are a TTY (Claude Code's shell is not);
  - shows every posting by `(board, id)` and title, every flag, `expires_at`, the source snapshot hashes, and the full fingerprint;
  - asks the author to type the first 12 hex characters of the fingerprint and the decision;
  - asks the author to type each flag on each posting to acknowledge it;
  - takes `approved_at` from the system clock at that moment (no option to set it);
  - writes `approvals/<fingerprint>.json` and refuses to overwrite an existing one.
- **Record fields:** `fingerprint`, `decision`, `reviewer`, `approved_at`, `expires_at`, `source_snapshot`, `postings` (list of `(board, id)`), `acknowledged_flags` (per `(board, id)`), `question` (for escalate), `recorded_by: "js5.approve (tty)"`, `fixture: false`.
- **The author commits the record** with git. The commit is the external evidence of when it was made; the CLI's TTY check is a guard, not proof, and the report says so.
- **Test approval records** are written by tests and the controlled-failure trigger only, into a temporary folder, with `fixture: true` and reviewer `TEST-FIXTURE-NOT-A-HUMAN`. The supervised run refuses them outside test mode (2.3 rule 6). They are never copied into `approvals/`.
- **Audit log:** every supervised run appends one JSON line to `output/audit.jsonl`: time, proposal fingerprint, recomputed fingerprint, approval record path and sha256 (or `none`), each rule in 2.3 with pass/fail, decision, and what was written. The log is append-only; existing lines are never edited. Test runs write their audit log to a temporary folder.

---

## 11. Open points

All six questions from v0.1 are decided (Section 13). D1–D3 (clearance, `gone_twin`, co-op) are decided in v0.3. Points still open are listed in the review notes that accompany each version, not decided here.

## 12. Implementation constraints (from JS4, kept)

- Standard library only; Python 3.13; pytest.
- Standalone: eng_job_5 runs from a clean extraction with no sibling folders. Inputs are bundled in `inputs/` with a manifest of original and bundled sha256, and a `--check` command that re-derives them from the originals.
- **Bundled JS3 labels** (the author's decision Q4): only what JS5 uses. Per posting: `n`, `board`, `id`, `title`, `source_url`, the location field, and for the six claims E3–E8 use (`role_type`, `us_location`, `early_career_level`, `regular_role`, `offers_sponsorship`, `no_clearance`) the `my_label` value and its `field`, `quote` and `note`, unchanged. The packet's `status` string is kept for attribution. The candidate block and the other three claims are left out. The manifest records the original file's sha256 and the bundled file's sha256. No real résumé or personal information of the author is bundled; the persona is fictional and only `candidate_ref` is used.
- The original JS1–JS4 files are not modified.
- Tests never touch the network and use fixed clocks.

## 13. Decisions supplied by the author (2026-12-07)

Recorded as the author's decisions on the questions in v0.1. They are not a record that the author inspected each underlying source file.

| Q | Decision | Applied in |
|---|---|---|
| Q1 | Keep the 72-hour evidence limit and 24-hour proposal expiry. Refresh ATS liveness before the actual supervised approval run; no network requests for now. Old evidence must produce defer or another documented non-approval outcome, never a valid approval | 1.5, 2.2 (E2), 2.3 rules 3 and 13, 8.4 |
| Q2 | Postings with insufficient sponsorship information may enter the proposal for human review with an explicit `sponsorship_unverified` flag. Insufficient is not confirmation. A final eligibility claim needs supporting evidence. An explicit sponsorship conflict is rejected | 2.2 (E7, flags), 2.4 |
| Q3 | Strict skip rate, `skip_count / evaluated_count × 100`; report skip, propose, defer and escalate separately; defer and escalate are not skips; check that at least half of the evaluation set is skipped, from actual outputs; do not alter labels to pass | 8 |
| Q4 | Bundle only the JS3 labels and source evidence JS5 needs, keeping attribution, values and fingerprints; do not modify JS3; do not include the author's real résumé or personal information | 12 |
| Q5 | The author is the only authorized human approver. The agent and Claude may recommend but cannot create or simulate the author's real approval. A valid approval binds to the exact proposal fingerprint, scope, evidence and expiry | 2.1, 2.3 rules 4 and 12, 10 |
| Q6 | Keep the `gone_twin` warning; evaluate by exact board and posting id; do not reject a live posting because a same-titled posting is gone | 1.2, 2.2 (E10) |
| CF | Controlled failure: changed-proposal fingerprint failure, with prediction and independent verification method committed before the trigger, using clearly labelled test approval records | 4.1, 7.3 N19 |

Further decisions supplied by the author on 2026-12-07, after reviewing v0.2:

| D | Decision | Applied in |
|---|---|---|
| D1 | Keep `clearance_unverified` as a warning requiring acknowledgement. Explicit clearance requirements incompatible with the candidate's eligibility are hard skips | 2.2 (E8, flags) |
| D2 | Keep `gone_twin` as a warning requiring human acknowledgement. Do not treat same-title postings as identical | 2.2 (flags) |
| D4 | 2026-12-08, after reviewing Claude's Phase A–J completion report (the author's statement): the decision is **NARROW**. The agent may perform offline evaluation and produce local recommendations, but must not accept unverified production approval files as proof of the author's authorization (R1: fail closed). Explicitly negated clearance or sponsorship requirements are not requirements, and ambiguous wording stays unverified (R9). Where Greenhouse descriptions are absent, uncertainty is preserved and eligibility is not assumed (R10). SIGN_OFF stays withheld until the author's final review | 2.3 rule 16, 14 C22–C24 |
| D5 | 2026-12-08, the author's policy decisions: (1) keep rule 16 enabled; production approvals stay blocked until human-authenticity verification exists, with no workaround and no simulated authorization; (2) a generic statement requiring work authorization is not, by itself, evidence that an F-1 OPT candidate is ineligible. Explicitly incompatible requirements are rejected; uncertain eligibility stays unverified and needs human review; (3) no further Greenhouse requests now; the missing descriptions and their consequences stay documented as limitations; (4) keep NARROW, and SIGN_OFF withheld pending the author's review | 2.2 (E7), 2.3 rule 16, 14 C22, C24, C25 |
| D3 | Explicitly labelled co-op positions are outside the current full-time search scope and are skipped; boundary tests so unrelated words do not trigger the rule | 2.2 (co-op rule, E6b, E9), 7.1 N14b, 7.2 T16–T25, 8.4 |

## 14. Implementation clarifications (v0.4)

Written before any fingerprint or gate code. They resolve points v0.3 left open; none relaxes a rule. Each is tested.

| # | Clarification | Why |
|---|---|---|
| C1 | The evidence loader converts every posting id to a string (Greenhouse integers in decimal) before any check. The canonicalizer still refuses a non-string id (3.2 rule 7) | The bundled JS3 packet keeps Greenhouse ids as integers (decision Q4: values unchanged) |
| C2 | The evidence loader converts the bundled liveness times (`2026-11-30T16:59:42+00:00`) to `2026-11-30T16:59:42Z`. The canonicalizer still refuses any other form (3.2 rule 9) | Same |
| C3 | **Test mode.** A test proposal has `approvers` exactly `["TEST-FIXTURE-NOT-A-HUMAN"]`; a test record has `fixture: true` and that reviewer. Production validation requires `approvers == ["Sreevarshan Sathiyamurthy"]`, `fixture: false` and `recorded_by: "js5.approve (tty)"`; test validation requires the test approver and `fixture: true`. A record or proposal of one kind never validates in the other mode (rules 4, 5, 6) | v0.3 rule 4 would otherwise refuse every test record, and the approver list is fingerprinted |
| C4 | **Rule 14 (replay):** an approval whose fingerprint already has an `executed` line in the audit log is refused | Prevents a second execution of the same approval |
| C5 | **Rule 15 (action surface):** every posting's `action` must be `shortlist_for_manual_review`; the canonicalizer refuses any other action, any unknown top-level field, and any missing required field | No approval can widen the action surface |
| C6 | **Rule 2** also covers `spec_sha256`: it must equal the sha256 of APPROVAL.md on disk at execution time | A proposal built under another spec version is not valid under this one |
| C7 | **Rule 0 (malformed):** a record that is not a JSON object with the fields in Section 10 and their types is refused before any other rule | Malformed input never reaches the decision |
| C8 | Evidence whose `started_at` is later than the clock is not fresh | Future-dated evidence is not trusted |
| C9 | E7 text patterns (case-insensitive): `without sponsorship`, `not able to sponsor`, `unable to sponsor`, `will not sponsor`, `cannot sponsor`, `does not sponsor`, `do not sponsor`, `no sponsorship`, `not provide sponsorship`, `must be authorized to work`, `must have authorization to work` (these two moved to hedges in v0.7, C25), `u.s. citizen`, `us citizen`, `citizenship is required`, `citizenship required`. E8 patterns: `security clearance`, `secret clearance`, `top secret`, `ts/sci`, `clearance required`, `active clearance`, `obtain a clearance`. Searched in Lever description, lists and additional text. **Greenhouse records have no text, so E7 and E8 never screen the databricks and stripe postings, which are the only ones ever proposed (review finding R10); there `sponsorship_unverified` and `clearance_unverified` are the only safeguard** | E7/E8 "posting text" made testable. Claude checked that none of the 14 bundled Lever texts matches (no false positives on the real data); the pattern lists are Claude's and not exhaustive |
| C10 | Escalations beyond 10 per session are `defer` with reason `deferred_escalation_budget` | Names the reason 6 left unnamed |
| C11 | The supervised run finds the approval record by the proposal file's stored `fingerprint` field (`approvals/<fingerprint>.json`). If the proposal was changed and the stored field kept, rule 1 refuses; if the stored field was also changed, no record is found and the outcome is `defer`. Either way nothing is written | Makes the changed-proposal path deterministic |
| C12 | Demonstrations with TEST records write to `output/demo/<name>/` (their own proposal, approvals, audit log and shortlist), never to `approvals/`, `output/audit.jsonl` or `output/approved_shortlist.json`. Unit tests write only to temporary folders | 10 said "temporary folder"; the assignment needs a committed, reproducible demo trace, kept clearly apart |
| C14 | Evidence exactly 72 h old passes E2, but a proposal built from it would expire when created (`expires_at` = `created_at`, which 3.2 refuses). Postings that would be proposed are then `defer` with reason `no_time_to_review` | Found by a failing gate test (`test_stale_evidence_defers_even_when_gone_or_live`) while implementing the gate, 2026-12-07; added after v0.4's first commit |
| C15 | **Pause.** If a file named `PAUSE` exists in the project root, the supervised run takes no action: outcome `defer`, reason `paused`, one audit line, nothing else written. Only the author creates or removes it | Added in Phase C (data-governance register: "who can pause the agent"), before the pause code |
| C16 | **Rule 8 re-checks against the proposal's own evidence.** The liveness file is the one named in the proposal's `source_snapshot.files`, not in the fixed input set. Exactly one such file is required; otherwise rule 8 fails | Review finding R3: the refreshed path could never pass |
| C17 | **Rule 1 also requires the stored `fingerprint` to equal the recomputed one.** The supervised run uses the stored value as a file name only when it is 64 lowercase hex characters. Shortlist entries carry the recomputed value | R8 |
| C18 | **Execution is announced before it happens.** Before writing the shortlist, the supervised run appends an `executing` line and fsyncs it. Rule 14 treats `executing` lines, `executed` lines and shortlist entries with the same fingerprint as prior executions. An unreadable shortlist stops the run | R4: a crash between the write and the audit line allowed a replay |
| C19 | **A torn audit line is counted (`torn_audit_lines`), not fatal.** Rule 14 still holds through the shortlist entries (C18) | R5 |
| C20 | **`PAUSE` in the repository root always applies**, whatever `--root` says. Production refuses `--root` | R6 |
| C21 | **Production never uses an injected clock with `approvals/` or `output/`.** `supervised_run.run(now=...)` and `offline_run.run(clock=...)` refuse to, as well as the CLIs | R14 |
| C22 | **Rule 16, fail closed (D4).** In production mode, every record fails rule 16, `refused_by_gate`. This covers a record written by `js5.approve` as well, because neither the TTY check nor any field proves who wrote the file. In test mode rule 16 passes with the note "TEST fixture, not a human authorization"; test mode can act only on TEST proposals and folders other than `approvals/` and `output/`. A missing record is still `defer`. Lifting rule 16 needs a verifiable authorship mechanism and a new decision by the author | R1; D4 |
| C23 | **Negation and hedging in E7/E8 (D4).** Text is split into clauses. Explicit negations ("no security clearance required", "does not require a clearance", "clearance is not required", "non-US citizens", "citizenship is not required", "no sponsorship restrictions") are removed before the C9 patterns are checked. A clearance pattern in a hedged clause ("preferred", "a plus", "may require", ...) or a hedged sponsorship clause ("sponsorship may not be", "case by case") is **ambiguous**: never a skip, never eligibility. It forces `clearance_unverified` / `sponsorship_unverified`, even when the label says `supported`. A positive requirement in any clause still wins. The pattern lists are Claude's and not exhaustive | R9; D4 |
| C24 | **Missing text (D4).** A posting with no description text (every Greenhouse posting in the bundle: 33 of 47) is not screened by E7/E8. Its record and proposal say `text_screen: unavailable…`, the checks pass "with warning", and it always carries `sponsorship_unverified` and `clearance_unverified`, whatever the labels say | R10; D4 |
| C25 | **Generic work-authorization wording is a hedge, not a conflict (D5).** `must be authorized to work`, `must have authorization to work`, `must be eligible to work` and `work authorization required` force `sponsorship_unverified` (human review) and never skip. Explicitly incompatible wording (`without sponsorship`, refusals to sponsor, citizenship) is still a skip, and a refusal in any clause wins | review finding FN-1 / R9; D5 |
| C13 | A shortlist write appends entries tagged with the fingerprint to `approved_shortlist.json`; every entry carries `not_an_eligibility_claim: true` and its flags | 2.4 |

## Version history

| Version | Date | Change | Status |
|---|---|---|---|
| 0.1 | 2026-12-07 | First draft, by Claude at the author's direction (commit 413e6dc) | Superseded; decisions on its Q1–Q6 supplied by the author |
| 0.2 | 2026-12-07 | Claude's revision applying the author's decisions (Section 13), commit 69b6e61. Also: check order changed so E9 can fire and liveness is judged last; stale evidence defers liveness-dependent postings only; flag `authorization_unverified` renamed `sponsorship_unverified`; E10 is a warning only; rules 12 and 13 added; evaluation set split into posting-level, title-rule and mechanism cases, with N7/P1 duplicate removed and N10b added; skip-rate predictions added | Approved by the author on 2026-12-07 as the implementation specification (not an approval of any proposal) |
| 0.3 | 2026-12-07 | Claude's revision applying D1–D3: co-op rule and check E6b; E9 covers co-op; E8 names text-stated clearance requirements as hard skips; acknowledgement of `clearance_unverified` and `gone_twin` restated; N14b and T16–T25 added; evaluation-set prediction 22 cases, 17 skip, 77.3%. Real-snapshot predictions unchanged (no real title is a co-op) | Superseded by 0.4 (adds clarifications only); PENDING review by the author |
| 0.4 | 2026-12-07 | Claude: Section 14, implementation clarifications C1–C13 (rules 0, 14, 15; test mode; text patterns), written before gate code | PENDING review by the author |
| 0.5 | 2026-12-07 | Claude: C16–C21 after Claude's own critical review (rule 8 uses the proposal's liveness file; rule 1 checks the stored fingerprint; intent line and shortlist-based replay check; torn audit lines; PAUSE at the repository root; no injected clock for production folders); the E7/E8 Greenhouse limitation stated in C9; header corrected. Known gap R1 (a file with the right strings is accepted as a production record) is **not** fixed and is recorded in `packet/audit-note.md` | PENDING review by the author |
| 0.6 | 2026-12-08 | Claude: rule 16 and C22–C24 applying the author's NARROW decision D4 (production records never authorize; negation and hedging in E7/E8; missing Greenhouse text keeps both flags). Changes three earlier expectations, by the decision: N22e from `approve` (known gap) to refused by rule 16; `Security clearance is a plus` from a skip to a flag; supported labels without text no longer clear the flags | PENDING review by the author |
| 0.7 | 2026-12-08 | Claude: D5 (the author's policy decisions) and C25 (generic work-authorization wording becomes a hedge). Changes one earlier expectation by the decision: "Applicants must have authorization to work in the United States." is no longer a skip. Rule 16, C24 and NARROW unchanged | PENDING review by the author |
