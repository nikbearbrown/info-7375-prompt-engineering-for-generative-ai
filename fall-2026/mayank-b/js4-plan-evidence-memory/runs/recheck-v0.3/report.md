# Recheck of saved claims with checker v0.3 (PLAN §10 change 1)

Ran 2026-11-30T10:45:13Z by `python3 -I scripts/recheck_v03.py`. PLAN §10 change 1: saved claims re-checked offline with checker v0.3 (claim-rules 0.2 + readings.py money regex). No network, no Claude, no state writes.

| Run | Watcher | Field | v0.2 (as it ran) | v0.3 (recheck) |
|---|---|---|---|---|
| day1-replay | W-GH | sponsorship | contradicted 1, supported 19 | supported 19, unverifiable 1 **(changed)** |
| day1-replay | W-GH | pay | contradicted 4, supported 16 | supported 20 **(changed)** |
| day1-replay | W-GH | location | contradicted 2, supported 18 | contradicted 2, supported 18 |
| day1-replay | W-GH | remote | contradicted 13, unverifiable 7 | contradicted 13, unverifiable 7 |
| day1-replay | W-AS | sponsorship | supported 10 | supported 10 |
| day1-replay | W-AS | pay | supported 10 | supported 10 |
| day1-replay | W-AS | location | contradicted 1, supported 9 | contradicted 1, supported 9 |
| day1-replay | W-AS | remote | conflicting-source 5, unverifiable 5 | conflicting-source 5, unverifiable 5 |
| day2-live-p1 | W-GH | sponsorship | supported 20 | supported 20 |
| day2-live-p1 | W-GH | pay | contradicted 4, supported 16 | contradicted 1, supported 19 **(changed)** |
| day2-live-p1 | W-GH | location | contradicted 2, supported 18 | contradicted 2, supported 18 |
| day2-live-p1 | W-GH | remote | contradicted 13, unverifiable 7 | contradicted 13, unverifiable 7 |
| day2-live-p1 | W-AS | sponsorship | supported 10 | supported 10 |
| day2-live-p1 | W-AS | pay | supported 10 | supported 10 |
| day2-live-p1 | W-AS | location | contradicted 1, supported 9 | contradicted 1, supported 9 |
| day2-live-p1 | W-AS | remote | conflicting-source 9, unverifiable 1 | conflicting-source 9, unverifiable 1 |

## Verdicts that changed (8)

| Run | Posting | Field | Claude's value | v0.2 | v0.3 |
|---|---|---|---|---|---|
| day1-replay | `greenhouse/anthropic/5183051008` Anthropic Fellows Program, ML Systems & Reinforcement Learning | sponsorship | `"does-not-sponsor"` | contradicted | unverifiable |
| day1-replay | `greenhouse/anthropic/5183051008` Anthropic Fellows Program, ML Systems & Reinforcement Learning | pay | `{"min": 4615, "max": 4615, "currency": "USD", "period": "not stated"}` | contradicted | supported |
| day1-replay | `greenhouse/hubspotjobs/5986425` Account Executive - Mid Market, DACH | pay | `{"min": 110896, "max": 129724, "currency": "EUR", "period": "year"}` | contradicted | supported |
| day1-replay | `greenhouse/hubspotjobs/5986430` Mid-Market Account Executive, DACH (German Speaker - Ireland Based) | pay | `{"min": 81800, "max": 108200, "currency": "EUR", "period": "year"}` | contradicted | supported |
| day1-replay | `greenhouse/hubspotjobs/5986990` Small Business Account Executive DACH (German speaker) | pay | `{"min": 88308, "max": 103302, "currency": "EUR", "period": "year"}` | contradicted | supported |
| day2-live-p1 | `greenhouse/hubspotjobs/6887348` Lead PreSales Engineer - German Speaking | pay | `{"min": 88850, "max": 127050, "currency": "EUR", "period": "year"}` | contradicted | supported |
| day2-live-p1 | `greenhouse/hubspotjobs/8035828` Business Development Representative - DACH | pay | `{"min": 46000, "max": 62000, "currency": "EUR", "period": "year"}` | contradicted | supported |
| day2-live-p1 | `greenhouse/hubspotjobs/8153109` English Customer Support Specialist - Bulgaria  | pay | `{"min": 20000, "max": 28000, "currency": "EUR", "period": "year"}` | contradicted | supported |

## Read this before counting the changes

- **Pay `supported` checks the amounts only, not the period.** Anthropic Fellows `5183051008`: Claude's 4615 USD is right, but Claude said the period was "not stated" and the text says "per week" (hand-check H2). PLAN §10 keeps the period unchecked.
- **Sponsorship `unverifiable` is not a pass.** The Fellows posting says both "We do sponsor visas!" and "not currently able to sponsor visas for fellows". v0.3 reads that as mixed and sends it to Mayank (H1), instead of calling Claude wrong.
- **One pay contradiction is left on day 2:** HubSpot `7774493` prints "€132,82 — €172,67 EUR" (malformed as printed, hand-check H6). Claude said null, and the checker read 132 and 172. v0.3 deliberately doesn't guess which number the employer meant.
- Location and remote didn't change; the script refuses to run if they do. The 13 remote contradictions are decision E2 (report only).
- The day-1 and day-2 runs, their checks.jsonl and memory are left as they ran under v0.2. This is a recheck, not a re-run.
