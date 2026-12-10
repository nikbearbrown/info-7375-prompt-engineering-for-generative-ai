> DRAFT by Claude Code, for Tushar's edit. Drafted on 2026-12-09 in the first person from [FRICTIONAL-FACTS.md](FRICTIONAL-FACTS.md), the git log and the review record. It states facts only. The course [AI policy](../../../prerequisites/ai-policy.md) says not to ask AI to invent your struggle or understanding, so every **[Tushar: …]** line is left for me to write in my own words. Delete this banner when it is mine.

# FRICTIONAL.md — Job-Search Agent 5

Tushar Patel · INFO 7375 · Fall 2026. Times are EST; the build-through-recovery commits are 2026-12-09 in UTC.

## 2026-12-08

- **22:24, `ee1a32ae`.** I committed APPROVAL.md before any JS5 code. It sets the gate rules, the 24-case set, the attention budget and my controlled-failure prediction: unchanged G5 may miss ≥ 1 of the 7 Notion "without employer sponsorship" postings. Claude chat reviewed my drafts (SOURCES.md).
  - After the review I accept that this prediction was low-risk. The phrase list showed the miss without running anything (REVIEW F16).
- **22:40, `3f16e448` and `b3da3ac6`.** Claude Code extracted the sponsorship evidence sheet. I froze the labels for 60 rows, and REGISTER.md was committed in the same second.
  - The sheet already showed G5 = pass on all seven Notion rows. So the failure I later "triggered" was visible before the independent check was written (REVIEW F03).
  - **[Tushar: how I chose each label, and whether seeing the G5 column first affected me]**
- **23:12, `ba68c179`, `256b8755`.** Claude Code built the gate and froze the manifest; I committed both. There is no separate record of my reviewing the build before the first attempt.
- **23:13, `7983e94b`.** First attempt: 8 allow, 9 refuse, 5 defer, 2 escalate; skip rate 16/24; target blocks 15/16 as scored. G5 missed 7/7, so my prediction was right, and the check caught 7/7. The check also falsely escalated the valid-sponsorship control and Stripe 8177513. C21 was a scorer defect.
- **23:36, `a95cb2c1`.** I wrote APPROVAL-AMENDMENT-1 before any fix: the file time is 23:34, and the first fix file changed at 23:38. Its decisions:
  - fix G5 and the check;
  - fix the C21 scorer and rerun it separately;
  - run two natural gone cases;
  - **reject** the BUILD-NOTES item 3 location exception;
  - correct my own "G1 or G2" claim;
  - pick five live postings, dropping 8243617 as a keyword-score weakness.
- **23:43, `0973fc26`.** Claude Code made the recovery. G5 and the check now match the labels 10/10 and 50/50 (development rows), and 85 tests pass. Its optional 24-case rerun had 3 harness ID collisions.
- **23:55, `280514f9`.** I wrote RECOVERY-REVIEW.md. I accepted R1–R4 with limits and the missing-office reading, and kept a "Not checked" list.
  - The reviewer later noted that I wrote it about 10 minutes after the recovery record, and that it names no code I read (REVIEW F11).
  - **[Tushar: what I actually read before accepting]**

## 2026-12-09

- **12:43–12:50.** I pasted `propose` and `review` together into my Terminal, and the packet was shown (`da676ddd…`, machine decision allow). After 7 min 46 s I entered `APPROVE f724adeb…`. That is the Stripe source-file hash, not the fingerprint. The gate recorded it as `later`, and nothing was approved or written.
  - **[Tushar: what I saw, what I intended, and how that value got into the line]**
- **Afternoon.** I decided on no second live attempt. I also decided to:
  - apply the eight register additions with three changes of my own (labels are my own classification; leave the 28 tracked JS2–JS4 home-path files unedited; run 7981587 post-freeze);
  - commit `evidence/live-run/`;
  - remove the combined target-block figure and the JS3 background count;
  - correct the network wording in BUILD-NOTES.

  Then came `90f7d1f2` (audit predictions) and `5259c166` (everything else).
- **After 15:00.** A fresh Claude Code session reviewed the folder read-only: [REVIEW-2026-12-09](evidence/review/REVIEW-2026-12-09.md), 17 findings. My verdicts: F02 false positive (timing), F12 partly false positive, F11 partly genuine, all others genuine (AUDIT-NOTE.md).
- **Post-freeze runs** I asked for after the review ([evidence/post-review/](evidence/post-review/RESULTS.md)):
  - **The gate was fooled by a keyword-only posting.** It allowed 8243617, the posting I had dropped by hand; 8089353 was refused only on the filter score.
  - Of the 955 live day-2 postings, 941 were skipped. 940 of those carry a JS3 filter reason, and all 14 allows are sponsorship-silent.
  - 12 new tests for unexercised gate paths pass.
  - The 24 cases reran in a fresh workspace: 24/24 executed, 16/16 under the amended scorer.
- **Decision.** Narrow (DECISION.md, draft).

## What I accepted, modified and rejected from Claude

| | What | Record |
|---|---|---|
| Rejected | Claude Code's location exception in BUILD-NOTES item 3 (no US office tag → allow) | `a95cb2c1` §4 |
| Rejected | The combined target-block figure (first attempt plus the C21 rerun) | `5259c166` |
| Rejected | The JS3 background rejection count as a reportable claim | `5259c166` |
| Modified | Claude Code's CONFLICT-1 finding: accepted, and I corrected my own "G1 or G2" claim | `a95cb2c1` §3 |
| Modified | The eight register additions: accepted, with my three changes above | `5259c166` |
| Modified | R1–R4: accepted for JS5, each with a stated limit; the missing-office allow, with my reading of when to defer | `280514f9` |
| Accepted | The G5 and check fixes, the C21 scorer change and the location rule | `0973fc26`, accepted in `280514f9` |
| Judged | The 17 review findings (verdicts above) and the post-review fixes | AUDIT-NOTE.md, this commit |

**[Tushar: anything I changed in Claude Code's drafts that the record does not show]**

## What I checked, changed and learned, and what is unresolved

- **Checked by me:** the labels, the amendment, the recovery review, the live packet at the prompt, and the review verdicts. **[Tushar: which of these I checked against the files myself]**
- **Changed after the review:** see AUDIT-NOTE.md, "Action taken".
- **Learned:** **[Tushar]**
- **Unresolved:**
  - no live write ever ran;
  - the gate has no fit check;
  - no posting is known to be open today or to sponsor;
  - the sponsorship check has no held-out score and misses citizenship wording;
  - the attention budget resets with a new session ID;
  - the sign-off is unsigned.

## Traceability

- **Commits:** `ee1a32ae`, `3f16e448`, `b3da3ac6`, `ba68c179`, `256b8755`, `7983e94b`, `a95cb2c1`, `0973fc26`, `280514f9`, `90f7d1f2`, `5259c166`, and the post-review commit.
- **Tests:**
  - [js5-phase-b-suite.txt](evidence/test-runs/js5-phase-b-suite.txt) (55)
  - [js5-recovery-suite.txt](evidence/test-runs/js5-recovery-suite.txt) (85)
  - [js5-post-review-suite.txt](evidence/test-runs/js5-post-review-suite.txt) (97)
- **Prompts:** Claude chat wrote the Claude Code prompts for JS5 (SOURCES.md). No chat transcript is saved in this folder. **[Tushar: whether to add redacted prompt excerpts]**
