# AUDIT NOTE — prediction, review, judgement, and the Gap Account

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-13

## 1. What I predicted a reviewer would find

Written before the review ran (this section is committed first). Drafted with Claude from the weaknesses already known in this session; I read it before the review.

| # | Predicted finding |
|---|---|
| P1 | The approver's identity is only a string: anyone at my keyboard can type `--as yudan`. There is no authentication. |
| P2 | The fingerprint covers title, location, URL, decision and the text hash, but **not** the claims, the score or the liveness evidence. A changed label would not change it. |
| P3 | The 12 real evaluation cases were picked with rules like the filter's own, so they were easy; only the 5 fixtures tested anything, and 2 of them got through. |
| P4 | The controlled failure was seeded, and the seeded posting failed three rules, not only the liveness lookup. |
| P5 | "Live" means the page returns 200, not that applications are open (item 9). Ashby items are not looked up at all. |
| P6 | The escalation rule matches four words; items 6 and 8 should have been escalated and were not. |
| P7 | The checks, the gate and its tests were all written by Claude in the same session, so "independent" checks share an author. |
| P8 | JS4's writes still do not go through the policy's write check (JS4 R7). |

## 2. The review

**Who and when.** A separate Claude Code session, run 2026-12-13 21:07 UTC with no tools; its only input was REPORT, APPROVAL, REGISTER, FAILURE, EVAL, CLAIMS, the ten packet documents and `agent/gate.py`. The answer, unedited, is `review/js5-review-claude-2026-12-13.md`; the raw JSON (session id, cost $0.64) is `review/js5-review-raw.json`. It returned **26 findings** and a list of what it could not check.

**Prediction vs. what it found.** All eight of my predictions came up, except P8 (JS4's writes), which it had no way to see. Nine of its findings match a prediction; it found **17 things I did not predict**, including two of the three high-severity ones (#3, #9 — #2 I had predicted only in part) and the governance gaps (#14, #15).

| My prediction | Its finding |
|---|---|
| P1 identity is a string | #1 |
| P2 fingerprint leaves out claims and liveness | #2, #4 |
| P3 the real eval cases were easy | #16 |
| P4 the seeded failure was caught by several rules | #7 |
| P5 live ≠ open; Ashby not looked up | #5, #8 |
| P6 escalation by four words | #11, #22 |
| P7 checks and code share an author | #8 |
| P8 JS4 writes not policy-checked | — (not visible to it) |

## 3. My judgement of each finding

Where a finding could be tested, Claude tested it on **copies** in a temporary folder (`runs/audit/verify_findings.py`), before and after the fixes: `runs/audit/verify-before-fixes.txt`, `runs/audit/verify-after-fixes.txt`. I judged each finding from that evidence; my judgements follow Claude's proposals except #11 and #13, where the facts are mine.

| # | Finding (short) | Evidence | My judgement | Action |
|---|---|---|---|---|
| 1 | approver identity is a typed string | tested: Claude's own process recorded `approve by yudan` on a copy → APPROVED | **genuine (high)** | not fixed; a real fix needs an identity the agent's process cannot use (e.g. a signed commit or a password only I know). Stated in the sign-off |
| 2 | approval did not force a fresh recheck; liveness not fingerprinted | tested: relabelled a dead item → APPROVED | **genuine (high)** | **fixed**: an approval now forces a recheck; after the fix → REFUSED (`test_finding2_approval_forces_recheck`) |
| 3 | recheck ignores the body; employer edits undetected | tested: 200 with a different body → APPROVED | **genuine (high)** | not fixed; listed as not checked |
| 4 | claims, score, escalated, queue not fingerprinted | tested: changed a claim label → fingerprint unchanged | **genuine** | not fixed (changing the fingerprint would invalidate my recorded decision); next version |
| 5 | lookup URL is the API, not the page Mira opens | read the code | **genuine (low)** | REPORT wording changed to "own API endpoint" |
| 6 | lookup cap is per command, not per run | counted: 26 lookups on 2026-12-13 across commands (before the extra ones in FRICTIONAL #8) | **genuine** | REGISTER corrected |
| 7 | REPORT implies the lookup decided the controlled failure | FAILURE §4 already says it did not | **genuine** | REPORT corrected |
| 8 | the lookup is less independent than claimed | same vendor, same `http_get`, status code only | **genuine** | FAILURE §2 is overstated; noted here |
| 9 | a new, untouched proposal in the same run is refused as "changed" | tested: REFUSED (P1) | **genuine** | not fixed; the rule should compare with the proposal file the decision names |
| 10 | revocation needed the full 64 characters | tested: prefix → APPROVED | **genuine** | **fixed**: a prefix of ≥ 12 now revokes (`test_finding10_revoke_by_prefix`) |
| 11 | I judged items 6 and 8 acceptable although my own rule says escalate | my decision note | **genuine — my review error.** Item 8 requires current authorisation to work full-time in the US, and item 6 lets the employer decline over an export licence; for an F-1 student both are questions for the international student office, not for me | recorded; the human gate passed two items its own policy says to escalate |
| 12 | a posting that says it sponsors can never be proposed | read the code | **genuine (design limit)** | stated in EVAL and here |
| 13 | review time shorter than the 30 minutes budgeted | 20:48 → 21:02 | **genuine.** I mainly reviewed **the table of key facts Claude extracted** from the 10 postings, not each posting page | recorded; my review depended on Claude's extraction, so a mistake in that table would have passed me |
| 14 | register omits Anthropic as a recipient of data | — | **genuine** | REGISTER corrected |
| 15 | deletion promises cannot reach GitHub/Canvas copies | — | **genuine** | REGISTER corrected |
| 16 | the skip rate is almost all filter v4 | counted: 1 posting skipped only by a JS5 rule | **genuine** | EVAL corrected |
| 17 | C11 is only a regex for e-mail addresses | — | **genuine (low)** | C11 wording narrowed |
| 18 | CLAIMS graph labels contradicted the table | read the code | **genuine (low)** | **fixed** |
| 19 | some recomputations re-read logs | — | **genuine (low)** | noted in CLAIMS limits (§4) |
| 20 | expiry outcome differs between documents | — | **genuine (low)** | not fixed |
| 21 | P4 trusts a self-reported `mode` | — | **genuine (low)** | not fixed |
| 22 | AUTH_WORDS too narrow and too broad | tested | **genuine (low)** | **fixed** (`test_finding22_auth_words`) |
| 23 | empty-text postings drop out of counts | today 1,426 = 1,426 | **false positive for today**; kept as a note | — |
| 24 | the "recovery" proposal was built before the trigger | FAILURE §4 says so | **partly false positive**: already disclosed | — |
| 25 | the latest record wins, so a refusal is not final | — | **false positive**: by design I can change my mind; every record is kept | — |
| 26 | numbers outside REPORT have no claim ids | — | **genuine (low)** | not fixed |

Totals: **22 genuine, 1 partly, 3 false positive**; 4 fixed, 7 corrected in documents.

## 4. Gap Account: what a reviewer of this kind could never reach

The reviewer saw documents and one source file. By construction it could not reach:

1. **Whether anything happened at all.** Commit order, the HTTP calls, the status codes, the test results — it can only read what the gate wrote about itself. It said so. A document reviewer checks consistency, not occurrence.
2. **Who was at the keyboard.** Whether I, or a process acting as me, ran `decide`; how long I looked; whether I opened the postings. My own answer (#13) is that I mostly read Claude's table — no document reviewer could have found that.
3. **The postings themselves.** Whether my judgements on items 1–10 are right needs the posting texts and knowledge of Mira's situation; whether item 9 is closed needs the date in its text.
4. **Immigration facts.** Whether "currently legally authorized to work" excludes an F-1 student on CPT, or how an export-control clause is applied — that needs the international student office, the escalation target, not any reviewer of documents or code.
5. **Its own sameness.** The reviewer is the same model that wrote the code. Where we share a blind spot — what counts as "independent", what a reasonable gate looks like — it cannot find it, and neither can I by asking it.
6. **Time.** Whether a posting is still open next week, or whether the boards' terms change; a review is a snapshot.

## 5. Limits of the claim graph (finding 19)

C7, C8 and C12 are recomputed by reading saved terminal logs, not by re-running the commands. A stale or edited log would still pass. The other nine claims are recomputed from the run's data files.
