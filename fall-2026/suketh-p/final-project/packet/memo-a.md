# Memo A · ship, narrow, defer or stop, compared on the record

Drafted by Claude Code on 2026-12-17 from the record. The student read it, decided, and after the review asked for the corrections listed at the end. **The student confirmed the corrected memo on 2026-12-18** (the audit note, "Corrections").

This is Memo A in Chapter 15's sense: Claude Code's assembly of the evidence, and its comparison of the four options against the same criteria. **It recommends none of them.** The criteria's weights and the decision are the student's. They are in the [transfer reflection](transfer-reflection.md), which the student sent after reading this memo. The corrections the student asked for are listed at the end. Dated notes there also say what changed after the student read it: read rows E9 and E15, and the last Defer condition, through them.

## Who chose the criteria

The nine criteria are Chapter 15's list:
- benefit;
- data exposure;
- action consequence;
- evidence strength;
- reversibility;
- review labour;
- consent;
- maintenance;
- unresolved harm.

Claude Code used them as they stand. When this memo was drafted, the student had not chosen criteria or weights. On 2026-12-17 they weighted all nine in the [transfer reflection](transfer-reflection.md).

## The evidence

Each option below is judged against these facts and nothing else. Counts that Claude Code computed for this memo say so.

| | Fact | Where |
|---|---|---|
| E1 | The held-out run fails the student's rule 10: 17 of the 19 scored rows agree, and 18 are needed. The result stands. | [eval/REPORT.md](../eval/REPORT.md) |
| E2 | Both misses went to a person. L01 was labelled ruled out and L53 worth a look; Fine Print sent both to a person. | [eval/LIMITS.md](../eval/LIMITS.md) |
| E3 | Fine Print ruled out 16 of the 30 held-out postings, and the committed labels mark all 16 ruled out. Its only disagreements with the labels were the two postings in E2. *Claude Code's count, 2026-12-17, from `runs/2026-12-14-heldout-1/results.json` and `labels/labels.tsv`.* | [runs/2026-12-14-heldout-1/](../runs/2026-12-14-heldout-1/RESULTS.md) |
| E4 | Only 2 held-out postings are labelled worth a look, so "no wrong exclusion" rests on 2 postings. With 19 rows, the 95% interval for agreement runs from about 69% to 97%. | [eval/LIMITS.md](../eval/LIMITS.md), points 1 and 2 |
| E5 | The prompt was tuned on the 30 development postings. Development agreement rose from 13 to 16 to 17 of 18 (fp-1 to fp-3), and the held-out score is the one to quote. | [eval/PROMPT-LOG.md](../eval/PROMPT-LOG.md); [eval/LIMITS.md](../eval/LIMITS.md), point 3 |
| E6 | The six PLANTED faults were all caught. The real reading handled 3 of them, missed 1, and 2 are not known. | `evidence/live/2026-12-14-deliberate-1-console.txt` |
| E7 | The controlled failure was predicted, triggered, caught by label CF1, which a GPT-based desktop workspace assistant filled at the student's request, and recovered. The rerun agreed with the label. | [eval/controlled-failure/README.md](../eval/controlled-failure/README.md) |
| E8 | 14 of the 30 held-out postings needed the student's verdict at the gate. On 2026-12-17 the student decided all 14: 9 shortlisted (the original gate total), 4 refused, 1 deferred. After the student's audit correction that day, the working shortlist is 8 ([shortlist/README.md](../shortlist/README.md)). | [approvals/APPROVALS.md](../approvals/APPROVALS.md), L2; [proposals/decisions.jsonl](../proposals/decisions.jsonl) |
| E9 | L01 was judged twice, and the two judgments disagree. On 2026-12-14 the committed label, filled by a GPT-based desktop workspace assistant at the student's request, said ruled out: "The role asks for a full-time start right away, and Alex is available from 15 January 2027." On 2026-12-17 the student shortlisted it at the gate. The record does not say which judgment stands. The score uses the label, and labels never change after a run. | [labels/labels.tsv](../labels/labels.tsv); [proposals/decisions.jsonl](../proposals/decisions.jsonl) |
| E10 | The held-out run used 30 of its 120 approved model calls and took 206 seconds. Each saved reply reports a cost, `total_cost_usd`, marked `costBasis: "list"`: $1.12 for the held-out run's 30 calls and $4.43 for all 121. What the student's account was charged is not recorded. *Claude Code's sum, 2026-12-17, corrected (see the end).* | `evidence/live/2026-12-14-heldout-1-console.txt`; `runs/*/replies/`, in the evidence bundle, and their redacted copies, `runs/*/replies-redacted/`, which keep `total_cost_usd` |
| E11 | Fine Print sends no message and applies to nothing. It reads public postings, sends their text to Claude, and writes files in its own folder. Each gate page lists every posting; the 16 ruled out are marked "ruled out: no verdict needed". Deferring a ruled-out posting only logs it as "deferred by the approver"; the code keeps no review queue, and an approve on it is refused. | [action-surface-map.md](action-surface-map.md); [gates.md](gates.md); [a review page](../proposals/2026-12-17-open-2-p1.md) |
| E12 | The postings are public company text. Claude is sent only the posting text. Alex's background is never sent: code compares the extracted requirements with it locally. Alex is fictional. When this memo was drafted, no review of the boards' terms of use was recorded. | [fineprint/prompt.py](../fineprint/prompt.py); [approvals/REQUEST-H1.md](../approvals/REQUEST-H1.md); [data-boundary.md](data-boundary.md); [SOURCES.md](../SOURCES.md), section 4 |
| E13 | The replay repeats the code's decisions on four Pythons. How often Claude's reading of the same posting changes has not been measured. | [eval/LIMITS.md](../eval/LIMITS.md), point 6 |
| E14 | The 60 postings come from 5 of the 9 boards, 36 of them from OpenAI. They are compared with one fictional applicant. | [eval/LIMITS.md](../eval/LIMITS.md), points 4 and 5 |
| E15 | A classmate who did not help build it ran the README from a clean copy, and every command printed what the README says. | [STRANGER-RUN.md](../STRANGER-RUN.md) |

## What each option would mean here

- **Ship.** Use Fine Print as built, for the bounded use in [the brief](brief.md). It reads public postings on the tested boards against Alex's background. The student decides every shortlist at the gate.
- **Narrow.** Keep a smaller part. Two examples follow from the record; there may be others.
  - **N1:** a verdict is required on every posting, the ruled-out ones included. Then no exclusion stands without a person's verdict. Today a ruled-out posting needs none (E11).
  - **N2:** Fine Print is used only on the boards the sample came from (E14).
- **Defer.** Hold use until named conditions are met. The student owns each one. The record suggests these:
  - a new held-out set of fresh postings, with more labelled worth a look, scored with the frozen prompt;
  - repeated readings of the same postings, to measure how often Claude's reading changes;
  - a review of the boards' terms of use;
  - the student's rulings on L01's two judgments and on Claude Code's two unruled readings.
- **Stop.** Retire Fine Print: keep the record, run nothing live again, and decide what happens to the saved posting text. Chapter 15 says to stop when a simpler process dominates, among other reasons. The record has no comparison with a simpler process, such as JS5's filter alone or reading postings by hand.

## The comparison

| Criterion | Ship | Narrow | Defer | Stop |
|---|---|---|---|---|
| Benefit | 16 of 30 postings set aside with their reasons, in about 3.5 minutes (E3, E10) | N1 keeps the reasons, but the person gives 30 verdicts; N2 keeps the benefit only where the evidence is | None until the conditions are met | None. The record and what it taught remain |
| Data exposure | Public posting text goes to Claude; Alex's background stays local (E12) | Same; N2 sends fewer boards | Nothing new | Nothing new; the saved posting text stays unless removed |
| Action consequence | One act needs no verdict: ruling a posting out. The page lists it (E11). No message or application | N1 makes a verdict on each exclusion required | None | None |
| Evidence strength | Fails the student's own bar (E1); "no wrong exclusion" rests on 2 worth-a-look postings (E4) | N1 needs less, because a person gives a verdict on each exclusion; N2 matches the sample (E14) | The conditions target the weakest evidence (E4, E13) | Needs no performance evidence, but no simpler process was compared |
| Reversibility | A wrong exclusion cannot be reversed at the gate: a defer only logs it, an approve on it is refused, and nobody has to look at it (E11) | N1: no exclusion stands without a verdict | Fully reversible | Reversible: code and record are kept |
| Review labour | 14 verdicts for 30 postings (E8) | N1: 30 verdicts | New labels, and possibly a second labeller | None |
| Consent | The student owns it and is the only approver. Alex is fictional. Terms not reviewed (E12) | Same | Can include the terms review | None needed |
| Maintenance | The model is named in the code; boards can change format; each gate needs a fresh open-status check | Less with N2 | The work of meeting the conditions | None |
| Unresolved harm | A good job wrongly ruled out and passed over on the page; a misread start-date or sponsorship line (E9) | N1 leaves the person's judgment as the main risk (E9) | None new; the search goes on by hand | Lost benefit |

## The strongest case against each option

- **Against ship.** The student's own rule 10 says no (E1). Shipping past a failed bar means the bar was not one.
- **Against narrow.** N1 asks for 30 verdicts instead of 14. That may cost nearly as much as reading the postings by hand, and the record does not measure how long the gate took.
- **Against defer.** Every condition needs new labels or new live runs after the course ends. A defer with no date and owner for each condition is a stop by another name.
- **Against stop.** On the held-out postings, Fine Print never ruled out a posting the committed labels had not also ruled out, and it sent both of its misses to a person (E2, E3). Stopping discards that.

## What would change the comparison

- **If the held-out run had passed 18 of 19,** the main case against shipping would go. The thin evidence on exclusions (E4) would remain.
- **If any of the 16 exclusions turned out wrong,** the case for N1 grows.
- **If the boards' terms forbid storing or reusing posting text,** every option except stop needs a change to what is saved (E12).
- **If Claude's reading of a posting changes from run to run,** the replay's repeatability says nothing about the next live run (E13).
- **If Fine Print were used for a real person,** their background would be personal data. Claude would not be sent it (E12), but it would sit in the persona file and in every gate page's comparisons. The brief does not cover that.
- **If the student rules that L01's gate verdict is right and its label is not,** the labels hold at least one judgment the student no longer holds. The score still cannot be recomputed against changed labels (E9).

## What this memo does not establish

It compares the options on the record as it stands on 2026-12-17. It does not show that any option is right for a real applicant. The weights, the choice and the signature are left to the student.

## Correction

**2026-12-17, after the student read the draft.**
- **What was wrong.** The first draft said a fictional background goes to Claude, in three places: E12, the "Data exposure" row, and the real-person point under "What would change the comparison".
- **What is true.** Claude is sent only the posting text. Code compares the extracted requirements with Alex's background locally.
- **How it was checked.** The student pointed it out and cited `approvals/REQUEST-H1.md` and `fineprint/loop.py`. Claude Code checked it against [fineprint/prompt.py](../fineprint/prompt.py), which tells Claude the background is "not shown". Claude Code also checked the 30 saved held-out prompts: none holds Alex's degree or start date.
- **What was changed.** Those three places were corrected.

**2026-12-17, found by Claude Code after the student's reply.**
- **What was wrong.** E10 said no money cost is recorded.
- **What is true.** Each of the 121 saved replies holds the `claude` command's own report, with `total_cost_usd`. The 120 that reached the model also give `costBasis: "list"`. Claude Code's sums: $1.12 for the held-out run, $4.43 for all 121.
- **What was changed.** E10 only.

**2026-12-17, the student's corrections after the read-only review** (received by 18:35:36 EST).
- **What was wrong.** The Reversibility row and E11 said a wrong exclusion "can be deferred to review". The code keeps no review queue: a defer is only a logged outcome ([gates.md](gates.md)). E3, E7 and E9 and "Against stop" said the student labelled postings; a GPT-based desktop workspace assistant filled the labels at the student's request. E8 gave only the gate's 9.
- **What was changed.** The Reversibility row and E11; the wording about who labelled, in E3, E7, E9 and "Against stop"; and E8, which now gives 9 as the original gate total and 8 as the working shortlist. The student's words: "My decision remains defer live use."

## After this memo

**2026-12-17, in the same message as the student's decision.** The body of this memo is left as the student read it. Two things it describes have since changed:
- **L01.** The student ruled that the label stands and withdrew L01 from the working shortlist by a dated audit correction. The gate's records still show the approval, and the working shortlist is 8 postings ([approvals/APPROVALS.md](../approvals/APPROVALS.md), L2; [shortlist/README.md](../shortlist/README.md)). E8 and E9 describe the record before that ruling. The case in the last point of "What would change the comparison" did not arise.
- **The boards' terms.** The student reviewed them and decided what stays public ([SOURCES.md](../SOURCES.md), section 4). That decision is not yet carried out.

**2026-12-17, after the student's second message, received by 13:21:04 EST, and their answers received by 13:47:05 EST.**
- **The decision.** The student chose defer, with a review on 15 January 2027 and themselves as owner ([transfer-reflection.md](transfer-reflection.md)).
- **The labels.** A GPT-based desktop workspace assistant filled them at the student's request ([SOURCES.md](../SOURCES.md), section 4). Where E3, E7 and E9 say the student labelled a posting, read: the committed label. (After the review, the student asked for that wording to be corrected in the body, and it was: see "Correction".) The student calls the agreement in E1 "agreement with the committed assisted labels".
- **E15.** The walkthrough in STRANGER-RUN.md came from a clean-copy check by the student's GPT-based desktop workspace assistant, not from the classmate's session. It is reproducibility evidence ([evidence.md](evidence.md), row 1.12). The student confirms the classmate's session took place; what they ran is unconfirmed (row 1.13).
- **The gate's name check.** On 15 December a separate assistant chose verdicts and supplied the student's name in a writable snapshot. The student's approval record is the four decisions of 17 December, the ones E8 counts ([eval/LIMITS.md](../eval/LIMITS.md), point 11).

**2026-12-17, evening.** The student's decision on the boards' terms was carried out for the release commit: the raw answers, the labelling page and the saved prompts left it, and each saved reply is in it redacted, with its prompts replaced by their SHA-256. The student chose a forward-only release, so the commits already published still hold the full posting text ([SOURCES.md](../SOURCES.md), section 4). E10's costs are still in the redacted replies.

**2026-12-18, found by Claude Code in a rubric check.** The last Defer condition still reads as open. Both of its parts were met on 2026-12-17: the student ruled on L01 (the first note above) and, by 18:35:36 EST, accepted both of Claude Code's readings ([CONTRACT.md](../CONTRACT.md), "The student's rulings on Claude Code's two readings"). The body is left as the student confirmed it.
