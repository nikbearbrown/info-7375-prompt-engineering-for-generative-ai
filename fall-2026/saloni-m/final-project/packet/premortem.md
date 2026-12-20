# 6. Premortem

prev: [gates](gates.md) · next: [evidence](evidence.md)

"It is January, and OPT Countdown failed. Why?" Each prediction below has a date that falls **before** the
build or run that tests it.

## Predicted before v1.0 was built

| # | predicted failure | written | where | what v1.0 does about it | tested by |
|---|---|---|---|---|---|
| M1 | **The hiring-lag guess decides the answer.** In October the only Apply (Formlabs, 0.317) cleared the bar by 0.017. | 2026-10-13 | [October brief §6](../evidence/prior/october-pitch-PROJECT-BRIEF-2026-10-13.md) (copy; original in `fall-2026/saloni-m/final-project-film/`) | ±15-day flip flag: FRAGILE answers show both alternatives | `test_flip_flag_marks_fragile_decisions`; fragile counts in [evidence](evidence.md) |
| M2 | **B6: a strong sponsor carries a role the student cannot do.** The scorer gave Apply (0.341) to fit 0. | 2026-11-23 | [November brief §4](../evidence/prior/film-2-PROJECT-BRIEF-2026-11-23.md) | R7 experience rule, plus independent check I3 | the [controlled failure](../CONTROLLED-FAILURE.md) |
| M3 | **A missing record is read as "won't sponsor".** HubSpot had no row; DraftKings had blank fields. | 2026-10-13 | October brief §2 | R6: **blocked** for a person, never skip | F04, `test_R6_*` |
| M4 | **A dead posting looks alive.** The engine's checker called a fake Klaviyo link active. | 2026-10-13 | October brief §2 | the API status is the only liveness source; 404 → skip | F02, `test_R4_*` |

## Predicted on 2026-12-20, before the held-out run

| # | predicted failure | why I expect it | how I will know |
|---|---|---|---|
| M5 | **The refusal extractor misses wordings it has never seen.** | It is a fixed list of patterns. On the dev set it already missed Ginkgo's "unable to sponsor or take over". F13 and F14 are two more wordings it misses. | held-out `refuses` agreement below 20/20; any unsafe row |
| M6 | **My labels and the agent disagree on "senior".** | My rule says "4+ years or a senior title". The agent uses gap > 2 years or a title word, and some postings state no years. | decision disagreements on too-senior rows (not part of the pass bar) |

**My held-out prediction (Saloni, 2026-12-20, committed before the held-out run):** I predict the held-out evaluation will correctly identify explicit sponsorship refusals, but may still have false positives or false negatives in posting availability because some employer career pages rely on JavaScript and may not expose their actual job status to the agent. I expect the overall result may still be a FAIL, particularly on open-status accuracy.

## The failure that would matter most

A posting that refuses sponsorship in words the extractor doesn't know, at a strong sponsor, with room
in the timeline. The agent would say **apply**, and the independent check would not catch it either,
because it reads the same extracted facts (see [audit-note §4](audit-note.md#4-gap-account)). The only
defence in v1.0 is the human gate. That is why the report says "no refusal phrase is not a promise to sponsor".
