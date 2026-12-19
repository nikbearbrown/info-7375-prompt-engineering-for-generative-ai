# Notes diff v0002 -> v0004

- v0003: writer A, run 20261130-day2-LIVE, mode LIVE, written_at 2026-11-30T22:30:30+00:00, parent v0002, 315 facts changed
- v0004: writer B, run 20261130-day2-LIVE, mode LIVE, written_at 2026-11-30T22:31:12+00:00, parent v0003, 340 facts changed

## klaviyo: board ok -> ok; postings 124 -> 129; added 5; status changed 4
  source of v0004's board fact: https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs?content=true observed_at 2026-11-30T22:30:25+00:00 (LIVE), sha256 6ce7e05672c75ee2…
  - greenhouse:klaviyo:7985568003 "Head of Sales, ANZ": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/7985568003 at 2026-11-30T22:30:27+00:00)
  - greenhouse:klaviyo:8044445003 "Sr. Payroll Specialist": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/8044445003 at 2026-11-30T22:30:27+00:00)
  - greenhouse:klaviyo:8177509003 "Account Executive, SMB - Eastern Europe (Polish)": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/8177509003 at 2026-11-30T22:30:27+00:00)
  - greenhouse:klaviyo:8210950003 "Sr. Manager, Solution Engineering - EMEA": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/8210950003 at 2026-11-30T22:30:28+00:00)
  + greenhouse:klaviyo:7685123003 "Inbound Growth Specialist" first seen 2026-11-30T22:30:25+00:00
  + greenhouse:klaviyo:8210535003 "Lead Security Engineer, Cloud Infrastructure" first seen 2026-11-30T22:30:25+00:00
  + greenhouse:klaviyo:8214069003 "Lead Analyst - Generalist" first seen 2026-11-30T22:30:25+00:00
  + greenhouse:klaviyo:8215612003 "Commercial Account Executive - DACH" first seen 2026-11-30T22:30:25+00:00
  + greenhouse:klaviyo:8215613003 "Commercial Account Executive, France" first seen 2026-11-30T22:30:25+00:00
## linear: board ok -> ok; postings 30 -> 30; added 0; status changed 0
  source of v0004's board fact: https://api.ashbyhq.com/posting-api/job-board/linear?includeCompensation=false observed_at 2026-11-30T22:30:43+00:00 (LIVE), sha256 7f3d851f3bfd2a84…
## oscar: board ok -> ok; postings 178 -> 184; added 6; status changed 3
  source of v0004's board fact: https://boards-api.greenhouse.io/v1/boards/oscar/jobs?content=true observed_at 2026-11-30T22:30:25+00:00 (LIVE), sha256 6b25d4f8f7ab2912…
  - greenhouse:oscar:8224082 "Staff Product Manager": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/oscar/jobs/8224082 at 2026-11-30T22:30:28+00:00)
  - greenhouse:oscar:8250366 "Staff Product Manager": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/oscar/jobs/8250366 at 2026-11-30T22:30:28+00:00)
  - greenhouse:oscar:8281722 "Associate Director, Actuarial": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/oscar/jobs/8281722 at 2026-11-30T22:30:28+00:00)
  + greenhouse:oscar:8380019 "Bilingual Behavioral Health Care Manager" first seen 2026-11-30T22:30:25+00:00
  + greenhouse:oscar:8380138 "Senior Product Designer, Design Systems" first seen 2026-11-30T22:30:25+00:00
  + greenhouse:oscar:8417400 "Internal Audit Lead" first seen 2026-11-30T22:30:25+00:00
  + greenhouse:oscar:8429954 "Senior Product Designer, Design Systems" first seen 2026-11-30T22:30:25+00:00
  + greenhouse:oscar:8429968 "Senior Product Designer, Design Systems" first seen 2026-11-30T22:30:25+00:00
  + … and 1 more
## oscarhealth-doesnotexist: board failed -> failed; postings 0 -> 0; added 0; status changed 0
  source of v0004's board fact: https://api.lever.co/v0/postings/oscarhealth-doesnotexist?mode=json observed_at 2026-11-30T22:30:43+00:00 (LIVE), sha256 66f6c1fa69105316…
## palantir: board ok -> ok; postings 305 -> 306; added 1; status changed 7
  source of v0004's board fact: https://api.lever.co/v0/postings/palantir?mode=json observed_at 2026-11-30T22:30:43+00:00 (LIVE), sha256 4be0c90b3004d149…
  - lever:palantir:1a581b97-ce5b-4b4c-84b0-dd54cf8cfe14 "Corporate Counsel": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/1a581b97-ce5b-4b4c-84b0-dd54cf8cfe14 at 2026-11-30T22:30:45+00:00)
  - lever:palantir:20f220d8-02bb-404f-bbf1-1022ff3df6b7 "International Accountant": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/20f220d8-02bb-404f-bbf1-1022ff3df6b7 at 2026-11-30T22:30:47+00:00)
  - lever:palantir:33243fb5-6907-40c7-930c-968b25d825d0 "Forward Deployed Infrastructure Engineer, New Grad - US Government": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/33243fb5-6907-40c7-930c-968b25d825d0 at 2026-11-30T22:30:47+00:00)
  - lever:palantir:5a28f3a5-8655-47f2-ab19-a79b8a319da8 "Forward Deployed Infrastructure Engineer, New Grad - US Government": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/5a28f3a5-8655-47f2-ab19-a79b8a319da8 at 2026-11-30T22:30:57+00:00)
  - lever:palantir:701a9307-0619-45d3-b077-cabe9897cd12 "Forward Deployed Infrastructure Engineer, New Grad - US Government": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/701a9307-0619-45d3-b077-cabe9897cd12 at 2026-11-30T22:30:58+00:00)
  - lever:palantir:91117724-9389-48dc-912f-98e48d4d45d8 "Forward Deployed Infrastructure Engineer, New Grad - US Government": listed -> not-listed (missing from today's successful list fetch (one miss); source list https://api.lever.co/v0/postings/palantir?mode=json at 2026-11-30T22:30:43+00:00)
  - lever:palantir:9804d4d1-bd2f-42d5-ae3e-3e3e51aa3830 "Corporate Counsel": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/9804d4d1-bd2f-42d5-ae3e-3e3e51aa3830 at 2026-11-30T22:31:08+00:00)
  + lever:palantir:ac42f0dd-c4df-44c9-895a-773f698a5c49 "Talent Program Manager" first seen 2026-11-30T22:30:43+00:00
## whoop: board empty -> empty; postings 0 -> 0; added 0; status changed 0
  source of v0004's board fact: https://api.lever.co/v0/postings/whoop?mode=json observed_at 2026-11-30T22:30:44+00:00 (LIVE), sha256 4f53cda18c2baa0c…

