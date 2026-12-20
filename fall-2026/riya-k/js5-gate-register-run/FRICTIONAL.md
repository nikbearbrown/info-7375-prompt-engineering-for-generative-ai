# FRICTIONAL: my honest log for JS5

Riya Kapadnis · 2026-12-13. **The "My words" lines are mine, typed in my Claude Code session on 2026-12-13 and pasted
unchanged** (spelling included). Claude added only the headings, the "What happened" facts with links and commit
hashes, and nothing else. Two answers (7 and 9) I picked from options Claude drafted after it pointed out my first
answers conflicted with my own evidence; my first answers are kept below them.

## 1. Labeling the eval set (my 5 escalates)
What happened: my first download had 5 escalates and no reasons; Claude pointed out the sheet's definition of escalate
without showing any agent answer; I re-checked and changed E01 and S6 to keep ([FINDINGS F5](FINDINGS.md); both
files in `evalset/`; frozen `8d09f8a`).

**My words:** yes i did not check it correctly and when i read it the second time i had marked it wrongly thats why i changed it.

## 2. The review sheet without years and requirements
What happened: I stopped mid-review and said the page did not give me enough to judge; the sheet was rebuilt with the
years and requirements boxes; the proposal fingerprint did not change ([F6](FINDINGS.md), `0e20b35`; old page kept as
`runs/20261213T215356Z-live/review-sheet-v1-no-years.html`).

**My words:** it was difficult to judge without any information because then i had to go through th eJD which wouldve been a lot more time consuming thats why it was difficult to g through withoiut the years abd requirements.

## 3. 19 seconds per posting
What happened: 3 min 14 s for 10 postings ([F8](FINDINGS.md); `state/decisions/js5-decision-20261213T215356Z-live.json`).

**My words:** i looked at the years if experience matches my persona and if not i was rejectiing it, and thats why it didnt take most time because all the required unformation was given at the top.

**Unresolved (from the record, not my words):** the years box is what I used; the sponsorship lines of the one posting
I kept were not read closely (review finding #5, SIGNOFF "Not checked" 1).

## 4. The controlled failure
What happened: the gate refused my yes when one posting I kept was changed (SEEDED); the independent rehash showed the
added sentence; the agent still kept the posting ([packet/07 §3](packet/07-evidence.md), [F7](FINDINGS.md)).

**My words:** it told that the agent sometimes gets it wrong.

## 5. Accepted, changed, rejected from Claude
**My words:** i accepted the way it selected the jobs, rejected the way it showcased it to me and changed the way they all showed me

Traceability: "selected the jobs" = the eval cases and the JS3 filter queue (`2f0b04c`, `f53c2f1`); "showcased" = the
first review sheet (`review-sheet-v1-no-years.html`); "changed" = the rebuilt sheet (`0e20b35`). I also accepted all
six review findings as genuine after checking where each one was ([packet/09 §3](packet/09-audit-note.md)).

## 6. Unresolved
**My words:** that some jobs still show that they dont have any requierments mentioned.

Also unresolved (from the record): the sponsorship phrase gaps F2 and F7 are not fixed; deferred postings are not
carried forward (review #4).

## 7. One task I would hand to an agent more readily
**My first answer:** acceptimg or rejecting based on visa requiremments.
**Changed to (picked from Claude's options after it showed this conflicts with F2/F7):** removing obvious non-matches
(non-US location, senior titles, closed postings) from hundreds of postings.

## 8. One thing I will keep practicing myself
**My words:** to check correctly before deciding.

## 9. Why narrow and not ship
**My first answer:** i prefer it that way
**Changed to (picked from Claude's options):** Because I kept only 1 of the 10 it showed me and it misses sponsorship
wording, so I only trust it to remove obvious non-matches and I read the rest myself.
