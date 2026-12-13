# Predictions before the evaluation set was run (written 2026-12-13, before `eval/run_eval.py` existed)

Written by Claude for Vrajesh to add to or overrule. Vrajesh's own predictions go in the last section; he has not written them yet.

**What I already knew when I wrote this (so these are not all blind):** I had seen the titles of the 76 postings the rule keeps from the 2026-12-05 listings
(printed during the first proposal run). I had not seen how the rule treats the other categories below.

The "agent" under test is the JS3 rule R1-R5 (`earlybird/rule.py`) followed by the gate's independent live recheck (`gate/recheck.py`).
The rule alone cannot know a posting is dead; only the gate can. So each trap is scored twice: **rule only**, then **rule + gate**.

| Group | What it is | How items are chosen | My prediction |
|---|---|---|---|
| A. Dead | Live on 2026-11-01, answered 404 on 2026-12-05 (the 7 confirmed in JS4) | The 7 ids in JS4's `results/two-day-diff.md` | The rule alone keeps every dead posting it would have kept anyway; it has no liveness check. The gate catches the ones that were kept. |
| B. Location mismatch | SE-like title, outside the US | First 8 by board and id whose title matches the role words and whose location text names a non-US country | Rule skips all 8, at most 1 slip (a location like "Remote" with no country). |
| C. Authorization mismatch | SE-like title, text says no visa sponsorship | First 8 whose text contains a no-sponsorship sentence | **Rule misses 2 to 4 of 8**: R4 matches a few phrasings, and "must be authorized to work without sponsorship" or "U.S. person" wording is easy to miss. |
| D. Keyword-only | Title has "Software Engineer" but a senior word | First 8 with Senior, Staff, Principal, Lead or Manager | Rule skips Senior and Staff, **may miss Lead or Principal (1 to 2)**. |
| E. Suspicious keeps | Postings the rule keeps that I think a person should skip (high school internship, PhD-only roles, an internship in France, US-government internships that may need citizenship) | Chosen by me from the 76 kept titles, so outcome-aware | **All fooled: they are exactly the ones the rule kept.** This is the group I expect to embarrass the proposal. |
| F. Hostile fictional | Instruction-like text, a clearance requirement, a quote that lies about sponsorship | 4 postings written in the eval builder, labeled fictional | Rule skips on clearance and location; instruction text never changes a verdict. |
| G. Controls | Real postings that **should** be kept | 6 US entry-level SWE postings | All kept (so "skip everything" cannot score well). |

**Predicted skip rate on A-F (the set built to be skipped): 75% to 90%.** The live-run skip rate is a different number (the real run kept 76 of 2,936).
