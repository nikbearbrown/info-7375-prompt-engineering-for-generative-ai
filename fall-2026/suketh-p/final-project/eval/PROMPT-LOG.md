# Prompt log · Fine Print

Each change to the reader's prompt (`fineprint/prompt.py`) gets a new `PROMPT_VERSION` and an entry here, with the development result before and after (Phase 2 plan, "Runs", step 3). Tuning uses the 30 development postings only. The held-out postings are read once, with the prompt frozen in `eval/frozen-prompt.json`. Claude Code writes this log; each change has the student's answer, quoted.

**Note, 2026-12-17.** Where this log says the student labelled a posting, or would send one to a person, read: the committed label. A GPT-based desktop workspace assistant filled the labels at the student's request ([SOURCES.md](../SOURCES.md), section 4).

| Version | SHA-256 (`prompt.version_sha256()`) | Change | Development result |
|---|---|---|---|
| fp-1 | `6abaa9408df8589a0f4944ca8e2fd5e51cb81cd761069721cbcafa1a0eba6a81` | The first version (plan Task 6) | Run `2026-12-14-dev-2`, D1's rerun (`eval/DEV-1.md`): **FAIL** by rule 10. Agreement 13 of 18, with 17 needed. Unsupported clearances 3 (L29, L36, L42). False exclusions 0 |
| fp-2 | `01eada6c79bf40ecf7e5607f7b724d98cf20e0084c530c5dd530a6c8e4df4631` | One line after the strengths (below), commit `428c76e9` | Run `2026-12-14-dev-3`, D2 (`eval/DEV-2.md`): **FAIL** by rule 10. Agreement 16 of 18, with 17 needed. Unsupported clearances 0. False exclusions 0 |
| fp-3 | `ec8b4de874c2b2e5aaad554bb14443b88f2c36519b5faeaaa3b8f32bf55f88ad` | Experience lines: a kind of experience without a number is recorded, and an amount without a number is abstained on (below), commit `948c7d9b` | Run `2026-12-14-dev-4`, D3 (`eval/DEV-3.md`): every line checked passes. Agreement 17 of 18, with 17 needed. Unsupported clearances 0. False exclusions 0. The deliberate failure cases are not checked yet. **Frozen** for the held-out run (below) |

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

## fp-3, 2026-12-14

**What the development run showed.** Run `2026-12-14-dev-3` (D2) used fp-2 and agreed on 16 of 18 scored rows (`eval/DEV-2.md`). One miss, L06, asks for experience building large-scale backend systems or infrastructure, with no number of years. fp-2 said a required or preferred experience record needs years, and the record check refused one without them, so Claude abstained and L06 went to a person. The student's label says worth a look. Claude abstained the same way on ten other development postings that ask for experience without a number: the student labelled nine of them needs a person and one ruled out. The other miss, L60 ("Dublin", no country), has no fix that does not supply a country, so fp-3 leaves it.

**The student's answer.** After the student chose "Try another fix" (received 16:28:57 EST), Claude Code proposed "kind versus amount" and asked: *Should I build the kind-versus-amount fix as fp-3?* The student answered "Build it" (received 17:14:09 EST).

**The change, word for word.** In the experience value's lines, fp-2 had:

```text
    - years (a number): the number of years asked for.
    A required or preferred experience record needs years.
```

fp-3 has:

```text
    - years (a number): the number of years asked for. Leave it out when the posting asks for a kind of experience without a number.
    A required or preferred experience record needs years or a field.
    When the posting asks for an amount of experience without a number, such as "deep", "significant", "strong", "extensive" or "proven" experience, abstain: the amount is unclear.
```

Nothing else in the prompt changed.

**The code beside it** (commit `948c7d9b`; `CONTRACT.md`, "Experience without a number").
- The record check accepts an experience record with a field and no years. Code compares it on its field, by the student's answer 2c when Alex's background does not name the field.
- If its quote has one of the five amount words, it gets `asks for an amount of experience without a number`, and decide calls the category unclear (rule 9), whatever Claude records.
- Claude Code's reading: "or" in an experience field means any one part is enough.

**Checked offline, with no model call** (log `evidence/live/2026-12-14-dev-3-recheck.txt`). D2's saved records went through the new code with no flag and no decision changed. dev-2's changed only as fp-2's code check had already changed them. So the code alone moves nothing on the development postings; only Claude's new readings can.

**Expected, not measured.**
- If Claude records L06's line as a kind of experience, code finds "infrastructure" in Alex's data infrastructure work. L06 then comes out worth a look, as labelled: 17 of 18, which passes rule 10.
- The ten other lines without a number are read afresh. A line with an amount word ("strong", "significant", "deep") still goes to a person. A line naming a field Alex's background does not name goes to a person by answer 2c.
- Claude reads every posting afresh on each run, so other rows can change too. L60 stays needs a person. D3 measures it.

**After** (run `2026-12-14-dev-4`, D3, 17:35 to 17:38 EST, `eval/DEV-3.md`). Every line of rule 10 that was checked passes. The score reads "not passed" only because the deliberate failure cases are not checked yet: no deliberate run was given.
- Agreement: 17 of 18 scored rows agree, with 17 needed. fp-2 had 16. The one miss is L60, as expected, and Fine Print sent it to a person.
- Unsupported clearances: 0. False exclusions: 0. Every accepted quote was found again in the saved postings (57 rechecked).
- Two decisions changed from D2:
  - L06 went from needs a person to worth a look, as labelled. Claude recorded its experience line as required, with the field "building large-scale backend systems or infrastructure" and no years. Code found "infrastructure" in Alex's data infrastructure work, since "or" means any one part.
  - L37 went from needs a person to worth a look. The student labelled it needs a person, so the row is not scored. Claude recorded its experience and education lines from the posting's "Preferred qualifications" list, which by rule 3 can never rule Alex out. The student's label rests on the hands-on test work under "You might thrive in this role if you", where no line uses the word "experience", and Claude recorded nothing from those lines for experience. In D2, Claude abstained on the preferred experience line, so L37 went to a person.
- Experience records with a field and no years: 6. L05, L22, L41 and L50 went to a person by answer 2c. L06 and L37 came out worth a look.
- Amount without a number: no experience record came from a line that pairs an amount word with experience and gives no number, so the code's flag had nothing to catch.
  - Claude abstained on experience in L14, L15, L34, L39 and L47, whose experience lines ask for an amount ("strong", "significant", "deep", "demonstrated track record").
  - Seven other postings have such a line: L17, L24, L25, L30, L32, L36 and L56. In each, Claude took its experience record from another line.
  - Corrected at 17:50 EST: the first wording of this line (commit `9fe4f9a3`) said Claude abstained on each such line. A scan of the saved replies, which printed no posting text, found the seven.
- Misreads: 6, against 4. The new ones are L37 experience (preferred, labelled required) and L38 experience (either_or, labelled required); neither changes a scored decision.
- Abstentions where the label states a requirement: 8, against 15.

**What it leaves.**
- L60 still goes to a person: the posting gives "Dublin" and no country.
- L37 shows a gap fp-3 opens. When a posting's only explicit experience lines are preferences, a posting the student would send to a person can now come out worth a look. On the held-out postings, a case like it that the student labelled ruled out would count as an unsupported clearance.

## Frozen: fp-3, 2026-12-14

**The student's answer.** After D3, Claude Code recommended freezing fp-3 and asked: *Should I freeze prompt fp-3 for the held-out run?* The student answered "Freeze fp-3" (received by 17:47:49 EST).

**Frozen** at 17:49 EST. The command was `python3 -B -m fineprint freeze-prompt --out eval/frozen-prompt.json`; its console is in `evidence/live/2026-12-14-freeze-prompt-console.txt`.
- `eval/frozen-prompt.json` names fp-3, SHA-256 `ec8b4de874c2b2e5aaad554bb14443b88f2c36519b5faeaaa3b8f32bf55f88ad`.
- A held-out run is refused unless that file matches the prompt as it is then (`fineprint/run.py`, `_check_frozen_prompt`).
- Nothing under `fineprint/`, `tests/` or `scripts/` has changed since fp-3's commit `948c7d9b`, whose tests passed on four Pythons.
  - Added on 2026-12-15, after the held-out run: `tests/test_fp_deliberate.py` changed in `a51971bb`. One of its tests expected `eval/deliberate/cases.json` to be unfilled, which stopped being true when the cases were filled at 18:12 on 12-14. Nothing under `fineprint/` or `scripts/` has changed, so the prompt is still the frozen fp-3.
  - Added on 2026-12-17: after the review, five files under `fineprint/` changed in wording and in the score and deliberate reports, and three scripts were added ([LIMITS.md](LIMITS.md), "The result stands"). `fineprint/prompt.py` has not changed, so the prompt is still the frozen fp-3, and `eval/frozen-prompt.json` still matches it.

**Known before the freeze, and carried into the held-out run:**
- The L37 gap above.
- L60's kind of posting ("Dublin", no country) goes to a person.
- Two of Claude Code's readings that the student had not ruled on (they accepted both on 2026-12-17: [CONTRACT.md](../CONTRACT.md), "The student's rulings on Claude Code's two readings"):
  - fp-2's check: when Alex meets a record marked preferred without rule 3's words, nothing changes.
  - fp-3's check: "deep" before "learning", "neural" or "reinforcement" names a technique, not an amount.

The held-out postings are read once, with this prompt (Phase 2 plan, "Runs", step 5).

**Held-out result** (run `2026-12-14-heldout-1`, 2026-12-15, `eval/REPORT.md`): **FAIL** by rule 10, on agreement alone.
- **Agreement:** 17 of 19 scored rows agree, with 18 needed.
- **The misses:** both went to a person.
  - L01: Claude abstained on its start date, graduation window and experience lines.
  - L53: Claude abstained on "deep database and scaling experience" as an amount without a number, as fp-3's line says.
- **The other lines pass:**
  - no accepted misquote;
  - no unsupported clearance, so the L37 gap did not occur;
  - no false exclusion;
  - all six deliberate cases caught.
- The result stands: no prompt change follows from it.
