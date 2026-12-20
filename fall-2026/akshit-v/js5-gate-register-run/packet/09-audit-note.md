# 09 · Audit note and Gap Account

> **Written by me.** The reviewer's reply is saved unchanged in `review/`.

## My prediction (before the review): what will a reviewer find?

A reviewer will ask how much of the decision making was done by me. (Something which the TA also pointed out in JS4.) Whilst I have used verbatim my ‘controlled failure’ prediction (from the choices given by Claude), decisions (both in APPROVAL.md and in the register) are my own – even when Claude wrote them. Again however, it is difficult to check this solely from looking at the packet.

## The reviewer and the findings

[Claude Code] **Who:** a fresh Claude Code session (`claude -p`, `claude-opus-5-5`, `--safe-mode`, no tools, no session persistence), session `276b6eb3-7d96-4492-b191-1b434a86ae2f`, asked at 2026-12-13T16:00:06+00:00 UTC, after my prediction was committed (`9b03bb2`).

**What it was given:** only `README.md`, `APPROVAL.md`, `REGISTER.md`, `CONTROLLED_FAILURE.md`, `claims/GRAPH.md`, `packet/01-brief.md`, `packet/02-data-boundary.md`, `packet/03-action-surface-map.md`, `packet/04-plan.md`, `packet/05-gates.md`, `packet/06-premortem.md`, `packet/07-evidence.md`, `packet/08-artifact.md`, `packet/09-audit-note.md`, `packet/10-transfer-reflection.md`, `packet/LINKS.md`. It could not open code, logs, links or commits. Prompt: `review/reviewer_system_prompt.md`; exact input: `review/reviewer_input_20261213T160006Z.md`.

**Its reply, verbatim** (also `review/claude_review_20261213T160006Z.md`):

> # Audit of the Job-Search Agent 5 packet
>
> I had only the text of the documents above. I could not open the code, the logs, the commits, `review/`, `eval/cases.json` or any linked file. Where a finding depends on what those files say, the finding says so.
>
> ## Finding 1: Almost none of the gate's rules ran on real data, and "Checked" implies they did
> - **Where:** README.md, Sign-off, "Checked" and "Not checked"; REGISTER.md, Deferral
> - **What is wrong:** The real run evaluated 558 postings, skipped 554 by scope or filter, and kept 4, all live. So the real data never exercised the dead-posting skip, the "does not sponsor" skip, the location skip, escalation, deferral, or refusal. "Not checked" lists only location, the attention budget, Lever and sponsorship statements. "Checked" says the rules "behave as APPROVAL.md says", and the only basis for that is unit tests and the evaluation set.
> - **Evidence:** "every real skip that day was scope (411) or filter (143)" (411 + 143 = 554; 558 − 554 = 4). "**The skip, escalation and deferral rules** behave as APPROVAL.md says, including the false friends found on real postings". REGISTER: "It has not happened on real data: 0 refusals on 2026-12-13."
> - **Severity:** high
>
> ## Finding 2: The controlled failure cites a decision in APPROVAL.md that does not exist
> - **Where:** CONTROLLED_FAILURE.md §1
> - **What is wrong:** The choice of failure is credited to the student and cited to "APPROVAL.md, answer 7". Section 7 of APPROVAL.md has only answers 1 (work authorization) and 2 (unplaceable location). The quoted phrase appears nowhere in APPROVAL.md. The only related line is in §3, in the text Claude drafted around the student's quotes.
> - **Evidence:** "The failure itself was my choice earlier (APPROVAL.md, answer 7: "shortlist that changes after my yes")." APPROVAL.md §3: "This is shown on a real proposal by changing one posting."
> - **Severity:** high
>
> ## Finding 3: The student's "own words" review of the recovery contains an unfilled either/or
> - **Where:** CONTROLLED_FAILURE.md §3, "My review of the recovery (my words)"
> - **What is wrong:** Whether the student re-read the four postings before the second approval is the fact that decides whether that approval means anything. The text leaves it as a template choice that was never made. The same paragraph also says the gate was "re-setting" the responses to 200. It re-checked them; it did not reset them.
> - **Evidence:** "And/or I did/ did not re-examine the four postings before entering my second ‘yes’." "the gate performed an automatic check (re-setting all four responses to 200)"
> - **Severity:** high
>
> ## Finding 4: The prediction is Claude's wording and describes a scripted outcome, so "my prediction held" proves little
> - **Where:** CONTROLLED_FAILURE.md §1–2; packet/06-premortem.md; README sign-off "By hand"
> - **What is wrong:** The prediction text was taken verbatim from Claude's option C. The trigger script, written before the prediction, inserts a skipped posting into the approved list. The "prediction" therefore restates what the script was built to do, and its "holding" was guaranteed. The one thing that actually went unexpectedly, the misleading "approved" message, was not predicted. Even so, the sign-off lists the prediction under "By hand".
> - **Evidence:** "I took option C's wording as written." "`experiments/controlled_failure.py`, written before this prediction". Sign-off "By hand": "my controlled-failure prediction (chosen from Claude's three drafts)". 06: "the failure I predicted was real".
> - **Severity:** high
>
> ## Finding 5: "Checked" rests on tests the signer never ran, and the claim graph checks labels, not truth
> - **Where:** README.md sign-off; claims/GRAPH.md (C5, C12); packet/LINKS.md
> - **What is wrong:** The checks named `Fingerprint::*`, `Predicate::*`, `AttentionBudget::*` and `Rules::*` were written and run by Claude, and the sign-off admits the student ran none of them.
>   - C5's parenthetical about the terminal check is "supported" only by the string "Akshit Verma" at `0/by`.
>   - C12 is "supported" by the agent's own `verified` status labels.
>   - The link checker confirms that a phrase exists in each target, not that the target supports the claim.
> - **Evidence:** "**By a test I wrote before reading Claude's code:** none." "**My own run of the test suite**" (under "Not checked"). C5: "The approval on record is by Akshit Verma (the gate refuses decisions from anything without a terminal)" → `0/by`.
> - **Severity:** high
>
> ## Finding 6: Required deliverables are blank, and the README describes the packet as done
> - **Where:** packet/09-audit-note.md, packet/10-transfer-reflection.md, README sign-off
> - **What is wrong:** The reviewer's findings, the student's judgments, the Gap Account, the ship/narrow/defer/stop decision, both transfer answers and the signature are all empty. The README timeline puts "the packet" at 09:13–09:31 with no caveat. I cannot see `review/`.
> - **Evidence:** 09: "_(filled after the review: who reviewed, when, what they were given; each finding as they wrote it)_". 10: "____________" under every heading. "**Signed or withheld:** ____________".
> - **Severity:** high
>
> ## Finding 7: The gate treats "cannot check live" as "no", but APPROVAL.md and the sign-off say it should be "not yet"
> - **Where:** CONTROLLED_FAILURE.md §2 vs APPROVAL.md §4 vs README sign-off
> - **What is wrong:** The gate's two reasons for "no" include a `cannot_check` liveness result. Under the student's rule, `cannot_check` should defer, not refuse. Either the code contradicts the rule, or the record mislabels a deferral as a refusal.
>
>   The "second independent catch" is also not a scope check. Scope is not one of the six predicate conditions in §2, so an out-of-scope posting is caught only incidentally, because Ashby cannot be live-checked.
> - **Evidence:** APPROVAL §4, "not yet" row: "A consequential claim (live, sponsorship) is cannot_check → re-check before deciding." CONTROLLED_FAILURE: "**no**, for two independent reasons … "ashby:snowflake:1af751fb-…: live is cannot_check now"". Sign-off: "says "not yet" when liveness can't be confirmed".
> - **Severity:** medium
>
> ## Finding 8: The evaluation set changed between runs, and its numbers disagree across documents
> - **Where:** README.md timeline and commands; packet/07-evidence.md; packet/03
> - **What is wrong:**
>   - **Case count:** The set was "committed before it ran" with 16 cases. Run 2 had 17, so one case was added after run 1 exposed a bug. "Committed before it ran" is not true of the run that is reported.
>   - **Unexplained misses:** The two mismatches in 15/17 are never identified.
>   - **Session counts:** The README says the evaluation uses 14 Claude sessions. 07 reports 18 Claude readings. 03 caps sessions at 15 per run.
>   - **Mislabelled known failure:** The keyword-stuffed job was tested and got through, which makes it a known failure. It is filed under "Not checked".
> - **Evidence:** "16 cases (10 real, 6 CONSTRUCTED)"; "13/16 as expected"; "17 cases, **53% skipped**, 15/17 as expected, 16/16 components"; "14 Claude sessions"; "18 repeated Claude readings"; "at most 15 per run".
> - **Severity:** medium
>
> ## Finding 9: The student's deferral case was turned into a refusal
> - **Where:** REGISTER.md, Deferral
> - **What is wrong:** The student describes a stop-and-ask: when the rule and Claude disagree, "the agent stops and I read the sentence myself". Claude implemented it as a refuse. APPROVAL.md §4 treats refuse and defer as distinct answers. APPROVAL.md also never says that a rule/Claude disagreement makes a claim `failed`, so that reinterpretation is Claude's, not the student's. It has never fired on real data.
> - **Evidence:** "the agent stops and I read the sentence myself" vs "[Claude Code] … a sponsorship claim whose check disagrees with Claude's reading is **refused**".
> - **Severity:** medium
>
> ## Finding 10: Several "my words" passages read as rewritten text, some garbled to the point of inverting their meaning
> - **Where:** APPROVAL.md §4–5; REGISTER.md header; packet/09
> - **What is wrong:** The short quoted decisions are terse and contain typos, such as "shoud" and "I will approve shortlist". The "Why (my words)" passages are long and polished, and some say things the student cannot mean.
>   - The skip rationale in §5 inverts the rule it is meant to justify.
>   - §4 talks about "votes", which do not exist in this system.
>   - REGISTER promises three corrections and shows one.
>   - 09 concedes that Claude wrote decisions, and it is the student's own text.
>
>   This is exactly the authorship question the student predicted a reviewer would raise.
> - **Evidence:** "I don't post anything regarding a sponsorship because lots of sponsors do not sponsor and if I didn't I would be discarding the majority of the good jobs." "as those that did not get that many votes the first time." "including three wording corrections I made". 09: "decisions … are my own – even when Claude wrote them."
> - **Severity:** medium
>
> **Smaller issues, not counted above:**
> - 04-plan says "fetch the four boards"; every other document says three.
> - REGISTER deletes the raw board responses on 2026-12-20, but the approval stays valid until 2026-12-23.
> - "Never: store another person's data" is asserted although postings were never searched for names.
> - The misleading "approved" wording in the gate's message was found and left unfixed.

## My judgment of each finding: genuine or false positive, and why

1. True. Only scope (411) and filter (143) caused skips during the actual running. As indicated in the README, this is based on testing and the assessment data. This needs to be stated.

2. True. My response to open question 7 was discussed verbally and has not been recorded within APPROVAL.md. It continues to only include open questions 1 and 2. Responses made verbally must be recorded to be recognised. I am recording this now, with today’s date.

3. True for the assessed version. Include details of any changes (or state if none have been made).

4. True factually. However, the conclusion is over-assertive. Although the activation script was recorded prior to my prediction, I retained option C’s language. Furthermore, I selected which aspect I would not be able to predict. The result could not therefore be guaranteed until the gate was run. Although my prediction is not as good an indication of my judgement as if I had composed it myself, it still holds some merit.

5. True. No testing was undertaken. Furthermore, the parenthetical comment in C5 is outside the trail recorded. Lastly, C12 validates the agent’s own confirmed tags not external ones. Although the hyperlink tool verifies that the relevant expression exists, it does not establish whether or not the referenced file backs up the statement.

6. True at the time of assessment. The packet was incomplete and sections 09, 10 and the sign off completed it.

7. Partially a false positive. The code does conform to my rule. Within gate.py, the ‘cannot_check’ command alone results in the response ‘not yet’. It was only displayed under the ‘no’ category as the fingerprint validation had previously rejected it. The reviewer is correct regarding the language. Nevertheless, ‘No, for two independent reasons’ is excessive. Had just the second of these reasons applied, the appropriate reply would have been ‘not yet’. I am rectifying this.

8. Varied. There is agreement in the figures – 14 Claude usages for each assessment; 18 sponsorships in total for both assessments and 15 is the agent’s additional limit. However, there is no information as to why these figures exist and so the ambiguity is reasonable. The README ought to mention that the 17 th instance was introduced following assessment 1. It is indeed incorrect to categorise the keyword-heavy task under ‘Not checked’. Despite this, it was tested and was unsuccessful.

9. True. Whilst I state that "stops and I read the sentence", the code rejects this and displays the sentence. I am continuing to use the rejection function as this is the more cautious approach. Should I wish to, I can then read-reapprove. I have kept my wording in REGISTER.md; the labeled note under it explains that "stops" means the code refuses the posting and shows it to me. [Updated by Claude Code at my request after this judgment was committed (`53a1c1b`); it first said: "I am adapting my language to align with that of the code."]

10. True. I have written the 'why’ sections. And are correct that some of the sentences are ambiguous (for example the ‘skip reason’ – "I don't post anything regarding a sponsorship because…" and also ‘votes’). I would also like to add that after identifying this I then amended my judgement (contrary to what is stated in the version you submitted – 53a1c1b).

Further points. ‘Four boards’ is a false positive. The run successfully locates four – one of which is the deliberately created 404 board. The remaining three are correctly identified.

## The Gap Account: what a reviewer of that kind could never reach

Claude managed well using just the information provided to identify parts of text which did not conform to code; and differences between the README file and what was executed. There are four categories of things beyond the scope of Claude’s analysis:

Conversations. Whilst my response to open question 7 did exist (finding 2) – and whilst my ‘my words’ sections were also created in conversation – only I could explain why the quoted text did not comply with the rules (finding 10). The reviewer could recognise that there was non-compliance.
Decision-maker. Whilst Claude recognised that I used the same wording as option C (finding 4), it could not recognise why I had made this decision – nor could it recognise which options I had discounted.
Common blind-spots with the author. Much of the packet was generated by Claude. Again, errors commonly produced (or accepted) by such models are most likely to escape both the author and the reviewer. Additional files will not overcome this issue – only a non-Claude reviewer would.
External information. Claude could not recognise how thoroughly I analysed the 4 postings, nor details of what was displayed on the relevant online boards on the day that the packet was executed. Nor could it recognise whether or not any of the omissions would have had any impact on a genuine job applicant – as Jack Spencer is also a simulated entity, and the agent never communicates with employers.
