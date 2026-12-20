# Gates: what must be true before each consequential step, and who clears it

Written 2026-12-08, before the supervised run (JS5), from the files each gate lives in; I read
and approved it on 2026-12-08 ("Yes, commit"). The [plan](plan.md) names the gate each step goes through.
*Updated after the run:* on 2026-12-09 (`a951aac`, `8b26d34`) the version line, the budget (5 to 3 postings), the
planted-mistake count and the independent checker's wording; on 2026-12-12 the version line, to 1.3.

## The approval gate ([APPROVAL.md](../APPROVAL.md) v1.3, approved by me 2026-12-09)

The one consequential action in this project is writing a posting to Jane's apply queue. This gate decides it.

| What chapter 13 asks for | How this gate does it |
|---|---|
| bound to exact content | the proposal's fingerprint is a SHA-256 over its whole bound part: the action, every posting's nine fields (system, board, id, url, title, locations, employment type, description, location facts), the reason, effects, rollback, FILTER.md's version, Jane's profile hash and the scope; a changed shortlist cannot ride on an old yes (Section 2) |
| a responsible decision | only I approve or revoke, by name; a decision needs the 8-character confirmation code shown on the review page; my decision is tied to the SHA-256 of the exact page I read (Section 3, rule 2) |
| no, not yet, and someone else | refuse, defer and escalate per posting; escalations go to the employer and to the Office of Global Services, and nobody is contacted in the course run (rules 2 and 6) |
| evidence | the saved board answers with their SHA-256s, FILTER.md's version and the profile hash, all inside the proposal |
| effects | one new local file; nothing is sent, no account is touched, no posting link is opened (Section 2) |
| rollback limits | partial: a later queue version replaces this one and the file can be deleted; if a person already applied by hand, the agent cannot undo that |
| expiry | 24 hours after my decision, used once; earlier if anything in rule 3 changes, if I revoke it, or if a posting closes (rule 4) |
| the check at the moment of use | the boards are fetched again and every rule is checked before the yes is spent; any change cancels the whole decision and it comes back to me (Section 4, steps 1 to 11) |
| while review is pending | at most 3 postings a sitting (1.3; it was 5 through live day 1); the rest wait in rank order; more than 15 waiting pauses intake; waiting never becomes approval (rule 5, Section 6) |

**Cleared by:** me, for each decision. **Tested by:** my own test ([tests/test_aravind_gate.py](../tests/test_aravind_gate.py); (corrected 2026-12-12: this said it was written before I read the gate's code; I had opened `job_agent/approval.py` before I filled in my part)); APPROVAL.md's 24 cases and the red-team cases; 67
planted mistakes in the gate itself, all caught (2026-12-08; part of a 179-mistake run across the whole agent,
[js5/MUTANTS-2026-12-08.md](../js5/MUTANTS-2026-12-08.md): its JS5 W, red-team and extra lines); and the independent checker below.

## The independent check (`tools/check_approval.py`)

Written from APPROVAL.md by a separate session told not to open the gate's code; its saved record shows it opened no file in
`job_agent/` ([js5/checker-helper/](../js5/checker-helper/README.md)). It imports nothing from `job_agent/`.
It rebuilds every posting from the saved answers and recomputes every fingerprint itself, so a bug in the gate shows
up as a disagreement. A test runs the real gate and then this checker on what it wrote
(`tests/test_crosscheck_approval.py`). **Cleared by:** nobody; it reports PASS or FAIL, and a FAIL pauses the agent.

## The permission gate ([GATE.md](../GATE.md))

Which hosts the agent may reach (three, GET only, no redirects), the budgets per run, the never-list, and which
folders it may write. Enforced in code and tested. **Cleared by:** a new version of GATE.md, by me; a command-line
flag may lower a budget and is refused if it tries to raise one.

## The filter ([FILTER.md](../FILTER.md) v1.1)

Which postings may be proposed at all. My rules R1 to R5. **Cleared by:** me, through a new version of FILTER.md;
never tuned after seeing the evaluation cards.

## The register gate (`tools/check_register.py`)

REGISTER.md's shape: the five sections, every tracked file in exactly one row, the labels, days and verbs. It checks
shape, never truth, and its "ready for review" is not an approval. **Cleared by:** me, by reading
[REGISTER.md](../REGISTER.md) (approved 2026-12-08).

## The evaluation gate

My labels for the 20 cards are committed before the agent runs on any card and before the cards' kinds are unsealed
([js5/eval/2026-12-07T044944Z/LABELS.md](../js5/eval/2026-12-07T044944Z/LABELS.md), committed 2026-12-08).
**Cleared by:** me.

## The publish gate

Nothing is pushed, no pull request is opened and nothing is uploaded to Canvas without my explicit word, each time.
**Cleared by:** me.
