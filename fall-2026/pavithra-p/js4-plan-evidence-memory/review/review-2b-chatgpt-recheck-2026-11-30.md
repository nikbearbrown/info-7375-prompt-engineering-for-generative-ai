# Review 2b: ChatGPT's re-check of the fix list (2026-11-30)

Claude Code checked ChatGPT's 15 criticisms against PLAN.md v1.0 and proposed a fix for each. I gave that table to ChatGPT, and this is its answer, pasted as I received it, unedited. It is a second AI opinion on the fixes, not my own verification; my own checks are recorded in PLAN.md section 8.

---

I checked all 15 rows against the original `PLAN.md` v1.0. **I agree with the majority of the findings and proposed fixes, but I would tighten a few before approving v1.1.**

## **Verification of all 15 findings**

| #  | Verdict          | My assessment                                                                                                                |
| -- | ---------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 1  | Agree            | Four postings per watcher resolves the nine-call budget contradiction.                                                       |
| 2  | Needs refinement | A file lock prevents simultaneous writes, but a crash between writing memory and notes could still leave inconsistent files. |
| 3  | Agree            | Every declared step dependency needs a corresponding graph edge and evidence condition.                                      |
| 4  | Agree            | Explicit watcher outcomes resolve the ambiguity for S9.                                                                      |
| 5  | Agree            | Claiming "listed by the source" instead of "accepting applications" is more defensible.                                      |
| 6  | Agree            | An empty but valid response is not a failed response.                                                                        |
| 7  | Needs refinement | Twenty lookups could consume 400 of the available 450 seconds, leaving only 50 seconds for everything else.                  |
| 8  | Agree            | Absence from Ashby's list does not independently prove that a posting is closed.                                             |
| 9  | Agree            | First discovered and first published are different facts.                                                                    |
| 10 | Needs refinement | Fixed word rules can misinterpret complex sponsorship conditions.                                                            |
| 11 | Agree            | Named metrics solve the swapped-number problem, provided missing or unexpected metrics are also rejected.                    |
| 12 | Agree            | Restricting summary input to verified counts reduces the injection surface. The claims call still needs verification.        |
| 13 | Agree            | Separating permissions makes the gate clearer and enforceable.                                                               |
| 14 | Agree            | Explicit seeded initialization is necessary.                                                                                 |
| 15 | Agree            | Expected for a draft, but must be completed before execution.                                                                |

## **Three fixes I would strengthen**

### **1. Memory consistency — Row 2**

A file lock solves the concurrency problem but not necessarily the crash problem.

Suppose Watcher A acquires the lock:

- Updates `state.json` to version 6.
- Crashes before updating `notes.json`.
- State is now version 6, but notes remain version 5.

Detecting the mismatch and stopping is acceptable as a safe refusal path, but do not claim the design guarantees transactional consistency or automatic recovery.

For this assignment, detection and safe refusal may be sufficient if demonstrated and documented honestly.

### **2. Time budget — Row 7**

| Operation               | Maximum time |
| ----------------------- | ------------ |
| 20 lookups × 20 seconds | 400 seconds  |
| Total watcher budget    | 450 seconds  |
| Remaining time          | 50 seconds   |

Those remaining 50 seconds must cover board requests, four Claude calls, checks and memory writes.

Use a shared execution deadline that each operation respects. Do not start another operation when insufficient time remains.

### **3. Sponsorship verification — Row 10**

Consider an employer stating:

> We sponsor experienced engineering candidates but cannot sponsor applicants to this graduate position.

Simple keyword and negation rules could interpret this incorrectly.

The safest approach is to recognize only clearly supported statements and classify ambiguous or conditional statements as `cannot tell`.

Also distinguish **work authorization requirements from visa sponsorship availability**. They are not the same thing.

## **Did I change your review prompt?**

**No.** I used the prompt you supplied and reviewed the attached `PLAN.md` against the assignment requirements.

However, I added an estimated grading breakdown and a sign-off recommendation beyond your explicitly requested numbered criticisms and counterexample. I did not modify your original prompt or plan.

## **Expected grade after revision**

| Version                                                         | Estimated Step 1 score |
| --------------------------------------------------------------- | ---------------------- |
| Original v1.0                                                   | 7.5/14                 |
| Proposed v1.1 fixes                                             | 12–13/14               |
| Refined fixes, complete review and testable evidence conditions | 13–14/14               |

These are provisional estimates, not awarded grades.

**My recommended counterexample remains the concurrent stale-write problem in Row 2.** It connects directly to Chapter 12's shared memory, revision rules, multiple agents and verification requirements.

One important academic integrity distinction: this is an additional AI review, not your independent human verification. You should personally check the findings and record which ones you accepted, modified or rejected, with your own reasoning.

I verified the written plan, not the implementation, saved API responses, hashes, GitHub commits or Claude's separate review. Those remain unverified.
