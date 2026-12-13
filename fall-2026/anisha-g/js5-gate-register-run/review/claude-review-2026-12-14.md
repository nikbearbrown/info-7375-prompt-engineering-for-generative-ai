1. The gate was never run on the agent's live-run shortlist, and its main REFUSE comes from the same labels the evaluation uses.
   - Problem: The live run's shortlist was empty. The gate was tested on the three postings the agent kept in the 20-posting evaluation. It refused them only because two of the three were on the must-skip list, which is the same set of hand labels the evaluation compares the agent against.
   - Evidence: logs/run_dec13_STOPPED_AT_S11.txt says "[S6] filter v1.2 on 233 new postings: kept 0". The proposal in out/result.md matches exactly the three keeps in that file: #7 Data Analyst Intern, #15 and #16 FP&A. FRICTIONAL Sitting 2 says the gate "refused the 3-job shortlist because two jobs were on my must-skip list". packet/05 still calls this "The gate on the agent's real proposal".
   - Why it matters: The must-skip check only knows 20 hand-labelled postings. On any real posting outside those 20, `pid in must_skip` is always false, so this REFUSE path does nothing. The REFUSE was built into the setup; it doesn't show the gate catching a bad proposal. (I can't see out/dec13/proposal.json or shortlist.json to confirm where the 3 postings came from.)

2. The evaluation can't embarrass the agent the way it's reported, and read honestly it already does.
   - Problem: Agreement is reported with no baseline.
   - Evidence: out/eval/result.md gives "My skip rate: 18/20 = 90%" and "Agreement: 17/20".
   - Why it matters:
     - An agent that skips everything would agree on 18 of 20, which beats the real agent's 17.
     - Only 2 postings are labelled "keep", and the agent got 1 of them, so precision and recall rest on 2 items.
     - 3 of the 18 skips (#1, #2, #12) are dead postings that any agent skips automatically ("not in today's list").
     - APPROVAL.md §5 says Claude Code chose the 20 candidates, with no stated sampling rule. They could just as easily have been picked to be easy.
     - The FP&A misses were caused by "matches on keywords". That's the exact trap §5 predicted, and it isn't discussed as a filter defect.

3. The "independent check" doesn't detect the failure that was predicted (stale data). It only detects a planted contradiction.
   - Problem: The checker only confirms that each shortlisted posting has a "live" record. It never checks how old that record is.
   - Evidence: FAILURE_PREDICTION §1: "the agent uses old information instead of checking the latest records". out/claims/graph.md C7, recomputed as: "every shortlisted id has a live record".
   - Why it matters:
     - A report built on a live record that is days old would be marked SUPPORTED. Only a planted "gone" record produces CONTRADICTED.
     - The constructed claim gives itself away: "liveness taken from my memory of 2026-11-30, NOT re-checked".
     - It says "2 of 2", but the approved shortlist had 1 posting.
     - The evidence file sits in out/failure/ and appears to have been built along with the fake report. Then the checker isn't independent of the trigger; it reads data from the same constructor. (I can't see out/failure/live_records.json or how it was produced.)

4. The recovery contradicts the student's own prediction, and the final report's main claim is already stale by her own rule.
   - Evidence:
     - FAILURE_PREDICTION §5: "Any changed shortlist should need fresh approval."
     - FRICTIONAL Sitting 3: "I accept the recovery because the original approved shortlist and fingerprint were restored."
     - The final report headline (packet/08): "Every shortlisted job is live".
   - Problem:
     - Putting back the old approval isn't a reviewed recovery. No new live check or new approval is recorded.
     - C7 relies on a GET "at approval" (03:11 IST). APPROVAL §2b only trusts a live check for 2 hours, yet the report states liveness in the present tense with no time attached.
     - Sitting 3 has no commit hashes, unlike Sittings 1 and 2. So "prediction committed before trigger" can't be checked from the log.
   - Why it matters: The recovery and its review are a required deliverable, and here they're weak and contradict the student's own plan.

5. The approval predicate is only partly enforced, and some of its inputs can be forged.
   - Evidence (js5/gate.py):
     - `approve(proposal, approver, at)` takes any approver name and any timestamp from whoever calls it. The only check is `approval.get("approver") not in APPROVERS`, a string comparison.
     - `decide()` trusts the stored `approval["expires_at"]` instead of recomputing `approved_at + EXPIRY`.
     - Nothing checks that `approved_at <= now` or that the approval came after the run.
     - APPROVAL §2b says postings must be checked live "Before approval", but the code measures freshness against `now`, the time of the decision, and never against `approved_at`.
     - `approve()` checks none of the predicate itself.
   - Why it matters:
     - Claude Code, or any script, can produce a valid "Anisha" approval. REGISTER §3 ("reject approvals from anyone other than me") and packet/03 ("only I can") are therefore unenforced.
     - Test #2 only rejects the literal name "Claude".
     - Smaller point: the fingerprint assumes pay and requirements are inside `text`. If the parser stores pay separately (for example a structured salary field), a pay change wouldn't cancel the yes. (I can't see the parser.)

6. The scenario #12 fix creates a false negative in the dangerous direction, and nothing tests for it.
   - Evidence: `work_auth_mention` drops any sentence that matches `EEO` ("regardless of|without regard to|equal (employment )?opportunity"). Sentences are split only on `[.!?]\s+`.
   - Problem:
     - A sentence like "As an equal opportunity employer we require candidates to be authorized to work without sponsorship" is ignored.
     - Greenhouse and Lever text often comes as HTML or lists with no sentence-ending punctuation. Then the whole posting can be one "sentence", and an EEO phrase anywhere in it hides a real sponsorship restriction.
     - In the other direction, `sponsor` matches "we sponsor hackathons".
   - Why it matters: Escalation is the main safeguard for work authorization. The regression test covers only the false alarm, not this false negative.

7. The escalation target doesn't make sense for a fictional persona and contradicts the student's own rule.
   - Evidence: APPROVAL §4c, REGISTER §5 and `ESCALATE_TO` all route to "the university's international student office". APPROVAL §5 says: "If her authorization is unknown, the agent should ask me."
   - Problem: A real office can't decide eligibility for Nadia, who is fictional. Her status is a persona fact that belongs in persona/resume.json, and its owner is the student. Escalating also means sending project data to an outside party, which the register doesn't cover. And `escalate_to` is just a string; there's no mechanism, owner response or record behind it.
   - Why it matters: The required "stop and ask a person" case names a person who can't actually answer the question.

8. Several "never" rules are enforced only by documents, not code, and the gate doesn't control any action.
   - Evidence:
     - packet/03 lists "Apply, email, message, log in, store another person's data | never | my never-list, REGISTER.md §3".
     - packet/08 gives as proof of "Nothing was sent anywhere" a quote of the register's intent ("send emails or messages").
     - decide() returns a dictionary, and nothing shown uses it to block an action.
     - §6 says to show "the most relevant ones first", but the code takes `ids[:budget]` in list order.
     - Postings 6–8 are never checked for must-skip, closed status or work authorization before being marked DEFER.
   - Why it matters: A statement of intent is being offered as evidence of behaviour. Real enforcement for HTTP actions may live in js4/policy.py, which I can't see. For "store another person's data" and "collect private personal data", no enforcement is cited at all.

9. The register is incomplete and contradicts itself on other people's data.
   - Evidence:
     - Row 3 publishes the full parsed posting texts on GitHub labelled "public".
     - The note under the table admits "Names of people inside posting texts were not checked".
     - §4 says the recruiters named in postings "have not given me personal consent", and §3 forbids storing other people's data.
   - Problem:
     - Rows are missing for logs/, state/versions/seen.v*.json (the memory), fixtures/, and the constructed out/failure files.
     - There's no row for data sent to Anthropic: Claude Code sessions, and `claude -p` in JS4, both send file contents off the laptop.
     - Row 1 says copies are kept only "During each run", but rows 2–3 keep them "Until grading is complete". That has no date and no named trigger.
     - "Delete … GitHub history" doesn't reach forks or clones.
     - The way to contest a result ("ask me") gives an affected employer no channel and no way of knowing they were rejected.
   - Why it matters: These are the data-handling and consent requirements of the brief.

10. Some claim-graph verdicts are checked too weakly to support the claims.
    - Evidence:
      - C10 and C11 are "SUPPORTED" because "all expected lines present" in a text log. The tests and the 10 deliberate wrong versions are never re-run, so an edited or stale log would pass.
      - C2 says "blind, before seeing the agent's decisions", but is verified only by "file hash matches the frozen one". That proves the file hasn't changed since it was frozen, not that it was frozen before the agent's output was seen. Only commit order can show that (a7e9214 before 07bb0ce), and I can't see the git log.
    - Smaller robustness point: decide() compares `datetime.fromisoformat` values that mix offsets (IST +05:30 in the logs, ET in the tests). Any timestamp with no offset will crash with a TypeError instead of returning DEFER.

Files I didn't have, which some findings depend on: js4/policy.py, js4/run.py, the parser, out/dec13/proposal.json and shortlist.json, out/failure/live_records.json, out/report/report.md, eval/candidates.md, persona/resume.json, the logs, and the git history.