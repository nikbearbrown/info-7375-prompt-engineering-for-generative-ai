# Day 1: known errors (2026-12-05)

*Drafted by Claude Code. Every row is generated from the files named here. Day 1's own files are **not** changed. This page records what is known to be wrong in them.*

**Day 1** is committed in `f1a9ab2e`. **The audit** that found these errors is `checks/absence_claims_day1.py` (commit `56ad1b8a`). **The fix** is PLAN.md section 10, entry A.

## The 18 wrong "not stated" claims

Day 1's S7 wrote these claims, and Day 1's S12 never checked them, because a "not stated" claim cites no evidence. The table shows:
- what S7 now writes for the same posting: the corrected rules, run on the unchanged Day 1 raw listing;
- what S12's new check 8 says about **Day 1's original claim**, read from `checks/absence-fix-2026-12-05/s12-recheck-day1/`.

| # | Posting | Claim | Title (untrusted) | Location (untrusted) | Day 1 said | S7 now writes | S12 check 8 on Day 1's claim |
|---|---|---|---|---|---|---|---|
| 1 | `anthropic:5390992008` | pay | Head of Field Programs, EMEA | London, UK | "no pay range found in the posting text" | stated: £195,000 – £225,000 GBP | contradicted |
| 2 | `anthropic:5433843008` | pay | Finance & Strategy, Deal Strategy | London, UK | "no pay range found in the posting text" | stated: £185,000 – £185,000 GBP | contradicted |
| 3 | `anthropic:5437933008` | pay | Finance & Strategy, Deal Strategy | Dublin, IE | "no pay range found in the posting text" | stated: €175.000 – €175.000 EUR | contradicted |
| 4 | `anthropic:5473999008` | pay | Partner Marketing Manager, Cloud Partners EM | London, UK | "no pay range found in the posting text" | stated: £160,000 – £200,000 GBP | contradicted |
| 5 | `anthropic:5475136008` | pay | International Infrastructure Accounting | Dublin, IE | "no pay range found in the posting text" | stated: €140.000 – €170.000 EUR | contradicted |
| 6 | `anthropic:5477416008` | pay | Research Engineer, AI Monitoring | London, UK | "no pay range found in the posting text" | stated: £375,000 – £640,000 GBP | contradicted |
| 7 | `anthropic:5482967008` | pay | Applied AI Architect, Industries | Paris, France | "no pay range found in the posting text" | stated: €190.000 – €220.000 EUR | contradicted |
| 8 | `anthropic:5484144008` | pay | Staff+ Software Engineer, Deployment | London, UK | "no pay range found in the posting text" | stated: £325,000 – £390,000 GBP | contradicted |
| 9 | `anthropic:5496899008` | pay | Partner Account Manager, DACH | Munich, Germany | "no pay range found in the posting text" | stated: €160.000 – €220.000 EUR | contradicted |
| 10 | `anthropic:5497703008` | pay | Enterprise Account Executive, Pharma, Health | Munich, Germany | "no pay range found in the posting text" | stated: €265.000 – €310.000 EUR | contradicted |
| 11 | `anthropic:5497776008` | pay | Enterprise Account Executive, Financial Serv | Munich, Germany | "no pay range found in the posting text" | stated: €265.000 – €310.000 EUR | contradicted |
| 12 | `anthropic:5497805008` | pay | Partner Account Manager, Benelux/Nordics | London, UK | "no pay range found in the posting text" | stated: £160,000 – £215,000 GBP | contradicted |
| 13 | `anthropic:5499991008` | pay | Account Executive, Beneficial Deployments  | London, UK | "no pay range found in the posting text" | stated: €205.000 – €265.000 EUR | contradicted |
| 14 | `anthropic:5502013008` | pay | Applied AI Architect, Industries | London, UK | "no pay range found in the posting text" | stated: £165,000 – £190,000 GBP | contradicted |
| 15 | `openai:9635775d-18fa-47bb-9ede-9a4137618de0` | remote | Partner Applied AI Engineer, AWS  | San Francisco · New York City | "not stated" | unclear: isRemote, workplaceType and the location fields are… | unverified |
| 16 | `openai:b8ee8378-63a1-4741-a07f-647ece282dea` | remote | Threat Detection and Response Engineering Ma | San Francisco · US - Remote | "not stated" | stated: a location field mentions Remote: 'US - Remote' | contradicted |
| 17 | `openai:c233b365-dcda-4104-b6c1-793cf20c2b1b` | remote | Greenfield Startups, Account Director | Bangalore - Remote | "not stated" | stated: a location field mentions Remote: 'Bangalore - Remote' | contradicted |
| 18 | `openai:f23e6564-d8a4-403c-87ac-5c77c810bf3d` | remote | Security Incident Response Team Manager | San Francisco · US - Remote | "not stated" | stated: a location field mentions Remote: 'US - Remote' | contradicted |

**17** are contradicted by a field that states the thing: the pay-range block, or a location field. **The 18th**, `openai:9635775d…`, states "open to remote (US-East)" only in its description. S12 treats description text as ambiguous, so it lists that case as **unverified**, not as an error. S7 now marks it **unclear**, never "remote".

## The 3 export-control postings: reclassified, not counted as errors

Day 1's "no visa or work-authorization wording found" is literally true for these. But each posting says "To comply with U.S. export control laws and regulations, candidates for this role may need to meet certain …" requirements, which may limit who can be hired. They are now classified conservatively:

| Posting | Title (untrusted) | Day 1 | Now | S12 check 8 on Day 1's claim |
|---|---|---|---|---|
| `openai:0cbc1196-37ee-4c41-b02b-12653309a8f7` | Optical Mechanical Engineer | not stated: "no visa or work-authorization wording found" | sponsorship **unclear**, plus export_control **stated**: 'export control laws and regulations, candidates' | unverified |
| `openai:343d9176-1bd5-48cf-a771-dd4ecf726b77` | Thermal Engineer | not stated: "no visa or work-authorization wording found" | sponsorship **unclear**, plus export_control **stated**: 'export control laws and regulations, candidates' | unverified |
| `openai:5d258f2f-6031-477d-b49c-aabd9e4ca443` | Hardware Design Engineer, AI for Chip Design | not stated: "no visa or work-authorization wording found" | sponsorship **unclear**, plus export_control **stated**: 'export control laws and regulations, candidates' | unverified |

## Where the wrong claims are, and what they affected

- **Where they are:**
  - `runs/day1-2026-12-05/<board>/claims.json`.
  - The `claim` facts in `memory/postings.v2.json` and `v3`, the current memory.
  - The `quoted_untrusted.claims` of those postings' notes in `memory/notes.json`.

  None of this is rewritten.
- **What they did not affect:** decisions and scores. S8 scores each posting from the raw listing through JS3's filter (`watcher.py`, `s8_score`), and it never reads S7's claims. The counts (new, still listed, not listed, lookups) do not depend on S7 either.
- **They stay in memory.** On Day 2, S7 makes field claims only for new and reappeared postings. If these 18 postings are still listed, memory keeps Day 1's wrong claims for them. The correction is here and in the S12 recheck, not in memory.

## Still unverified in Day 1 (11 claims, for a person to read)

S12's check 8 found something that *might* contradict these "not stated" claims, but the evidence is not clear:

| Board | Posting | Claim | Why | Text (untrusted) |
|---|---|---|---|---|
| anthropic | `anthropic:5501749008` | remote | the title or description mentions 'remote', which may not be about this role | 'er infrastructure Harden the services and networking behind remote sessions, from how sess' |
| openai | `openai:0a1722e3-493a-459` | pay | the text has a currency amount that may not be this role's pay | 'ice and/or software-as-a-service Achieving revenue targets >$1M per year for more than 3 y' |
| openai | `openai:0cbc1196-37ee-4c4` | sponsorship | the description has wording that may concern visas or eligibility | 'rs to implement practical improvements. To comply with U.S. export control laws and regula' |
| openai | `openai:1b4d1f86-7b2a-438` | pay | the text has a currency amount that may not be this role's pay | 'ice and/or software-as-a-service Achieving revenue targets >$2M per year for more than 3 y' |
| openai | `openai:1ca0d397-e17c-4cf` | pay | the text has a currency amount that may not be this role's pay | 'ice and/or software-as-a-service Achieving revenue targets >$2M per year for more than 3 y' |
| openai | `openai:343d9176-1bd5-48c` | sponsorship | the description has wording that may concern visas or eligibility | 'tion development and production ramp-up To comply with U.S. export control laws and regula' |
| openai | `openai:5d258f2f-6031-477` | sponsorship | the description has wording that may concern visas or eligibility | 'th a semiconductor partner or customer. To comply with U.S. export control laws and regula' |
| openai | `openai:9635775d-18fa-47b` | remote | the title or description mentions 'remote', which may not be about this role | 'this person is based in our New York, NY office but open to remote (US-East). We use a hyb' |
| openai | `openai:e778df45-93d4-4b2` | pay | the text has a currency amount that may not be this role's pay | 'ency in both French and English. Achieving revenue targets >$2M per year for more than 3 y' |
| openai | `openai:efa4ffde-fc8e-4ec` | pay | the text has a currency amount that may not be this role's pay | 'ice and/or software-as-a-service Achieving revenue targets >$2M per year for more than 3 y' |
| openai | `openai:f68233de-f299-473` | sponsorship | the description has wording that may concern visas or eligibility | 'ucture, data systems, and engineering toolchains, including export-controlled environments' |

Every other Day 1 "not stated" claim **holds** under S12's wider rules. That means only that nothing was found. It is not a proof of absence.
