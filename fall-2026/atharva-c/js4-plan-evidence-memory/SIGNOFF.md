# Sign-off — Job-Search Agent 4

*Drafted by Claude (Opus 5.5) on 2026-11-30 and reviewed, edited and signed by me (Atharva). Every "How" entry is written as it actually happened.*

## Checked: which properties, by which of my own tests

| Property | Test / evidence |
| :--- | :--- |
| Plan written and committed before any JS4 code or run | `git log`: `3586d97` (PLAN v1.0) precedes all agent code and every run |
| Plan is acyclic **and** executable in the listed order | `python3 -m agent.plan_check`; `tests/test_liveness_scorers_plan.py::PlanCheck` (including `test_acyclic_but_not_executable_in_listed_order`) |
| Every derived edge has a condition | `tests/test_run_logic.py::EdgeCoverage::test_every_derived_edge_has_a_condition` |
| Failed board ≠ gone (the review counterexample) | `test_run_logic.py::DiffScoping::test_failed_board_is_unobserved_not_gone`, `::test_v1_0_style_diff_is_caught_by_the_edge_check`; `test_run.py::test_day2_failed_board_is_not_gone` |
| Stale write rejected | `test_memory.py::CompareAndSwap::test_stale_write_is_rejected_and_logged`; `test_run.py::test_stale_write_rejected`; the real rejection in `state/rejections.jsonl` |
| Planted errors caught | `test_run_logic.py::ClaimChecks::test_planted_count_fails` and 6 others; 5 planted runs in `out/run-20261130-044309Z/planted-*/` |
| Fresh is not true | `test_run.py::test_day2_gone_posting_and_fresh_is_not_true`; 5 real 404s in `out/two-day-diff.md` |
| Lost update predicted, then triggered | `PREMORTEM.md` (prediction `1efc79b`, results `c6cdb4e`); `test_memory.py::test_unsafe_write_exists_only_for_the_premortem_and_loses_data` |
| Posting text is data | `test_run_logic.py::Notes::test_posting_text_is_data`, `::test_render_cannot_break_out_of_quote`; `out/premortem/result.json` |
| Every remembered fact has a source | `edges.check_memory` on every read; 0 unlabeled facts in v1 and v2 |

## How

- **By hand (2026-11-30, me):**
  - I ran `python3 -m unittest discover -s tests -t .` (50 tests OK) and `python3 -m agent.verify out/run-20261130-044309Z` (123 claims, 123 pass, 0 fail) in my own terminal.
  - I opened `affirm:8005408003` in my own browser at about 01:33 ET on 2026-11-30: the API returned `{"status": 404, "error": "Job not found"}`.
  - I read the posting page for `affirm:8017340003` (Software Engineer I, Fullstack (Search), Remote US) against the agent's claims:
    - **Pay: correct but incomplete.** The agent claims $130,000–$180,000. The page lists that range only for CA/WA/NY/NJ/CT, and $115,000–$165,000 for all other US states. The agent takes the first `$` range in the text. `verify.check_pay` passes because the quote and numbers match the source, so it cannot see that the quote is one of two location tiers. Only reading the page caught this.
    - **Sponsorship: "not stated" holds for the job description, which never says whether Affirm sponsors.** The page's application form does ask whether the candidate needs immigration sponsorship. The agent reads only the posting text from the API, which does not include form questions, so the page mentions sponsorship in a place the agent never sees.
  - I read the posting page for `robinhood:7263592` (Software Engineer, Backend) on 2026-12-05:
    - **Pay (`v1.3` multi-tier claim): matches.** The page lists all three zones verbatim under Base Pay Range: Zone 1 (Menlo Park, CA; New York, NY; Bellevue, WA; Washington, DC) $166,000 - $195,000 USD; Zone 2 (Denver, CO; Westlake, TX; Chicago, IL) $147,000 - $172,000 USD; Zone 3 (Lake Mary, FL; Clearwater, FL; Gainesville, FL) $130,000 - $152,000 USD.
    - **Sponsorship:** same API-boundary pattern as `affirm:8017340003`. The job description text never states whether Robinhood sponsors visas (`"not stated"` holds for the API body text), while the Greenhouse application form at the bottom of the page explicitly asks: "Will you now (or in the future) require visa sponsorship in order to work in the US?"
    - **Remote / location:** the location header lists `Menlo Park, CA; New York, NY`, and the body explicitly emphasizes in-office work ("At Robinhood, we believe in the power of in-person work..."); nothing about remote work is stated, so `remote: false` matches the page.
  - I read the posting page for `wealthfront:f5a0963a-ca1a-4140-b9e6-dbf6072093fe` (Backend Engineer) on 2026-12-05:
    - **Pay (`v1.3` claim): matches.** The posting lists a single base pay range of $150,000 - $189,000.
    - **Sponsorship:** not stated in the posting text (matches `"not stated"` for the Lever API description; Lever's `/apply` form is on a separate tab/endpoint rather than embedded below the description like Greenhouse).
    - **Remote / hybrid (`remote: false` vs. page):** the page header and first line specify Hybrid ("Palo Alto, CA; New York City, NY; Seattle, WA; San Francisco, CA | Hybrid" and "This role supports hybrid in-office US-based work in San Francisco - Bay Area, New York, and Seattle"). The agent's `remote` check only tests whether `"remote"` appears in the raw `categories.location` string (which holds only `"Palo Alto, CA"`; the other three cities are in a separate `allLocations` field and "hybrid" in `workplaceType`, neither of which the agent reads), so it outputs `remote: false`—matching the non-remote check, while confirming Row #6 of `EVIDENCE_MATRIX.md` ("hybrid is not modeled"). It also means the agent's **location** claim lists 1 of the 4 cities, and the location check passes because it compares against that same single field.
- **By a test I wrote before reading Claude's code:** **none.** Claude wrote all 62 tests (50 for the runs, plus 12 for the v1.3 pay fix, committed before that code in `a333a03`). Tests-first in the git sense: `bacab72` (memory) and `12b1f6d` (diff/edges/claims/verify/notes) were committed and seen failing before the code. The tests in `test_liveness_scorers_plan.py` and `test_run.py` were written after the code. The closest thing I authored in advance is my JS3 hand labels (`labels/`), used by `agent.independence`.
- **By recomputation:** `agent/verify.py` recomputes every claim from the raw files instead of from the generator's outputs. `agent.memdiff` and `agent.independence` recompute the diff and the overlap from the history files.
- **With Claude's help:** Claude wrote the plan, all code, and all tests, ran every command, and drafted every document. A separate Claude subagent reviewed the plan.

## Not checked

1. **Sponsorship meaning.** The check confirms the quote exists, not what it says (`out/gap-sponsorship-misreading.txt`: a flipped reading passes). On the 15–16 shortlisted postings every claim was "not stated", so the meaning check never mattered here. On other postings it would. Also, "not stated" covers only the posting text the API returns, not the application form: on `affirm:8017340003` and `robinhood:7263592` the application form asks about sponsorship (checked by hand).
2. **Whether "live" means the application is open.** The posting API returned 200 for 15 postings. Whether that implies the apply form works was not checked.
3. **18 of the 23 dropped postings** were not liveness-checked (budget). Memory records them as `listed: false` only.
4. **Pay is the first `$` range.** I checked one posting by hand (`affirm:8017340003`) and the rule was **wrong in a way the automated check cannot catch**: the first range is the CA/WA/NY/NJ/CT tier, and a second, lower range applies to all other US states. Afterwards, the saved data showed 12 of the 16 shortlisted postings have 2–3 tiers; **v1.3 fixes the rule** (every tier claimed with its label, and a check that counts ranges in the source; `out/run-20261130-044309Z/v1.3-pay-tiers/`). Still not checked: which tier applies to the persona (Sam has no state), and base vs total pay.
5. **Injection influence.** Posting text cannot give orders, but it can raise its own score (the planted posting was kept by both workers).
6. **Notes and memory are not committed together.** The rejected rerun's notes stayed in `notes.json`.
7. **No human plan review.** The only reviewer was Claude.

8. **Location for multi-city Lever postings.** Found by hand on `wealthfront:f5a0963a-…`: the agent reads only `categories.location` (one city), so its location claim lists 1 of 4 cities, and hybrid (`workplaceType`) is not modeled. Not fixed in code; not checked on the other Lever postings.

## Not claiming

- That the shortlist is good. Job fit is JS3's measurement, and worker B confirms nothing: it shares all of A's errors.
- That a two-day diff over 3 boards says anything about other boards or longer periods. The two observations are 6.4 days apart, not one day.
- That the memory design is safe across machines. The lock is a local file, tested only in one process on one Mac.
- That a Claude-written summary would pass the checks. That test failed to run.

## Before I sign (my to-do)

- [x] Run `python3 -m unittest discover -s tests -t .` and `python3 -m agent.verify out/run-20261130-044309Z` myself (2026-11-30: 50 OK; 123/123).
- [x] Open a "gone" posting's API URL myself and note the time (`affirm:8005408003`, 404 at about 01:33 ET on 2026-11-30; the other 4 were opened by Claude).
- [x] Read the sponsorship/pay quotes for 3 shortlisted postings against the posting text (`affirm:8017340003` on 2026-11-30, where I found the second pay tier; `robinhood:7263592` and `wealthfront:f5a0963a-…` on 2026-12-05, which added the Lever location gap).
- [x] Confirm or reject each row of `REVIEW.md`, and accept or reject the four new budget keys (all 13 rows decided; rows 1, 6, 7, 12 re-checked myself; all 4 budget keys accepted).
- [x] Rewrite the docs in my own words; write "In my own words" in FRICTIONAL.md (sections still in Claude's draft are listed in `SOURCES.md`).

**Signed or withheld:** Signed — Atharva C., 2026-11-30

## Driver's seat

| What Claude should do | What I should do | Why |
| :--- | :--- | :--- |
| Draft the plan and code, run the checks, find counterexamples (as reviewer), recompute numbers | Decide which plan changes to accept, which budgets to allow, and whether to sign | The plan and budgets decide what the agent is allowed to do. That decision is mine |
| Implement checks that read a different source from the generator | **Decide which check counts as independent** | Claude wrote both the generator and the checks, and a second Claude reviewed the plan. If Claude also decides that its checks are independent of its generator, that is the same author grading its own work. Example from this run: worker B *looks* like a second opinion, but it shares all of A's errors. Only someone outside the generator can rule which checks count |
| Mark seeded and replayed runs, keep failed attempts, log unplanned actions | Read the logs and confirm nothing was hidden | Honesty about verification is what I sign for |
| Never apply, email, log in, or send anything | Apply, if I want to, myself | The agent's action surface stops at reading |

### The decisions that were mine (in my own words)

After reading affirm:8017340003 by hand, I decided that passing verify.check_pay was not enough to trust the salary claim and logged the missed $115,000–$165,000 national tier as an unverified gap, alongside accepting the 20-request liveness cap knowing 18 dropped postings would stay unchecked (listed: false only) and narrowing REVIEW.md to the four rows I re-ran myself. It matters that I made those calls rather than Claude because Claude wrote both the extraction rules and the verifier—letting the same author decide what counts as "verified" or "independent" just rubber-stamps its own blind spots, whereas I am the one relying on the shortlist and signing off on what is actually proven.
