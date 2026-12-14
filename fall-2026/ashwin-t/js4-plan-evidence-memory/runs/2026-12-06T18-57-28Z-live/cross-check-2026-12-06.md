# Claude Code's cross-check of this run (2026-12-06, before approval)

Done by Claude Code with a throwaway script that reads the raw files with `json` and a regex; it does not import
`agent4`. This is AI-run checking, not Ashwin's hand check (that is MY-DECISIONS Part C).

| Report line | Raw evidence | Agrees |
|---|---|---|
| klaviyo 131 observed | `raw/list__greenhouse__klaviyo__attempt-1.json`: 131 jobs, `meta.total` 131, no duplicate ids | yes |
| hubspotjobs 63 observed | `raw/list__greenhouse__hubspotjobs__attempt-1.json`: 63 jobs, `meta.total` 63, no duplicate ids | yes |
| 131 / 63 new to memory | baseline is revision 0 (`state/memory.json` did not exist), so every id is new | yes |
| 8041054003 location "Boston, MA", not remote | `location.name` is `Boston, MA` | yes |
| Pay $116,000–$174,000 USD, unit not stated | content: "Base Pay Range For US Locations: $116,000 — $174,000 USD"; no "per year", "hour" near it ("annual" appears only in "annual cash bonus plan") | yes |
| Sponsorship wording: none found | no "sponsor", "visa", "authoriz", "immigration", "work permit" in the content | yes |
| 8041054003 rechecked, HTTP 200 | `raw/job__greenhouse__klaviyo__8041054003__liveness__attempt-1.json` has id 8041054003 | yes |
| 156 remembered, 67 not in this list | historical memory has 156 ids; 67 are absent from today's klaviyo list | yes |
| 7517734003, 7554273003 HTTP 404 | both raw files are `{"status":404,"error":"Job not found"}`; they are the two smallest missing ids | yes |

Not shown in the report: hubspotjobs 5986119 was also rechecked (HTTP 200, id matches). The filter rejected it
("Senior Account Executive, Mid-Market -France"), so it has no shortlist line; PLAN §2 picks the smallest available id
when a board has no shortlisted posting. The result is in `checks.json` and in the proposal's `verified_live_at`.
Only 1 of 194 postings passed the inherited JS3 filter (193 REJECT, `decisions.json`).
