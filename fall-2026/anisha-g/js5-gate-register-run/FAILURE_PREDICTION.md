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

## 2. How to trigger it on purpose
*What should we do to make it happen? (Claude Code will build exactly this; label it "constructed" if it is not a natural event.)*

**My answer:**

## 3. The independent check that should catch it
*Which check should notice it, and why is that check independent of the part that failed? (For example, it reads a different source.)*

**My answer:**

## 4. What I predict the check will show
*What exactly do you expect to see? For example: the gate says REFUSE with the reason "…", or a count of 1 mismatch.*

**My answer:**

## 5. The recovery I expect to review
*After the check catches it, what should happen, and what will you check before accepting the recovery?*

**My answer:**
