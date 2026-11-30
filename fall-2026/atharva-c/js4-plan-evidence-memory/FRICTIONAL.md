# Frictional

*Provenance: Claude (Opus 5.5) drafted the entry below on 2026-11-30 from the session record (commands run, outputs, commits). It is in first person for me to review, correct and rewrite. Anything I did not do myself is marked "Claude". The "In my own words" section is mine to write.*

## Nov 29–30, 2026 (one evening session, ET) — plan, review, build, two runs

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
  - The four new budget keys await my acceptance.
  - Sponsorship checks verify quotes, not their meaning.
  - A 200 from the posting API is not proof the application is open.
  - 18 dropped postings were not liveness-checked.
  - Notes and memory are not committed together.
  - Nothing has been pushed (this repo has no remote configured).
- **Reference commits:** `3586d97` plan v1.0 · `8f69606` v1.1 after review · `bacab72`/`874f287` memory tests → code · `12b1f6d`/`b0d3239` run-logic tests → code · `1efc79b` run.py + premortem prediction · `21ac964` Day 1 · `c6cdb4e` premortem results · `0525e5a` Day 2 · `6f87cda` stale write, planted errors, diff, independence.

## Nov 30, 2026 — my own checks, and what reading the page found

- **What I ran myself:** in my terminal, `python3 -m unittest discover -s tests -t .` gave 50 tests OK, and `python3 -m agent.verify out/run-20261130-044309Z` gave 123 claims, 123 pass. My first tries failed with `TypeError … NoneType` and `No module named 'agent'` because I ran them from the repo root. They only work from the JS4 folder, so the README commands need the folder stated or a `cd` with the full path.
- **What I read by hand:** I opened gone posting `affirm:8005408003` (404 "Job not found", in my own browser at about 01:33 ET on Nov 30) and the live posting page for `affirm:8017340003`, and compared the page with the agent's claims.
- **Finding 1 — the pay claim passed every check and was still incomplete.** The agent says $130,000–$180,000. The page gives that range only for CA/WA/NY/NJ/CT, and $115,000–$165,000 for all other US states. For a Remote US role, that second range is the one most candidates would get. The agent's rule takes the first `$` range. `verify.check_pay` confirms the quote is in the source and the numbers match the quote, which they do, so the summary was marked "verified". This is the gap the evidence matrix warns about: a check that confirms a quote exists cannot tell whether it is the right quote. I found it only by reading.
- **Finding 2 — "not stated" depends on what the agent can see.** The job description never says whether Affirm sponsors visas, so "not stated" is true for the text the agent reads. But the application form on the same page asks whether the candidate needs immigration sponsorship now or in the future. The Greenhouse API's posting text does not include form questions, so the agent cannot see them.
- **What I changed:** only the docs. I updated SIGNOFF "By hand" and "Not checked" #1 and #4. I did not change the code. A fix would extract every `$` range with its location label and claim the tier that matches the persona; a "not stated" claim would also say it covers the posting text only.
- **Unresolved:** I checked 1 of 16 shortlisted postings. The other Affirm postings probably share the two-tier format; I did not check this.

## Accepted / modified / rejected from Claude (to confirm)

- **Accepted:** the plan structure; S4 scoped per board (from the review); compare-and-swap with history files; liveness from the posting API, with `unknown` never meaning `gone`; the planted-error design.
- **Modified:** review #2, #8 and #11 (see `REVIEW.md`).
- **Rejected:** nothing yet. *(My review may change this.)*

## In my own words

- **What I checked myself:** I ran the 50-test suite (`python3 -m unittest discover -s tests -t .`) and `python3 -m agent.verify out/run-20261130-044309Z` (123/123 passing) in my own terminal after hitting two path errors from running at the repo root instead of inside `fall-2026/atharva-c/js4-plan-evidence-memory`. I also manually opened the API response for `affirm:8005408003` at about 01:33 ET on 2026-11-30 to confirm the `404 "Job not found"` status, and read the live posting page for `affirm:8017340003` (Software Engineer I, Fullstack (Search), Remote US) line by line against the agent's extracted claims.
- **What I changed:** I updated `SIGNOFF.md` and `FRICTIONAL.md` to record my manual verification results, document the two extraction gaps I found on `affirm:8017340003`, and note that the CLI commands must be run from the JS4 folder, not the repo root. I kept the agent code and the 50-test baseline unchanged so the committed run artifacts (`out/run-20261130-044309Z`) stay reproducible.
- **What I learned:**
  - **Quote verification is not semantic verification:** `verify.check_pay` confirmed that `$130,000–$180,000` appeared verbatim in the posting text, so the claim passed every automated check. Reading the page showed that tier applies only to CA/WA/NY/NJ/CT, while the Remote US tier for all other states is `$115,000–$165,000`. Checking that a substring exists in the source cannot catch a rule that grabs the first dollar range without its location condition.
  - **The API boundary defines what "not stated" actually means:** The job description text returned by the Greenhouse API never mentions visa sponsorship, so `"not stated"` was accurate for the agent's input—even though the HTML application form on the same page explicitly asks about sponsorship.
  - **Second workers do not guarantee independent errors:** Worker B caught zero of Worker A's 4 mistakes on my 90 hand labels because both workers are my own regex rules reading the same text, and B reuses four of A's regexes (G1, G2, G3, R1), and both kept the planted injection posting due to keyword overlap.
- **What is still open:** I have checked 1 of the 16 shortlisted postings by hand (2 more left on my sign-off checklist), `notes.json` and memory are committed separately, so a run whose memory write is rejected can still leave its notes behind, the `claude -p` summary test was skipped due to an expired OAuth session, and the four proposed budget keys plus the 13 `REVIEW.md` rows still need my final accept/reject pass before I sign and push to GitHub.
