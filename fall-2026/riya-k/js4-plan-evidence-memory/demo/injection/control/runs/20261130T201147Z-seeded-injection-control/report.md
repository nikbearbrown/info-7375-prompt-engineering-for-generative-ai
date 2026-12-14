# Report 20261130T201147Z-seeded-injection-control

- Kind: **SEEDED** · day label: SEEDED injection demo (control)
- **Exit: `finished`** · 0.765 s · C-TRACE: **pass**
- Memory read at v0, notes at v0

| worker | memory write | notes write | stale rejections | budget used |
|---|---|---|---|---|
| GH | nothing_to_write vNone (read vNone, merged onto None) | None vNone | none | {'lists': 0, 'retries': 0, 'lookups': 0, 'requests': 0} |
| AB | written v1 (read v0, merged onto None) | written v1 | none | {'lists': 1, 'retries': 0, 'lookups': 0, 'requests': 1} |

| board | status | postings | new | gone (confirmed) | missing (unverified) |
|---|---|---|---|---|---|
| ashby:notion | ok | 177 | 0 | 0 | 0 |

Total postings 177, new 0.

| check:verdict | count |
|---|---|
| C-LIVE:not run | 177 |
| C-LOC:pass | 177 |
| C-NEW:pass | 177 |
| C-PAY:not run | 92 |
| C-PAY:pass | 85 |
| C-QUOTE:not run | 168 |
| C-QUOTE:pass | 9 |
