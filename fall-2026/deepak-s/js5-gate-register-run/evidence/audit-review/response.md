# Review: Job-Search Agent 5 packet (Deepak Kumaran T S)

I checked only the files I was given. These files mention REPORT.md, CLAIMS.md, CONTROLLED_FAILURE.md, SIGNOFF.md, the evidence files, the code and the commit history, but I did not have them. I have flagged a claim about those files only where a document I was given makes it.

---

**F1. The audit note, the Gap Account and the decision are missing, but other documents say they exist.**
- **Where:**
  - `packet/09-audit-note.md` §2–4: "(added after the review)" and "(added after the review, in my words)".
  - `packet/10-transfer-reflection.md` has a header line and nothing else.
  - `packet/01-brief.md`: "The answer is in [the transfer reflection] …"
  - `packet/07-evidence.md`: "Every claim in the final report is traced to a record … 33 supported, 0 UNSUPPORTED".
- **What is wrong:**
  - There is no review and no judgment of any finding as genuine or false positive.
  - There is no Gap Account, no ship/narrow/defer/stop decision, and no "hand to an agent" or "keep practicing" task.
  - 01-brief says the answer is in a file that is empty.
  - The 33/0 claim check ran before the decision existed, so it cannot cover the final report.
- **Why it matters:** Together these components are worth 18 points (12 and 6). The brief also asks for "the decision … with the reasons" and "a Gap Account." The packet says these parts exist and are verified when they do not.

**F2. The approval can be written by the AI, and nothing a grader can see ties it to a human.**
- **Where:**
  - `packet/03-action-surface-map.md`: "`approve`, `revoke` … | Claude Code, only from my AskUserQuestion answer | approver name … this is not authentication".
  - `REGISTER.md` Never #8: "approve anything itself".
  - `APPROVAL.md` provenance: "private log items 18 to 25".
  - `REGISTER.md`: "`private/` is in .gitignore and never committed".
  - `packet/05-gates.md`: "Cleared by" is supported only by the link phrase "Deepak Kumaran T S".
- **What is wrong:**
  - The process that writes `approvals.json` is Claude Code.
  - The predicate checks only that a name string matches.
  - The only record that the human actually answered (the AskUserQuestion log) is kept out of the repository on purpose.
  - So an approval the AI wrote unprompted would look exactly like a real one. The evidence for "who cleared which gate" is just that a name appears in a JSON file.
- **Why it matters:** This is the central claim of Step 1, that "somebody has to be accountable." Never #8 cannot be enforced or checked in this design. The audit note predicts "Approver is just a name" but does not mention that the AI is the one writing the approval.

**F3. The controlled failure was seeded, it is not shown how the 404 was produced, and the recovery has not been reviewed.**
- **Where:**
  - `packet/09-audit-note.md`: "the closure was simulated with a real 404 body".
  - `packet/05-gates.md`: "The same proposal after a SEEDED closure".
  - `packet/06-premortem.md`: "this matches the expected observation word for word".
  - `packet/08-artifact.md`: "the recovery proposal holds 2 items and waits for a fresh decision".
- **What is wrong:**
  - If a stored 404 body was injected, the independent check (a fresh GET to the posting's own endpoint) was not exercised. Only the gate's handling of a 404 was. No document says where the injection happened.
  - A word-for-word match between the prediction and the observation suggests the gate's reason string was written to match the prediction. It is not independent confirmation.
  - The brief requires a "reviewed recovery." The recovery is still waiting for a decision, so it has not been reviewed.
  - The real approved shortlist was changed by a simulated event. The packet does not say which posting was dropped or whether it is actually still live.
- **Why it matters:** This is worth 12 points: "triggered, caught by an independent check, recovered with review." Two of the three parts are not shown.

**F4. The evaluation set was chosen so that it would be skipped, and the one test that fooled the agent is counted as a success.**
- **Where:**
  - `APPROVAL.md` §5: "two per category, plus the day-3 live keeps". The table has seven rows and only one keyword-only item.
  - `APPROVAL.md` §5: "Both authorization items have no role word, so filter v1 would also reject them" and "Both dead items are already absent from the day-2 lists".
  - `packet/07-evidence.md`: "Skipped 7 of 10 … The keyword-only item was skipped only because it had closed. Filter v1 still keeps it."
  - `APPROVAL.md` §5: "What happened when I tried to fool my own agent is recorded in Phase 3e."
- **What is wrong:**
  - The 7/10 result follows from how the set was built: 7 items were chosen to be skipped and 3 were known keeps.
  - Four of the seven are skipped trivially, either because the posting is not in any list or because the filter rejects it before any gate check.
  - The agent was fooled by the keyword-only item, but it is counted as a skip because the posting closed.
  - The "two per category" claim is wrong: the keyword-only category has one item.
  - The "tried to fool my own agent" result is not in the packet.
- **Why it matters:** The brief asks for a set that "can embarrass the proposal" and for "what you found when you tried to fool your own agent." The skip rate as reported says nothing about discrimination. Only the two location items could show it, and the packet does not show which mechanism rejected them.

**F5. The link check confirms that a phrase is present, not that the claim is true.**
- **Where:**
  - `packet/LINKS.md`: "A link passes only when its target opens and the quoted phrase beside it appears there. Result: 48 links, 48 pass".
- **What is wrong:** Many phrases are only headings or names, so the claim next to them goes unchecked. Examples:
  - "Transfer reflection" passes against an empty file (see F1).
  - "Its stop conditions and refusal paths still hold" is checked only against the heading "4. Stop conditions and refusal paths".
  - "nothing: no code path exists" is checked against "The agent may never", which is a policy statement, not a search of the code.
  - The REFUSE with "fingerprint mismatch" is checked against "fingerprints differ: True". That shows the fingerprints differ, not that the gate refused.
  - Each packet file links to LINKS.md using LINKS.md's own title, which is circular.
- **Why it matters:** The brief says "a link is a claim, so open each target and confirm it says what the link says." The "48 pass" result stands in for that verification and overstates it.

**F6. The Never rule on other people's data is narrowed, and the data labeled personal is kept indefinitely.**
- **Where:**
  - `REGISTER.md` Never #6: "store another person's data … in state, notes, proposals, approvals, evaluation, reports or the packet".
  - Data table: role mailboxes are labeled "personal (the stricter choice)", yet "The dataset text keeps the role mailbox … 30 occurrences per day". The deletion entry says "`git rm`. History keeps old commits … which I have not done".
  - `packet/02-data-boundary.md`: "Nothing about a person is derived into state, notes, proposals, approvals, evaluation, reports or this packet", supported only by an email scan, while "Not checked: personal names".
- **What is wrong:**
  - The brief's rule ("store another person's data") has no list of exempt files. The register writes the rule to leave out exactly the files where the personal data actually sits: raw bodies and datasets.
  - The deletion method does not delete anything from git history.
  - "Nothing about a person" covers names, but the only check run looks for email addresses. ESCALATE records store an "exact quote" from posting text, and no one checked those quotes for names.
- **Why it matters:** This affects the register's Never and Data answers, which are scored. The student's own "minimized" statement is contradicted by 30 copies a day kept in a public repository.

**F7. DEFER and ESCALATE are never shown being returned by the gate.**
- **Where:**
  - `APPROVAL.md` §4–6.
  - `packet/05-gates.md` shows only APPROVE and two REFUSE outcomes.
  - Day 3 had "3 items", against a budget of 5.
  - Both authorization items are rejected by the filter before the gate.
  - Predicate #5: "the review was within the attention budget".
- **What is wrong:**
  - No shown record has a queue longer than 5, so DEFER is never exercised.
  - No authorization posting gets past the filter, so ESCALATE is never reached in the real pipeline. The evaluation runner sets that check off by running it on every item.
  - Predicate #5 can only count items. It cannot check that a human read the full posting text.
- **Why it matters:** The brief says "The gate must be able to say no, not yet, and 'this needs someone else.'" Only "no" is evidenced.

**F8. The independence and coverage claims are broader than what is shown.**
- **Where:**
  - `packet/07-evidence.md`: "In JS5 every gate item gets a new GET to its own endpoint, separate from the board list".
  - `packet/06-premortem.md` lists "an Ashby posting checked only by list membership" as a failure that has not been triggered.
  - `packet/01-brief.md`: "watches six public job boards".
  - The scope includes "stripe-js2-nonexistent (the deliberate 404)".
  - `packet/04-plan.md`: "`loop`, exit 3 (INCOMPLETE …)".
- **What is wrong:**
  - If an Ashby check means "is it still in the list," it re-reads the board list. That breaks APPROVAL predicate 4 for 2 of the 5 real boards.
  - "Every gate item" is true for day 3 only because day 3 had no Ashby items.
  - "Six boards" includes one board that never exists, so real coverage is five.
  - Every run ends INCOMPLETE, but the predicate does not require a complete run before an approval counts.
- **Why it matters:** Independence was the JS4 grading point that this packet says it fixed. The scope of what an approval covers is overstated.

**F9. The "(my words)" statements contradict the rules they are meant to endorse.**
- **Where and what is wrong:**
  - **Expiry.** APPROVAL §1 (my words): "expires after 48 hours or when a new run changes the evidence". The rule says any new run ends the approval.
  - **Contact.** REGISTER Data (my words): role mailboxes are "never contacted without my explicit approval". Never #2 and the note say "Never, even with my approval".
  - **Escalation.** APPROVAL §4 (my words): "escalated to Career Services and a human reviewer". The text says "I take the question there myself".
  - **Pause.** REGISTER Owners (my words): the "PAUSE file that stops the automation and checks the approval gate before any external data is fetched". This misstates what the PAUSE file does.
- **Why it matters:** These sentences are the only evidence of the student's own understanding. Every binding rule was "chosen … from options drafted by Claude Code." Where the student's words and the rule disagree, the rules are Claude's and the student's stated understanding is different.

**F10. APPROVAL.md says it was written before the gate code, but it states day-3 results.**
- **Where:**
  - `APPROVAL.md`: "Written before the gate code (Phase 1)" and "jobwatch/gate.py … built in Phase 2".
  - It also says the dead items were "re-checked by a fresh lookup on day 3" and "re-checked on day 3", and includes "plus the day-3 live keeps".
  - `packet/04-plan.md`: "commit be66970 … first gate code is in a later commit (52dbb42)".
- **What is wrong:**
  - The day-3 proposal (20261213T205808Z) needed the `propose` and `lookup` commands, which needed the gate code. So either APPROVAL.md was edited after the gate existed, or it describes in the past tense things that had not run yet.
  - The second case breaks the course rule "Past tense only for what ran."
  - No commit diff or timestamp is shown to settle which case it is.
- **Why it matters:** Step 1 says "Write APPROVAL.md before you build the gate." The ordering claim cannot be checked, and the text argues against it.

**F11. The evidence given for the 48-hour expiry does not support it.**
- **Where:** `APPROVAL.md` §1: "Postings change quickly: 102 postings present on day 1 were gone from the day-2 lists".
- **What is wrong:**
  - Day 1 is 20261125 and day 2 is 20261206, which is 11 days apart.
  - Losing 102 postings over 11 days says nothing about change within 48 hours.
  - "Gone from the lists" is not the same as closed. `06-premortem` says 86 of the gone-candidates were "unverified (budget)".
- **Why it matters:** The expiry is a required, scored part of the approval, and the only reason given for it is cited wrongly.

**F12. The agent is set up for a fictional persona, but the decision and escalation are about the real student.**
- **Where:**
  - `packet/01-brief.md`: the agent searches "for a fictional persona, Riley Okafor".
  - `APPROVAL.md` §5: "location is outside my markets".
  - `REGISTER.md` Deferral: "Riley's persona has no work-authorization field". The (my words) sentence says "rather than making assumptions about my eligibility". The case goes to "the university career services office".
  - The brief asks: "would you rely on it for your own search tomorrow?"
- **What is wrong:**
  - The documents use "my" for what are Riley's markets and Riley's eligibility.
  - Sending a fictional person's authorization question to a real office cannot produce an answer.
  - A decision about the student's own use cannot rest on results tuned to a persona's roles and cities. The packet does not say how the two would differ.
- **Why it matters:** The deferral case and the final decision, both scored, depend on knowing whose search this is. The documents never settle that.
