# FRICTIONAL — Job-Search Agent 4

Riya Kapadnis. **How this file was made (disclosed):** the "What happened" parts were compiled by Claude Code from the
repo's own files (PLAN, FINDINGS, MEMORY, PREMORTEM, run reports), with commit hashes and links. The **My take** lines
are typed by me, in my own words.

## 1. The plan review, and #12's false premise (2026-11-30)
Evidence: `PLAN.md` §8–§9 · `review/fact-checks.txt` · commit `8df025e`

**What happened:** a fresh headless Claude session (no access to my chat) reviewed PLAN v1.0 and returned 21
findings. The factual ones (#11, #12, #14, #15) were checked against JS2's saved files. #12 said Day 0 might lack
boards, so everything would look "new"; the files showed JS2 day 2 saved all 4 real boards, so the premise was false,
but the fix (three separate "new" labels) was still worth taking. 18 accepted, 3 taken in part (#12, #14, #15).

**My take:** 2026-11-30: it is important to check the reviewerrs claim because it will not alwasy be correct so we have to intervene every once a while. i was relieved that i checked and caught the mistake early on.

## 2. Counterexample #1: why every run has a loser (2026-11-30)
Evidence: `PLAN.md` §9 · `PREMORTEM.md` §1–§3 · `MEMORY.md` §2 · `demo/premortem/result.json` · commits `8df025e` (prediction), `29c09cf` (trigger)

**What happened:** the two workers (GH, AB) share one memory file. Under v1.0's edge rule, the worker whose write was
rejected as stale could never pass S5 → S6, so Databricks and Anthropic would silently drop out of every run, because
with split boards there is always a loser. The premortem predicted a lost update with no error. The trigger showed
it: the naive writer lost AB's notes with "no error"; the real writer rejected GH's write as stale, GH merged, and
all 4 notes survived. The real Day 0 and Day 1 runs hit the same stale rejection, once each, and merged.

**My take:** 2026-11-30:i didnt expect every run. silent failure is scary because you neever knowdata is missing

## 3. F1: Day 1 never checked "live" (2026-11-30)
Evidence: `FINDINGS.md` F1 · `PLAN.md` §11 A1 · commits `c3c5184` (Day 1), `17be97d` (v1.2 amendment)

**What happened:** C-LIVE has a budget of 10 per-posting lookups per run. v1.1 sent them first to "gone?"
candidates. Day 1 had 138 (Databricks) and 127 (Anthropic), so all 10 went there and no listed posting was ever
checked against its source (C-LIVE: 2,567 `not run`). v1.2 A1 (my choice): per Greenhouse board, 3 "gone?"
candidates + 2 `new_since` postings, id ascending, budget unchanged at 10. Day 0 and Day 1 were not re-run or edited.

**My take:**
i did it because 3+2 shares the same 10 checks between both questions

## 4. F2: "without employer sponsorship" mislabelled (2026-11-30)
Evidence: `FINDINGS.md` F2 · `tests/test_v12.py` · `tests/logs/03-*` (fail) → `04-*` (pass) · commit `bc990df`

**What happened:** Notion's "requires authorization to work in the United States without employer sponsorship now or
in the future" was labeled only `mentions` (7 postings); OpenAI's "will sponsor the clearance process" was labeled
`says_sponsorship` (2). C-QUOTE passed every one, because the quotes are real text. v1.2 A2 (my choice) added the
"without ... sponsorship" phrase rule and made clearance sponsorship `mentions`. The tests were written first and
logged failing (`03`), then passing (`04`). The offline recheck moved exactly those 9 claims.

**My take:**
For someone on F-1, a wrong 'sponsors' label means wasting time filling the form and then getting a rejection

## 5. The gone postings, and the one I checked by hand (2026-11-30)
Evidence: `MEMORY.md` §4 · `SIGNOFF.md` by-hand row · commit `ae33444`

**What happened:** on Day 1, 10 remembered postings were missing from the list and returned HTTP 404 from the source,
so memory v4 marks them `gone`. Two are new-grad roles that fit Arya: Databricks 6865698002 and 6865704002. I opened
6865698002 in my own browser on 2026-11-30 at 3:38 PM ET and got `{"status":404,"error":"Job not found"}`. That
confirms the agent read the endpoint right, for one posting; it doesn't prove the endpoint is right. The other 410
missing postings stay `missing_from_list`, `live: unverified`.

**My take:**
I checked it myself ebcause i wanted to make sure tehe agent gave the correect jobs which were opwn

## 6. Day 2 live run, run by me (2026-12-01)
Evidence: `runs/runs/20261201T171943Z-day2-live/report.md` · `FINDINGS.md` F8 · `MEMORY.md` §4 · commit `e962ff7`

**What happened:** I ran Day 2 live at 17:19 UTC under v1.2. A1: 4 listed postings got C-LIVE for the first time (all
HTTP 200, now `live: verified`) and 6 candidates were confirmed gone (404), including another new-grad role (Databricks
6866549002, Amsterdam). Four of those six had been `missing_from_list` since Day 1. A2: Notion's 7 "without employer
sponsorship" postings are now `says_no_sponsorship`; the OpenAI clearance pair are `mentions`.

**My take:**
i wanted to run it myself because i wanted to see what results did it actually give

## 7. What I accepted, modified or rejected from Claude (2026-12-06)
Evidence: `PLAN.md` §9 (verdict column) and §11 · `SIGNOFF.md` Driver's seat

**What happened:** Claude drafted the plan from my four choices (boards, days, workers, the failure to predict) and
wrote all code and tests. Of the review's 21 findings, 18 were accepted and 3 taken in part (#12, #14, #15) after the
file checks. The v1.2 lookup split and sponsorship phrases were my choices after reading FINDINGS. Not fixed, by
decision: F3 (pay check) and F6 (Anthropic's sponsorship caveat), both listed in SIGNOFF.

**My take:**
I accepted the counterexample because the fix lets it merge onto the new version. I only partly took #12 because when I checked,JS2's saved files had all 4 boards, so the reviewer's worry was wrong. I chose not to fix F6, Anthropic's sponsorship caveat because the label "sponsors" is defensible

## 8. Still unresolved (2026-12-06)
Evidence: `SIGNOFF.md` "Not checked"

**What happened:** open items: the other 718 `work_auth` labels nobody has read; pay units and revenue ranges (F3);
no Ashby liveness at all (no per-posting endpoint on my allow-list); only 4 of ~1,520 Greenhouse postings checked
live; location rule blind spots; site terms not re-read.

**My take:**
The closed jobs matter the most to me because i dont want her to apply to a closed job and to fix it i would add more lookups for jobs she actually wants to apply to
