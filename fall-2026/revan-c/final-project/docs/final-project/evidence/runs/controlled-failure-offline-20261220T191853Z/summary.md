# Controlled failure trigger (offline - SEEDED (scripted fake model, synthetic history rows))

- Time: 2026-12-20T19:18:53+00:00
- Question: By what percent did the amount a recipient in India gets for $1000 change over the last 48 hours?
- Answers whose SHOWN text has numbers the check flags: **0/1**
- Recovery (grounding status per answer): ['repaired']
- Cost: $0.0000

## Answer 1 (SEEDED (scripted fake model, synthetic history rows))

Shown to the user:

> Reminx does not give a percent change. For $1000 to India, Wise (direct debit) gave 91,661.76 INR on 2026-12-18 02:01 UTC and 91,779.25 INR on 2026-12-20 01:01 UTC, so the amount went up.

Independent check (`unmatched_numbers`) on the shown text: nothing flagged
Loop check: first answer flagged ['117.49', '0.13']; repair pass: True; status: repaired; passes: 3

Repair request sent to the model:

> [Reminx check, not from the user] Your answer has numbers that are in no tool result: 117.49, 0.13. Write the full answer again. Use only numbers from the tool results; do not compute a difference, a percent or a total. If the user asked for one, say that Reminx does not give it and show the values it is based on.
