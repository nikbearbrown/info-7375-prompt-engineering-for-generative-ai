# SOURCES — Job-Search Agent 4

Compiled by Claude Code from the committed records and my instructions, 2026-11-28; reviewed and approved by me.

## External sources actually used

### Terms of use and API documentation (read for `TERMS-GATE.md`)

Cited exactly as in `TERMS-GATE.md`. Claude Chat read these pages and summarised them; I read the summary and made each decision myself. No request was made to either job-board API for that review.

**Greenhouse (`boards-api.greenhouse.io`; Databricks, Stripe):**
- Job Board API documentation: https://docs.greenhouse.io/job-board
- My Greenhouse User Agreement (effective January 29, 2025): https://my.greenhouse.io/users/agreement
- Greenhouse legal index: https://greenhouse.com/legal

**Ashby (`api.ashbyhq.com`; Plaid):**
- Ashby Job Postings API: https://developers.ashbyhq.com/docs/public-job-posting-api
- Dedicated Partner Job Feeds: https://developers.ashbyhq.com/docs/dedicated-partner-job-feeds
- Ashby Customer Terms of Service (last updated September 29, 2025): https://www.ashbyhq.com/resources/terms
- Ashby Terms and Policies index: https://www.ashbyhq.com/resources/terms-and-policies

On the Greenhouse rate-limit sentence, `TERMS-GATE.md` records two observations: I saw the sentence on the page in my browser on 2026-11-27, and a text copy retrieved by Claude Chat did not contain it.

### Job-board data

- **Saved JS3 responses (replayed, never copied into JS4):** read by path from JS3 commit `c2e624eed28e441adfd9d7fce69168f7247529b0`. Each sha256 was checked against the JS3 trace:
  - Databricks, Stripe and Plaid from the November 17, 2026 collection (`runs/2026-11-17T21-47-06-167440-0500/`);
  - Plaid from the November 19, 2026 collection (`runs/2026-11-19T17-31-47-142253-0500/`).
- **One live Greenhouse run on 2026-11-28** (`evidence/runs/c7-live-2026-11-28/`), with 8 GET requests and 0 to Ashby:
  - `https://boards-api.greenhouse.io/v1/boards/databricks/jobs?content=true`
  - `https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true`
  - 2 positive controls and 4 lookups, each at `https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id}`
  - The raw responses are kept only locally, in `evidence/live-raw/` (ignored by git); their sha256 values are in the report.
- **Live Ashby requests:** none. TERMS-GATE.md records Ashby as no-go.

## Reused code

From my JS3 project, commit `c2e624eed28e441adfd9d7fce69168f7247529b0`, read with `git show`; the JS3 folder itself was not changed. Copied files, with source and destination sha256 values and the one modification to `job_filter.py`, are listed in `PROVENANCE.md`:
- `job_filter.py` (copied and modified)
- `descriptions.py`, `rule.py` and `parsers.py` (copied unchanged)

`loop.py` was not copied.

## The persona

**Priya Nair is a fictional persona.** It was inherited through JS1, JS2 and JS3; JS1's `CONTRACT.md` records its origin as the Reallocation Engine's `search/examples/priya-nair/`. In JS4 the persona appears only through the JS3 filter rules. No persona file was copied into JS4, and no real résumé is used anywhere.

## My decisions and contributions

- **The plan:** the design decisions in `PLAN.md` Version 1, my decision on each review finding (`REVIEW.md`, Part 2), the terms-of-use decisions (`TERMS-GATE.md`), and every decision behind Versions 2.2 and 2.3 (18 and 10 decisions, `PLAN.md` section 15).
- **Predictions:** I approved the predictions in `PREDICTIONS.md`.
- **Implementation choices:** I made the 11 choices in `README.md` and the choice of where the two-worker demonstration record is stored (a `board_runs` entry).
- **Runs:** I gave the go-ahead for the single live run and for every commit and push.
- **The premortem:** ChatGPT helped draft the initial PREMORTEM.md wording; Claude Chat reviewed it and suggested additions; I approved the final version, which was committed before the two-worker test.
- **The sign-off and the friction log:** the driver's seat "why" sentences, `FRICTIONAL.md`, and signing.

## What each AI tool contributed

### Claude Chat (claude.ai)
- **Advisor** throughout.
- **First reviewer of `PLAN.md` Version 1**, recorded in `REVIEW.md` (findings R1-R8; R1 is the counterexample that changed the plan). I verified each criticism and made each decision myself.
- **`PLAN.md` wording:** gave the section outline and questions for Version 1, and drafted the wording of Versions 2, 2.1, 2.2 and 2.3 from my decisions. I reviewed and approved each version before it was committed (`PLAN.md` header).
- **Terms-of-use research:** read the pages listed above and summarised them for `TERMS-GATE.md`.
- **`EVIDENCE-MATRIX.md`:** drafted it from my approved plan; I reviewed every row (`EVIDENCE-MATRIX.md` header).
- **`PREDICTIONS.md`:** proposed the predictions; I reviewed each one, adjusted what I disagreed with, and approved them (`PREDICTIONS.md` header).
- **Implementation choices:** recommended them, including choice 8 (K3 reads `offices[].location` only).
- **Prompts:** Claude Chat prepared the prompts I gave Claude Code; I reviewed each before sending it.

### Claude Code (the Claude Code CLI in my terminal; model `claude-opus-5-5`)
- **Ambiguity lists:** listed the ambiguities found while writing the tests, which led to my 18 and 10 decisions in `PLAN.md` Versions 2.2 and 2.3.
- **Tests:** wrote the tests and seeded or planted fixtures before implementation (C3c), with three red runs against interface stubs. Later added `tests/test_policy_http_errors.py`, `tests/test_injection_scored.py`, `tests/test_run_live.py` and `tests/test_two_workers.py` (the last after `PREMORTEM.md` was committed).
- **Code:** implemented the `agent/` modules, copied the JS3 filter files with provenance, and wrote `agent/run.py` (replay, planted, stale-write, live with `--dry-run`, and the two-worker demonstration).
- **Runs:** ran the tests, the four offline runs, the live dry run, the single live run (once, at my instruction) and the two-worker demonstration.
- **Diagnostics:**
  - found the vacuous P11 fixture by running the filter
  - found the IncompleteRead gap
  - counted lowercase Ashby countries
  - traced the P5 absent quotes to normalization step 2
  - broke down the K3 "insufficient" results and the K2 "insufficient" claims
  - privacy and path checks before each commit
- **Git:** made the commits and pushes at my instruction. The four earliest JS4 commits (9d81c4b3, acf59c14, 757809e6, 204fbbb4) carry no co-author line, so the records do not show who made them.
- **Drafts:** drafted `README.md`, `PROVENANCE.md`, this file, the `SIGNOFF.md` lists and a list of FRICTIONAL candidates from the records.

### ChatGPT
- **`PLAN.md` Version 1:** the initial text was drafted with ChatGPT assistance, based on my approved design decisions (`PLAN.md` header).
- **`PREMORTEM.md`:** ChatGPT helped draft the initial PREMORTEM.md wording; Claude Chat reviewed it and suggested additions; I approved the final version, which was committed before the two-worker test.
- **Step C8 prompt:** reviewed my C8 prompt and pointed out the assignment's "two workers, one notes file" requirement. This led to the shared-notes tests and demonstration in step C8.
