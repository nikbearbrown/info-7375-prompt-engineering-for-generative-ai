# FRICTIONAL.md: JS4 honest log

_Claude Code drafted options for these entries at my request. I chose one for each and edited it (SOURCES.md)._

> **STATUS: DRAFT, waiting for Mayank.** For each entry, pick A or B or rewrite it. The labels are removed after you choose. The facts come from the files named in each entry.

### 1. The review changed the plan (PLAN v0.1 `4c430e24` → v0.2 `98ac101a`; `review/`)
- **A.** I expected the reviewer to nitpick wording. Its first counterexample was about Priya: "We do sponsor visas!" is in all 635 Anthropic postings, and my v0.1 check would have accepted it as "sponsors" because the quote really is in the text. The next sentence says they can't sponsor every role. I chose C1 as the counterexample and agreed with the rest, partly on C5 and C13.
- **B.** The review found 14 problems, and C1 was the one that mattered. A quote existing in the text doesn't make the claim true. v0.2 checks the value with separate phrase rules.

### 2. The checker failed differently, and was still wrong (day 1 run; EVIDENCE-MATRIX "What the checks got wrong")
- **A.** On day 1, every pay "contradiction" (4 of 4) and the one sponsorship "contradiction" were the checker's mistakes. It couldn't read "4,615 USD" or "€110.896", and it missed "not currently able to sponsor visas for fellows". What I learned: "fails differently" means the errors land in different places, not that the checker is right.
- **B.** I assumed a Python lookup is the trustworthy side. Day 1 showed the lookup can be the one that's wrong, on formats and phrasings it has no rule for.

### 3. The summary check passed a wrong sentence (day 1 `narration.json`)
- **A.** Haiku's narration said W-GH "wrote 2 memory versions". 2 is the version number; W-GH wrote one version. The summary check passed it, because 2 is a real fact value. My check verifies numbers, not what the sentence says about them.
- **B.** Numbers matching isn't meaning matching. The "42 vs 99" check caught the planted number, but it can't catch a right number in a wrong sentence.

### 4. New to me is not newly posted (day 2; STATE.md §3)
- **A.** The one "new" HubSpot posting, 8043166, was first published on 2026-07-02. My memory hadn't seen it, but it isn't new. A report saying "1 new posting" would mislead Priya into thinking it just opened.
- **B.** "New" was a claim about my memory, not about the posting, and the employer's own `first_published` field showed the difference.

### 5. What I accepted, modified or rejected from Claude
- **Accepted:** the code, the tests, the review's C1–C14 (C5 and C13 only partly), the phrase rules, the P1 trigger design.
- **Modified:** _(fill: e.g. E1/E2 decisions, a budget, a rule)_
- **Rejected:** _(fill: e.g. "the reviewer's claim that the day-1 date was wrong (C13): it is right in ET")_

### 6. Unresolved
- **A.** Notion's liveness check isn't independent: a second fetch of the same list. A planted employer-voice lie passes every check I have. The remote field contradicts the text on 13 Anthropic postings, and I haven't decided which to trust.
- **B.** _(write your own)_
