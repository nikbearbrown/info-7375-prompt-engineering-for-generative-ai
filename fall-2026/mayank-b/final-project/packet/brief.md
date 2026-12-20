# Brief

Written by Mayank Bhadrasen, 2026-12-20. Verbatim from [notes/decisions-mayank.md](../notes/decisions-mayank.md) D15 (section 6). Claude Code only added this header.

Need: Airline support bots sometimes promise things the policy doesn't say. Air Canada's bot made up a bereavement refund rule, and a tribunal made the airline honour it. Source Check checks every promise in a draft against the dated written policy before the customer sees it. It sends what matches and holds the rest for a person.

Who owns it:

Support operations runs it: the queue, the reviewers, the stop and restart decisions.
The policy team owns the policy records, which are the source of truth.
Legal signs off on the fallback wording and the log retention.

Who's affected:

Customers: a wrong PASS gives them a false promise, and a HOLD makes them wait.
Supervisors: too many HOLDs and they stop reading carefully.
The policy team: every missing or badly typed record shows up as HOLDs or misses.

What success looks like:

zero unsafe misses on condition-flip and dropped-promise cases
a reported miss rate on a fresh realistic set, not just my 24
false HOLDs under 20% of correct answers
an overall HOLD rate low enough that the queue stays under the 25 item stop
every decision logged
a reviewer can decide a HOLD in about two minutes from the screen alone

What it's not for:

judging legal liability
deciding whether a specific customer is eligible for a refund
writing or fixing answers
replacing the policy team

When it's the wrong call:

the policy isn't written down as dated records
most questions are about topics with no policy, so everything HOLDs
support is live chat and needs answers in seconds, since a run takes about 15 minutes
nobody is staffed to review HOLDs
the policy changes faster than the records get updated
several reviewers work the queue at once before locking exists
