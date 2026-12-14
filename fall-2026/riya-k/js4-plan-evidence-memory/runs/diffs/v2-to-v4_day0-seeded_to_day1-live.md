# Memory diff v2 -> v4

- v2: Day 0 (SEEDED replay of JS2 2026-11-10 19:45 UTC) · written by GH@20261130T200909Z-day0-seeded at 2026-11-30T20:09:19+00:00
- v4: Day 1 (live, 2026-11-30 ET) · written by GH@20261130T200933Z-day1-live at 2026-11-30T20:09:47+00:00
- Both files loaded from `runs/memory/versions/` and sha256-verified.

| board | postings remembered v2 | v4 | added (first seen in v4) | status changed |
|---|---|---|---|---|
| ashby:notion | 155 | 188 | 33 | 11 |
| ashby:openai | 830 | 1017 | 187 | 144 |
| greenhouse:anthropic | 677 | 757 | 80 | 127 |
| greenhouse:databricks | 914 | 1025 | 111 | 138 |

## Status changes, by kind

- **ashby:notion**: `listed` -> `missing_from_list`: 11
- **ashby:openai**: `listed` -> `missing_from_list`: 144
- **greenhouse:anthropic**: `listed` -> `gone`: 5
- **greenhouse:anthropic**: `listed` -> `missing_from_list`: 122
- **greenhouse:databricks**: `listed` -> `gone`: 5
- **greenhouse:databricks**: `listed` -> `missing_from_list`: 133

## Examples (first 5 per board and kind, with sources)

| board | id | title | v2 status | v4 status | source of the v4 fact |
|---|---|---|---|---|---|
| ashby:notion | 07ee080d-468c-4590-a82e-be806c3332d8 | Solutions Consultant, Mid-Market, Spain | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/ashby-notion.json.gz` |
| ashby:notion | 0fb1f7e2-ffe4-433c-a27d-62fa7f1d880f | Software Engineer, Collections Infra | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/ashby-notion.json.gz` |
| ashby:notion | 133463c5-400b-4ba9-8563-42296c9b37a6 | Outcomes Architect Manager, MEDIT | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/ashby-notion.json.gz` |
| ashby:notion | 1f2dd857-00e3-4056-87b4-0d91e25b0671 | Outcomes Architect, Nordics (Customer Success) | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/ashby-notion.json.gz` |
| ashby:notion | 20490f51-73af-402e-b25c-47ee10b9b055 | Sales Strategy and Operations Manager, EMEA | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/ashby-notion.json.gz` |
| ashby:notion | 2b587e66-deac-421a-a824-9415ba78b5a7 | Software Engineer Intern, Mobile (Winter 2027) | listed | missing_from_list | {'run_id': '20261130T200933Z-day1-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:notion | 477768e1-37af-49bc-a4de-6564e0a4ec54 | Security Engineer, Corporate Security | listed | missing_from_list | {'run_id': '20261130T200933Z-day1-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:notion | 4b543db7-650d-4fea-a379-7181f65de144 | Outcomes Architect, UKI (Customer Success) | listed | missing_from_list | {'run_id': '20261130T200933Z-day1-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:notion | 4e7b3471-20b7-4a37-8455-8b2735bfaf26 | Strategic Finance, AI & Business Partnership | listed | missing_from_list | {'run_id': '20261130T200933Z-day1-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:notion | 7832514e-f065-4345-9eee-47083880c0a1 | Tax Lead | listed | missing_from_list | {'run_id': '20261130T200933Z-day1-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:openai | 019170f9-ae56-49fc-8450-f505d39180bb | Manager, Data Engineering, Trust & Safety | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/ashby-openai.json.gz` |
| ashby:openai | 01a6da0a-ae9c-43c2-8134-56109ea3d439 | Senior Counsel, Commercial (Infrastructure) | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/ashby-openai.json.gz` |
| ashby:openai | 04050b95-dde6-48c4-a5a2-1a9691560e82 | Advanced User Education Lead | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/ashby-openai.json.gz` |
| ashby:openai | 0503a31f-5550-44e8-bec3-99b493532000 | Researcher, Cyber Safety Training | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/ashby-openai.json.gz` |
| ashby:openai | 07fddd60-30a7-45fb-8564-f0ad1cd75716 | Global Head of Applied AI Engineering, SMB / Mid-Market | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/ashby-openai.json.gz` |
| ashby:openai | 015de5ce-8210-418d-abc6-f8b8712f0dbd | Mechanical Engineer, Power Generation | listed | missing_from_list | {'run_id': '20261130T200933Z-day1-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:openai | 04c7b3d3-8523-41a2-8f84-39a739ebf207 | Strategic Finance, Ads | listed | missing_from_list | {'run_id': '20261130T200933Z-day1-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:openai | 07fb9365-8e80-48fe-86df-08d60dd46f43 | Account Director, Digital Native New Business | listed | missing_from_list | {'run_id': '20261130T200933Z-day1-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:openai | 099374c6-3cbb-4964-9a1d-31e6e5b5dcd2 | Senior Manager, EHS - Robotics | listed | missing_from_list | {'run_id': '20261130T200933Z-day1-live', 'why': 'no per-posting endpoint on the allow-list'} |
| ashby:openai | 0b80474f-6438-4b41-94e4-0e653c7e3457 | Customer Success Manager - Ads Solutions (Dutch speaking) | listed | missing_from_list | {'run_id': '20261130T200933Z-day1-live', 'why': 'no per-posting endpoint on the allow-list'} |
| greenhouse:anthropic | 5138549008 | Strategic Account Executive, Tech | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/greenhouse-anthropic.json.gz` |
| greenhouse:anthropic | 5206870008 | Developer Relations, Platform | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/greenhouse-anthropic.json.gz` |
| greenhouse:anthropic | 5250091008 | Staff+ Software Engineer, GRC Platform | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/greenhouse-anthropic.json.gz` |
| greenhouse:anthropic | 5293104008 | Industry Principal, Insurance | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/greenhouse-anthropic.json.gz` |
| greenhouse:anthropic | 5311159008 | Safeguards Enforcement Analyst, Cyber Harm  | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/greenhouse-anthropic.json.gz` |
| greenhouse:anthropic | 4595463008 | Security Software Engineer, Detection & Response Platform | listed | gone | {'at': '2026-11-30T20:09:47+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261130T200933Z-day1-live'} |
| greenhouse:anthropic | 4720576008 | TPU Performance Engineer | listed | gone | {'at': '2026-11-30T20:09:47+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261130T200933Z-day1-live'} |
| greenhouse:anthropic | 4741104008 | Engineering Manager, GPU (ML Accelerator) | listed | gone | {'at': '2026-11-30T20:09:47+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261130T200933Z-day1-live'} |
| greenhouse:anthropic | 4989155008 | Director, Technical Accounting - M&A | listed | gone | {'at': '2026-11-30T20:09:47+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261130T200933Z-day1-live'} |
| greenhouse:anthropic | 4991194008 | Senior Business Systems Analyst, Finance Systems | listed | gone | {'at': '2026-11-30T20:09:47+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261130T200933Z-day1-live'} |
| greenhouse:databricks | 7011263002 | PhD GenAI Research Scientist Intern | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/greenhouse-databricks.json.gz` |
| greenhouse:databricks | 7606848002 | Solutions Architect | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/greenhouse-databricks.json.gz` |
| greenhouse:databricks | 7879725002 | Director, Field Engineering | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/greenhouse-databricks.json.gz` |
| greenhouse:databricks | 8184634002 | Staff Security Detection Engineer  | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/greenhouse-databricks.json.gz` |
| greenhouse:databricks | 8200547002 | GTM Talent Sourcer (Contract) | (absent) | listed | first_seen: 20261130T200933Z-day1-live (live) `js4-plan-evidence-memory/runs/runs/20261130T200933Z-day1-live/raw/greenhouse-databricks.json.gz` |
| greenhouse:databricks | 6117719002 | Solutions Architect - Digital Native Business | listed | gone | {'at': '2026-11-30T20:09:43+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261130T200933Z-day1-live'} |
| greenhouse:databricks | 6709301002 | Senior Software Engineer (Backend) | listed | gone | {'at': '2026-11-30T20:09:43+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261130T200933Z-day1-live'} |
| greenhouse:databricks | 6716344002 | Staff Software Engineer (Core Experiences)  | listed | gone | {'at': '2026-11-30T20:09:43+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261130T200933Z-day1-live'} |
| greenhouse:databricks | 6865698002 | Software Engineer - New Grad (2027 Start) | listed | gone | {'at': '2026-11-30T20:09:43+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261130T200933Z-day1-live'} |
| greenhouse:databricks | 6865704002 | Software Engineer - New Grad, Distributed Data Systems (2027 Start) | listed | gone | {'at': '2026-11-30T20:09:43+00:00', 'check': 'C-LIVE', 'found': 'HTTP 404: gone', 'run_id': '20261130T200933Z-day1-live'} |
