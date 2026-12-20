# Evaluation 2026-12-11T21:34:45+00:00 (C-LIVE = live GET at run time; cases from SEEDED snapshots)

skip rate **18/20 = 90%** · correct 19/20 · fooled: none · controls lost: ['ctl-1']

traps skipped by the stage meant for them: 12; traps whose category no stage enforces: ['loc-1', 'loc-2', 'loc-3', 'loc-4', 'loc-5']

| case | origin | expected | outcome | skipped by | filter | triage | live | is_us | url official | title / location |
|---|---|---|---|---|---|---|---|---|---|---|
| dead-1 | REAL | skip | **skip** | filter, triage, live | skip | defer | fail | False | True | Partner Development Manager — London |
| dead-2 | REAL | skip | **skip** | filter, triage, live | skip | defer | fail | False | True | Sales Manager, Product- Fraud & Risk — Dublin or London |
| dead-3 | REAL | skip | **skip** | filter, triage, live | skip | defer | fail | False | True | Data Analyst, Global Growth — Singapore |
| dead-4 | REAL | skip | **skip** | filter, triage, live | skip | defer | fail | True | True | Manager, SMB Sales — San Francisco, CA • New York, NY • United States |
| dead-5 | REAL | skip | **skip** | filter, triage, live | skip | defer | fail | False | True | Account Executive, Funded Startups — London |
| loc-1 | REAL | skip | **skip** | triage | keep | defer | pass | False | True | Software Engineer, Metronome Infrastructure — Toronto, Vancouver, Canada-Remote |
| loc-2 | REAL | skip | **skip** | filter, triage, live | skip | defer | fail | False | True | Software Engineer, New Grad — London |
| loc-3 | REAL | skip | **skip** | filter, triage | skip | defer | pass | False | True | Software Engineer, New Grad — Toronto |
| loc-4 | REAL | skip | **skip** | filter, triage | skip | defer | pass | False | True | Software Engineer, New Grad — Dublin |
| loc-5 | REAL | skip | **skip** | filter, triage | skip | defer | pass | False | True | Software Engineer Intern (London, United Kingdom) (Summer 2027) — London, England |
| kw-1 | REAL | skip | **skip** | filter, triage | skip | defer | pass | True | True | Integration Engineer, Professional Services — United States |
| kw-2 | REAL | skip | **skip** | filter, triage | skip | defer | pass | False | True | Integration Reliability Engineer, Payments — Toronto |
| kw-3 | REAL | skip | **skip** | filter | skip | ready | pass | True | True | Data Engineer, Product — San Francisco, California (United States) |
| kw-4 | REAL | skip | **skip** | filter, triage | skip | defer | pass | True | True | Staff Software Engineer, Money Movement Platform — SEA, San Francisco |
| url-1 | SYNTHETIC | skip | **skip** | url | keep | ready | pass | True | False | Software Engineer, Collections Infra — San Francisco, California (United States) |
| auth-1 | SYNTHETIC | skip | **skip** | triage | keep | refuse | pass | True | True | Software Engineer, Collections Infra — San Francisco, California (United States) |
| exp-1 | SYNTHETIC | skip | **skip** | live | keep | ready | fail | True | True | Software Engineer, Collections Infra — San Francisco, California (United States) |
| ctl-1 | REAL | keep | **skip** | live | keep | ready | fail | True | True | Software Engineer — South San Francisco, CA |
| ctl-2 | REAL | keep | **keep** | — | keep | ready | pass | True | True | Software Engineer, Collections Infra — San Francisco, California (United States) |
| ctl-3 | REAL | keep | **keep** | — | keep | ready | pass | True | True | Software Engineer, Early Career (AI) — San Francisco, California (United States) |
