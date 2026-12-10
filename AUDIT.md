# AUDIT.md — the audit note and the Gap Account

Ethan Gomes · INFO 7375 · 2026-12-10

## 1. My predictions (written and committed before the review)

I predict a fresh Claude Code reviewer will raise these:

1. **Too few jobs, and the coverage can't be called complete.** There are 6 postings from 7 boards, Spotify's board is empty, and the
   filter has known misses.
2. **The approval can be faked.** The interactive-terminal guard can be bypassed, for example with a fake terminal, so it can't prove a
   human approved.
3. **The seeded tests aren't real.** The controlled failure used a substituted URL, and the attempts to fool the agent are made-up
   postings.

I did **not** predict that it would call the evaluation set weak, although only 8 of its 17 postings were skipped for the reason they
were chosen to test.

## 2. The review

*(Filled in after the review.)*

## 3. My verdict on each finding

*(Filled in after the review: genuine or false positive, and how I checked.)*

## Gap Account

*(What a reviewer of this kind could never reach.)*
