# Report 20261130T200933Z-day1-live

- Kind: live · day label: Day 1 (live, 2026-11-30 ET)
- **Exit: `incomplete`** · 14.595 s · C-TRACE: **pass**
- Memory read at v2, notes at v2

| worker | memory write | notes write | stale rejections | budget used |
|---|---|---|---|---|
| GH | written v4 (read v2, merged onto 3) | written v4 | expected v2, found v3; expected v2, found v3 | {'lists': 2, 'retries': 0, 'lookups': 10, 'requests': 12} |
| AB | written v3 (read v2, merged onto None) | written v3 | none | {'lists': 3, 'retries': 0, 'lookups': 0, 'requests': 3} |

| board | status | postings | new | gone (confirmed) | missing (unverified) |
|---|---|---|---|---|---|
| greenhouse:databricks | ok | 887 | 111 | 5 | 133 |
| greenhouse:anthropic | ok | 630 | 80 | 5 | 122 |
| ashby:openai | ok | 873 | 187 | 0 | 144 |
| ashby:notion | ok | 177 | 33 | 0 | 11 |
| ashby:notarealco-js4 | failed | None | 0 | 0 | 0 |

Total postings 2567, new 411.

| check:verdict | count |
|---|---|
| C-GONE:fail | 10 |
| C-GONE:not run | 410 |
| C-LIVE:not run | 2567 |
| C-LOC:pass | 2567 |
| C-NEW:pass | 2567 |
| C-PAY:fail | 1 |
| C-PAY:not run | 848 |
| C-PAY:pass | 1718 |
| C-QUOTE:not run | 1849 |
| C-QUOTE:pass | 718 |

## Escalated to Riya

- `ashby:notarealco-js4`: failed: HTTP 404 (4xx: not retried)
