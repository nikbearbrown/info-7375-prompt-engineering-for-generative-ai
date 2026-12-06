# By-hand checks, 2026-12-06

The by-hand checks were run by Aravind. SIGNOFF.md, section "How", lists them.

| File | What it shows |
|---|---|
| `20261206-1738ET-gh-stripe-8172510-404.png` | `boards-api.greenhouse.io/v1/boards/stripe/jobs/8172510` opened in a browser, returning `{"status":404,"error":"Job not found"}`. Screenshot taken at 17:38 ET. The first check of the same page was at about 17:33 ET; its screenshot (stamped 17:33:36) was deleted. |

The day-2 live run checked the same id with a single-posting GET and got 404 (`evidence/runs/20261206T214729Z-day2-live/liveness.json`).
