# Report 20261201T171943Z-day2-live

- Kind: live · day label: Day 2 (live, 2026-12-01 ET)
- **Exit: `incomplete`** · 12.916 s · C-TRACE: **pass**
- Memory read at v4, notes at v4

| worker | memory write | notes write | stale rejections | budget used |
|---|---|---|---|---|
| GH | written v6 (read v4, merged onto 5) | written v6 | expected v4, found v5; expected v4, found v5 | {'lists': 2, 'retries': 0, 'lookups': 10, 'requests': 12} |
| AB | written v5 (read v4, merged onto None) | written v5 | none | {'lists': 3, 'retries': 0, 'lookups': 0, 'requests': 3} |

| board | status | postings | new | gone (confirmed) | missing (unverified) |
|---|---|---|---|---|---|
| greenhouse:databricks | ok | 882 | 8 | 3 | 143 |
| greenhouse:anthropic | ok | 638 | 14 | 3 | 125 |
| ashby:openai | ok | 861 | 8 | 0 | 164 |
| ashby:notion | ok | 177 | 2 | 0 | 13 |
| ashby:notarealco-js4 | failed | None | 0 | 0 | 0 |

Total postings 2558, new 32.

| check:verdict | count |
|---|---|
| C-GONE:fail | 6 |
| C-GONE:not run | 445 |
| C-LIVE:not run | 2554 |
| C-LIVE:pass | 4 |
| C-LOC:pass | 2558 |
| C-NEW:pass | 2558 |
| C-PAY:fail | 1 |
| C-PAY:not run | 851 |
| C-PAY:pass | 1706 |
| C-QUOTE:not run | 1832 |
| C-QUOTE:pass | 726 |

## Escalated to Riya

- `ashby:notarealco-js4`: failed: HTTP 404 (4xx: not retried)
