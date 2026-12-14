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

`python3 scripts/review_packet.py`: one `claude -p` call, no tools, the packet pasted in as data; the
reply saved unedited in `review/claude-review-<stamp>.json` with the model label the CLI reported.
Prompt: `prompts/review_packet_v1.md`. Run 2026-12-14 01:08:19 UTC (20:08 ET), after the predictions
commit `3dde4497`; record `review/claude-review-20261214T010958Z.json`; CLI reported `claude-sonnet-5-5`
(plus `claude-haiku-4-5-20251001`, which the CLI also listed). The *where* and *finding (short)* columns
are copied from that record by Claude Code; the other columns are mine.

| #   | where | finding (short) | evidence located? | genuine / false positive | my reasoning | action: revise / defend / acknowledge |
| --- | ----- | --------------- | ----------------- | ------------------------ | ------------ | ------------------------------------- |
| R1  | brief Owner; APPROVAL §8; REGISTER §2, §5 | owner statement and every §8 choice are unfilled placeholders |                   |                          |              |                                       |
| R2  | action-surface-map; REGISTER §2; evidence | Claude Code (which ran commands, edited rules, committed) is not a row in the map |                   |                          |              |                                       |
| R3  | gates G4; evidence; CONTROLLED-FAILURE | A9 for Ashby is the same company/system; all 3 exported are Ashby; only failure was SIMULATED on Greenhouse |                   |                          |              |                                       |
| R4  | evidence A9 spot-check row; APPROVAL A9; gates G4 | Ashby text-sha match rests on unsaved output; APPROVAL says text compared only for Greenhouse, G4 says every item |                   |                          |              |                                       |
| R5  | APPROVAL §11 vs evidence 15:15:40; §6 | São Paulo skip should make 14 misses into 15; injection case counted as a leak though §6 allows 'kept but flagged' |                   |                          |              |                                       |
| R6  | pre-mortem F10; APPROVAL §10 G3 | F10 called 'already guarded', but G3 says the guard was added after the failure was seen |                   |                          |              |                                       |
| R7  | CONTROLLED-FAILURE §1–§2 | naive outcome comes from the test script itself; prediction restates setup and is hedged; casebook commit field empty |                   |                          |              |                                       |
| R8  | CLAIMS C14; plan P2; evidence | C14 cites 42 tests and a wrong-versions run that predate --only (46 tests now); tests and wrong versions both by Claude Code |                   |                          |              |                                       |
| R9  | REGISTER §4, D1/D7; data-boundary seams 1, 3 | delete promise does not reach eval_set.json, JS3 snapshot or the GitHub push; names never searched |                   |                          |              |                                       |
| R10  | APPROVAL A2; REGISTER §2; C16; evidence | approval is a typed --by string in a shell Claude Code also uses; cannot be told apart from anyone typing the name |                   |                          |              |                                       |
| R11  | REGISTER §1 vs data-boundary, action map | no D-rows for out/failure, verify, demo, claims; 365-day 'failure record' undefined in REGISTER; map omits seeded/JS4 reads |                   |                          |              |                                       |
| R12  | brief vs REGISTER §3, §6; gates G3 / APPROVAL §5 | brief cites site terms that REGISTER excludes; robots.txt claim has no record; skip-rate defer cannot fire live at 97% |                   |                          |              |                                       |

SALONI-WRITES: one row per finding. Open the file and section the reviewer names before you judge.
"Accept everything" and "reject everything" are both failures.

## 3. Scoring the predictions

| prediction | matched / partly / missed | note |
| ---------- | ------------------------- | ---- |
| P1         |                           |      |
| P2         |                           |      |
| P3         |                           |      |

## 4. Failed cases and corrections already recorded

- The first live proposal (`P-20261213T151416Z-live-1`) had two defects that I/Claude Code found on its
  review sheet: accented place names, and ties sorted so that only OpenAI postings could be proposed.
  Both were fixed, and the proposal is now refused by the rules-version check ([APPROVAL §10](../APPROVAL.md)).
- One orphan claim was removed from Claude's draft report ([CLAIMS §3](../CLAIMS.md)).
- The controlled failure and its recovery: [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md).

## 5. Gap Account

For each gap: would a better prompt, a second run, a different reviewer or more evidence close it
(**contingent miss**), or does it turn on what kind of reviewer this is (**structural gap for this
review**)? Name who could close it.

SALONI-WRITES: at least one of each kind. Material you can draw on (your call which are real):

- the reviewer only read the packet, not the code or the run outputs (contingent: give it the code);
- the reviewer and the draft-writer are the same model family, and so is whoever wrote the SYNTHETIC
  cases (correlated blind spots: a second Claude pass will not close it);
- whether an "Applied AI Architect" role is worth Priya's time is a judgment from your own job-search
  experience, not stated in the packet;
- you bear the cost of a wrong shortlist and the reviewer does not;
- whether the escalation should go to an international-student advisor and not you depends on
  something only you know about your own situation.

## 6. Sign-off

The sign-off is [SIGNOFF.md](../SIGNOFF.md), the last thing this audit says.
