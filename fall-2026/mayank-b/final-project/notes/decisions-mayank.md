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
