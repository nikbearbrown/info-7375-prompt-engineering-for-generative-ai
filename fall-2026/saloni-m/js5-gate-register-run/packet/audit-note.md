# 9. Audit note

Previous: [artifact](artifact.md). Next: [transfer-reflection](transfer-reflection.md).

Chapter 15's order: predict the reviewer's findings first, then get the review, then judge each finding
myself, then write what a reviewer of that kind could not reach. `scripts/review_packet.py` refuses to
run until §1 is committed exactly as written.

## 1. My predictions (before the review)

Three specific findings I expect, each with a location, a reason, and whether I expect it to be genuine.
At least one names a seam between two artifacts.

<!-- PREDICTIONS START -->

**Prediction 1 — A9 verification independence**

- **Where:** `APPROVAL.md`, §A9, and `js5/verify_source.py`.
- **What I expect:** The reviewer will question whether A9 is truly independent because, although it uses a different endpoint and verification implementation, the Ashby API and public job page are both operated by Ashby.
- **My judgment:** I think this is a genuine limitation, not a complete failure of the check. Using a separate endpoint and implementation reduces the risk of relying on stale proposal data, but it does not provide independence from the job board itself. This distinction should be documented clearly.

**Prediction 2 — Casebook and controlled-failure record (seam)**

- **Where:** `out/failure/casebook-*.json` and `CONTROLLED-FAILURE.md`, §2.
- **What I expect:** The reviewer will identify a disagreement between the casebook's empty `committed` field and the statement in §2 that my prediction was committed before the trigger.
- **My judgment:** I think this is a genuine documentation and traceability issue. The prediction check may have worked, but the empty field means the machine-generated record does not independently establish the commit reference. The commit history and the documented script bug provide context, but the discrepancy should remain visible rather than being treated as fully resolved.

**Prediction 3 — Duplicate refusal records**

- **Where:** `out/decisions.jsonl` and `packet/evidence.md`.
- **What I expect:** The reviewer will flag the two refusal records associated with the same proposal, particularly because they were recorded close together with revised reasons.
- **My judgment:** I think this is a genuine auditability concern, even if the second record was intentional. Multiple decisions for one proposal can make it unclear which refusal is authoritative unless the relationship between the records and the reason for the revision are explicitly explained.
<!-- PREDICTIONS END -->

## 2. The review

`python3 scripts/review_packet.py`: one `claude -p` call, no tools, the packet pasted in as data; the reply saved unedited in `review/claude-review-<stamp>.json` with the model label the CLI reported. Prompt: `prompts/review_packet_v1.md`. Run 2026-12-14 01:08:19 UTC (20:08 ET), after the predictions commit `3dde4497`; record `review/claude-review-20261214T010958Z.json`; CLI reported `claude-sonnet-5-5` (plus `claude-haiku-4-5-20251001`, which the CLI also listed). The _where_ and _finding (short)_ columns are copied from that record by Claude Code; the other columns are mine.

| #   | where                                             | finding (short)                                                                                                              | evidence located? | genuine / false positive | my reasoning                                                                                                                                                                                                                                                                                                                                                                            | action: revise / defend / acknowledge |
| --- | ------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- | ----------------- | ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| R1  | brief Owner; APPROVAL §8; REGISTER §2, §5         | owner statement and every §8 choice are unfilled placeholders                                                                | Yes               | Genuine                  | These are required ownership and decision records, not optional formatting. Leaving them blank means the packet does not establish who owns the process or what choices were made.                                                                                                                                                                                                      | Revise                                |
| R2  | action-surface-map; REGISTER §2; evidence         | Claude Code (which ran commands, edited rules, committed) is not a row in the map                                            | Yes               | Genuine                  | Claude Code performed consequential actions in the workflow. Omitting it makes the action map incomplete and obscures which actions were automated or agent-assisted.                                                                                                                                                                                                                   | Revise                                |
| R3  | gates G4; evidence; CONTROLLED-FAILURE            | A9 for Ashby is the same company/system; all 3 exported are Ashby; only failure was SIMULATED on Greenhouse                  | Yes               | Genuine limitation       | A separate endpoint and implementation are useful, but they do not make the source independent when both endpoints are operated by Ashby. The controlled failure also does not demonstrate an Ashby-specific failure.                                                                                                                                                                   | Acknowledge                           |
| R4  | evidence A9 spot-check row; APPROVAL A9; gates G4 | Ashby text-sha match rests on unsaved output; APPROVAL says text compared only for Greenhouse, G4 says every item            | Partly            | Partly genuine           | The claim that the Ashby comparison rests on unsaved output is not supported by the available record: the export record has `text_compared: true` for all three items. However, the documentation does conflict: APPROVAL A9 describes text comparison only for Greenhouse, while G4 says it applies to every item.                                                                     | Revise                                |
| R5  | APPROVAL §11 vs evidence 15:15:40; §6             | São Paulo skip should make 14 misses into 15; injection case counted as a leak though §6 allows 'kept but flagged'           | Partly            | Partly genuine           | São Paulo was classified as an eligibility skip because the location/visa label was ignored, so it was not counted as a miss. The count of 14 is therefore not necessarily wrong, but §11 should explain the category. The injection result is a real inconsistency: `evaluate.py` counts a kept-but-flagged posting as a leak, while APPROVAL §6 describes that outcome as acceptable. | Revise                                |
| R6  | pre-mortem F10; APPROVAL §10 G3                   | F10 called 'already guarded', but G3 says the guard was added after the failure was seen                                     | Yes               | Genuine                  | These descriptions give different timelines for the guard. If the guard was added after the failure, the pre-mortem should not describe it as already guarded. The history should distinguish the original risk from the later correction.                                                                                                                                              | Revise                                |
| R7  | CONTROLLED-FAILURE §1–§2                          | naive outcome comes from the test script itself; prediction restates setup and is hedged; casebook commit field empty        | Partly            | Partly genuine           | The naive outcome is generated by the controlled test, not an independent observation of a real production failure. My prediction was made before the trigger, but it was partly based on the setup described in the test. The empty casebook `committed` field is a traceability weakness, although the commit history confirms the prediction was committed before the test.          | Acknowledge                           |
| R8  | CLAIMS C14; plan P2; evidence                     | C14 cites 42 tests and a wrong-versions run that predate --only (46 tests now); tests and wrong versions both by Claude Code | Yes               | Genuine                  | C14 is stale because the current test suite has 46 passing tests, not 42. The provenance also matters: Claude Code ran the tests and wrong-version check, so these results should not be described as independent human verification. That does not make the results false, but it limits what they establish.                                                                          | Revise                                |
| R9  | REGISTER §4, D1/D7; data-boundary seams 1, 3      | delete promise does not reach eval_set.json, JS3 snapshot or the GitHub push; names never searched                           | Yes               | Genuine limitation       | The deletion promise is broader than the demonstrated deletion boundary. The listed files and GitHub push are not covered by the described process, and names were not searched. I should narrow the promise to what is actually covered and state what remains outside it.                                                                                                             | Revise                                |
| R10 | APPROVAL A2; REGISTER §2; C16; evidence           | approval is a typed --by string in a shell Claude Code also uses; cannot be told apart from anyone typing the name           | Yes               | Genuine limitation       | The approval record proves that a decision was recorded with the supplied reviewer string. It does not authenticate who typed that string, particularly when Claude Code also operates in the shell. I should not treat the field as identity verification.                                                                                                                             | Acknowledge                           |
| R11 | REGISTER §1 vs data-boundary, action map          | no D-rows for out/failure, verify, demo, claims; 365-day 'failure record' undefined in REGISTER; map omits seeded/JS4 reads  | Yes               | Genuine                  | The register and action map do not cover all the data and operations described elsewhere. The 365-day retention reference also needs a clear definition of which failure records it covers. These omissions make the data lifecycle harder to audit.                                                                                                                                    | Revise                                |
| R12 | brief vs REGISTER §3, §6; gates G3 / APPROVAL §5  | brief cites site terms that REGISTER excludes; robots.txt claim has no record; skip-rate defer cannot fire live at 97%       | Yes               | Genuine                  | The brief and register do not describe the same source boundary. The robots.txt statement lacks supporting evidence, and the stated skip-rate deferral cannot trigger when the live rate is already 97%. These are documentation and rule-design issues that need to be corrected or qualified.                                                                                         | Revise                                |

## 3. Scoring the predictions

| prediction | matched / partly / missed | note                                                                                                                                                                                                                                                                                                     |
| ---------- | ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P1         | Matched                   | R3 questioned whether A9 is independent when the Ashby API and public job page belong to the same company. It also identified that the controlled failure was simulated on Greenhouse, while the three recovered postings were Ashby postings.                                                           |
| P2         | Partly                    | R7 identified the empty casebook `committed` field, which was the traceability seam I predicted. It also questioned the source of the naive outcome and the wording of my prediction. The commit history confirms the prediction was committed before the trigger, but the casebook field remains empty. |
| P3         | Missed                    | The reviewer did not identify the two refusal records for the same proposal. I still consider this a genuine auditability concern because the relationship between the records and the reason for the revised refusal should be clear.                                                                   |

## 4. Failed cases and corrections already recorded

- The first live proposal (`P-20261213T151416Z-live-1`) had two defects that I/Claude Code found on its review sheet: accented place names, and ties sorted so that only OpenAI postings could be proposed. Both were fixed, and the proposal is now refused by the rules-version check ([APPROVAL §10](../APPROVAL.md)).
- One orphan claim was removed from Claude's draft report ([CLAIMS §3](../CLAIMS.md)).
- The controlled failure and its recovery: [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md).

## 4b. Remediation after my judgments (facts by Claude Code, 2026-12-14 ~01:25 UTC)

Each change below was checked against the file, code or record it names. Nothing in §1, in the saved
review record, or in any decision record was edited.

| # | my action | what changed, or where the limitation now stands |
|---|---|---|
| R1 | revise | **not done by Claude Code**: the owner statement, APPROVAL §8 and REGISTER §2/§5 are my own words to write |
| R2 | revise | Claude Code added as a row in [action-surface-map](action-surface-map.md): what it read, wrote, ran and did not run (`js5.gate decide`), and what authority it worked under |
| R3 | acknowledge | stated in [evidence](evidence.md) "does not show": SIMULATED on Greenhouse only; no Ashby closure observed |
| R4 | revise | APPROVAL A9 annotated (original wording kept) + §10 G5; [gates](gates.md) G4 says both systems; the evidence row points to `text_compared: true` in `out/act/exported-P-20261214T005858Z-recovery-1--approve--20261214T010257Z--20261214T010350Z.json` |
| R5 | revise | APPROVAL §11 explains why `js3-audit-40` is an "eligibility skip", not a miss; §6 + §10 G6 state that the scorer counts kept-but-flagged as a leak and why it was left strict |
| R6 | revise | [pre-mortem](pre-mortem.md) intro and F10 corrected: F10 was half guarded until G3. Checking this also showed F7 and F8 were never in APPROVAL.md, and the intro now says so |
| R7 | acknowledge | CONTROLLED-FAILURE §2 row 4 and evidence "does not show" |
| R8 | revise | CLAIMS C14: 46 tests; wrong versions re-run against current code (`out/demo/wrong-versions-20261214T012130Z.json`, 6 of 6); both Claude Code's, not independent. Also plan P2 and README |
| R9 | revise | REGISTER §4 contest row narrowed to what can be deleted (the local run folder) and what cannot (eval set, JS3 snapshot, git history, GitHub) |
| R10 | acknowledge | evidence "does not show"; action map Claude Code row |
| R11 | revise | REGISTER D12–D16 added; D3/D5 retention corrected (`out/act`, `out/verify`, `out/claims`, `out/decisions.jsonl` have no automatic retention); data-boundary defines the 365-day set and adds the earlier assignments' files; action map reads corrected |
| R12 | revise | robots.txt saved (REGISTER D16, HTTP 200, matches the claim); brief and REGISTER §6 now say the terms were **not** reviewed; skip-rate rule **kept**, its purpose stated (tripwire for a broken filter, tested offline) instead of moving the threshold |

**Prediction 3: the duplicate refusals.** `P-20261214T003444Z-after-escalation-clean-1` has two
refuse records, at 00:43:12 and 00:43:42 UTC. Same proposal, fingerprint, decision, approver and
items; only the reason text differs (wording in [evidence](evidence.md)). Both were kept on purpose: deleting one
would rewrite the trail. In code neither is authoritative: `js5/gate.py` reads revoke records (A5) but never
consults earlier refuse records. Why the second was recorded (Saloni): I recorded the refusal again because the revised wording more accurately identifies Priya's job-search criteria, describes my review as an assessment rather than a verification, and avoids overstating the fit of the retained roles; the second refusal is the version I stand by.

**New finding while checking P3 (fixed after, on my instruction, APPROVAL §10 G7):** APPROVAL §5 says a refused proposal "cannot be
approved later". The code does not enforce it. In memory (nothing written), `gate.make_decision(...,
"approve", ...)` on the refused proposal above returned an approve record, and `auto_outcome` says
"ready". No exported approval is affected: the recovery proposal was never refused. *Fixed in G7:* the gate now
reads the decision history and refuses an approve of a refused proposal; 5 regression tests; checked in
memory on the real history (both refused proposals now refused, the recovery proposal unaffected), with
the recovery proposal, its approval record and `out/decisions.jsonl` byte-identical before and after.

## 5. Gap Account

The review was useful, but it was limited by the material and perspective available to the reviewer. I distinguish between contingent misses, which could be reduced with more evidence or a different review process, and structural gaps, which cannot be closed simply by asking the same kind of reviewer to run again.

**Contingent gap — The reviewer did not inspect the implementation or run outputs.**

The reviewer received the packet as data and did not independently inspect the source code or raw run outputs. R4 demonstrates why this matters: the reviewer described the Ashby text-hash comparison as resting on unsaved output, but the export record contains `text_compared: true` for all three exported postings. The reviewer could identify a documentation mismatch, but could not fully verify the implementation from the packet alone. Providing the relevant source code, raw verification records, and export outputs to a technical reviewer could close this gap. A reviewer with access to those materials should verify that the recorded comparisons correspond to the actual implementation.

**Contingent gap — The packet's documents and evidence were not kept fully synchronized.**

R4, R6, R8, and R12 expose inconsistencies between documentation, test results, and the recorded process. The stale test count, conflicting descriptions of A9, and differences between the brief and register are issues that a careful final consistency check could catch. These gaps could be reduced with automated checks for stale counts, missing references, and conflicting rule descriptions, followed by a human review of the updated packet. The person maintaining the packet and the project owner should close them before sign-off.

**Structural gap — The reviewer, draft writer, and synthetic-case author share a model family.**

The review was conducted using Claude, while Claude was also used to help draft and implement parts of the packet. The synthetic cases were also prepared with Claude assistance. This creates a risk of correlated blind spots: a second review by another Claude model may repeat assumptions or overlook the same weaknesses. A reviewer from a different model family or, preferably, an independent human technical reviewer would provide a more meaningful challenge. The project owner should arrange that review and record its scope.

**Structural gap — The reviewer does not bear the consequences of a wrong shortlist.**

The reviewer can assess whether the process appears consistent with the written criteria, but it does not bear the cost of a poor job recommendation. I do. Whether a customer-facing Applied AI Architect role is worth Priya's time, or whether a role is sufficiently close to her actual experience, requires judgment about the candidate and her priorities. Those decisions cannot be delegated to a packet reviewer. I must make and document the final fit judgment rather than treating the reviewer's assessment as approval to apply.

**Structural gap — Sponsorship and immigration decisions require qualified, case-specific judgment.**

The packet can identify when sponsorship information is missing or when a posting has an uncertain authorization requirement. It cannot establish whether a particular employer will sponsor Priya, whether a role is compatible with her work authorization, or what immigration strategy is appropriate. Those questions need confirmation from the employer's recruiting or immigration team and, where necessary, Northeastern's international-student office or a qualified immigration professional. The reviewer cannot close this gap by interpreting incomplete job-posting language.

Overall, the review identified several real documentation and process weaknesses, but it did not independently verify the underlying implementation or resolve candidate-fit and immigration questions. I accept the findings that are supported, correct the partial and genuine inconsistencies, and keep the remaining limitations visible rather than claiming that the review established more than it did.

## 6. Sign-off

The sign-off is [SIGNOFF.md](../SIGNOFF.md), the last thing this audit says.
