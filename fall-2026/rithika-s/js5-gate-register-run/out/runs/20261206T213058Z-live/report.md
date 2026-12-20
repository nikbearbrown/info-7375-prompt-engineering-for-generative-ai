# JS4 run 20261206T213058Z-live

**LIVE RUN**

Status: **finished**

This is the agent's own report. Claims from Claude are listed with their evidence check result; only passed claims were written to memory.

## Preflight

- git HEAD: 4bfcb99e065a5109328c830e67d9e5c7ed10c038
- config/boards.json: 1d308ed4c34cc7544e327f23c7a5215dd2c7b06d4543ae2ccca6d84ab0d81ecb
- config/boards_demo_3.json: 79743eeb82a40d80df9231d299d3b0592fb3dd812da40777dedf840dbdcf4f94
- config/budgets.json: c368d80e44e31fb3645325467d9f12e3c3168c79849ac08fa4b51aa1a2320e1d
- config/filter-v1.0.json: 710eb075d25a104d29be1906e3863b3da12e0e77d87c59a9a4a6408746c9fcdc
- config/filter-v1.1-t3.json: efb42d1481abc13e5c87085707b23094e8171956a7e774c9548de1dd913dd2ad
- config/filter-v1.1.json: d8f0b3c4713c9cc8e89673903d3bcc8ccfa41586bf707a64743969816e7d1dad
- config/injection_patterns.json: fdd5da2541e01c495cd97d00d55a9e718d26d66fb89728ee031ec022f9866fdc
- config/js4_budgets.json: 89530b9e0b4142b0c10f24fe43f88563cd0d2c71d369bc7646f99614627ba0a8

## Input

- raw: out/raw/20261206T213058Z-live_scaleai.json
- raw SHA-256: 3edee6168893703034dda8f175f626d4a79b1bd66fd8cd38f40ebd85deb38045
- fetched_at: 20261206T213058Z

Memory read at version 1 (SHA-256 1d80511b1abd355fe541960aacae809e237ebd1f961260df3f341b01c5ad4fc2).

## Counts (from the trace)

- raw_postings: 160
- memory_postings_before: 169
- new: 20
- still_listed: 140
- reappeared: 0
- gone: 29
- newly_gone: 29
- worker_a_scored: 20
- worker_a_kept: 0
- worker_b_judged: 10
- worker_b_rejected: 0
- not_judged_budget: 10
- injection_flagged: 0

## New (20)

- 4565769005:  Staff Product Designer, Global Public Sector
- 4565836005: Finance Fellow - Human Frontier Collective
- 4644742005: Forward Deployed Product Manager, Enterprise
- 4714509005: Senior Software Engineer, Agent Oversight
- 4753437005: Senior Engineering Manager, Kuwait
- 4753798005: Account Executive, Navy
- 4753822005: Account Executive, Army
- 4753839005: Account Executive, Air Force
- 4755784005: Head of EMEA Policy
- 4756303005: Account Executive, Defense Intelligence Agency (DIA)
- 4757137005: Director & AGC, U.S. Public Sector
- 4757344005: Director, Business Finance
- 4757966005: Strategic Projects Lead, Cyber
- 4758377005: Senior Quality Software Engineer, Agentic Applications 
- 4758383005: Senior Director, Solutions Architecture & Advisory, Enterprise GTM
- 4758824005: HR Generalist 
- 4759479005: HR Ops Generalist
- 4759798005: Vice President, Chief of Staff to the CEO
- 4760224005: Executive Assistant, Enterprise GTM
- 4760481005: NeurIPS 2026 - Job Application

## Reappeared (0)

- (none)

## Gone (29)

- 4594879005: Software Engineer, Platform
- 4609736005: AI Product Manager (Coding/Multimodal)
- 4612329005: Medical Fellow - Human Frontier Collective (UK)
- 4613327005: Finance Fellow - Human Frontier Collective (UK)
- 4613333005: Legal Fellow - Human Frontier Collective (UK)
- 4620719005: STEM Fellow - Human Frontier Collective (UK)
- 4661647005: Machine Learning Fellow - Human Frontier Collective (UK)
- 4661650005: Machine Learning Fellow - Human Frontier Collective (Canada)
- 4662232005: Head of GTM Strategy & Operations, Enterprise
- 4663533005: Senior Accountant
- 4676610005: Staff Full-Stack Software Engineer, (Forward Deployed), GPS
- 4689950005: SWE Fellow - Human Frontier Collective (UK)
- 4689954005: SWE Fellow - Human Frontier Collective (Canada)
- 4695042005: Research Advisor - Human Frontier Collective (UK)
- 4702890005: Product Leadership, Forward Deployed & Strategy
- 4704285005: Subject Matter Expert
- 4717642005: Executive Assistant
- 4720501005: Senior AI Product Manager
- 4727135005: Program Manager, Technical Enablement
- 4727138005: Program Manager, Sales Enablement
- 4727671005: Deployment Strategist - DHS/DOJ
- 4730846005: Software Engineering Intern (Summer 2027) 
- 4731928005: Contributor Experience Manager, Community
- 4732394005: Senior Full-Stack Software Engineer, (Forward deployed), GPS
- 4732430005: Staff Full-Stack Software Engineer, (Forward Deployed), GPS
- 4736243005: Public Sector Lead, Defence & Security
- 4745295005: Contracts Manager
- 4748288005: Global Procurement Analyst
- 4748372005: Expansion Specialist, Bids & Business Development

## Worker A (filter v1.1): 0 kept of 20


## Worker B (Claude judgment, a judgment not a record): ok

- 4753822005: judged not_fit (C7 quotes: pass)
- 4760481005: judged not_fit (C7 quotes: pass)
- 4759479005: judged not_fit (C7 quotes: pass)
- 4758824005: judged not_fit (C7 quotes: pass)
- 4565769005: judged not_fit (C7 quotes: pass)
- 4760224005: judged not_fit (C7 quotes: pass)
- 4644742005: judged not_fit (C7 quotes: pass)
- 4759798005: judged not_fit (C7 quotes: pass)
- 4758377005: judged not_fit (C7 quotes: pass)
- 4758383005: judged not_fit (C7 quotes: pass)
- 4565836005: not judged (budget)
- 4714509005: not judged (budget)
- 4753437005: not judged (budget)
- 4753798005: not judged (budget)
- 4753839005: not judged (budget)
- 4755784005: not judged (budget)
- 4756303005: not judged (budget)
- 4757137005: not judged (budget)
- 4757344005: not judged (budget)
- 4757966005: not judged (budget)

## Summary claims (ok)

- [PASS] C6 count posting None: This run fetched 160 raw postings from the job board. (trace raw_postings = 160)
- [PASS] C6 count posting None: Before this run, memory held 169 postings. (trace memory_postings_before = 169)
- [PASS] C6 count posting None: 20 postings were new in this run. (trace new = 20)
- [PASS] C6 count posting None: 140 previously seen postings are still listed. (trace still_listed = 140)
- [PASS] C6 count posting None: 29 postings disappeared from the board in this run. (trace newly_gone = 29)
- [PASS] C6 count posting None: No previously gone postings reappeared. (trace reappeared = 0)
- [PASS] C6 count posting None: Worker A rule-scored 20 postings. (trace worker_a_scored = 20)
- [PASS] C6 count posting None: Worker A kept none of the postings it scored. (trace worker_a_kept = 0)
- [PASS] C6 count posting None: Worker B judged 10 postings. (trace worker_b_judged = 10)
- [PASS] C6 count posting None: 10 postings were not judged by Worker B because of the budget limit. (trace not_judged_budget = 10)
- [PASS] C6 count posting None: The worker_b_rejected count for this run is 0. (trace worker_b_rejected = 0)
- [PASS] C6 count posting None: No postings were flagged for prompt injection. (trace injection_flagged = 0)
- [PASS] C3 location posting 4753822005: The Army Account Executive posting is listed in Detroit and Huntsville, though its content asks for Washington, DC. (raw location 'Detroit, MI; Huntsville, AL')
- [PASS] C3 location posting 4760481005: The NeurIPS 2026 application posting lists San Francisco, Seattle, and New York. (raw location 'San Francisco, CA; Seattle, WA; New York, NY')
- [PASS] C3 location posting 4759479005: The HR Ops Generalist posting is in Dubai. (raw location 'Dubai, UAE')
- [PASS] C3 location posting 4758824005: The HR Generalist posting is in Dubai. (raw location 'Dubai, UAE')
- [PASS] C3 location posting 4565769005: The Staff Product Designer posting is in London. (raw location 'London, UK')
- [PASS] C3 location posting 4760224005: The Executive Assistant, Enterprise GTM posting is in San Francisco. (raw location 'San Francisco, CA')
- [PASS] C3 location posting 4644742005: The Forward Deployed Product Manager posting is in London. (raw location 'London, UK')
- [PASS] C3 location posting 4759798005: The Chief of Staff to the CEO posting is in San Francisco. (raw location 'San Francisco, CA')
- [PASS] C3 location posting 4758377005: The Senior Quality Software Engineer, Agentic Applications posting is in San Francisco. (raw location 'San Francisco, CA')
- [PASS] C3 location posting 4758383005: The Senior Director, Solutions Architecture posting lists San Francisco and New York. (raw location 'San Francisco, CA; New York, NY')
- [PASS] C5 pay posting 4760481005: The NeurIPS 2026 posting's San Francisco base salary range starts at $176,000. (all numbers found: ['176000', '2026'])
- [PASS] C5 pay posting 4760224005: The Executive Assistant posting's base salary range starts at $151,200. (all numbers found: ['151200'])
- [PASS] C5 pay posting 4759798005: The Chief of Staff posting's San Francisco base salary range starts at $342,400. (all numbers found: ['342400'])
- [PASS] C4 sponsorship posting 4759479005: The HR Ops Generalist posting requires existing right to work in the UAE. (quote found in raw content)
- [PASS] C1 live posting 4758377005: The Senior Quality Software Engineer, Agentic Applications posting was live in this run. (on live board now: True)
- [PASS] C1 live posting 4644742005: The Forward Deployed Product Manager posting was live in this run. (on live board now: True)

## Files

- trace: out/runs/20261206T213058Z-live/trace.jsonl
- raw: out/raw/20261206T213058Z-live_scaleai.json
- notes_A: out/state/notes.json (version 2)
- notes_B: out/state/notes.json (version 3)
- summary: out/runs/20261206T213058Z-live/summary.json
- evidence: out/runs/20261206T213058Z-live/evidence.json
- state: out/state/seen.json (version 2)
- state_archived: out/state/history/seen.v1.json
