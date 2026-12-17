# What this evaluation can and cannot show

Claude Code drafted this page on 2026-12-15 from the files linked, and brought point 9 up to date on 2026-12-17 after the second open-status check. Later on 2026-12-17 it rewrote points 7 and 8 from the student's account of how the labels were made, and added point 11 in the student's words, both from their message received by 13:21:04 EST. **The student has not yet confirmed it.** Every count comes from the file named beside it. The interval in point 2 is Claude Code's calculation.

## What it can show

The held-out run read 30 postings once, with the frozen prompt fp-3 ([REPORT.md](REPORT.md)).

- **Agreement.** Fine Print agreed with the committed label on 17 of the 19 scored rows, the ones not labelled needs a person. Rule 10 needs 18, so the run fails. A separate desktop assistant filled the labels at the student's request (points 7 and 8).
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
7. **How a person would label these postings, or how much two careful readers would disagree.** No person labelled them. At the student's request, a separate desktop assistant filled all 60 labels from the labelling page (the student's "approved review page"), using the student's contract and Alex's fictional background ([SOURCES.md](../SOURCES.md), section 4). So the score measures agreement with what the student calls "the committed assisted labels" ([packet/transfer-reflection.md](../packet/transfer-reflection.md)), not with a person's reading. There is no human labeller and no second labeller. Two machine readers can also share a misreading, and agreement would not show it. The labels put 11 of the 30 held-out postings at needs a person, and those are left out of the score.
8. **That the labels were blind.**
   - **How they were made.** In the student's words: "I asked a separate desktop assistant to fill the 60 labels from the approved review page using my contract and Alex’s fictional background. The committed 60-row TSV and the separate CF1 label match the generated files byte for byte, and both were fixed before Fine Print’s first model call." The record does not name the assistant, and the generated files are not in the repository, so the byte-for-byte match is the student's statement.
   - **When they were fixed.** `8d8d0366` (the 60) and `bfbf4076` (CF1) are both dated 10:07:04 EST on 2026-12-14. Fine Print's first model call came at 10:49:07 that day. Neither file has changed since: their SHA-256s are `fd6353b4…` and `64cf25bf…`, and every run and score page records the first. In the student's words, "The timestamps and hashes establish when the labels were fixed." They do not show what the assistant was given beyond what the student names.
   - **What came before.** The labelling page shows each posting's board, capture time, title, location and text, and no filter score or model output ([design/DESIGN.md](../design/DESIGN.md), "Labels"). No Fine Print output existed yet. The student had seen the sample's overall counts ([README.md](../README.md), "Labels").
   - Claude Code drafted the prompt changes. It had seen all 60 labels, held-out included, since the student attached the label file before it was committed (10:07 EST on 2026-12-14). The changes were drawn from development results, but the record cannot show that seeing the held-out labels had no influence.
   - A lapse at 09:36 EST printed 12 lines of posting text from the label page ([approvals/REQUEST-H1.md](../approvals/REQUEST-H1.md)).
9. **Which postings are open now.** The postings were captured on 2026-12-13. The open-status check asked only about the 14 held-out postings that Fine Print did not rule out, the ones the gate asks about. It ran twice: L1 between 20:02:58 and 20:03:03 EST on 2026-12-15, and L2 between 12:09:32 and 12:09:38 EST on 2026-12-17 ([approvals/APPROVALS.md](../approvals/APPROVALS.md)). All 14 were open both times. Open means the posting's own address answered with its ID (3 Greenhouse postings) or its board's listing included it (11 Ashby postings), at that moment ([runs/2026-12-17-open-2/open-status.json](../runs/2026-12-17-open-2/open-status.json)). The check says nothing about the 16 held-out postings Fine Print ruled out, the 30 development postings, or any posting after 12:09 EST on 2026-12-17.
10. **That the rules are right.** Fine Print is scored against the student's own rules, as the assisted labels apply them. Agreement shows that Fine Print applies those rules the way the labels do. It does not show that the rules suit a real job search.
11. **That the named approver made each decision.** The student's words, received by 13:21:04 EST on 2026-12-17, copied word for word: "The gate checks the page fingerprint and the entered approver name. The 15 December batch shows the limit of that check. A separate assistant chose the verdicts and supplied my name while running the commands in a writable snapshot. My human approval record is the four decisions I made and recorded in the project checkout on 17 December."
    - **The batch** (Claude Code, from files kept on the student's machine). It ran at 01:37:29Z on 2026-12-16, 20:37:29 EST on 15 December, on L1's four review pages, in a writable copy of the project at commit `44bedb13`. None of its decisions is in [proposals/decisions.jsonl](../proposals/decisions.jsonl). In this project, L1's pages expired with no decision ([packet/plan.md](../packet/plan.md), "What changed the plan", item 9).
    - **The student's four decisions** are the only ones in `proposals/decisions.jsonl`, accepted from 17:11:29Z to 17:12:12Z on 2026-12-17 ([packet/gates.md](../packet/gates.md); the [gate console](../evidence/live/2026-12-17-open-2-gate-console.txt), rebuilt from the student's paste).
    - **What code can check.** The fingerprint ties a decision to the page's bytes. The name is compared as text, so nothing in the repository can show who typed it.
