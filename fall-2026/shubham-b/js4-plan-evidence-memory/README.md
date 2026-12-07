# Job-Search Agent 4 — The Plan, the Evidence, and the Memory

**Student:** Shubham Bagwe · **Course:** INFO 7375 — Prompt Engineering for Generative AI (Northeastern University) · **Instructor:** Nik Bear Brown · **Assignment:** JS4

The JS3 agent filters, scores and offers its work as a tool. This layer makes it **plan before it
acts, check what it claims, and remember across days without fooling itself**. A day-run is a plan
read from `PLAN.md` (the code takes its steps, edges and budgets from the file). Two watchers run as
two processes and share one versioned memory that refuses stale writes. Every claim the agent
makes about a posting is checked against something other than what produced it. Discovery only:
the agent never applies, emails, messages or logs in. The résumé is still the fictional persona
Kiran Joshi.

**Started from:** my own JS3 agent (this repository), not the Reallocation
Engine or Lectern. **Start here:** [`PLAN.md`](PLAN.md): v0.1 committed before any
JS4 code, reviewed, v0.2 committed before any run.

| Deliverable | Where |
|---|---|
| The reviewed plan: steps, graph, edge evidence, stops, budgets, the review and its counterexample | [`PLAN.md`](PLAN.md) (§4 the review; §6 findings after v0.2; §8 changes); the plan reviewer's reply in [`docs/js4/review/`](docs/js4/review/) |
| Tool evidence matrix and the checks' results, incl. the planted 99-vs-200 error | [`docs/js4/EVIDENCE_MATRIX.md`](docs/js4/EVIDENCE_MATRIX.md); `data/js4/days/*/*/report.md`, `summary.planted_check.json` |
| Memory: versions, the stale-write rejection, sources on every fact, fresh-is-not-true, the diffs | [`docs/js4/MEMORY.md`](docs/js4/MEMORY.md); `data/js4/memory/` (`v*.json`, `writes.jsonl`, `rejected/`) |
| Two watchers, independence, premortem and the triggered failure, injected posting | [`docs/js4/TWO_WORKERS.md`](docs/js4/TWO_WORKERS.md), [`docs/js4/PREMORTEM.md`](docs/js4/PREMORTEM.md); `data/js4/premortem/` |
| Sign-off and driver's seat | [below](#sign-off--job-search-agent-4) |
| Sources, Frictional | [`SOURCES.md`](SOURCES.md), [`FRICTIONAL.md`](FRICTIONAL.md) |

## Language and toolchain

| | |
|---|---|
| Language | Python ≥ 3.12 (run on 3.14.5) |
| Package manager | `uv` 0.11.0; dependencies pinned in `uv.lock` |
| Runtime libraries | `httpx`, `pydantic` (no new dependency in JS4; the checks module is standard library only) |
| Dev tools | `pytest`, `ruff`, `mypy --strict` |
| Model | `claude-sonnet-5-5` through the `claude` CLI (Claude Code 2.1.330), subscription sign-in, no API key: one call per day-run, the summary (O2) |
| Network | GET only, to `boards-api.greenhouse.io` and `api.ashbyhq.com` (allow-list) |
| Platform | macOS (darwin); the memory's atomic write needs a POSIX filesystem with hard links |

## Commands (from this folder)

```bash
uv sync
uv run pytest -q                                   # JS4 tests, offline; 24 passed on 2026-12-06
uv run ruff check . && uv run mypy src

uv run python -m job_search_agent.js4 plan-check   # PLAN.md graph: acyclic, no hidden dependency
uv run python -m job_search_agent.js4 seed         # S0, once: memory v0001 from the saved 2026-11-11 lists (already done; refuses to run twice)
uv run python -m job_search_agent.js4 run          # one day-run: both watchers in parallel, O1-O5 (live network, one claude call)
uv run python -m job_search_agent.js4 plant data/js4/days/<day>/<run>      # the planted wrong number, checked by O3
uv run python -m job_search_agent.js4 premortem data/js4/days/<day>/<run>  # forced stale write + injected posting, on a copy of the memory
```

## What ran

| When (UTC) | What | Result |
|---|---|---|
| 2026-11-30 00:46 | probe (13 GETs) of the plan's one unverified assumption | 8/8 off-list Stripe IDs give 404 per-job; the one 200 was relisted (PLAN §4) |
| 2026-11-30 00:51 | `seed` | v0001: 1,132 postings from the saved 2026-11-11 lists, labelled seeded |
| 2026-11-30 00:51 (Nov. 29 ET) | **day 1**, live | 1,124 fetched; 200 new; 15 gone (per-job 404); 193 missing (170 unchecked: budget); 6 new kept; gh's first write stale → rebased; Claude summary accepted by O3 |
| 2026-11-30 00:52 | `plant` on day 1 | `new` 200 → 99 in a copy: O3 **rejected** it |
| 2026-11-30 00:53 | `premortem`, seeded replay on a copy of memory | gh's write (held 3 s) rejected as stale, rebased; the refused write would have reverted all 237 Ashby records; the injected posting stored as text, summary did not obey it |
| 2026-11-30 21:33 (Nov. 30 ET) | **day 2**, live | 1,112 fetched, 4/4 boards complete; 9 new (Stripe); 2 relisted; 38 gone confirmed (15 Greenhouse by per-job 404, 23 Ashby by a second list absence 20 h 41 min after the first, labelled `single_source`); 176 missing (175 Greenhouse unchecked: per-job budget of 15 used, 1 Ramp posting first absent today); 0 new kept; gh's first write stale → rebased (1 rejected); memory v0003 → v0005; Claude summary accepted by O3 (10/10 claims) |

## Build chronology and provenance

1. **Plan first (2026-11-29):** I drafted `PLAN.md` v0.1 before any JS4 code or
   run. It defines the workers, revision rule, graph, evidence edges, budgets, stop paths, and
   premortem prediction.
2. **Review and revised plan (2026-11-29):** The review changed v0.1 into v0.2 before
   any run; C1–C6 changed the plan, including the C1 handling of unchecked missing postings. This
   commit also began the memory store, plan checker, and checks module while the review ran. No JS4
   run happened before v0.2.
3. **Implementation and pre-run probe (2026-11-29):** Claude implemented the watchers,
   orchestrator, report, CLI, and fixtures. The public-endpoint probe recorded in `PLAN.md` §4 ran
   before day 1.
4. **Runs (2026-11-30):** Day 1 and day 2 then produced the saved reports, memory
   versions, diffs, stale-write evidence, planted-error check, and seeded premortem replay.

## Sign-off — Job-Search Agent 4

**Checked**

* C1: Recounted the saved Stripe board snapshots from November 9 and November 11. Used `jq` to count the jobs, `comm` to identify IDs present in the earlier list but absent from the later list, and `wc -l` to count the resulting 18 dropped IDs.
* Verified that job ID `6570259`, which was among those 18 IDs, appeared again in the November 30 Greenhouse Stripe board output.
* Verified stale-write rejection and rebase behavior in both live runs by reading `data/js4/memory/writes.jsonl`. In day 1, Greenhouse's write based on v0001 was rejected after Ashby had written v0002, then Greenhouse rebased and was accepted as v0003. In day 2, Greenhouse's write based on v0003 was rejected after Ashby had written v0004, then Greenhouse rebased and was accepted as v0005. Also inspected the separate premortem copy's `writes.jsonl`, where the staged Greenhouse write was rejected and then accepted after rebasing.
* Ran `uv run pytest -q tests/js4/test_memory.py -k own_keys`. The test `test_rebase_stops_when_newer_version_changed_own_keys` passed.

**How**

* I personally recomputed the C1 counts and compared the saved ID lists rather than relying only on the plan's claim.
* I ran the `jq` command against the November 30 saved board output to verify the return of `6570259`.
* I read the live memory write log and the separate premortem copy's write log to verify the stale-write and rebase sequences. I also checked the saved premortem result. I read the recorded results; I did independently recompute the premortem's 237-record comparison.
* I wrote the `own_keys` test. I ran it and checked the result.
* Claude built and ran the evidence checks, wrote the evidence matrix, and implemented the memory handling, watchers, and budget code. The checks listed above and their reports are the checks I personally performed and reviewed.
* The evidence matrix final review and acceptance was done by me.

**Not checked**

* The 175 Greenhouse postings left unchecked after day 2 were not individually verified through per-job checks.
* The two watchers use the same codebase and ran on the same machine. I did not test independent implementations or distributed execution.
* The prompt-injection result comes from one seeded replay, one model call, and one injected wording. It does not cover every possible injection.
* Ashby's `gone` classifications rely on repeated absence from the same allowed source and are labelled `single_source`; I did not independently establish that every such posting was permanently closed.

**Not claiming**

* A `gone` classification proves a job is permanently closed. A posting may be hidden or temporarily absent from the source.
* One successful prompt-injection replay proves the system resists other injection attempts.
* The two watchers represent independent implementations or independent model opinions.
* Every missing posting was individually checked, or that the unchecked backlog has cleared.
* Passing tests or the premortem replay proves the system is free of failures.
* The agent makes hiring decisions or submits applications. It supports job discovery and evidence review.

**Signed or withheld**

Signed — Shubham Bagwe, 2026-12-06.

## Driver's seat — Job-Search Agent 4

| Decision area | What Claude should do (and did) | What I should do (and did) | Why my decision mattered |
|---|---|---|---|
| Plan | Claude reviewed and suggested cristics to the plan. | I drafted the v0.1 and understood the critics provided. I verified the C1 counterexample against the saved board data and adopted the changes in new v0.2 plan. | The plan defines what the agent is allowed to do and how its results are judged. I needed to understand and justify the changes before adopting them, rather than approve Claude's recommendations without scrutiny. |
| Evidence matrix | Claude built and ran the evidence checks and wrote the evidence matrix. | I reviewed the evidence available to me and identified what I had and had not personally verified. | I am responsible for deciding what evidence is sufficient to support a claim and what must remain a limitation. |
| Shared memory | Claude implemented the memory handling. | I ran the `own_keys` test and checked the live and premortem write logs. | A passing test and a recorded rejection support specific claims, not a general guarantee that every concurrent-write scenario is safe. |
| Two watchers | Claude implemented the watchers and reviewed their behavior. | I assessed the evidence for their shared execution environment and did not describe them as independent implementations. | Whether a check counts as independent is an evidence judgment. That decision stays mine because it affects how much confidence the result deserves. |
| Premortem | Claude implemented and ran the seeded trigger on November 30 using a copy of memory. | I inspected the saved trigger output and ran the `own_keys` conflict test afterward. | I needed to distinguish what the replay actually demonstrated from what it did not test. The trigger was staged on a copy, not a live concurrent run. |
| Budgets and future runs | Claude implemented the budget code and documented the watcher limits. | I chose to keep `max_per_job_checks=15` unchanged for future runs, knowing that the unchecked Greenhouse backlog remained. | Raising the budget would change request usage and operational risk. I made the trade-off rather than treating a larger budget as automatically better. |
| Final sign-off | Claude reviewed the README wording and supporting evidence. | I decided which claims I could sign, which limitations to disclose, and whether the evidence justified signing. | The final sign-off is my responsibility. Claude's review does not replace my judgment about whether a check is trustworthy or independent. |

The division of work matters: Claude can draft, implement, run checks, inspect outputs, and suggest conclusions. I remain responsible for checking the evidence, deciding which checks count as independent, identifying what remains unverified, and signing only claims that the evidence supports.
