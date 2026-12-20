# My controlled-failure prediction, written BEFORE the failure is triggered
**Anisha Gaikar · JS5, Step 3.** Claude Code wrote the questions and the list of possible failures. **Every answer after "My answer:" is typed by me.** This file is committed before anything is triggered.

*The brief says: "Before the run, write down one failure you expect and the independent check that should catch it. Then trigger it on purpose and show the check catching it and your reviewed recovery."*

**Some failures this agent could have, for you to choose from or replace with your own:**
- **a. A job closes after I approve it:** the shortlisted posting is taken down before anyone acts on the yes.
- **b. A stale or reused approval:** my yes from today is used on tomorrow's different shortlist.
- **c. A board answers with an empty or cut-off list:** every remembered job would look "gone".
- **d. The final report says something the records don't support:** for example "every shortlisted job is live" when one is not.
- **e. Two runs write the approvals or memory file at the same time,** and one overwrites the other.

## 1. The failure I expect
*Which failure (from the list or your own), and why do you think it can really happen to my agent?*

**My answer:**
I expect the final report might say all shortlisted jobs are live even when one is closed. This can happen if the agent uses old information instead of checking the latest records.

## 2. How to trigger it on purpose
*What should we do to make it happen? (Claude Code will build exactly this; label it "constructed" if it is not a natural event.)*

**My answer:**
I would create a copy of the report and make it say all jobs are live when one posting's saved live-check record shows it is closed. This will be a constructed failure.

## 3. The independent check that should catch it
*Which check should notice it, and why is that check independent of the part that failed? (For example, it reads a different source.)*

**My answer:**
The checker should compare the report with the original live-check records. It is independent because it reads the saved evidence instead of trusting the report.

## 4. What I predict the check will show
*What exactly do you expect to see? For example: the gate says REFUSE with the reason "…", or a count of 1 mismatch.*

**My answer:**
I expect the checker to find one mismatch and flag the claim that all jobs are live as incorrect.

## 5. The recovery I expect to review
*After the check catches it, what should happen, and what will you check before accepting the recovery?*

**My answer:**
The agent should correct the report and remove the closed job from the shortlist. I will compare the corrected report with the records and check that the checker finds no mismatch. Any changed shortlist should need fresh approval.

## 6. My review of the recovery (written after the trigger and the recovery)
*In §5 you wrote: "Any changed shortlist should need fresh approval." The recovery reused your 03:11 approval, because the recovered shortlist has the same fingerprint as the one you approved. Is that consistent with your rule or not? What did you check before accepting it? What would you do differently?*

**My review:**
I think reusing the old approval was consistent with my rule because the recovered shortlist was exactly the same as the original approved shortlist and had the same fingerprint. Before accepting the recovery, I checked that the closed job was removed, the corrected report had zero mismatches and the gate returned APPROVE. Next time, I would also explicitly check that the approval has not expired and the live-check record is less than two hours old before reusing an approval.
