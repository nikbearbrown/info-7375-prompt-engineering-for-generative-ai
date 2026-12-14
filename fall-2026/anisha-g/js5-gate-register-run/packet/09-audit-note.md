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
### Facts the reviewer could not see (Claude Code, checked 2026-12-14; for me to use, not judgments)
- **#1 Where the proposal came from:** `js5/approve.py` builds it from filter v1.2's keeps over **all 1,717 postings listed** on 2026-12-13, not only the new ones. "[S6] kept 0" counted the 233 *new* postings only. The 20 candidates were built to include the filter's 3 keeps (`eval/candidates.md`: "Picked by a fixed rule"). The must-skip list covers only those 20 postings.
- **#2 The sampling rule exists:** it is in `eval/candidates.md` (the 3 keeps, the 9 highest-scoring rejects, 5 at random with seed 20261213, 3 gone), not in APPROVAL.md.
- **#3 Where `out/failure/live_records.json` came from:** it is a copy of two real records from my runs: Stripe 8194291, HTTP 200 at 03:11 IST (my narrowed approval), and Stripe 5601879, HTTP 404 at 02:24 IST (the live run). The checker does **not** look at how old a record is.
- **#4:** my Sitting 3 entry has no commit hashes. The prediction was committed in `e49f6f5`, before the trigger in `841a9e5`.
- **#5:** `approve()` accepts any name typed on the command line; there is no login. Anyone who can run commands in this folder could type "Anisha".
- **#8:** `js4/policy.py` (not shown to the reviewer) refuses every method except GET, every host except the 2 job boards, and any path with apply / login / signin / message / email, before any request is made. Nothing in code stops "storing another person's data". `ids[:5]` is in filter-score order (highest first), because the proposal is sorted by score.
- **#10:** the git history shows my labels (`6645bcb`) were committed **before** the evaluation run that showed the agent's decisions (`2bb5c0c`).

### My judgments
*For each finding: **genuine** or **false positive**, and why, in my words. A finding can be partly genuine.*


1. Partly genuine, the proposal came from all 1,717 postings, but the must-skip check only covers the 20 jobs I labelled. This means other unsuitable jobs could still pass the gate.

2. Genuine, 20 postings are a small sample and skipping everything would give 90% agreement. I would need to test more varied jobs before trusting the filter's accuracy.

3. Genuine, the checker should also check how old the live record is. A job that was active earlier might already be closed when I review it.

4. Partly genuine, the recovered shortlist was the same as the original approved list, but the live claim should include the time. I should check that the original approval and live records are still valid before reusing them.

5. Genuine, anyone can type my name because there is no identity verification. A real version of this agent would need a way to verify who is approving the jobs.

6. Genuine, the citizenship fix could miss a real work authorization requirement. I would still need to read the original job requirements before making a decision.

7. Genuine, Nadia is fictional, so the student office can only provide general guidance. I should decide based on her defined profile and leave the job pending if I am unsure.

8. Partly genuine, the policy blocks apply, login, messaging and email, but there is no code to prevent storing another person's data. This means some privacy rules still depend on me checking the data manually.

9. Genuine, we checked email addresses but not people's names, and the register may be incomplete. I should check for other personal details and make sure all stored files are included in the register.

10. Partly genuine, checking saved logs is not the same as running the tests again, but the commit history confirms that my labels were frozen before the evaluation. Running the tests independently would give stronger evidence that the results can be reproduced.
## 4. Gap Account: what a reviewer of this kind could never reach
*Filled after the review: what could Claude, reading my files, never see or know?*
The reviewer can read my files and results, but it cannot know what I was thinking while making decisions or how much I actually understood. It cannot know why I accepted or rejected certain suggestions unless I wrote down my reasons. It also cannot know Nadia's actual needs because she is fictional. A reviewer cannot know if the Stripe job is still live because the saved files only show its status at 03:11 IST. The hash shows when my 20 labels were frozen, but it cannot prove what I had seen before writing them. The reviewer also cannot verify whether I actually typed my name to approve the shortlist or someone else did.

## 5. My prediction against the actual findings (written by me)
*Compare your §1 prediction with the 10 findings: which ones did you predict, which did you miss, and what does that tell you?*

**My answer:**
I predicted the problems with keyword matching, the small evaluation set, work authorization checks and personal data. These were related to findings #1, #2, #6 and #9.

I missed the problems with old live records, approval reuse, identity verification, the fictional persona, policy enforcement and independent verification.

This showed me that I was focusing more on whether the agent selected the right jobs and less on whether its approvals, evidence and safety rules were reliable. The review helped me identify weaknesses that I had not considered before.

*Links (added by Claude Code):* the findings I chose to fix, tests first [tests/test_claimcheck.py](../tests/test_claimcheck.py), which says: "Review findings #3 and #4"; the decision these judgments fed [10-transfer-reflection.md](10-transfer-reflection.md), which says: "NARROW".
