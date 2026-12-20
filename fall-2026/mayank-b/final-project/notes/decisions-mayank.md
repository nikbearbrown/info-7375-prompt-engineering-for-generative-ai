# Mayank's decisions, verbatim

Each answer is copied exactly from Mayank's chat message, with the UTC time Claude Code recorded it ("before" that time). Claude Code asked open questions; where it gave facts to decide from, that is noted.

## D1. Which project (recorded before 2026-12-19T07:52:26Z)
Context: Claude Code compared idea 6 (Source Check, the October pitch) and idea 8 (the job-search agent) with facts on what existed, what was missing and the time each needed; it said its own lean had earlier been 8 for time reasons.

> "6, it's my own October pitch and I have reviewed the TA's feedback which i couldnt implement properly in the JS assignment, so I want to work in accordance with the feedback I received, deciding not choosing and working on my own"

## Q-open-1. A question Mayank raised (recorded 2026-12-20T05:20:44Z; answered in D2)
Context: Claude Code explained the dropped-condition-word risk from PROJECT-BRIEF.md §6. It then reported, from reading slice/source_check/checker.py and slice/data/cases.json, that the October checker picks the policy version by the date the check runs (`today`), and that the cases carry no booking, travel or answer date.
> "Which date picks the policy version, the booking date, the travel date, or the date the bot answered?"

## D2. Which date picks the policy version (answer to Q-open-1, recorded 2026-12-20T05:24:05Z)
Context: Claude Code showed that the October checker uses the date the check runs, and gave the example of RFD-2026-01 (90 days) changing to RFD-2027-03 (60 days) on 2027-03-01.
> "the booking date, as generally all the refund processes check the dates of the initial transaction and then count the days for refund policies"
Follow-ups answered in D3.

## D3. Follow-ups to D2 (recorded 2026-12-20T05:37:34Z)
Context: Claude Code asked three open follow-ups: topics tied to travel rather than purchase; a missing or unreadable booking date; and whether the booking date decides both the version and where counting starts.
> "1. Topics tied to travel, not purchase
>
> Yes, the booking date still picks the version, because the customer made the purchase under those rules. But the checker also looks at today's version for that topic. If the two doesnt match on the claim, it's a HOLD with a "policy changed since booking" reason, and a person decides.
>
> 2. Booking date missing or unreadable
>
> HOLD. Without a booking date I can't pick a version, so the claim can't be checked, and "can't be checked" is a HOLD by our own rule. falling to the latest version is how a wrong answer gets a PASS. The booking date should come from the ticket record, not from Claude reading the text.
>
> 3. Version vs counting
>
> No, they're separate. The booking date picks the version, and the rule's own anchor decides where counting starts: booking, departure or travel. So each rule needs an anchor field, and the checker compares anchors too. "90 days of travel" vs "90 days of booking" should HOLD. Rebooking is the case where the two dates can differ, so for v1 any changed booking HOLDs until the rule is written down."

## D4. Two readings of D3 confirmed (recorded 2026-12-20T05:45:14Z)
Context: Claude Code asked him to confirm or correct two places where its build went beyond his words: (1) an unknown rebooking status HOLDs (test marked EXTENSION); (2) the today's-version check applies to every topic, not only travel-tied ones.
> "Unknown rebooking status. If the ticket record doesn't say whether the booking changed, I HOLD it. I applied your "can't be checked is a HOLD" rule to that field; this test is marked EXTENSION. - yes"
> "Today's-version check on every topic. You gave that answer under "topics tied to travel". I read it as applying to every topic, refunds included. Is that what you meant? - yes, you got it right"

## D5. The gate contract: answers to the 6 gate questions (recorded 2026-12-20T06:15:33Z)
Context: Claude Code asked six open questions (who reviews and what they see; reviewer actions; what an approval is tied to; how long it lasts; what Source Check must never do; what happens when the checker isn't sure), each with points to think about and no options.
Note: in answer 2 he wrote a parenthetical aside addressed to Claude Code, saying it pointed to answer 4 and asking that it not be included in his answer. It is removed below at his request and marked [aside removed].

> 1. Who reviews a held answer, and what must they see?
> A support supervisor trained on the policy, because a supervisor is more likely to know when a policy changed.
> They should see the original draft, every claim Claude extracted with its source_quote, the policy line each claim was checked against, with version id and effective date including today’s version if it differs from the booking date version, booking date, travel date, and fare type, the hold reasons in simple languge. However customer's name, email, payment details shouldn’t be visible to them
>
> 2. What can the reviewer do, and what happens after each?
> - Approve: the exact text they saw goes to the outbox. A reason is required, because they're overriding the checker and that's what an auditor will look at first.
> - Reject: the customer gets a fixed fallback line ("a member of our team will follow up with you"), and the case goes to a human reply queue. Never silence, because a customer getting nothing is a bad experience and in some cases customer loss. A reason is required here as well so I can see patterns in what the bot gets wrong.
> - Edit: the edited text is a new draft with a new hash. It goes back through extract and check from the start. Their old view doesn't count for the new text.
> - Defer: it stays in the queue marked deferred, with a short reason. It can't be deferred past the max wait [aside removed], after which the customer gets the fallback line.
>
> 3. What must an approval be tied to?
> A brief summary of everything the reviewer saw: draft text, extracted claims, policy version ids (booking date one and today's), the ticket record including booking date, and the hold reason. Plus the approver id and the time.
> At send time, the release code analyzes the info from the current data. If anything changed (one word in the draft, a different extraction, a new policy version, an edited booking date), the hashes don't match, the send is refused, and it goes back to the queue. That's how the code knows the screen showed X and not Y.
> An approval is single use. It's tied to one ticket id and gets marked consumed when sent, so it can't send twice or go to a different customer.
> Only ids on a human reviewer allowlist can approve. The bot and Claude have their own ids, and those are refused in code, no matter what.
>
> 4. How long should an approval last?
> One hour from when the reviewer decides, or until any policy version for that topic changes, whichever comes first. An approved answer should go out within seconds anyway. The hour only covers queue lag, and a short window keeps it from going stale.
> If the policy changes at midnight, every open approval for that topic is void right away. The answer gets rechecked against the new version.
> At expiry it goes back to the queue with an "approval expired" reason. It's not auto-refused, because the answer might still be right.
> Separately, a held answer can't wait more than 24 hours total. After that the customer gets the fallback line, so nobody waits forever.
>
> 5. What must Source Check never do?
> 1. Never send an answer unless the checker said PASS or a valid, unexpired human approval matches the exact text.
> 2. Never write to the policy files. They're read only, and no tool that can change them is exposed.
> 3. Claude never decides PASS or HOLD and never approves. I still stand by the October line: Claude only extracts.
> 4. No decision without a log entry. The log is written before the action, so if the log write fails, nothing is sent.
> 5. Never send a held answer because of a timeout, an expiry or an error. Those paths only lead to HOLD or the fallback.
> Each of these becomes a test that tries to break it.
>
> 6. When the checker isn't sure
> - Broken output from Claude: retry once with the same input. If it's still broken, HOLD with "extraction invalid", and it counts as a system failure.
> - Promise Claude didn't pull out: HOLD, caught by the coverage check.
> - Topic with no policy: HOLD with "no policy for topic".
> - Two versions conflict: HOLD with both versions shown.
> - Timeout or error: HOLD, and it counts as a system failure.
> So the October rule covers all of them for the answer itself. What it doesn't cover is the difference between "this answer is unsure" and "the system is broken". The first is a normal HOLD. The second should stop the run.
> Stop the whole run if:
> - 3 system failures in a row: the API or config is probably broken, and piling up HOLDs won't fix it.
> - More than half of the last 20 answers HOLD: something systemic changed, like a new policy or a broken prompt.
> - 25 or more items are open in the queue: past that, reviewers stop reading carefully, which is exactly the second October risk.
> When it stops, the log says which rule fired, and nothing is sent until a person restarts it.

## D6. Stranger run and Docker (recorded 2026-12-20T06:21:48Z)
> "Who is your stranger, and when can they do the run? - Vipul Patil, he's MSIS grad from Northeastern, lives nearby, he'll run as soon the project is finished"
> "Can I start Docker Desktop for Prof's tool? - check the ram usage on the mac, clear unnecessary files for some storage if its near to full as it already started lagging, then start the docker for the tool, tell me if you need naything from my side"
