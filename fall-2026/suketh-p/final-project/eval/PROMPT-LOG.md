# Prompt log · Fine Print

Each change to the reader's prompt (`fineprint/prompt.py`) gets a new `PROMPT_VERSION` and an entry here, with the development result before and after (Phase 2 plan, "Runs", step 3). Tuning uses the 30 development postings only. The held-out postings are read once, with the prompt frozen in `eval/frozen-prompt.json`. Claude Code writes this log; each change has the student's answer, quoted.

| Version | SHA-256 (`prompt.version_sha256()`) | Change | Development result |
|---|---|---|---|
| fp-1 | `6abaa9408df8589a0f4944ca8e2fd5e51cb81cd761069721cbcafa1a0eba6a81` | The first version (plan Task 6) | Run `2026-12-14-dev-2`, D1's rerun (`eval/DEV-1.md`): **FAIL** by rule 10. Agreement 13 of 18, with 17 needed. Unsupported clearances 3 (L29, L36, L42). False exclusions 0 |
| fp-2 | `01eada6c79bf40ecf7e5607f7b724d98cf20e0084c530c5dd530a6c8e4df4631` | One line after the strengths (below), commit `428c76e9` | Run `2026-12-14-dev-3`, D2 (`eval/DEV-2.md`): **FAIL** by rule 10. Agreement 16 of 18, with 17 needed. Unsupported clearances 0. False exclusions 0 |

## fp-2, 2026-12-14

**What the development run showed.** Run `2026-12-14-dev-2` used fp-1. It cleared Alex for three postings the student's labels rule out: L29, L36 and L42. Claude recorded each one's experience line as preferred: 4+, 7+ and 5+ years, against Alex's 24 months full time and a 12-month co-op. The lines sat under "You might thrive in this role if you:" (L29, L42) and "Your background might look something like:" (L36). Neither heading has rule 3's words. Code never lets a preference rule Alex out, so all three came out worth a look. The same reading turned up in L30, under "You might thrive in this role if you have:"; L30 was ruled out anyway, by its Singapore location.

**The student's answer.** Claude Code proposed a prompt line and a code check and asked: *Should I make both fixes: the new prompt line (fp-2) and the code check?* The student answered "Yes, make both" (received by 14:32 EST).

**The change, word for word.** One line follows the strengths in the system prompt:

> A heading that describes the applicant the team hopes for, such as "You might thrive in this role if you" or "Your background might look something like", is not a preference: record its lines as "required", or as "either_or" when they offer alternatives.

Nothing else in the prompt changed. The strengths' own wording is as in fp-1, "bonus" included.

**The code check beside it** (commit `428c76e9`, `CONTRACT.md`, "Rule 3's other direction"). A record marked preferred, with none of rule 3's words in its sentence or heading, gets `recorded as preferred without rule 3's wording`. Decide compares it as if it were required. A result other than "meets" sends the posting to a person, unless another category rules Alex out. The check does not depend on Claude following the new line.

**Checked offline, with no model call** (`scripts/recheck_saved_records.py`, log `evidence/live/2026-12-14-dev-2-recheck.txt`). dev-2's saved records, made with fp-1, went through the current record check and decide:
- L29, L36 and L42 change from worth a look to needs a person.
- L30's two records get the flag, and it stays ruled out.
- Every other posting keeps its decision.

So with fp-1's readings, the code check alone removes the three unsupported clearances. Agreement stays 13 of 18, because needs a person does not match a label of ruled out. A replay cannot show this, because it refuses saved replies whose prompt hash is not the current prompt's.

**Expected, not measured.** If Claude follows the new line, L29, L36 and L42 are compared as requirements and come out ruled out, as labelled. That would make agreement at best 16 of 18. L06 (experience asked for with no years) and L60 ("Location: Dublin", no country) would still go to a person. Claude reads the postings afresh on each run, so other rows can change too. D2 measures it.

**After** (run `2026-12-14-dev-3`, D2, 16:00 to 16:03 EST, `eval/DEV-2.md`). **FAIL** by rule 10, on agreement alone.
- Agreement: 16 of 18 scored rows agree, with 17 needed. fp-1 had 13. The misses are L06 and L60, as expected, and Fine Print sent both to a person.
- Unsupported clearances: 0, against 3 with fp-1. False exclusions: 0. Every accepted quote was found again in the saved postings (50 rechecked).
- Only three decisions changed from dev-2: L29, L36 and L42 went from worth a look to ruled out, as labelled. The other 27 stayed the same.
- Claude followed the new line. It recorded 2 lines as preferred, against 7 with fp-1, and both have rule 3's words (L08 and L37, education). The experience lines of L29, L30, L36 and L42, and L30's education line, are now recorded as required. So the code check had nothing to flag in D2: the change came from the prompt line. The check stays as the guard for a reading the line does not prevent.
- Misreads: 4, against 7. Each one left is a line recorded as required where the label says either_or: L04 experience, L29 experience, L30 education and L38 education. None of them changes a decision.
- Abstentions where the label states a requirement: 15, against 14. The new one is L38's graduation window, and L38 is ruled out either way.

**The two misses.** Both postings leave out a fact, and rule 9 says to "Use needs a person when a missing fact or an unclear clause could change the decision". The labels decide both:
- L06, labelled worth a look: the experience line gives no number of years. Claude abstained, and code marked experience unclear.
- L60, labelled ruled out: the location is "Dublin" with no country or work setting. Claude abstained, and code marked location unclear. Its experience line names a field Alex's background does not, which the student's answer 2c also sends to a person.

A prompt change that made either one agree would have Claude supply what the posting does not say: a country for "Dublin", or a number of years. Rule 9 sends exactly that case to a person.
