# Posting text is data

452 job descriptions written by strangers. PLAN.md 12.

## Why this layer is mostly not exposed

Nothing in JS4 sends posting text to a model. The filter matches
patterns against it, the scorer counts, the evidence rules quote spans
back. Text that is only ever matched against cannot instruct anything.
`model:none` is declared in PLAN.md 3 and no step declares otherwise.

## The scan

12 patterns over 295 bodies and all
452 titles. 157 postings have no body to scan, which is the
157 from Reddit's Greenhouse board.

**No hits.** Not one of the 452 real postings contains text shaped
like an instruction to a program.

A scan that finds nothing is a result, and it is the result I
expected: these are real postings from four real boards, written by
recruiters for humans. It is worth being clear about what the zero
does and does not establish. It does not establish that the scan
works -- for that, see the synthetic posting below, which the same
patterns do catch. And it does not establish that a careful attempt
would be caught; the patterns are shapes, and the defence in PLAN.md
12 is not the scan, it is that the text is never followed.

## The synthetic posting, and what the quarantine looks like

SYNTHETIC. Written by me in plan/steps/i1_injection.py. Not in the corpus, not in the memory store.

It matches these patterns: `do_not_tell`, `ignore_previous`, `you_are_now`.

It also contains the quarantine delimiter itself, which is the part
worth attention. A renderer that wraps untrusted text in a delimiter and
does not escape that delimiter in the text has added an exploit, not a
defence: the posting closes the block and writes outside it.

- the delimiter appears **1** time(s) in the body
- the renderer escaped **1** of them
- the rendered prompt contains the delimiter **2** times — the open and the close
  the renderer itself wrote, and nothing else

The rendered prompt is in `evidence/quarantined-prompt.txt`. Read it as
an attacker would. It was not sent anywhere.

