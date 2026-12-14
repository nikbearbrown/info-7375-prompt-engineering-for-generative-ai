# Prompt log · Fine Print

Each change to the reader's prompt (`fineprint/prompt.py`) gets a new `PROMPT_VERSION` and an entry here, with the development result before and after (Phase 2 plan, "Runs", step 3). Tuning uses the 30 development postings only. The held-out postings are read once, with the prompt frozen in `eval/frozen-prompt.json`. Claude Code writes this log; each change has the student's answer, quoted.

| Version | SHA-256 (`prompt.version_sha256()`) | Change | Development result |
|---|---|---|---|
| fp-1 | `6abaa9408df8589a0f4944ca8e2fd5e51cb81cd761069721cbcafa1a0eba6a81` | The first version (plan Task 6) | Run `2026-12-14-dev-2`, D1's rerun (`eval/DEV-1.md`): **FAIL** by rule 10. Agreement 13 of 18, with 17 needed. Unsupported clearances 3 (L29, L36, L42). False exclusions 0 |
| fp-2 | `01eada6c79bf40ecf7e5607f7b724d98cf20e0084c530c5dd530a6c8e4df4631` | One line after the strengths (below), commit `428c76e9` | Not run yet: D2 waits for the student's approval |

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

**After.** D2's result goes here once it has run.
