# Transfer reflection

The student's reflection, received by 13:21:04 EST on 2026-12-17 and copied word for word. It replaces their first version, received by 12:49:52 EST that day (commit `088ca966`). Claude Code added only this note, and changed the target of the "Rows 1.3 and 1.4" link: in the same message the student asked for evidence row 1.3 to be updated, and its heading changed. The student says an assistant helped draft their 17 December responses ([SOURCES.md](../SOURCES.md), section 4).

## What Claude produced

Claude assembled [Memo A](memo-a.md), which compares ship, narrow, defer and stop against the same nine criteria and 15 facts from the record. I used that comparison to make my decision.

## What I add that the packet couldn't show

I give evidence strength 25%, data exposure 20%, consent 15%, unresolved harm 15%, action consequence 10%, reversibility 5%, benefit 5%, review labour 3% and maintenance 2%. A quicker shortlist has some value to me, but I need enough evidence to rely on it and a clear basis for using the posting text.

My L01 verdict showed where my own judgement can go wrong. I approved it at the gate and then withdrew it after going back to the wording. The posting asked for an immediate start, and Alex could start on 15 January. The [dated correction](../shortlist/README.md) records that change.

## Why I trust the evidence

- [Rows 1.3 and 1.4](evidence.md#13-the-labels-were-fixed-before-fine-prints-first-model-call) tie the fixed label file and frozen prompt to the result. Fine Print matched 17 of 19 scored rows and needed 18. That is agreement with the committed assisted labels.
- [Rows 1.6 and 1.8](evidence.md#16-every-accepted-quote-was-found-again-in-the-saved-postings-57-rechecked) show why I check the text around a quote. The independent recheck found all 57 accepted quotes. In the [controlled recovery](../eval/controlled-failure/README.md), the quote was exact and the reader gave it the wrong strength. The fix caught the “Nice to have” case, and the same requirement under “Minimum qualifications” still ruled Alex out.
- [Rows 1.9 to 1.11](evidence.md#19-the-replay-repeats-the-held-out-decisions) show two things I can inspect. Replay reproduced all 30 decisions from saved replies, and the gate receipts matched the review page hashes. The hashes bind decisions to the pages. The terminal record helps establish who made the decisions.

The packet does not establish how reliably Fine Print would read new postings for a real applicant.

## Why deferring is right for these people

For someone using the shortlist, a misread can waste time on one role or cause them to pass over another. Only two held-out postings were labelled worth a look. I also gave 14 verdicts for 30 postings, and I haven’t measured whether that saves time over reading the postings myself. For the employers whose text was captured, I haven’t established permission to redistribute the full posting bodies.

- **Ship.** I reject it because the run missed my pass bar and the data-use question is open.
- **Narrow live use.** Reviewing every posting would give me a chance to catch more mistakes. It would still take review time I haven’t measured and use posting data I need to clear first.
- **Stop.** I reject it because the offline replay and controlled recovery still have value for the course and for testing improvements.

I’ll delegate requirement extraction and offline replay. The [replay record](evidence.md#19-the-replay-repeats-the-held-out-decisions) gives me a way to check the result. I’ll keep checking the exact wording and headings myself, as the [controlled recovery](../eval/controlled-failure/README.md) shows. I’ll make the shortlist decisions myself, as recorded in the [17 December gate receipts](../proposals/decisions.jsonl).

## The recommendation I sign

I defer live use and will keep Fine Print as an offline course prototype. I’ll review the decision on 15 January 2027. As project owner and sole approver, I may reopen it once I can establish permitted data use, pass Rule 10 on a fresh set with more eligible postings and independent human labels, and compare the review time with reading the postings by hand.
