# What this evaluation can and cannot show

Claude Code drafted this page on 2026-12-15 from the files linked, and brought point 9 up to date on 2026-12-17 after the second open-status check. **The student has not yet confirmed it.** Every count comes from the file named beside it. The interval in point 2 is Claude Code's calculation.

## What it can show

The held-out run read 30 postings once, with the frozen prompt fp-3 ([REPORT.md](REPORT.md)).

- **Agreement.** Fine Print agreed with the student's label on 17 of the 19 rows the student decided. Rule 10 needs 18, so the run fails.
- **Both misses went to a person.** L01 (labelled ruled out) and L53 (labelled worth a look) both came out needs a person.
- **No wrong clearance or wrong exclusion.** No posting labelled ruled out was cleared (17 such postings). No posting labelled worth a look was ruled out (2 such postings).
- **Quotes.** An independent recheck found all 57 accepted quotes in the saved postings.
- **Planted faults.** The six deliberate faults ([deliberate/cases.json](deliberate/cases.json)) and the controlled failure ([controlled-failure/README.md](controlled-failure/README.md)) were each caught by the check named for them.
- **Repeatable code.** Replaying the saved replies gives the same 30 decisions on four Pythons ([README.md](../README.md), "Replay").
- **The result stands.** No label and no line of code under `fineprint/` or `scripts/` has changed since the prompt was frozen (`7dcebdf4`). The labels date from `8d8d0366`.

## What it cannot show

1. **How well Fine Print finds jobs worth a look.** Of the 60 labels, 3 say worth a look: 1 in development, 2 held-out. Of the 19 held-out rows scored, 17 are labelled ruled out. So the score mostly measures exclusions, and "no wrong exclusion" rests on 2 postings.
2. **A precise agreement rate.** 17 of 19 is 89%. With 19 rows, a 95% Wilson interval runs from about 69% to 97%. The data fit a true rate above the 90% bar as well as below it. Development's 17 of 18 is nearly as wide: about 74% to 99%.
3. **How a prompt does on postings it was not tuned on, from development alone.** The prompt changed twice, each time from the development run's own misses ([PROMPT-LOG.md](PROMPT-LOG.md)):

   | Prompt | Run | Development agreement |
   |---|---|---|
   | fp-1 | dev-2 | 13 of 18 ([DEV-1.md](DEV-1.md)) |
   | fp-2 | dev-3 | 16 of 18 ([DEV-2.md](DEV-2.md)) |
   | fp-3 | dev-4 | 17 of 18, the 17 needed ([DEV-3.md](DEV-3.md)) |

   On the held-out postings, fp-3 scored 17 of 19, below the 18 needed. A score reached by tuning on the same 30 postings is optimistic. The held-out score is the one to quote.
4. **Other boards.** The 60 come from 5 of the 9 boards captured on 2026-12-13: OpenAI 36, Stripe 16, Figma 4, Notion 3 and Anthropic 1. Postings named in earlier work (1,530) were left out, and all of them were on the three boards captured before. So the sample leans on the new boards, mostly OpenAI ([SAMPLE.md](SAMPLE.md); [approvals/APPROVALS.md](../approvals/APPROVALS.md), "Other facts about the sample"). Only 8 unseen postings passed the full filter; 22 more came through the fallback.
5. **Other applicants.** Every rule compares a posting with one fictional person, Alex ([persona/alex_background.json](../persona/alex_background.json)). Nothing here says how Fine Print would do for anyone else.
6. **Whether Claude reads a posting the same way twice.** Each run read each posting once. The replay repeats the code, not Claude, because it reuses the saved replies. No run measured how often Claude's reading of the same posting changes.
7. **How much two careful readers would disagree.** One person labelled all 60 postings; there is no second labeller. The student labelled 11 of the 30 held-out postings needs a person, and those are left out of the score.
8. **That the labels were blind.**
   - Before labelling, the student saw the sample's overall counts, but no model output ([README.md](../README.md), "Labels").
   - The record does not yet say how the labels were filled in. `SOURCES.md` will.
   - Claude Code drafted the prompt changes. It had seen all 60 labels, held-out included, since the student attached the label file before it was committed (10:07 EST on 2026-12-14). The changes were drawn from development results, but the record cannot show that seeing the held-out labels had no influence.
   - A lapse at 09:36 EST printed 12 lines of posting text from the label page ([approvals/REQUEST-H1.md](../approvals/REQUEST-H1.md)).
9. **Which postings are open now.** The postings were captured on 2026-12-13. The open-status check asked only about the 14 held-out postings that Fine Print did not rule out, the ones the gate asks about. It ran twice: L1 between 20:02:58 and 20:03:03 EST on 2026-12-15, and L2 between 12:09:32 and 12:09:38 EST on 2026-12-17 ([approvals/APPROVALS.md](../approvals/APPROVALS.md)). All 14 were open both times. Open means the posting's own address answered with its ID (3 Greenhouse postings) or its board's listing included it (11 Ashby postings), at that moment ([runs/2026-12-17-open-2/open-status.json](../runs/2026-12-17-open-2/open-status.json)). The check says nothing about the 16 held-out postings Fine Print ruled out, the 30 development postings, or any posting after 12:09 EST on 2026-12-17.
10. **That the rules are right.** Fine Print is scored against the student's own rules and labels. Agreement shows that Fine Print applies those rules the way the student does. It does not show that the rules suit a real job search.
