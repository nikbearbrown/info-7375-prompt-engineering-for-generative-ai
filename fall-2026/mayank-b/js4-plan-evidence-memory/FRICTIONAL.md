# FRICTIONAL.md: JS4 honest log

_Claude Code drafted options for these entries at my request. On 2026-12-06 I chose one option for each entry (`notes/decisions-chat-2026-12-06.txt`, SOURCES.md)._


### 1. The review changed the plan (PLAN v0.1 `7ce4e806` → v0.2 `533f6eb7`; `review/`)
I expected the reviewer to nitpick wording. Its first counterexample was about Priya: "We do sponsor visas!" is in all 635 Anthropic postings, and my v0.1 check would have accepted it as "sponsors" because the quote really is in the text. The next sentence says they can't sponsor every role. I chose C1 as the counterexample and agreed with the rest, partly on C5 and C13.

### 2. The checker failed differently, and was still wrong (day 1 run; EVIDENCE-MATRIX "What the checks got wrong")
On day 1, every pay "contradiction" (4 of 4) and the one sponsorship "contradiction" were the checker's mistakes. It couldn't read "4,615 USD" or "€110.896", and it missed "not currently able to sponsor visas for fellows". What I learned: "fails differently" means the errors land in different places, not that the checker is right.

### 3. The summary check passed a wrong sentence (day 1 `narration.json`)
Haiku's narration said W-GH "wrote 2 memory versions". 2 is the version number; W-GH wrote one version. The summary check passed it, because 2 is a real fact value. My check verifies numbers, not what the sentence says about them.

### 4. New to me is not newly posted (day 2; STATE.md §3)
"New" was a claim about my memory, not about the posting, and the employer's own `first_published` field showed the difference.

### 5. What I accepted, modified or rejected from Claude
- **Accepted:** the code, the tests, the review's C1–C14 (C5 and C13 only partly), the phrase rules, the P1 trigger design.
- **Modified:** nothing.
- **Rejected:** the options I didn't select: the non-★ alternatives in plan decisions D1–D10 and E1–E3, and the unchosen drafts in this file and in SIGNOFF.md.

### 6. Unresolved
Notion's liveness check isn't independent: a second fetch of the same list. A planted employer-voice lie passes every check I have. The remote field contradicts the text on 13 Anthropic postings. I judged one of the 13 by hand (H4: I trusted the metadata) but not the other 12.
