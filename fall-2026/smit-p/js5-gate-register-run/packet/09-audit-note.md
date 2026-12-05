# 09 · Audit note and Gap Account

> **Authorship.** The predictions, the verdict on each finding and the Gap Account selections are
> Smit's (2026-12-04), chosen from options Claude offered. The reviewer's findings are a separate
> Claude agent's, as received. The wording of this note is Claude's.

## Executive summary

Before the review, Smit predicted what a reviewer would find. A separate Claude agent then read this
folder cold, offline and read-only, and reported 15 findings. Smit judged 5 genuine and 10 false
positive, and the 5 genuine ones were fixed. Only one of his five predictions was found clearly, and
the most serious findings were ones nobody predicted: claims in the documents that the records did
not back. Then comes the Gap Account: what a reviewer that only reads files can never reach, whatever
it does.

## 1. Predicted before the review

Committed in [AUDIT-PREDICTIONS.md](../AUDIT-PREDICTIONS.md) <!-- says: "committed before the review started" -->
(`92473146`), before the reviewer started:

| Smit's prediction | Did the reviewer find it? |
|---|---|
| the gate is fooled by text | **partly**: finding 4 (the keyword-only traps were caught by other rules, and the seeded one got through) |
| an approval can be forged | **partly**: finding 7 (`decided_at` is written by Claude), not forgery as such |
| the sample is tiny | **yes**: finding 11 (417 of 459 refusals are title rejects) |
| names are not scanned | no (the reviewer checked emails, finding 14) |
| recall is unmeasured | no |

## 2. The review and Smit's verdicts

Reviewer: a Claude Code agent, given the assignment's requirements and this folder, read-only and
offline, 2026-12-04. It ran the tests and the two checkers and restored their outputs.

| # | Finding (short) | Smit's verdict | What was done |
|---|---|---|---|
| 1 | use-time live re-check optional and not recorded; the CONTROL copy re-wrote the private shortlist without one | **genuine** | re-check is now the default and is recorded; a real re-checked use on 2026-12-05; CONTROLLED-FAILURE.md corrected |
| 2 | claim C3 ("live again when used") not read from the use log | **genuine** | C3 now reads `use-log.jsonl` |
| 3 | REGISTER cited SEEDED-4 as escalation working; it was a missed "no" | **genuine** | the "U.S." split was fixed, so SEEDED-4 is now refused; SEEDED-6 added as the real escalation case; REGISTER corrected |
| 4 | "7 of 7 real traps skipped" overstates which rule caught them | false positive | — (the claim's wording was still made precise in C4) |
| 5 | the pause check is in `gate.py` and `use.py` only | false positive | the REGISTER sentence was corrected to say so (a factual correction; see below) |
| 6 | APPROVAL condition 6 (every item proposed by the gate) not enforced | **genuine** | enforced in `gate.verify`; test added |
| 7 | the reviews were implausibly fast; two timestamps swapped | false positive | the swapped timestamps were corrected (factual) |
| 8 | the recovery proposal differs only in timestamps | false positive | — |
| 9 | "nothing written" evidence compares filenames only | false positive | — (CONTROLLED-FAILURE.md now points to the absent `wrote` entry) |
| 10 | verify and propose share one `fingerprint()` | **genuine** | a second binding (raw file SHA-256) added and tested; the recorded approvals predate it |
| 11 | the skip rate mostly measures title rejects | false positive | — (stated in the report anyway) |
| 12 | C9's record does not show "Linear" | false positive | — |
| 13 | escalation is a label, not a send; wrong file name in APPROVAL | false positive | the REGISTER and APPROVAL wording corrected (factual) |
| 14 | one role mailbox missing from REGISTER's list | false positive | added (factual) |
| 15 | the action map understated lookups and writes | false positive | the map was corrected (factual) |

**Verdicts as recorded.** Smit was asked once more about 5, 7, 13 and 14, which contain checkable
facts, and expressed no preference, so his first verdicts stand. Where a false-positive verdict left
a sentence that was simply untrue, Claude corrected the sentence and says so here. The verdict, about
whether the finding matters, is still Smit's.

## 3. The Gap Account: what a reviewer of this kind could never reach

The reviewer reads files, offline, after the fact. Smit chose two things it can never reach:

**Whether the job is good.** No file holds whether the one approved posting, Spotify's Backend
Engineer - Data Infrastructure, is worth Aarav's time: the team, the real pay band, whether Spotify
sponsors OPT hires in practice, the interview odds. The record shows what the posting *says* and that
the gate's rules passed it. Worth is decided by a person with a life the files do not describe.

**The world today.** The reviewer read saved responses. It cannot know whether the posting is open
now, whether "level decided later" means junior or senior at this company, or whether the board has
changed since the run. The agent's own answer to this gap is the use-time live re-check. The reviewer
can only confirm that the check *ran* and what it *returned* then.

Offered but not chosen by Smit: whether the person who clicked "Approve" understood the posting, and
whether a TA or the international student office would agree with the agent's escalate and refuse
calls on visa wording.
