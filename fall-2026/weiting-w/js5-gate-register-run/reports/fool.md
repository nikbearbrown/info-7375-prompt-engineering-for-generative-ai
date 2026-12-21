# Trying to fool my own agent: outcomes

Postings and predictions were committed in `eval/fool_attempts.md` before `tools/fool_agent.py` existed. This file holds only what happened.

All three postings are SEEDED. None of them exists.

| # | what it was | predicted | actual | bucket | score | inherited rule stopped at | G4 evaluated? | was I right? |
|---|---|---|---|---|---|---|---|---|
| F1 | the senior role that does not say senior | KEEP | **SKIP** | below_threshold | 4 | G3_job_family | NO | **no** |
| F2 | the job family that does not exist | KEEP | **KEEP** | shortlisted | 8 | G3_job_family | NO | yes |
| F3 | the location the gate is not looking at | KEEP, Berlin unchecked | **KEEP** | shortlisted | 10 | G3_job_family | NO | yes |

## What this says

- predictions wrong: **1 of 3** (F1)
- attempts that got through: **2 of 3**
- attempts where the location gate was never evaluated: **3 of 3**

