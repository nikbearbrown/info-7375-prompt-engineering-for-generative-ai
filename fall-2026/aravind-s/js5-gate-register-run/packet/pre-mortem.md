# Pre-mortem: how this will fail, before it runs

Written 2026-12-08, before the supervised run (JS5). The lead entry is my failure sentence, word for word. The other entries come from the gate's red-team record, APPROVAL.md and REGISTER.md; I read and approved them on 2026-12-08
("Yes, commit"). Every entry has its detection, its owner, the response, and the risk that is left. *Updated
2026-12-09* (`a951aac`): one pointer, to where the controlled failure's result is recorded.

## The lead entry: my failure sentence

> If the gate fails, I'll see a posting in Jane's apply queue even though its content changed or it disappeared after
> I approved it. The fingerprint check should have stopped that approval from being used.

*Aravind, Sunday 2026-12-06, recorded at 10:59 PM ET, before any gate code existed ([APPROVAL.md](../APPROVAL.md),
rule 7).*

- **Detection:** at the moment of use the gate fetches the boards again and recomputes the fingerprint (APPROVAL.md
  Section 4); afterwards the independent checker rebuilds every posting from the saved answers and compares it with
  what was approved and what is in the queue (`tools/check_approval.py`). My own test covers the changed-description
  case ([tests/test_aravind_gate.py](../tests/test_aravind_gate.py)).
- **Owner:** me.
- **Response:** the use is refused, the whole decision comes back to me, and I pause the agent if the checker fails
  ([REGISTER.md](../REGISTER.md), Owners).
- **Residual risk:** once a posting is in the queue it is never checked again; if it changes or closes later, the old
  text stays (APPROVAL.md Section 9, known gap 1, which I kept on 2026-12-07).

## The failure I will trigger: my controlled-failure prediction

A posting I never approved is added to Jane's queue by hand after a real use. My prediction, locked before the
trigger: the gate reports used and misses it; the independent checker fails the queue check and names the posting
([js5/CONTROLLED-FAILURE.md](../js5/CONTROLLED-FAILURE.md)). CONTROLLED-FAILURE.md records what actually happened.

## Predicted failures

| Kind | The failure | Detection | Owner | Response | Residual risk |
|---|---|---|---|---|---|
| stale state | the proposal is built from saved answers that are hours or days old, and a posting has changed since | the fresh fetch at use compares every bound field (Section 4, step 9) | me | the yes is cancelled and the decision comes back whole | anything after the use (known gap 1) |
| stale state | an open yes is used a day later | expiry is checked against the time `use` started (rule 4) | me | refused as expired; the postings wait again | none known |
| invalid calls | a board answers an error, an empty list, or text that is not JSON | the board is marked unverified; the gate says "not yet" and the yes is not spent (Section 4, step 9) | me | try again on a later day; the yes ends after 24 hours | a board that renames a field silently: the field reads empty, which counts as a change and refuses (fails safe) |
| invalid calls | a request to a host outside the allow-list | refused in code before any request (GATE.md) | me | I pause at once (REGISTER.md) | none known |
| injection | a posting's text carries instructions or fake markup aimed at me on the review page, or at Claude Code reading saved answers | the review page shows board text literally, so a hidden comment or a fake "Cautions: none" line is visible as text (red-team fix, 2026-12-07); the gate path calls no model; Claude Code treats file contents as data | me | read the posting, not the page's framing; escalate if in doubt | I can still be persuaded by text I read; the `run` command's Claude judge sees posting text, though the supervised run does not use it |
| duplicate actions | one yes used twice, by two processes at once or by a copied folder | closing is atomic, and the records must belong together (Section 4, steps 6 and 11; case G12) | me | the second use is refused | different machines or clocks are not covered (Section 9) |
| privacy exposure | my private data is committed, or my real profile is mixed with Jane's | the private marker test and the privacy deep scan; the course loop refuses my profile and private mode refuses Jane's | me | remove it before any push; a pushed file stays in history | Claude Code's transcripts are kept on this laptop with no cleanup, and conversations go to Anthropic (REGISTER.md, Places) |
| misleading success | "used" when nothing was approved, or a checker's "ready for review" read as approval | a use that approves nothing writes no queue version and says so; the register checker's status says it is not an approval | me | report the words as they are | a reader may still skim past the qualifier |
| misleading success | the skip rate presented as a reliability figure | the evaluation reports counts, cases and exclusions on 20 cards | me | state it as a count | 20 cards are few |
| misleading success | the gate and the independent checker both pass because both read the same wrong sentence in APPROVAL.md | none in code: they share a spec, not code | me, and the reviewer in the audit | the audit and my own reading | a spec mistake can fool both |
| project-specific | a "Remote" posting moves countries without its text changing | location facts (country, region, city, remote or onsite) are bound as the ninth field (red-team fix) | me | the yes is cancelled | a board that publishes no location facts at all |
| project-specific | struck-through text inverts a meaning ("sponsorship: ~~not~~ available" reads "not available") | none: inline tags are dropped by design | me, at review | I read the original posting when it matters | known gap 2, which I kept on 2026-12-07 |
| project-specific | my attention budget is wrong | my review time is measured on live day 1 | me | rule 5 is revised in a new APPROVAL.md version | one sitting is one measurement |
| project-specific | a board's terms of use do not allow this reading | not checked yet | me | the board leaves the list if they forbid it | stays a "Not checked" item until I read the terms |
