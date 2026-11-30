# EVIDENCE — the tool evidence matrix and the checks that ran

**Status: Claude's draft. Waiting for my review.** It is drawn from:
- the two live runs, `runs/2026-11-30T144719Z_day2/` (under v1.2) and `runs/2026-11-30T154818Z_day3/` (under v1.3)
- the re-check `runs/2026-11-30T154809Z_recheck_v1.3/`
- the demonstrations `runs/2026-11-30T144913Z_demos/`

## The matrix
Every claim the agent publishes about a posting, the check behind it, and why that check fails differently from whatever produced the claim. "Present in today's API response" means exactly that. It does not mean a person can still apply.

| Claim | Produced by | Check | Failure it catches | Why it fails differently | Ran? |
|---|---|---|---|---|---|
| Present in today's board response | the fresh snapshot (adapters parse) and memory's `present_latest` | **C1:** each id looked up in today's saved raw file with `json.loads` | memory carrying a posting forward as live | the check reads today's source file. It doesn't read memory or the parser's output. | **yes** |
| New since the previous snapshot; absent from today's response | `diff.py` on the two snapshots | **C2:** both sets recomputed from the two saved raw files with `json.loads` | memory drift; a wrong merge marking an old posting new | it ignores memory, the diff, and the adapters | **yes** |
| Board identity | S2's identity request (JS3's `same_employer`) | **E3 identity audit:** S3 re-reads the saved `_board.json.gz` with its own comparison | a valid board for the wrong employer; S2's verdict trusted blindly | it uses a different saved file and different code from S2's check | **yes** (9/9) |
| Role/title, seniority, years, skills | filter v1.2 (rule words, skill words) | **C3:** each recorded word found in the posting's parsed text; the title signal is checked as FILTER.md defines the match (below) | a verdict citing words the posting doesn't contain | a substring lookup against the source, not a re-run of the filter | **yes** |
| Location / remote | the posting's location fields | **C3** | a paraphrased or invented location | a lookup against the source | **yes** |
| Sponsorship wording | R4's refusal phrases, else a "sponsor/visa" sentence | **C3**, with what it means reviewed by me | an invented or misattributed line | a lookup against the source. It proves the line is there, **not what it means** (see the false friend below). | **yes** |
| Pay | the pay extractor in `checks.py` (stated amounts only, never converted) | **C3** | a pay figure the posting doesn't state | a lookup against the source. It proves the text is there, **not that it is pay** (see below). | **yes** |
| Claude's six claims (role, seniority, years, location, sponsorship, skills) | `claude -p` (one live call), or a reused JS3 claim on an exact prompt match | **C3** (quote found) plus the schema check | an invented quote; a reply with extra fields or instructions | a lookup. A model re-reading its own output would not be a check. | **yes** |
| Changed since the previous run (v1.3) | `memory.changes()`, from memory's presence flags | **C5:** recomputed from the previous run's raw file (named in memory) and today's, with `json.loads` | memory keeping a posting "present" after a later run lost it (the v1.2 bug) | it reads two raw files, not memory's flags | **yes** (day 3) |
| Report totals | `agent.totals()` from the run's objects | **C4:** every count recomputed from `trace.jsonl` events | a summary number that differs from the trace | it counts trace events and never reads the summary | **yes**, plus the planted error |

## What the checks showed (day 2, 2026-11-30, under v1.2)

| Check | Result | What it covered |
|---|---|---|
| C1 present | **14/14 boards pass** | 4,219 ids the report calls present, each found in today's raw file |
| C2 new/absent | **14/14 boards pass** | 244 new and 265 absent, each recomputed from the two raw files |
| E3 identity audit | 9/9 Greenhouse boards pass | the saved board names |
| C3 quotes | **95/95 pass** | 33 Claude claim quotes, 31 skill words, 12 pay amounts, 9 title signals, 9 locations, 1 sponsorship line, across the 9 kept postings |
| C4 totals | **pass** | 10 totals recomputed from the trace |
| Write audit (S10) | **pass** | 54 writes, each by a step whose permission tokens allow it, all inside `runs/` or `state/` |

## Day 3 (2026-11-30, about an hour later, under v1.3)

| Check | Result | What it covered |
|---|---|---|
| C1 | 14/14 pass | 4,220 ids present today |
| C2 | 14/14 pass | 247 new and 267 absent, against the frozen baseline |
| C3 | 89/89 pass | the 9 kept postings' quotes under the v1.3 pay and sponsorship rules |
| **C5** | **14/14 pass** | since day 2: 5 newly absent, 6 newly present, each recomputed from the day-2 and day-3 raw files |
| C4, write audit | pass | |

**The planted error** (`runs/2026-11-30T144913Z_demos/demos.md`, section 1, and test `C4PlantedError`). A **constructed** trace with 42 new postings, and a summary claiming 99. C4 fails it with `{"new": {"summary": 99, "trace": 42}}`. The 42 is constructed test data, not a live count.

## What passed but was wrong on day 2: presence is not meaning
Every quote below **passed C3**, because the text really is in the posting. Each is still a wrong or doubtful claim. A lookup against the source catches invented text. It cannot catch a misreading of text that exists.

| Posting | Claim | What C3 confirmed | Why the claim is wrong or doubtful |
|---|---|---|---|
| FanDuel "Analyst", "Campaign Analytics, Data Analyst", and both "Product Analyst" postings | Pay: several amounts, one of them "$0" | "$0" is in the text | It comes from "health plans … as low as **$0 per paycheck**". It isn't pay. |
| Axios "Salesforce Business Analyst" | Pay: "$100" | "$100" is in the text | It's a "$100 monthly work-from-home stipend", not pay |
| Axios "Salesforce Business Analyst" | Sponsorship: "mentions sponsorship or visas" | "Virtual company-sponsored social events" is in the text | It's a false friend of the word "sponsor". It says nothing about visas. |
| Stripe "Operations Insights, Business Partner Analyst" (the one live Claude call) | Location supported: "The job can be done from the US" | "100% Telecommuting permitted." is in the text | Relevant, but it doesn't say *from the US*. The posting's location field ("South San Francisco, CA; US-PERM") is better evidence. |
| FanDuel "Product Analyst" (×2) | Title signal "analyst" | checked as a whole word, case-insensitive, in the title | Filter v1.2 records a bare "analyst" as the label "analyst", not the title's own text. The first offline smoke run's C3 failed on this before the check was aligned with FILTER.md's match rule. |

**Fixed in v1.3, with the change measured on the same data.** PLAN.md "Reopened decisions" has the details.
- **The new rules:** an amount counts as pay only with a pay word on its line or the line before. "Sponsor" counts only with a visa or work-authorization word in the same sentence.
- **The re-check of day 2's saved raw files** (`runs/2026-11-30T154809Z_recheck_v1.3/recheck.md`):
  - **Removed:** all four "$0" amounts, the "$100" stipend, and "company-sponsored social events".
  - **Kept:** every real salary range (Datadog, Stripe, Axios, and FanDuel ×4).
  - **C3** passes on every remaining quote.
- **Day 3, run under v1.3,** shows the same clean result.
- **Still unchanged:** C3 only proves presence. Whether a quoted line means what the claim says stays my review.
- **Not fixed: the location claim** from the live Claude call ("100% Telecommuting permitted.").

**A gap found while testing v1.3, recorded and not fixed:** the frozen filter v1.2's R4 matches "does not sponsor" but not "do not sponsor", "sponsorship is not available", "not eligible for sponsorship", or "unable to provide sponsorship for employment visa".
- **How big it is:** in day 2's corpus, 12 of the 59 postings with a refusal-like sentence get past R4. They include Veeva entry-level consulting roles.
- **Why it isn't fixed:** the filter is frozen for JS4 (PLAN.md), so this is a known gap, not a change.

## How independent are these checks?
- **C1 and C2 read the same raw files the claims came from,** with different code (`json.loads` rather than the adapters). They catch errors in parsing, diffing, and memory. They **cannot** catch a board API that itself returned stale or wrong data, because no second source was consulted.
- **C3 is independent of the filter and of Claude, but not of the posting text.** It proves presence, never interpretation.
- **C4 is independent of the summary,** but both come from one run of one program. A bug that wrote a wrong event into the trace and the matching wrong total into the summary would pass.
- **Which checks count as independent is my call** (`SIGNOFF.md`, driver's seat).
