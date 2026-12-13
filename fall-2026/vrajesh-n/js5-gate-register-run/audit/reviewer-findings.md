# Reviewer findings (fresh Claude subagent, run 2026-12-13)

The reviewer was given only the folder path and a skeptical-reviewer brief. It was told not to read `audit/`, SIGNOFF.md or FRICTIONAL.md, and not to run the mutation check or the network lookups. Its report is paraphrased below, one row per finding, in its order. "Claude check" is what I (Claude) verified after reading it. The last column is for Vrajesh to fill in himself: GENUINE or FALSE-POSITIVE, with a reason.

| # | Severity (reviewer) | Finding | Claude check | Vrajesh judges |
|---|---|---|---|---|
| 1 | HIGH | "Only a person can approve" is a convention: `approve()` is a plain function, `trigger.py` calls it, the approver is a free-text name, `record_sha256` is unkeyed, the terminal check passes for a pty, and typing 8 characters printed on the line above checks nothing about review | Verified true from code. Already stated as a limit in SIGNOFF "Not checked" (no signature), but REGISTER and 03 say "only a person at a terminal" more strongly than the code delivers | |
| 2 | HIGH | The gate's re-read is not independent of the generator: it uses `rule.judge` and `claimmod.label_claims`, the same modules as `proposal.build`. It catches tampering, not a bug in R1-R5 | True. The `_sources` docstring and 05-gates.md overstate it. Only the live endpoint is an independent data source | |
| 3 | HIGH | 08-artifact.md says the real proposal "has expired"; its `expires_at` is 2026-12-14T21:54:09Z, so it had not | Verified: the proposal was built 2026-12-13 from 12-05 listings. The sentence was wrong and is FIXED in packet/08-artifact.md. The deeper point stands (see 8) | |
| 4 | HIGH | The eval groups mostly score right-answer-wrong-reason: group C is skipped for senior titles (R2), not the sponsorship rule (R4); several B skips are R2, not R3; group A dead postings were skipped as irrelevant titles so the gate's liveness check never ran on them | Taken from the reviewer's reading of `results/eval-results.md`; I have not re-derived the per-rule reasons. If true, 77.3% is real as a skip rate but not evidence about R3, R4 or the gate | |
| 5 | MEDIUM | REPORT names 6 fooled postings (group E); the results list 10 (also B-06 and F-05 to F-07). Group E was chosen after seeing what the rule kept, so "all 6 fooled" is true by construction | Count is right: 10 fooled in `eval-results.md`. REPORT C5 only covers group E. Not yet changed | |
| 6 | MEDIUM | Predictions and the controlled-failure prediction were written by Claude, not the student; REPORT says "I predicted" | True, and disclosed in the files themselves. The wording in REPORT should say Claude drafted them | |
| 7 | MEDIUM | "Recovered with review" is not met: the recovery is "proposed by Claude, NOT yet reviewed by Vrajesh" and APPROVED came from a script-written stand-in | True. It stays open until Vrajesh reviews it and says so himself | |
| 8 | MEDIUM | `scope.day` and staleness are not checked by `decide()`; a 42-day-old snapshot proposal was APPROVED after recovery; no maximum expiry; `decision` and `schema` fields unchecked | Plausible, from the reviewer's reading of `decide()`. APPROVAL.md predicate 4 promises a day check. Either implement it test-first or edit APPROVAL.md to say it is not enforced | |
| 9 | MEDIUM | 16/16 mutation score is the author's own: no mutants for scope/day, the email-escalation path, or a recomputed-hash forgery; M5 is caught only incidentally | Plausible. The reviewer did not run it | |
| 10 | MEDIUM | Link check only tests that a phrase appears in the target; "imports nothing" is satisfied by a docstring; 06-premortem rests on one "LOST UPDATE" line; 09 and 10 are placeholders | True for the placeholders. The rest is a fair description of what the check does | |
| 11 | LOW | The controlled-failure prediction rested on inconsistent evidence (10 of 10 sampled answered 404 vs. 7 recorded gone and 3 on a held-back board) | The APPROVAL.md wording was corrected before commit; PREDICTION.md may still carry the older phrasing. Not re-checked | |
| 12 | LOW | REGISTER lists `approvals/*.json` though `trigger.py` removes it; consent, terms and second-person fields are placeholders; the deferral case is only unit-tested | First part FIXED in REGISTER.md. The placeholders are Vrajesh's to fill | |
| 13 | LOW | 24 h expiry and 10-item limit are presented as a measured attention budget, but "about 2 minutes each" is an assumption | True; REPORT C2 should say it is a declared limit | |
| 14 | LOW | Claim graph is circular: "SUPPORTED" means a record exists and matches, and it never covered packet statements like the "expired" claim | True, and finding 3 is a live example | |

## What the reviewer said it could not check
Who approved, reviewed or wrote anything (only commit order); whether the network calls happened as logged; whether the rule is correct (no ground truth for the 76 or 2,936); whether the mutation script injects what it claims; whether the 4 company mailboxes were the only personal-data hits (names were not scanned); whether JS1-JS4 are sound.

## Compared with `audit/predictions.md`
(To be written after Vrajesh has judged the rows: which of the 11 predictions the reviewer hit, which it missed, and which findings were not predicted.)

## What Claude changed in response (2026-12-13, same day, not yet committed)

| Finding | Change |
|---|---|
| 1 | REGISTER.md, packet/03 and REPORT now say "a name list plus a console check, not a signature". No code change: a real fix needs signing keys, which this build does not have |
| 2 | `_sources` docstring, packet/05 and REPORT now say the re-read reuses the rule code and only the live lookup is independent |
| 3 | packet/08-artifact.md corrected (the proposal had not expired) |
| 4 | REPORT states that group C was skipped on R2, group B partly on R2, and group A by R1/R2, so the gate's liveness check was not exercised by the set. The labels were NOT changed after the fact |
| 5 | REPORT now reports all 10 fooled postings (claim C14) and says group E is true by construction. B-06's label is flagged as doubtful |
| 6 | REPORT says the predictions and labels are Claude's |
| 7 | REPORT says the recovery is stand-in and unreviewed. Still open until Vrajesh reviews it |
| 8 | Implemented test-first: staleness limit (14 days), `scope.day` vs source path, expiry cap, record `schema` and `decision`. Red run `review/7-red-after-audit.txt`, green `review/8-green-after-audit.txt`. The recorded controlled failure was not re-run |
| 9 | 8 more mutants (M17-M24) and 3 dedicated precedence/escalation tests: 24 of 24 caught. Claude still chose the mutants |
| 10 | Not changed. Placeholders 09 and 10 stay until the audit note and Vrajesh's reflection are written |
| 11 | PREDICTION.md was committed before the trigger and is left as written; the "every one of the 10 sampled" phrasing there is looser than APPROVAL.md (7 recorded gone, 3 on a held-back board) |
| 12 | `approvals/` reference fixed in REGISTER.md; placeholders remain for Vrajesh |
| 13 | APPROVAL.md section 9 and REPORT say the 10-item and 2-minute figures are declared assumptions |
| 14 | Claim graph now has C13 and C14; the "expired" error in packet/08 is the example of what it did not cover |
