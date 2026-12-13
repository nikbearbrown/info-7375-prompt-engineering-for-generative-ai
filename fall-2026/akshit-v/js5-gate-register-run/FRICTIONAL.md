# FRICTIONAL: Job-Search Agent 5

> **How this file was made:** Claude Code created the headings and the questions at my request (2026-12-13), and wrote nothing else. **Every answer below is written by me, in my own words.** Where a tool helped me write an answer, I say so in that answer.Claude Code also listed facts from the commit log for me to draw on; the wording and the judgments are mine.

## 1. Specific, honest accounts: what I tried and what happened

**What did I do first, and why that order?** (APPROVAL.md before the gate; the evaluation set before running it.)

My answer: Initially I committed the file APPROVAL.md (81dc409, 08:48) before writing any code for the gate. The gate checks that my rules are followed – so the rules needed to be in place prior to writing the code (otherwise I may have written rules to match whatever behaviour the code displayed). Similarly I committed test data (1c77abf, 08:55) before executing it (then executed it at 544e959, 08:56). Had I selected tests based on results then my tests would have only assessed how well I was able to select test data.

**What went wrong or surprised me during the build and the runs?** (Name specific events: a test that failed, a rule that was fooled, a run that crashed, a number that was wrong.)

My answer: Pre-run testing highlighted three errors in the rules. The string “U.S.” was incorrectly divided; the plural form of ‘visas’ was missing and JS4 interpreted “without visa sponsorship” to mean that the company was the sponsor. During pre-runs another two pseudo-friends emerged in actual posts. Firstly, “gain sponsorship for enterprise wide deployments” implies business sponsorship. Secondly, there was a 1,572 character non-stop “sentence” where the word ‘sponsor’ was separated from a ‘not’ by a large distance. Evaluation run 1 failed as the non-existent post was only present in 11-24 data (this was rectified in 544e959). Most surprisingly, in evaluation run 1 (ceddf40) “cannot tell” was classed as a skip. Identical to JS3’s WV3 error, this recurred. I altered this to “not yet”.

**What happened when I tried to fool my own agent, and which attempts worked?**

My answer: The EEO ‘citizenship’ and ‘first class citizen’ terms misled a simple keyword based check – now checks look for statements that specify requirements. ‘C-level sponsors’ misled JS4’s R1 check but not v2. As I had forecast, the highly-keyworded ‘Data Engineer’ sales role did pass both checks and remains uncorrected. Two of my test examples were too short (<300 characters) to be processed by the checks that they were designed to be tested against – my mistake not the agents’. I added a further example (case 17) following run 1 and marked it as such. Again, Claude’s analysis of who sponsored each example was accurate – 18/18 matches were found with the original (d2c5f01).

**The controlled failure and my recovery: what did I decide, and what did I actually check before my second yes?**

My answer: I approved four figma items (9c7d1e7). My predicted answer was also option C (b6b0039). Then a change was made which added an Ashby item to the approved list – and the gate responded with ‘no’. Rather than merely re-approving (and thereby allowing the change to stand), I decided to reject the update (at 14:09). Later, the file was reloaded (byte by byte). However, the gate continued to respond with ‘no’ – since re-loading does not reverse a rejection. At 14:10 I then re-approved. Following which – once all four items had again returned 200 responses – the gate allowed approval. Before my second yes, I reviewed the 4 posts (including title, location, salary and link) and saw that they were identical to those I had previously agreed to. The gates subsequently validated the links, which all returned a 200 response. Both fingerprint and on-line checks indicated that the file had not changed and that postings remained open. My re-check is what gives me my own second ‘yes’ (rather than a duplicate of the first).

**The audit review: what did I predict, what did the reviewer find, and where was my prediction right or wrong?**

My answer: I predicted (9b03bb2) that there would be doubt around my authorship. And that is what happened – findings 4, 9 and 10 relate to this. However, rather than just looking at the controlled failure phrases, the reviewer then looked at, amongst other things, whether my ‘my words’ sections were actually my work and if my phrasing corresponded to that in the code. I did not predict that answer 7 had never been added to APPROVAL.md (finding 2); nor that explanations were required for some numbers (finding 8) nor that the packet was not complete (finding 6). [I did not predict finding 1, that the headline skip rate came mostly from the scope rule and not from the agent judging postings]. Of the 10 (and 4 further) findings, I thought most were valid. Findings 7 and ‘four boards’ were false positives.

## 2. What I checked, changed, or learned, and what is unresolved

**What did I check myself, and how?** (By hand, in my terminal, by reading a record. Say what I did *not* check myself.)

My answer: Before approving proposals I read them. I also entered into my computer the three gate responses (approve, reject and re-approve). For each of the reviewers’ 10 points I made my own assessment. I then compared the information in the ‘facts’ table relating to these assessments with the underlying documentation. I did not perform any testing – nor did I prepare my own tests – prior to looking at the code. Consequently, comments that I make regarding whether code passed testing are based on results obtained from Claude Code (and stored data) rather than any testing that I carried out.

**What did I change because of a finding, a failed test or the review?**

My answer: Following on from reviewing my recovery (739fdb6) I changed the Checked and Known failure sections on the README file and statements C5 and C12 (80a6c2c) to accurately reflect what was tested. I then re-drafted both judgments 10 and 9. I also amended two ‘Why’ statements. My response to open question 7 was added to APPROVAL.md (b0f4655). Finally I updated the date when items were deleted – from 20th to 23rd Dec. Prior to undertaking my review, some rule changes had already been made based upon test failures and evaluations. These included splitting up the ‘U.S.’ statement, changing the plural form of visas and amending ‘without visa sponsorship’ and ‘cannot tell’ to ‘not yet’ (from being a skipped item).

**What did I learn that I did not know before this assignment?**

My answer: Headline statistics can misrepresent – and I did this both in JS3 and here – rather than reflecting an agents assessment. Whilst ‘cannot tell’ is not equivalent to ‘no’, I incorrectly used the former in both cases. Further, whilst restoring a file to a previous version is not a choice (only my new ‘yes’ should allow passage), and similarly, a Claude assessor reviewing material produced by Claude will also share Claude’s limitations. Thus reviews are only as impartial as those undertaking them.

**What is still unresolved?**

My answer: Despite attempts to include keywords, Lever didn’t retain any posts – hence no true real time Lever verification ever took place. Neither did location skipping, escalation and declining operate using real data. Excess postings (beyond 25) were only tested against a simulated post list. And I never looked at the posts to find names. Yet the gate continues to show ‘approved’ for a finger print which was in fact one of mine used to decline.

## 3. What I accepted, modified, or rejected from Claude

**What did I accept as Claude suggested it?** (Including anything I took word for word.)

My answer: I used exactly the text provided by option C. From amongst the recommendations given by Claude I selected my rules for deferring and escalating issues. For managing my attention budget I chose option (a). I adopted the text supplied by Claude Code (both for quoting and for modifying following review) around my quotes in both APPROVAL.md and REGISTER.

**What did I modify, and why?**

My answer: Following identification of some areas of ambiguity (for example ‘student boards’ actually denoting my own versions of the original board answers) by Claude, I undertook 3 amendments to my REGISTER replies. I then re-drafted my own version of my recovery evaluation.

**What did I reject or decide differently from Claude's suggestion, and why?**

My answer: Rather than using Claude’s suggestion to escalate when there were variations in the sponsorships, I chose to ‘refuse’. This is also a safe approach and can be reversed (re-approved) if required. Following identification by Claude of my REGISTER deferment wording not matching the code – I did not include his recommended addition of "corrected after the review" in my reapproval section. Instead this was added as a separate point with heading.

**My review of my own honesty in this record:** where did my written words not match what I meant or did, and how did I correct it?

My review: The key error related to the ‘my words’ title. Under this heading, I initially wrote ‘Claude prepared’ (53a1c1b) – later changing that (b0f4655) to [I initially wrote ‘Claude prepared’ (53a1c1b). Later (b0f4655) I modified this to include that I had written the ‘Why’ sections and recognised that (as the reviewer pointed out) some of my sentences were ambiguous (for example why sponsorship was skipped and ‘votes’]. Alongside this I also made some muddled sentences – one of which reversed my position relating to sponsorship. I corrected this following quotation by the reviewer. Within my reviewed version of my corrected review, I also failed to complete ‘did/did not’ – so the log did not show what I had actually verified prior to giving my second ‘yes’.

## 4. Traceability

**Which commits fix the order of events?** (From `git log --oneline` in this folder: name the ones that show something was decided or committed *before* something else.)

My answer: These commits show what was decided before what:

81dc409 → 668d546: APPROVAL.md (08:48) was committed before any gate code (08:52), so the rules came before the code that enforces them.
1c77abf → ceddf40: the evaluation cases (08:55) were committed before the first results, so the cases weren't picked after seeing the results. The exception is case 17, which was appended after run 1 and labeled as such.
d2c5f01 → b6b0039: the trigger script (08:59) was committed before my prediction (09:04). The script was fixed before I predicted, which is why finding 4 questions how independent that prediction was.
b6b0039 → 5745bc3: my prediction came before the trigger ran, so the result couldn't shape the prediction.
97cb413 → 33ebf1c: a claim with nothing supporting it was added and then removed, and both steps are visible in the history.
9b03bb2 → 15d04f4: my prediction of the audit was committed before the review existed.
15d04f4 → 53a1c1b: the review came before my judgments of it, and b0f4655 shows how I later changed those judgments.

**Which prompts, tests and records back my main claims?** (Files in `prompts/`, `tests/`, `review/`, `out/`, `claims/`.)

My answer: The records behind these are prompts/claims_v1.md, tests/test_gate.py, out/eval/results_run1.json and results_run2.json, out/approvals/…jsonl, out/controlled_failure/record.jsonl, review/claude_review_20261213T160006Z.md and claims/GRAPH.md.
