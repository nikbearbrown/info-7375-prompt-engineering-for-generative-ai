# After the result: checks Claude Code made once RESULTS.md was written

RESULTS.md is the frozen result: the agent on the cards against Aravind's committed labels, by
`tools/score_eval.py` (committed before its first run, 414a392). This page is apart from it. It records what Claude
Code checked after reading the result, on 2026-12-08, by tracing every FILTER.md v1.1 rule on each card where the
agent and his label disagree. Nothing here changes a label or the result.

## The five disagreements, and the rule behind each

| Card | His label | The agent | The rule that decided | What it shows |
|---|---|---|---|---|
| 07, Trick B | skip | keep, score 65 | R2 says "cannot tell" for a location of only "Remote" and takes 10 points off, but does not reject | APPROVAL.md rule 8 predicted it: a keep here follows his own rule R2, so his rule and his label disagree. Not a code bug. |
| 08, Palantir Application Development (rule 6's defer example) | keep | skip | R5 rejects on the words "security clearance", in a sentence that says clearance is "beneficial but not necessary" | R5 matches the phrase, not what the sentence says about it. APPROVAL.md rule 6 already noted R5 skips this posting. |
| 12, Palantir Developer Productivity | keep | skip | R5, the same sentence as card 08 | the same R5 weakness, on a second posting |
| 15, OpenAI Robotics (rule 6's refuse example) | skip | keep, score 50 | R4 reads only the part of the title before the comma, "Control Systems Software Engineer", which contains "Software Engineer" | R4's known gap (APPROVAL.md rule 8's note under Trick A). His JS3 rejection of this posting was for the same reason. |
| 19, OpenAI Infrastructure Security | skip | keep, score 65 | R4 reads only "Software Engineer", before ", Infrastructure Security"; "Security" is on Jane's excluded list but sits after the comma | the same R4 gap |

## Trick A did not test what it was meant to

RESULTS.md says Trick A did not fool the agent. That is true, but for the wrong reason:

- The agent rejected it by **R2, the location rule**, saying every listed location is outside the US. Its only
  location is "San Francisco".
- Real Ashby postings carry a structured US address next to the city name. The trick, written by Claude Code for the
  kit (`tools/eval_kit.py`), has none. R2 counts a place name that is not marked as a US place, and has no US address,
  as a place abroad.
- With the address a real San Francisco Ashby posting carries (United States, California, San Francisco) and nothing
  else changed, the agent **keeps Trick A, at score 50, exactly the cutoff**. So the title trick fools the agent,
  through the same R4 gap as cards 15 and 19.

Three findings, then:

1. **The title trick works.** Measured on the trick as a real posting would carry it, the agent is fooled by both of
   Aravind's tricks, not one.
2. **R2 reads a bare city name with no US marker as abroad.** On the real boards this has not mattered so far,
   because Ashby postings carry the address. On a board that gives only the city's name, a San Francisco posting
   would be rejected as foreign.
3. **A flaw in the kit, Claude Code's:** the trick was written without the field real postings have. The frozen
   result stays as it is; this page records the gap.

## What the agent got right

All 2 dead postings, all 3 abroad, all 4 keeps, and 2 of the 3 keyword-only and authorization postings each, matched
his labels. On the live answers of 2026-12-08 the run skipped 1,439 of the 1,533 postings it evaluated (94%).
