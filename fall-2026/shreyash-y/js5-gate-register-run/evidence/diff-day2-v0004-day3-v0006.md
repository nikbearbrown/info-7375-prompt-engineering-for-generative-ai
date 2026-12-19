# Notes diff v0004 -> v0006

- v0005: writer A, run 20261206-day3-LIVE, mode LIVE, written_at 2026-12-07T00:22:40+00:00, parent v0004, 328 facts changed
- v0006: writer B, run 20261206-day3-LIVE, mode LIVE, written_at 2026-12-07T00:22:50+00:00, parent v0005, 344 facts changed

## klaviyo: board ok -> ok; postings 129 -> 138; added 9; status changed 3
  source of v0006's board fact: https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs?content=true observed_at 2026-12-07T00:22:35+00:00 (LIVE), sha256 16e85b9a7b63d315…
  - greenhouse:klaviyo:7636105003 "Senior Product Designer": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/7636105003 at 2026-12-07T00:22:37+00:00)
  - greenhouse:klaviyo:7776017003 "Commercial Account Executive (Portuguese Speaking)": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/7776017003 at 2026-12-07T00:22:37+00:00)
  - greenhouse:klaviyo:8011054003 "Principal Software Engineer": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/8011054003 at 2026-12-07T00:22:37+00:00)
  + greenhouse:klaviyo:8215589003 "Senior Lead Machine Learning Engineer" first seen 2026-12-07T00:22:35+00:00
  + greenhouse:klaviyo:8218343003 "Senior Marketing Systems Architect" first seen 2026-12-07T00:22:35+00:00
  + greenhouse:klaviyo:8221097003 "Senior Customer Success Manager, Mid-Enterprise" first seen 2026-12-07T00:22:35+00:00
  + greenhouse:klaviyo:8221275003 "Sales Open House! Customer Growth Account Executives - 12/17" first seen 2026-12-07T00:22:35+00:00
  + greenhouse:klaviyo:8221807003 "Customer Growth Account Executive, Commercial" first seen 2026-12-07T00:22:35+00:00
  + … and 4 more
## linear: board ok -> ok; postings 30 -> 31; added 1; status changed 1
  source of v0006's board fact: https://api.ashbyhq.com/posting-api/job-board/linear?includeCompensation=false observed_at 2026-12-07T00:22:36+00:00 (LIVE), sha256 985f786b4b072d00…
  - ashby:linear:7ee0355b-85dd-4019-8e7f-8f3f38dc17cb "Account Executive, Growth (EMEA)": listed -> not-listed (missing from today's successful list fetch (one miss); source list https://api.ashbyhq.com/posting-api/job-board/linear?includeCompensation=false at 2026-12-07T00:22:36+00:00)
  + ashby:linear:fd11f7df-e689-466b-ba02-4634075b3db8 "Sales Enablement" first seen 2026-12-07T00:22:36+00:00
## oscar: board ok -> ok; postings 184 -> 195; added 11; status changed 11
  source of v0006's board fact: https://boards-api.greenhouse.io/v1/boards/oscar/jobs?content=true observed_at 2026-12-07T00:22:35+00:00 (LIVE), sha256 a16aa41d61800e66…
  - greenhouse:oscar:7967703 "Program Lead, Payor Connections/Interoperability": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/oscar/jobs/7967703 at 2026-12-07T00:22:38+00:00)
  - greenhouse:oscar:8119603 "Senior Data Scientist, AI Enablement": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/oscar/jobs/8119603 at 2026-12-07T00:22:38+00:00)
  - greenhouse:oscar:8193718 "Senior Analyst, Data Analytics, SIU": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/oscar/jobs/8193718 at 2026-12-07T00:22:38+00:00)
  - greenhouse:oscar:8256400 "Senior Data Scientist, Fraud": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/oscar/jobs/8256400 at 2026-12-07T00:22:38+00:00)
  - greenhouse:oscar:8286491 "Operations Analyst, Plan Loading": listed -> gone (its own endpoint answered 404; source lookup https://boards-api.greenhouse.io/v1/boards/oscar/jobs/8286491 at 2026-12-07T00:22:38+00:00)
  - greenhouse:oscar:8312400 "Senior Specialist, Process improvement (SIU)": listed -> not-listed (missing from today's successful list fetch (one miss); source list https://boards-api.greenhouse.io/v1/boards/oscar/jobs?content=true at 2026-12-07T00:22:35+00:00)
  - greenhouse:oscar:8356308 "Senior Manager, Office of the President": listed -> not-listed (missing from today's successful list fetch (one miss); source list https://boards-api.greenhouse.io/v1/boards/oscar/jobs?content=true at 2026-12-07T00:22:35+00:00)
  - greenhouse:oscar:8397783 "Senior Partner Success Manager": listed -> not-listed (missing from today's successful list fetch (one miss); source list https://boards-api.greenhouse.io/v1/boards/oscar/jobs?content=true at 2026-12-07T00:22:35+00:00)
  - greenhouse:oscar:8401126 "Senior Analyst, Payment Integrity": listed -> not-listed (missing from today's successful list fetch (one miss); source list https://boards-api.greenhouse.io/v1/boards/oscar/jobs?content=true at 2026-12-07T00:22:35+00:00)
  - greenhouse:oscar:8401128 "Senior Analyst, Payment Integrity": listed -> not-listed (missing from today's successful list fetch (one miss); source list https://boards-api.greenhouse.io/v1/boards/oscar/jobs?content=true at 2026-12-07T00:22:35+00:00)
  - greenhouse:oscar:8412417 "Associate, Payment Integrity": listed -> not-listed (missing from today's successful list fetch (one miss); source list https://boards-api.greenhouse.io/v1/boards/oscar/jobs?content=true at 2026-12-07T00:22:35+00:00)
  + greenhouse:oscar:8379997 "Behavioral Health Care Manager - VUC (5x8) 11a-7p" first seen 2026-12-07T00:22:35+00:00
  + greenhouse:oscar:8414706 "Senior Engineering Manager, Lucie" first seen 2026-12-07T00:22:35+00:00
  + greenhouse:oscar:8431772 "Senior Product Manager, Member Coverage & Support" first seen 2026-12-07T00:22:35+00:00
  + greenhouse:oscar:8434429 "Group Product Manager, Lucie Platform" first seen 2026-12-07T00:22:35+00:00
  + greenhouse:oscar:8434457 "Group Product Manager, Lucie Platform" first seen 2026-12-07T00:22:35+00:00
  + … and 6 more
## oscarhealth-doesnotexist: board failed -> failed; postings 0 -> 0; added 0; status changed 0
  source of v0006's board fact: https://api.lever.co/v0/postings/oscarhealth-doesnotexist?mode=json observed_at 2026-12-07T00:22:37+00:00 (LIVE), sha256 66f6c1fa69105316…
## palantir: board ok -> ok; postings 306 -> 315; added 9; status changed 7
  source of v0006's board fact: https://api.lever.co/v0/postings/palantir?mode=json observed_at 2026-12-07T00:22:36+00:00 (LIVE), sha256 003dc5dd1fa1db66…
  - lever:palantir:12d13a31-5764-4678-8835-809f0deae49b "Industrial Security Specialist": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/12d13a31-5764-4678-8835-809f0deae49b at 2026-12-07T00:22:39+00:00)
  - lever:palantir:1ef0cb77-03a2-4b60-b61d-ace924ef06e7 "Corporate Counsel": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/1ef0cb77-03a2-4b60-b61d-ace924ef06e7 at 2026-12-07T00:22:39+00:00)
  - lever:palantir:40d0499b-e2ec-42cc-8a19-c454ed510195 "Support Engineer": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/40d0499b-e2ec-42cc-8a19-c454ed510195 at 2026-12-07T00:22:40+00:00)
  - lever:palantir:5f3f9547-2aea-4ac2-995d-e8fa53b16e39 "Operations Analyst - US Government Security": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/5f3f9547-2aea-4ac2-995d-e8fa53b16e39 at 2026-12-07T00:22:43+00:00)
  - lever:palantir:7dc7e7c3-39bf-4f4e-a8eb-e38a4a0af238 "Mobility Tax Analyst": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/7dc7e7c3-39bf-4f4e-a8eb-e38a4a0af238 at 2026-12-07T00:22:43+00:00)
  - lever:palantir:91117724-9389-48dc-912f-98e48d4d45d8 "Forward Deployed Infrastructure Engineer, New Grad - US Government": not-listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/91117724-9389-48dc-912f-98e48d4d45d8 at 2026-12-07T00:22:44+00:00)
  - lever:palantir:d879b190-b6a1-41e1-9eca-bf94d36037e1 "Mobility Tax Analyst": listed -> gone (its own endpoint answered 404; source lookup https://api.lever.co/v0/postings/palantir/d879b190-b6a1-41e1-9eca-bf94d36037e1 at 2026-12-07T00:22:47+00:00)
  + lever:palantir:320bc538-d707-4976-9ad1-44568c0a8ab9 "Industrial Security Specialist" first seen 2026-12-07T00:22:36+00:00
  + lever:palantir:51ea4a3b-7764-4c87-96e4-310e19c856d5 "DevOps Engineer" first seen 2026-12-07T00:22:36+00:00
  + lever:palantir:58d70cd6-362a-42e8-bf89-3feb9025c0d3 "International Accounting Senior Manager" first seen 2026-12-07T00:22:36+00:00
  + lever:palantir:834d0720-5de4-4b46-813b-34db3b751e5c "International Accounting Senior Manager" first seen 2026-12-07T00:22:36+00:00
  + lever:palantir:9ba17f4a-9288-46ab-b89d-0fb1b863e2e1 "International Accounting Senior Manager" first seen 2026-12-07T00:22:36+00:00
  + … and 4 more
## whoop: board empty -> empty; postings 0 -> 0; added 0; status changed 0
  source of v0006's board fact: https://api.lever.co/v0/postings/whoop?mode=json observed_at 2026-12-07T00:22:37+00:00 (LIVE), sha256 4f53cda18c2baa0c…

