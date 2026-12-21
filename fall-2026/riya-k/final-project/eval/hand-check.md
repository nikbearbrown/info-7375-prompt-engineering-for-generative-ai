# Hand check of the answer key (CONTRACT §5)

Checked by Riya Kapadnis on 2026-12-20 (2026-12-20T20:25:33.612Z), method: **raw rows, counted or added by hand** (eval/spot-check.html, built by tools/make_spot_check.py). The sheet shows plain row listings, no totals, so the count or sum is hers: a third method. **Limits (audit #7, judged genuine):** the sheet showed the answer key before counting, so it was not blind; the rows on each card were selected by SQL Claude wrote (for D10 that SQL decided which invoices contain Rock, so the sum checks the addition, not the selection); Q01's rows were pre-numbered.

Her download is saved unchanged as `eval/spot-check.json` (sha256 `3b9849f51cc31ab4c910a0eee4f4cdbad0cba2ccfba443f42a3d277166a4cd5e`). Her words below are copied from it verbatim.

| id | answer key | what she got | verdict | what she did (her words) |
|---|---|---|---|---|
| Q01 | 59 | 59 | matches | i saw that there are 59 entries |
| Q02 | USA 13, Canada 8, Brazil 5, France 5, Germany 4 | USA 13, Canada 8, Brazil 5, France 5, Germany 4 | matches | i saw that the numbers match, brazil and france have same number but because alphabetically b comes before f we put b first |
| Q05 | Jane Peacock 21 | Jane Peacock-21 | matches | i counted how many customers jane peacock has and it matches to the answer key |
| H09 | 5 | 5 | matches | i counted 5 employees who nobody reports to |
| H19 | Jane Peacock; manager Nancy Edwards | Jane peacock, manager nancy edwards | matches | i checked the hirring dates and the person whho has the earliest hiring date i checked who they reporg to |
| D10 | Germany 102.96 (part) | 102.96 | matches | i added total column once and i got 102.96 |
| H13 | Prague 90.24 (part) | 90.24 | matches | i added the totals column and got the same result that is 90.24 |
| H04 | Helena Holý 49.62 (part) | 49.62 | matches | yes helena holy spent more than $45, i added the total column |

**Result:** 8/8 match. The ambiguous Q02 (Brazil/France tie) is included, and so is D10 (the controlled-failure question).

**What this does not cover:** D10, H13 and H04 were checked for one slice each (Germany, Prague, Helena Holý), not the whole answer; H13 checks Prague's total, not that it is the highest city. 22 of the 30 gold answers were not hand-checked (they rest on the gold SQL and the plain-Python recompute agreeing).

An earlier sheet (`eval/hand-check.html`) asked the checker to judge the gold SQL text. It was replaced by this raw-row check on 2026-12-20, because judging SQL that Claude drafted is not independent of Claude; counting raw rows is.
