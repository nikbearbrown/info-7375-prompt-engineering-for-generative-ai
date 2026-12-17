# 5. Gates

Status: pre-build skeleton, 2026-12-16 (updated 2026-12-16 with Aditya's expiry, display, pass-mark and metric decisions, quoted; updated 2026-12-17 with his practice-set exclusion, leakage-check and AI-DEMO-034 decisions, quoted; updated 2026-12-17 with his isolated held-out decision, his D1/D2 rules transcribed from his worksheet, and his P-01 test decision). **The contract and the acceptance tests are Aditya's**
and are not written yet. Claude (Opus 5.5) supplied only the structure below and the
technical facts marked *design fact*. Links: [brief](brief.md) · [plan](plan.md) ·
[action-surface-map](action-surface-map.md) · [pre-mortem](pre-mortem.md) · tests:
[`../tests/acceptance/`](../tests/acceptance/README.md).

## 5.1 The delegation contract (Aditya)

One testable condition per handoff, from Film 2 ([APPENDIX §2](../../final-project-film-2/APPENDIX.md)),
written before Claude implements anything.

| Handoff | Condition that must hold (Aditya) | Success test | Broken-input test(s) | Wrong behaviour the tests must catch (Aditya) |
|---|---|---|---|---|
| H1 raw store | **OPEN** | `test_h1_success` | `test_h1_broken_*` | **OPEN** |
| H2 observations | **OPEN** | `test_h2_success` | `test_h2_broken_*` | **OPEN** |
| H3 checker | **OPEN** | `test_h3_success` | `test_h3_broken_*` | **OPEN** |
| H4 coordinator review | **OPEN** | `test_h4_success` | `test_h4_broken_*` | **OPEN** |
| H5 executor | **OPEN** | `test_h5_success` | `test_h5_broken_*` | **OPEN** |
| Three cases (professor) | **OPEN** | `test_three_cases.py` | — | **OPEN** |
| Controlled failure | **OPEN** | `test_forced_omission.py` | — | **OPEN** |

**Recorded test decision (Aditya, 2026-12-17).** `test_raw_checks_catch_tumble_independently`
keeps its assertion that the raw-sentence check flags the tumble sentence with the trained model:
"Keep the raw-model tumble assertion. I want the evaluation to be capable of failing honestly. A
model miss must be reported without weakening the assertion or changing the original prediction."
If the model misses it, the failing test is the reported result; P-01 in
[PREDICTIONS.md](../PREDICTIONS.md) stays as recorded.

## 5.2 The human gate (coordinator decision)

| Field | Value |
|---|---|
| Decision options | approve · refuse · defer |
| What the approver sees (the snapshot) | evidence quotes with surrounding context and locations, the proposed action, target, exact payload, proposal version, relevant check results (model score/threshold/revision and rule results), expiry — **OPEN (Aditya): confirm or change** |
| Binding | *design fact:* the decision stores the SHA-256 digest of the canonical snapshot and the id of the recorded snapshot request it is bound to; the executor recomputes the digest from current state. **Aditya, 2026-12-16:** "distinguish a recorded snapshot request from proof that a human actually viewed or understood the rendered page." A snapshot request is only the former. **Aditya, 2026-12-16 22:35 EST:** "Require decide() to take the exact snapshot_request_id submitted by the page and validate it against the item, digest and freshness so another tab's refresh cannot revive a stale request." ([INTERFACE.md §8](../daythread/INTERFACE.md)) |
| One decision per snapshot request | **Aditya, 2026-12-17:** "Each snapshot request may authorize only one accepted decision. A subsequent decision using the same request must be rejected with snapshot_request_consumed. A new decision requires a fresh snapshot request. Preserve the existing display_not_fresh behavior following deferral or material changes." ([INTERFACE.md §8](../daythread/INTERFACE.md), v0.5.1) |
| Authority | the coordinator role (fictional) — **OPEN (Aditya): who plays it in the demo** |
| Expiry | **Aditya, 2026-12-16:** "set the default approval validity to 24 hours from proposal creation, with an absolute expiry timestamp included in the displayed snapshot and its digest. Approval, refresh and deferral must never extend that deadline. Reject execution at now >= expires_at." **Aditya, 2026-12-16 22:35 EST:** "At now >= expires_at, decide(approve) must raise ContractViolation("approval_expired") without recording an approval. Keep the independent expiry check in execute() and write no receipt." Revisions: "I accept rule 1 for a material revision only. Give it a new proposal ID, its own 24-hour deadline, a fresh snapshot and a new decision. Supersede the old proposal without changing its deadline. A no-op must not reset the clock." Interface: [INTERFACE.md §5](../daythread/INTERFACE.md) |
| Pending behaviour | no decision means pending; defer means not executed. **Aditya, 2026-12-16:** "Require a fresh display after deferral or material changes." **Aditya, 2026-12-16 22:35 EST:** "Defer re-queues without extending expiry." |
| Rollback limits | *design fact:* the only effect is a local simulated receipt; a receipt cannot be "unsent", only superseded by a recorded correction |

## 5.3 Why a hash is not a person

*Design fact:* a digest proves that a decision refers to exactly this content. It does not prove
who made the decision. Anyone who can reach the local page or the database could record a
decision in the reviewer's name. This build has no authentication. The reviewer name is a typed
label, and the README and the sign-off say so.

## 5.4 Evaluation gate (Aditya, frozen before tuning)

| Item | Value |
|---|---|
| Labeling rules (what is label 1 vs 0; other speakers; negation; ambiguous) | **Aditya (worksheet D1; transcribed 2026-12-17 because the held-out generation prompt quotes it):** "Label 1 when a client clearly reports their own recent fall, missed scheduled dose, confusion or failure to eat a meal. Recent means since the last check-in, or today, yesterday or last night in a standalone check-in. Treat a clear unqualified self-report as current unless the text places it in the past. A negated action can affirm a concern, for example not taking a scheduled dose. Label 0 for a denial of the concern, another person’s event, remote history like last year, a near miss, a hypothetical, “fell asleep” or “fell behind.” A clear positive survives an unrelated denial. I’ll keep unresolved hedges such as “I might have slipped” and unclear speakers in a separate development review group before scoring. The model gets client speech only. In other_person rows the client is talking about somebody else. Non-client speakers get separate workflow tests." |
| Case types and their definitions | **Aditya (worksheet D2; transcribed 2026-12-17):** "I’ll use one case_type per scored row. true_concern — a direct affirmative self-report. unfamiliar_wording — a clear indirect self-report. negation — denial of the concern. other_person — the client reports somebody else’s event. near_match — a similar expression with unrelated meaning. hard_negative — a clear historical, hypothetical or near-miss event. I’ll avoid overlapping cases. For a negative that still overlaps, use other_person, negation, near_match, then hard_negative in that order. Use the affirmed concern_type for positives and none for negatives." |
| Metrics and denominators | **Aditya, 2026-12-16:** "Calculate F2 directly as 5TP/(5TP+4FN+FP). Report F2 as zero whenever TP=0 and the denominator is positive. Report N/A only when the denominator is zero. Apply the same denominator-zero convention to precision, recall and FPR. Report all raw counts alongside metrics." Per-case-type reporting: **OPEN: confirm** |
| Pass mark for the fine-tuned checker vs the keyword baseline | **Aditya, 2026-12-16 (formal D4 pass mark; same as P-02 in [PREDICTIONS.md](../PREDICTIONS.md)):** "Require strictly higher positive-class F2 than the frozen keyword baseline, recall ≥85% (at least 17/20 positives detected) and false-positive rate ≤15% (at most 3/20 negatives flagged). All three conditions must hold simultaneously before deterministic rule corrections. A tie is not a win." |
| Split protocol (group by scenario family; dev vs held-out) | **OPEN: confirm** the train/dev part (the practice-set exclusion, the leakage checks and the held-out protocol below are already approved). *Superseded part of his worksheet D5 (2026-12-16):* "I’ll write and label 40 private synthetic sentences before training data generation and seal the file outside the repo." |
| Held-out provenance (protocol change) | **Aditya, 2026-12-17:** "HELD-OUT: isolated. I approve the isolated synthetic held-out generation approach you proposed, with transparent AI attribution, independent generation, human label review and disclosure of the same-model-family limitation." A separate Claude Code session that Aditya starts generates the 40 rows from [GENERATION-PROMPT.md](../eval/heldout/GENERATION-PROMPT.md), with no access to this project, the practice set, the training data or this conversation. Aditya reviews every label and seals the file before any training data exist. Unchanged: the distribution, metrics, pass mark, predictions, leakage checks and single final evaluation. Details: [SCHEMA.md](../eval/heldout/SCHEMA.md), [data-boundary D4, D14](data-boundary.md). |
| Held-out structure and attribution checks | `python3 -B eval/seal_heldout.py validate` (and again inside `seal`): 40 rows `HO-001`…`040`; 3 `true_concern` + 2 `unfamiliar_wording` per concern; 5 of each negative case type with `concern_type: none`; all `speaker: client`; unique normalized texts; 20 `ho_` families with one positive and one negative each, and all four negative types in each topic (*Claude's specification, following Aditya's practice-set structure*); excluded phrases; `written_by` limited to `isolated-claude-session`, `isolated-claude-session; text edited by Aditya Raj` or `Aditya Raj`. Prints counts and line numbers only. |
| Same-model-family limit (disclosed with every held-out result) | The held-out and training sentences both come from Claude, so the held-out result may be optimistic compared with wording people actually use. Claims are limited to Claude-generated, student-reviewed synthetic sentences. |
| Practice set exclusion ([data-boundary D13](data-boundary.md)) | **Aditya, 2026-12-17:** the 40-row practice set (`AI-DEMO-001`…`040`) is "explicitly exclude[d] … from training, development, tuning, model selection and independent held-out evaluation". The development assistant has seen it, so it can never serve as the held-out set. |
| Leakage checks against the practice set | **Aditya, 2026-12-17:** "normalized exact-match and word-set Jaccard similarity checks at >= 0.80 when appropriate". *Definitions (Claude, following that decision):* normalize = Unicode NFKC, curly quotes to straight, casefold, collapse whitespace, strip trailing `.!?`. Word set = the `[a-z0-9']+` tokens of the normalized text. Jaccard = \|A∩B\| / \|A∪B\|. *When:* (1) every time training or development data are generated or regenerated, before any training: each row is compared with all 40 practice rows. A normalized exact match is removed. Each pair at or above 0.80 is listed with both texts for Aditya to inspect, and his keep-or-remove decision is recorded before training. (2) Once, in the frozen final evaluation, after the seal is verified: held-out vs practice set, reported with row IDs and scores. Held-out rows are never edited or dropped after sealing; any overlap is reported and the affected claim narrowed, with no retuning. (3) Never earlier against the sealed file, because that would mean opening it. |
| Labeling interpretation recorded on the practice set | **Aditya, 2026-12-17, on `AI-DEMO-034` ("The movers confused the labels…"): retain `near_match`.** "The movers confusing labels describes an ordinary logistical mistake. It does not establish that another person experienced the type of cognitive confusion DayThread is designed to detect." *Claude's reading of the consequence for the overlap order:* `other_person` applies only when the other person experienced the concern itself. Another person's ordinary mistake that merely shares a word is `near_match`. |
| End-to-end workflow pass criteria | **OPEN** |
