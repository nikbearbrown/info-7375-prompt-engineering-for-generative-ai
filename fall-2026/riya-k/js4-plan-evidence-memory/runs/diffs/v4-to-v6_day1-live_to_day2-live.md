# Memory diff v4 -> v6

- v4: Day 1 (live, 2026-11-30 ET) · written by GH@20261130T200933Z-day1-live at 2026-11-30T20:09:47+00:00
- v6: Day 2 (live, 2026-12-01 ET) · written by GH@20261201T171943Z-day2-live at 2026-12-01T17:19:55+00:00
- Both files loaded from `runs/memory/versions/` and sha256-verified.

| board | postings remembered v4 | v6 | added (first seen in v6) | status changed |
|---|---|---|---|---|
| ashby:notion | 188 | 190 | 2 | 2 |
| ashby:openai | 1017 | 1025 | 8 | 20 |
| greenhouse:anthropic | 757 | 771 | 14 | 9 |
| greenhouse:databricks | 1025 | 1033 | 8 | 14 |

## Status changes, by kind

- **ashby:notion**: `listed` -> `missing_from_list`: 2
- **ashby:openai**: `listed` -> `missing_from_list`: 20
- **greenhouse:anthropic**: `listed` -> `missing_from_list`: 6
- **greenhouse:anthropic**: `missing_from_list` -> `gone`: 3
- **greenhouse:databricks**: `listed` -> `gone`: 2
- **greenhouse:databricks**: `listed` -> `missing_from_list`: 11
- **greenhouse:databricks**: `missing_from_list` -> `gone`: 1

## Examples (first 5 per board and kind, with sources)

| board | id | title | v4 status | v6 status | source of the v6 fact |
|---|---|---|---|---|---|
| ashby:notion | 91f1c46f-c6f3-4b3d-877a-16067ac0487f | Head of Field Strategy & Operations | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/ashby-notion.json.gz` |
| ashby:notion | d7679f6b-c58b-40e6-8a0c-18f47808f7e7 | General Manager, UKI | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/ashby-notion.json.gz` |
| ashby:notion | 0d000633-4a69-4dae-ab5f-da19b5ab8cc0 | Business Operations & Strategy | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:notion | e3d8dc06-da05-4e9d-a143-2e9c51fa3d51 | Software Engineer, Infrastructure Security | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:openai | 1ca0d397-e17c-4cf5-83f0-89b51b942892 | Account Director, Mid Market | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/ashby-openai.json.gz` |
| ashby:openai | 336b5a18-1360-49f0-bcb9-b7d2d9331feb | Head of Enablement Leads, Mega Accounts | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/ashby-openai.json.gz` |
| ashby:openai | 3c8466fa-116d-4b1b-b088-38e6b12aa80e | Head of Global Workplace Operations | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/ashby-openai.json.gz` |
| ashby:openai | 4341f6dd-925a-43da-8c19-5195ef8b990c | Head of Enablement Leads, AMER | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/ashby-openai.json.gz` |
| ashby:openai | 691b5603-a76c-4c74-8abc-9a02aeb7707e | Violence Risk & Prevention Specialist | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/ashby-openai.json.gz` |
| ashby:openai | 2475c6c9-97c1-461b-8c73-0b9ce993860a | Strategic Delivery Lead, Federal Civilian & State and Local Government | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:openai | 2ace6bbe-a7ac-4930-bcdc-14c618179b1f | Product Designer, Accessibility | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:openai | 2b5587bf-9df9-4606-920b-a988e392a2d2 | Art Director, Business Marketing | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:openai | 2bc7ca9b-4eae-4bda-982b-c1ac1d4e8596 | Partner Director, Oracle North America | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:openai | 31b9754b-6ed1-4ee1-80ad-d087cba053c4 | Executive Business Partner, EMEA (Strategy) | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'no per-posting endpoint on the allow-list'} |
| greenhouse:anthropic | 5443897008 | New Hire Onboarding Operations Coordinator | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/greenhouse-anthropic.json.gz` |
| greenhouse:anthropic | 5445989008 | Senior Analyst, Travel & Expense | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/greenhouse-anthropic.json.gz` |
| greenhouse:anthropic | 5487287008 | IT Support Engineer  | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/greenhouse-anthropic.json.gz` |
| greenhouse:anthropic | 5492812008 | Engineering Manager, Engineering Trust | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/greenhouse-anthropic.json.gz` |
| greenhouse:anthropic | 5493884008 | Community Engagement Manager, Data Centres (Australia) | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/greenhouse-anthropic.json.gz` |
| greenhouse:anthropic | 5098092008 | Software Engineering Manager, Network Security | missing_from_list | gone | {'at': '2026-12-01T17:19:55+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261201T171943Z-day2-live'} |
| greenhouse:anthropic | 5104756008 | Enterprise Account Executive, System Integrators | missing_from_list | gone | {'at': '2026-12-01T17:19:55+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261201T171943Z-day2-live'} |
| greenhouse:anthropic | 5108111008 | Strategic Account Executive, Tech | missing_from_list | gone | {'at': '2026-12-01T17:19:55+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261201T171943Z-day2-live'} |
| greenhouse:anthropic | 5138042008 | Product Support Specialist | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'outside sample'} |
| greenhouse:anthropic | 5358098008 | Finance & Strategy, Compute | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'outside sample'} |
| greenhouse:databricks | 8514430002 | Sr. Forward Deployed Engineer | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/greenhouse-databricks.json.gz` |
| greenhouse:databricks | 8644002002 | Senior Manager, Global Delivery Excellence | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/greenhouse-databricks.json.gz` |
| greenhouse:databricks | 8885067002 | Sr. Solutions Engineer | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/greenhouse-databricks.json.gz` |
| greenhouse:databricks | 8899912002 | Named Core Account Executive-Automotive | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/greenhouse-databricks.json.gz` |
| greenhouse:databricks | 8910866002 | Senior Engagement Manager, Forward Deployed Engineering | (absent) | listed | first_seen: 20261201T171943Z-day2-live (live) `js4-plan-evidence-memory/runs/runs/20261201T171943Z-day2-live/raw/greenhouse-databricks.json.gz` |
| greenhouse:databricks | 5507088002 | Staff Data Scientist  | listed | gone | {'at': '2026-12-01T17:19:51+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261201T171943Z-day2-live'} |
| greenhouse:databricks | 5634684002 | Senior Data Scientist  | listed | gone | {'at': '2026-12-01T17:19:51+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261201T171943Z-day2-live'} |
| greenhouse:databricks | 6866549002 | Software Engineer - New Grad (2027 Start) - Amsterdam | missing_from_list | gone | {'at': '2026-12-01T17:19:51+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261201T171943Z-day2-live'} |
| greenhouse:databricks | 7069793002 | Staff Data Scientist - Infrastructure | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'outside sample'} |
| greenhouse:databricks | 8178287002 |  Staff Data Scientist - Trust and Safety | listed | missing_from_list | {'run_id': '20261201T171943Z-day2-live', 'why': 'outside sample'} |
