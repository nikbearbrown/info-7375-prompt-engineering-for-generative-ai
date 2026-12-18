# Capture run 2026-12-13-capture-1

Written by `python3 -B -m fineprint collect` (`fineprint/collect.py`); nothing here is typed by hand.

- Exit: **finished**: every board was usable.
- Approval: `2026-12-13-capture-1:9` (run ID and request limit).
- Started 2026-12-13T18:37:45Z, ended 2026-12-13T18:37:57Z: 9 requests sent in 12.06 s.
- Budgets: 10 s per request, 1 s between requests, 180 s per run, at most 9 requests (the approval's limit).

| Board | Endpoint | HTTP | Outcome | Postings | Saved body (gzip) | SHA-256 of the body | Reason |
|---|---|---|---|---|---|---|---|
| greenhouse/anthropic | `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true` | 200 | usable | 718 | `raw/greenhouse-anthropic.body.gz` | `fffd230f096fbd2334d28005d679745e0cad6159ddba74751de9f8cf3a7caa8e` |  |
| greenhouse/databricks | `https://boards-api.greenhouse.io/v1/boards/databricks/jobs?content=true` | 200 | usable | 802 | `raw/greenhouse-databricks.body.gz` | `953be2b6daeceb09c48163540780d5dd166c0551a6137c42a84d6982cad55e3a` |  |
| ashby/linear | `https://api.ashbyhq.com/posting-api/job-board/linear` | 200 | usable | 30 | `raw/ashby-linear.body.gz` | `75af12fd5352e72dbd10dfb2275f1dfe0993223083a9f695a49becca6d67fc66` |  |
| greenhouse/stripe | `https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true` | 200 | usable | 731 | `raw/greenhouse-stripe.body.gz` | `31de5a11986bb9a9152cae320f73e1c80670153eb7faa998b249f858ebda87d2` |  |
| greenhouse/figma | `https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true` | 200 | usable | 147 | `raw/greenhouse-figma.body.gz` | `a59de97687436cede2f1f09ab1f08b321db695168229fc297087fc19cce1523e` |  |
| greenhouse/hubspotjobs | `https://boards-api.greenhouse.io/v1/boards/hubspotjobs/jobs?content=true` | 200 | usable | 51 | `raw/greenhouse-hubspotjobs.body.gz` | `11c1c677874138f1052bde31073b34763492d920e2f9db9611c25081e1a456da` |  |
| greenhouse/realtimeboardglobal | `https://boards-api.greenhouse.io/v1/boards/realtimeboardglobal/jobs?content=true` | 200 | usable | 11 | `raw/greenhouse-realtimeboardglobal.body.gz` | `f3c0f0f485fd9743d878b4f07effbe1f30d781b67484a03f73b3012da0bd12d4` |  |
| ashby/openai | `https://api.ashbyhq.com/posting-api/job-board/openai` | 200 | usable | 904 | `raw/ashby-openai.body.gz` | `dc31ff8b009bc5ff7b5319217d544f8c593f58556af4b20894469b26abd6b584` |  |
| ashby/notion | `https://api.ashbyhq.com/posting-api/job-board/notion` | 200 | usable | 172 | `raw/ashby-notion.body.gz` | `2cf64563771cdbaa3bee507d8ea6d9e5e09e5e95e64bdc10db257c7c4cf417f7` |  |

Each body was saved and hashed before it was read. `trace.json` holds every request with its time; `jobwatch.corpus.load` checks each saved body against it before reading the postings.
