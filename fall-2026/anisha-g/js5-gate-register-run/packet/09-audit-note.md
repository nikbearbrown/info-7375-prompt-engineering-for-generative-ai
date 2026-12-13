# 09 · Audit note and Gap Account
**Written by me (Anisha)**, except the reviewer's raw reply, which is Claude's, saved unedited in `review/`.

## 1. My prediction, BEFORE the review (committed before the reviewer runs)
*What will the reviewer find? Name 2–4 weaknesses you expect it to point out.*

**My prediction:**

- I think the reviewer will find that the agent relies too much on keywords because it kept two finance analyst jobs that I marked as skip.
- The work authorization check might still give false alarms in other situations.
- Testing only 20 job postings might not cover all possible cases.
- The reviewer might find that personal data was not fully checked because we checked for email addresses but not people's names in the postings.

## 2. The review
*Filled by Claude Code (facts only).*
- **The reviewer:** Claude, a fresh headless session (`claude -p --model opus --tools ""`). It had no tools and no memory of this project; it was run from an empty folder. Started 2026-12-14 03:32:01 IST; reported cost $0.393.
- **What it saw:** only the 18 files listed in the prompt. It did not see the git history, `js4/policy.py`, the posting data, or this conversation.
- **The exact prompt:** [review/prompt.txt](../review/prompt.txt), which says: "Be a hard, specific reviewer".
- **The raw reply, unedited:** [review/claude-review-2026-12-14.md](../review/claude-review-2026-12-14.md), which says: "The gate was never run on the agent's live-run shortlist"; the full JSON is in `review/claude-review-2026-12-14.json`.
- **No classmate or TA reviewed this packet.**

## 3. My judgment of each finding
*Filled after the review: for each finding, genuine or false positive, and why, in my words.*

## 4. Gap Account: what a reviewer of this kind could never reach
*Filled after the review: what could Claude, reading my files, never see or know?*
