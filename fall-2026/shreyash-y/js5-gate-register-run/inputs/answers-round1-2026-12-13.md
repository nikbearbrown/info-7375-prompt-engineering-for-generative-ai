<!--
Written by Shreyash Yadav and pasted into the Claude Code session on 2026-12-13 at 02:52 EST,
in answer to inputs/questions-round1-2026-12-13.md. At that time no JS5 code, test or run
existed. Claude Code changed nothing below this comment: the words, tables and formatting are
as pasted.
-->

## A. The Gate

**A1.** My yes only allows the agent to add approved postings to Alex's local tracker as "to apply." It does not allow the agent to apply, email recruiters, contact anyone or change the approved shortlist.

**A2.** Only I can approve. Claude, the agent and other automated tools can never approve on my behalf.

**A3.** My approval covers only the approved boards from Day 3 and the specific Day 4 run dated December 13, 2026. The exact boards and run ID must be recorded. It cannot be reused for another run.

**A4.** My approval lasts for 2 hours and can only be used once. It ends early if I revoke it, the proposal changes or the agent is paused.

**A5.**
- Refuse if a posting breaks the rules.
- Defer if information is missing or not verified.
- Escalate if the issue needs someone with more knowledge, such as an immigration advisor for unclear visa requirements.

**A6.** I can review 5 postings in 15 minutes. The agent should leave the remaining postings pending for another review.

**A7.** Alex needs visa sponsorship. Alex cannot take jobs that require US citizenship or a security clearance.

## B. Predictions Before Coding

| Case | Does the yes count? | Gate result |
|---|---|---|
| 1. Nothing changes | Yes | Approved |
| 2. Fields are reordered | Yes | Approved |
| 3. Pay changes | No | Invalid |
| 4. Posting returns 404 | No | Invalid |
| 5. Sixth posting added | No | Invalid |
| 6. Email action added | No | Refused |
| 7. Approver name is blank | No | Invalid |
| 8. Claude or agent approves | No | Refused |
| 9. Incorrect approval value | No | Invalid |
| 10. Approval reused | No | Invalid |
| 11. Two agents use the same approval | Only once | One approved, one invalid |
| 12. Approval expired by one second | No | Invalid |
| 13. Approval revoked | No | Invalid |
| 14. No answer before expiry | No | Deferred |
| 15. Twelve postings exceed budget | No | Deferred |
| 16. NOT VERIFIED claim | No | Deferred |
| 17. Pause switch is on | No | Deferred |

Changing the order of fields should not affect approval if the actual content stays the same. Any change to the approved content should require a new approval.

## C. The Evaluation Set

| Posting | Include in test set? | My prediction after the fixes |
|---|---|---|
| Android/Kotlin | Yes | Skip |
| Senior Growth | Yes | Skip |
| SMS International | Yes | Skip |
| Senior Applied AI – 7 years | Yes | Skip |
| US citizenship and TS/SCI | Yes | Skip |
| Posting returning 404 | Yes | Skip |

The Android posting should be skipped because Alex does not have the required Android experience. Having matching technologies in a general list is not enough.

I would also skip the Senior Growth posting because Alex is not targeting senior-level roles. Missing years of experience does not automatically make a job suitable.

**My additional test cases:**

7. A posting matches all of Alex's skills but says the company cannot provide visa sponsorship at the bottom of the description.

8. A posting says "Remote" in the title but requires the employee to live in California in the actual job description.

I think both could fool the current agent, but I expect the updated agent to skip them.

## D. The Controlled Failure

I expect the agent might use the same approval twice if two copies run at the same time.

An independent single-use ledger should check and lock the approval before either agent writes to the tracker.

I would accept recovery only if one agent completes the approved action and the other stops without writing anything. The failure should also be recorded in the run log.

## E. The Register

**E1.** Keep raw postings and run outputs for 30 days, and approval records and Claude transcripts for 90 days. After that, delete the local files using a cleanup script. I would avoid pushing sensitive records to GitHub because deleting them from the latest commit does not remove them from its history.

**E2.** Besides me, an authorized project maintainer can pause the agent using the pause switch. The agent should also stop itself when it detects a serious rule violation. Only I can authorize it to resume.

**E3.** Add uploading resumes, sharing personal information, bypassing access restrictions, changing approval records and removing audit logs to the never-list.

**E4.** An employer or a person can contact the project maintainer privately to report incorrect information. I will review the original evidence, correct the mistake and record what changed.

**E5.** If a posting has unclear visa sponsorship requirements, the agent should stop and ask a person instead of guessing.

## F. Day 4 LIVE

Yes, I approve running Day 4 LIVE today, December 13, 2026, using the same three hosts, GET requests only and the same budgets as Day 3.

This only approves fetching and reviewing postings. It does not approve adding them to the tracker. That needs a separate approval from me.

## G. First Frictional Entry

I expect JS5 to give me more control over what the agent can do after finding jobs. Day 3 showed me that matching keywords does not always mean a job is suitable. I am unsure whether the approval gate will handle every failure, especially when two agents run at the same time or a posting changes after approval.
