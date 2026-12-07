# Report 20261130T200909Z-day0-seeded

- Kind: **SEEDED** · day label: Day 0 (SEEDED replay of JS2 2026-11-10 19:45 UTC)
- **Exit: `incomplete`** · 10.334 s · C-TRACE: **pass**
- Memory read at v0, notes at v0

| worker | memory write | notes write | stale rejections | budget used |
|---|---|---|---|---|
| GH | written v2 (read v0, merged onto 1) | written v2 | expected v0, found v1; expected v0, found v1 | {'lists': 2, 'retries': 0, 'lookups': 0, 'requests': 2} |
| AB | written v1 (read v0, merged onto None) | written v1 | none | {'lists': 3, 'retries': 1, 'lookups': 0, 'requests': 4} |

| board | status | postings | new | gone (confirmed) | missing (unverified) |
|---|---|---|---|---|---|
| greenhouse:databricks | ok | 914 | 0 | 0 | 0 |
| greenhouse:anthropic | ok | 677 | 0 | 0 | 0 |
| ashby:openai | ok | 830 | 0 | 0 | 0 |
| ashby:notion | ok | 155 | 0 | 0 | 0 |
| ashby:notarealco-js4 | failed | None | 0 | 0 | 0 |

Total postings 2576, new 0.

| check:verdict | count |
|---|---|
| C-LIVE:not run | 2576 |
| C-LOC:pass | 2576 |
| C-NEW:pass | 2576 |
| C-PAY:fail | 1 |
| C-PAY:not run | 1498 |
| C-PAY:pass | 1077 |
| C-QUOTE:not run | 1845 |
| C-QUOTE:pass | 731 |

## Escalated to Riya

- `ashby:notarealco-js4`: failed: transient: no saved response for https://api.ashbyhq.com/posting-api/job-board/notarealco-js4?includeCompensation=true (seeded run)
