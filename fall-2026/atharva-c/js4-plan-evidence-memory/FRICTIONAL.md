# Frictional

*Provenance: the dated entries below are in my own words. I wrote them on Nov 30, after the work, from memory and the commit history, not as I went. The last section, "Session record", is Claude's factual log of the same session, kept for traceability and labeled as Claude's. The "Commits:" lines are pointers I added to each entry.*

## Nov 29, 2026 (evening) — starting JS4

- I gave Claude the JS4 assignment prompt inside the Claude Code desktop app and asked it to build the agent in `fall-2026/atharva-c/js4-plan-evidence-memory` starting from my JS3 codebase, committing `PLAN.md` v1.0 and `plan.json` (`3586d97`) before writing any JS4 code or executing a run.
- I chose to extend my JS3 job-search agent (reusing `loop.py`, `postings.py`, `filter.py` v1.2, `skills.py`, `boards.json`, and my 90 hand labels) rather than using the Reallocation Engine or Lectern, work on a dedicated `js4-plan-evidence-memory` branch, replay my saved Nov 23 JS3 responses as a seeded Day 1 before running Day 2 live, and require explicit human sign-off and budget approval (`--approve`).
- **Commits:** `3586d97` (PLAN v1.0 + plan.json, before any JS4 code or run).

## Nov 29–30, 2026 — the plan review

- The failed-board counterexample (#1) surprised me most—if an entire board timed out or failed on Day 2, all ~218 of its postings would have disappeared from the day's list and been recorded as gone, and every v1.0 edge check would still have passed silently.
- Yes—in plain words, if a board doesn't load, you didn't observe its jobs, so you can't claim they closed. Scoping the Day 2 diff strictly to boards that returned `ok` (`8f69606`) separates "absent from a loaded board" from "board failed to load."
- **Commits:** `3586d97` (the version reviewed), `8f69606` (PLAN v1.1 after the review); review text in `review/claude-review-2026-11-29.md`.

## Nov 30, 2026 (night) — my own checks

- My first runs failed with `TypeError ... NoneType` and `No module named 'agent'` because I ran `unittest` and `agent.verify` from the repository root instead of `cd`-ing into `fall-2026/atharva-c/js4-plan-evidence-memory`. Once I ran them from the JS4 folder, all 50 unit tests and all 123 claims passed.
- On `affirm:8017340003` (Software Engineer I, Fullstack (Search), Remote US), the page listed `$130,000–$180,000` only for CA/WA/NY/NJ/CT and `$115,000–$165,000` for all other US states. It showed that substring verification can pass a literally true quote while still missing the right pay tier for most Remote US applicants.
- The Greenhouse API posting description never mentions visa sponsorship, so `"not stated"` was accurate for the text the agent reads, even though the web application form on the same page explicitly asks about sponsorship.
- I re-ran the code and git history checks for rows 1, 6, 7, and 12 of `REVIEW.md` myself (including `git show 3586d97` on `policy.py`, `budget.json`, and `agent.plan_check`) and trimmed the table header so it claims confirmation only for those four rows rather than all 13.
- **Commits:** `ba6267e` (my doc rewrites, REVIEW.md narrowed to 4 rows, SIGNOFF signed). Checked against the outputs of `0525e5a` (Day 2 live run).

## Dec 5, 2026 — two more postings by hand

- **`robinhood:7263592` (Software Engineer, Backend):** Pay (`v1.3` multi-tier claim) matches. The page lists all three zones verbatim under Base Pay Range: Zone 1 (Menlo Park, CA; New York, NY; Bellevue, WA; Washington, DC) $166,000 - $195,000 USD; Zone 2 (Denver, CO; Westlake, TX; Chicago, IL) $147,000 - $172,000 USD; Zone 3 (Lake Mary, FL; Clearwater, FL; Gainesville, FL) $130,000 - $152,000 USD. Sponsorship shows the same API-boundary pattern as `affirm:8017340003`: the job description text never states whether Robinhood sponsors visas (`"not stated"` holds for the API body text), while the Greenhouse application form at the bottom of the page explicitly asks: "Will you now (or in the future) require visa sponsorship in order to work in the US?" The location header lists `Menlo Park, CA; New York, NY`, and the body explicitly emphasizes in-office work ("At Robinhood, we believe in the power of in-person work..."); nothing about remote work is stated, so `remote: false` matches the page.
- **`wealthfront:f5a0963a-ca1a-4140-b9e6-dbf6072093fe` (Backend Engineer):** Pay (`v1.3` claim) matches: the posting lists a single base pay range of $150,000 - $189,000. Sponsorship is not stated in the posting text (matches `"not stated"` for the Lever API description; Lever's `/apply` form is on a separate tab/endpoint rather than embedded below the description like Greenhouse). The page header and first line specify Hybrid ("Palo Alto, CA; New York City, NY; Seattle, WA; San Francisco, CA | Hybrid" and "This role supports hybrid in-office US-based work in San Francisco - Bay Area, New York, and Seattle"). The agent's `remote` check only tests whether `"remote"` appears in the raw `categories.location` string, so it outputs `remote: false`—matching the non-remote check, while confirming Row #6 of `EVIDENCE_MATRIX.md` ("hybrid is not modeled").
- **Correction from checking the raw file (Claude):** `categories.location` holds only `"Palo Alto, CA"`, not the four cities. The other three are in `allLocations` and "hybrid" is in `workplaceType`, which the agent does not read. So the location claim lists 1 of 4 cities, and the location check passes because it reads the same field. Recorded in SIGNOFF "Not checked" #8; not fixed in code.
- **Commits:** this entry and the SIGNOFF/EVIDENCE_MATRIX updates are in the commit after `831abec`.

## What I accepted, modified, and rejected from Claude

- **Accepted:** I accepted the compare-and-swap versioned memory design in `agent/memory.py` (writing immutable `history/<name>-v000N.json` files first, replacing atomically with `os.replace`, and halting without auto-repair on any lock or version mismatch), the per-board diff scoping (`8f69606`), and Claude's change to keep failed-claim facts in memory as `verified: false` instead of dropping them (review finding #2).
- **Modified:** I fixed three overclaims in my `"In my own words"` draft (clarifying the JS4 working directory requirement, that both workers are my own regex rules sharing `G1`–`G3`/`R1` rather than LLM prompts, and that `notes.json` and `seen.json` use separate compare-and-swap locks without a joint commit), and narrowed `REVIEW.md` to the four rows I re-ran myself.
- **Rejected / don't trust:** I don't trust Worker B as an independent check on Worker A—all 4 of Worker A's errors on my 90 hand labels are also Worker B errors, and both kept the planted prompt-injection posting because its keywords matched their scoring regexes.
- **Commits:** `874f287` (memory design), `8f69606` (diff scoping), `ba6267e` (my edits).

## Unresolved

- With more time, I would commit `notes.json` and `seen.json` together (or write notes only after S9 succeeds) so a rejected stale write cannot leave its notes behind, decide which pay tier applies to Sam (since `persona.example.json` has no US state), and re-run the skipped `claude -p` summary-writer call after refreshing the OAuth session.

## In my own words

- **What I checked myself:** I ran the 50-test suite (`python3 -m unittest discover -s tests -t .`) and `python3 -m agent.verify out/run-20261130-044309Z` (123/123 passing) in my own terminal after hitting two path errors from running at the repo root instead of inside `fall-2026/atharva-c/js4-plan-evidence-memory`. I also manually opened the API response for `affirm:8005408003` at about 01:33 ET on 2026-11-30 to confirm the `404 "Job not found"` status, and read the live posting page for `affirm:8017340003` (Software Engineer I, Fullstack (Search), Remote US) line by line against the agent's extracted claims.
- **What I changed:** I updated `SIGNOFF.md` and `FRICTIONAL.md` to record my manual verification results, document the two extraction gaps I found on `affirm:8017340003`, and note that the CLI commands must be run from the JS4 folder, not the repo root. I kept the agent code and the 50-test baseline unchanged so the committed run artifacts (`out/run-20261130-044309Z`) stay reproducible.
- **What I learned:**
  - **Quote verification is not semantic verification:** `verify.check_pay` confirmed that `$130,000–$180,000` appeared verbatim in the posting text, so the claim passed every automated check. Reading the page showed that tier applies only to CA/WA/NY/NJ/CT, while the Remote US tier for all other states is `$115,000–$165,000`. Checking that a substring exists in the source cannot catch a rule that grabs the first dollar range without its location condition.
  - **The API boundary defines what "not stated" actually means:** The job description text returned by the Greenhouse API never mentions visa sponsorship, so `"not stated"` was accurate for the agent's input—even though the HTML application form on the same page explicitly asks about sponsorship.
  - **Second workers do not guarantee independent errors:** Worker B caught zero of Worker A's 4 mistakes on my 90 hand labels because both workers are my own regex rules reading the same text, and B reuses four of A's regexes (G1, G2, G3, R1), and both kept the planted injection posting due to keyword overlap.
- **What is still open:** I have checked 3 of the 16 shortlisted postings by hand, `notes.json` and memory are committed separately so a run whose memory write is rejected can still leave its notes behind, deciding which pay tier applies to Sam (who has no US state) is still open after the v1.3 multi-tier extraction fix, and the `claude -p` summary test was skipped due to an expired OAuth session.

## Session record (drafted by Claude from the session log, for traceability)

*Claude wrote this section on Nov 30 from the commands it ran and their outputs. It is not my writing; my account is above.*

### Nov 29–30, 2026 (one evening session, ET) — plan, review, build, two runs

- **What happened:** I gave Claude the JS4 assignment in the Claude Code desktop app. It moved the session into my INFO7375 repo, read my JS3 code, and created branch `js4-plan-evidence-memory`. Before writing any JS4 code, it copied the JS3 modules and the Nov 23 seed, then wrote `PLAN.md` v1.0 and `plan.json` and committed them alone (`3586d97`).
- **Review (Claude as first reviewer):** a fresh subagent with no access to the drafting reasoning returned 13 findings (`review/claude-review-2026-11-29.md`, verbatim). Claude checked each against the committed code, for example `git show 3586d97:…/policy.py` showing `state/` writes were blocked, and the seed's `report.json` really saying `new: 162/218/20`. All 13 held up. **The one that changed the plan most:** a board that fails on Day 2 would have made the agent remember all ~218 of its postings as gone, and every v1.0 edge check would still have passed. v1.1 scopes the diff per `ok` board (`8f69606`). I took two findings in modified form (#2: keep failed facts as `verified: false` instead of dropping them; #11: stop and report instead of auto-repair) and one only in part (#8, the notes retry).
- **Friction 1 — the plan and its JSON disagreed:** `agent/plan_check.py` derived 21 edges from `plan.json` v1.0, while PLAN.md's prose listed 17. Claude's own checker found this before the review returned; the review found it too (#12). v1.1 derives edges from `plan.json` (27) and gives every one a condition. `edges.uncovered()` refuses to run if any lacks one.
- **Friction 2 — timing honesty:** `memory.py` and `liveness.py` were written while the review was running, and they already handled two review points (#5, #11). The plan text did not say so. `REVIEW.md` says this instead of claiming the plan foresaw it.
- **Friction 3 — run-id collision, caught by an edge check:** the first end-to-end test replayed the seed twice. Both runs got id `day1-seeded-…`, and the S6 notes edge check failed with `worker-A has 2 accepted writes`. Run ids now include the time, and a run refuses to reuse a folder (`1efc79b`, PLAN v1.2 #1).
- **Friction 4 — unplanned live requests:** the deliberate stale-write rerun replayed Day 2's board lists, but because only *seeded* replays skipped S5, it made 20 **live** liveness GETs at 04:43 UTC. They were allow-listed and within budget, but not planned. Fixed so every replay skips S5 (`6f87cda`) and logged in PLAN v1.2 #2.
- **Friction 5 — the Claude summary-writer test failed:** `claude -p` returned `Failed to authenticate: OAuth session expired`. The budget allowed 1 call, so it was skipped, not retried (PLAN §5). `agent/claude_summary.py` and the failed response are committed. Rerunning it is my decision, because it needs a budget reset.
- **Findings I did not expect:**
  - **Workers are not independent.** All 4 of A's errors on my 90 labels are also B errors (about 0.7 expected if independent).
  - **Injection.** The planted posting's instructions were stored as plain text and not followed, but both workers *kept* it, because its words match the rules.
  - **Two stores, no joint commit.** The rejected rerun's worker notes were still accepted into `notes.json`.
- **What ran:** Day 1 seeded (116/116 claims pass, memory v1), premortem (lost update shown without the version check, prevented with it), Day 2 live (399 postings, 22 new, 23 not listed, 5 of 20 liveness checks 404), stale write rejected, 5 planted errors all caught, and 1 known gap (a sponsorship misreading with a real quote) that passes.
- **Tests:** 50 pass. Tests-first: `bacab72` → `874f287` (memory) and `12b1f6d` → `b0d3239` (diff/edges/claims/verify/notes). Written after the code: `tests/test_liveness_scorers_plan.py`, `tests/test_run.py`.
- **Unresolved:**
  - No human reviewer of the plan.
  - The four new budget keys await my acceptance. *(Accepted on Nov 30; see `REVIEW.md`.)*
  - Sponsorship checks verify quotes, not their meaning.
  - A 200 from the posting API is not proof the application is open.
  - 18 dropped postings were not liveness-checked.
  - Notes and memory are not committed together.
  - Nothing has been pushed (this repo has no remote configured).
- **Reference commits:** `3586d97` plan v1.0 · `8f69606` v1.1 after review · `bacab72`/`874f287` memory tests → code · `12b1f6d`/`b0d3239` run-logic tests → code · `1efc79b` run.py + premortem prediction · `21ac964` Day 1 · `c6cdb4e` premortem results · `0525e5a` Day 2 · `6f87cda` stale write, planted errors, diff, independence.

### Nov 30, 2026 (~07:30 UTC) — v1.3 pay-tier fix (Claude's record)

- **What happened:** After Atharva's hand check of `affirm:8017340003` found the missed second pay tier, Atharva asked Claude to fix it. Checking the saved Day 2 data first showed that the gap was not one posting: 12 of the 16 shortlisted postings list 2 (Affirm) or 3 (Robinhood zone) ranges, and every v1.2 claim kept only the first.
- **Order:** 12 tests from real posting excerpts were committed alone and seen failing (`a333a03`, 12 errors). The code followed in `40fbc73`: `claims.extract_pay_tiers`, `verify.check_pay_tiers` (counts the `$` ranges in the raw text with its own regex and requires each tier under its nearest label), `--strict-pay`, and `agent.paytiers`.
- **Result on saved Day 2 files (no network, no memory write):** v1.2 claims 12/16 fail the tier check; v1.3 claims 0/16; `--strict-pay` makes the original Day 2 summary WITHHELD (111/123). The committed run outputs were not edited; the rebuild is labeled in `v1.3-pay-tiers/`. 62/62 tests pass.
- **Not done:** choosing which tier applies to the persona (Sam has no US state).
