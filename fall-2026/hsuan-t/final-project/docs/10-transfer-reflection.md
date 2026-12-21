# 10 · Transfer reflection and decision

Packet document 10 of 10 ([index](README.md)).

**This document is Isaac's.** The reflection and the decision are written by him. Claude wrote only
the evidence summary below, so he has the numbers in one place. Claude made no decision here.

## Evidence summary for the decision (Claude, from the files)

| Question | Answer from the evidence | Source |
|---|---|---|
| Does it find the jobs Isaac would apply to? | Yes on this sample: 5 / 5 held-out, 6 / 6 dev | [EVAL_REPORT.md](../EVAL_REPORT.md) §1, §3 |
| Is the list short enough? | No: held-out precision 0.50, under the 0.70 line | §1 |
| Are its reasons true? | 0 made-up quotes in 43 real calls (14 + 14 + 15); a planted bent quote was caught | §2; [failure/RECOVERY_REVIEW.md](../failure/RECOVERY_REVIEW.md) |
| Is it better than plain rules? | By one posting of 30 (0.833 vs 0.800), inside run-to-run variation | §1, §3 |
| What causes its errors? | years under "You might thrive" (4), off-target ML / security titles (2), depth (3) | §6 |
| Which errors can a rule fix? | the first two, by Isaac's decisions (ISSUES 3.1, 9.1); depth needs a human | §6 |
| Can it act on its own? | No: it cannot apply, email or log in; the gate binds approval to the cards shown | [03-action-surface-map.md](03-action-surface-map.md), [05-gates.md](05-gates.md) |

The four options, as the brief names them: **ship** (use as is), **narrow** (use for a smaller
job, for example as a skip-list filter only, with the apply list always read by hand), **defer**
(wait for a fix and a new evaluation), **stop**.

## What I will hand to an agent more readily (Isaac)

I can hand it to AI, but the key is that you must question the AI's output.

> 原話：「可以交给 AI 用，但重点是你要去质疑 AI 的输出。」

## What I will keep practicing myself (Isaac)

Practicing how to prove it. AI output covers all kinds of fields, and one method does not fit every
place, so this needs more thought.

> 原話：「就练习如何证明吧，因为 AI 输出的领域各式各样，那同一套方式并不适用在所有地方，所以这还需要去多加思考。」

## Decision: ship / narrow / defer / stop, with reasons (Isaac)

Decision: **ship**

Reasons:

I think it can ship and can be used: I tried it and it works quite well.

> 原話：「我覺得可以 ship 可以用了 是用下來 還不錯」

From my own-résumé trial (FRICTIONAL entry 11): it truly reflects the data I filled in; if you want
a stricter filter, write the profile stricter; whether you can really do a job is up to you.

Decided by: Isaac  Date: 2026-12-20
(Answers given in Chinese in chat and translated.)
