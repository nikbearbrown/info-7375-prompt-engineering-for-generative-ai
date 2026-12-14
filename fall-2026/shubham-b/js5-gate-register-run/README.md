# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

**Student:** Shubham Bagwe · **Course:** INFO 7375 — Prompt Engineering for Generative AI (Northeastern University) · **Instructor:** Nik Bear Brown · **Assignment:** JS5

> **Drafted by Claude (Claude Code, Opus 5.5) on 2026-12-13 at Shubham Bagwe's request**, from the records linked below. The sign-off is Shubham Bagwe's and is left for him.

The JS4 agent plans, checks and remembers. This layer puts a **human approval gate** in front of
its shortlist, writes down **whose data it touches and what it must never do**, and runs it
**once under supervision** with a failure predicted in advance. Discovery only: the agent never
applies, emails, messages or logs in. The candidate is still the fictional persona Kiran Joshi.

**Started from:** my own JS4 agent (this repository). **Start here:** [`packet/brief.md`](packet/brief.md).

| Deliverable | Where |
|---|---|
| Approval predicate, fingerprint, expiry, scope, refusal and deferral, evaluation set | [`APPROVAL.md`](APPROVAL.md) (written before the gate code); code in `src/job_search_agent/js5/`, `scripts/js3_liveness.py`; tests in `tests/js5/` |
| The register: data, owners, never-list, people and consent, a deferral case | [`REGISTER.md`](REGISTER.md) |
| The controlled failure: prediction, trigger, independent check, recovery | [`FAILURE_PREDICTION.md`](FAILURE_PREDICTION.md), [`packet/premortem.md`](packet/premortem.md), `data/js5/failure/`, [`docs/js5/ISOLATED_TRIGGER.md`](docs/js5/ISOLATED_TRIGGER.md) |
| Claim-to-evidence graph | [`packet/claims.json`](packet/claims.json), [`packet/claim-graph.md`](packet/claim-graph.md), `scripts/claim_graph.py` |
| The ten-document packet | [`packet/`](packet/brief.md#the-packet) |
| Audit note, fresh review, Gap Account | [`packet/audit-note.md`](packet/audit-note.md), [`docs/js5/AUDIT_PREDICTIONS.md`](docs/js5/AUDIT_PREDICTIONS.md), [`docs/js5/REVIEW_2026-12-13.md`](docs/js5/REVIEW_2026-12-13.md) |
| Decision and transfer reflection | [`packet/transfer-reflection.md`](packet/transfer-reflection.md) |
| Sign-off | [below](#sign-off--job-search-agent-5) |
| Sources, Frictional | [`SOURCES.md`](SOURCES.md), [`FRICTIONAL.md`](FRICTIONAL.md) |

## Language and toolchain

| | |
|---|---|
| Language | Python ≥ 3.12 (run on 3.14.5) |
| Package manager | `uv` 0.11.0; dependencies pinned in `uv.lock` |
| Runtime libraries | `httpx`, `pydantic` (no new dependency in JS5; `scripts/js3_liveness.py` and `scripts/claim_graph.py` are standard library only) |
| Dev tools | `pytest`, `ruff`, `mypy --strict` |
| Model | none in JS5: no JS5 command calls Claude or the `claude` CLI |
| Network | GET only, to `boards-api.greenhouse.io` and `api.ashbyhq.com` (allow-list) |
| Platform | macOS (darwin); `approve` and `decide` need an interactive terminal |

## Commands (from this folder)

```bash
uv sync
uv run pytest -q tests                              # offline: tests/js4 and tests/js5
uv run python scripts/claim_graph.py                # recomputes every claim from the records; rewrites packet/claim-graph.*
uv run python scripts/check_links.py                # every relative link and anchor resolves

uv run python -m job_search_agent.js5 propose       # live fetch, filter v0.3, gate, top 10 + NOT REVIEWED queue, fingerprint
uv run python scripts/js3_liveness.py --proposal data/js5/proposals/<P>.json   # the independent checker (imports nothing from the agent)
uv run python -m job_search_agent.js5 status data/js5/proposals/<P>.json      # read-only: does an approval count now?
uv run python -m job_search_agent.js5 approve data/js5/proposals/<P>.json     # owner only, at a terminal: retype the first 8 fingerprint characters
uv run python -m job_search_agent.js5 decide data/js5/proposals/<P>.json refuse|defer|escalate|resolve|revoke --reason "…" [--key <posting>]
uv run python -m job_search_agent.js5 eval          # the five-posting evaluation set (APPROVAL.md §5)
uv run python -m job_search_agent.js5 trigger [--isolated]   # the pre-registered controlled failure; refuses unless FAILURE_PREDICTION.md is committed and unchanged
```

`propose`, the checker, `eval` and `trigger` use the network and write records. `approve` and
`decide` append to `data/js5/decisions.jsonl`, which is append-only and hash-chained.

## What ran (2026-12-13, UTC)

The full timeline, with a record for each step, is in [`packet/plan.md`](packet/plan.md#the-run-as-it-happened-2026-12-13-utc).
The records do not identify who typed each command; see the Gap Account, Limitation 2, in
[`packet/audit-note.md`](packet/audit-note.md). Claim IDs (C-xx) are checked in [`packet/claim-graph.md`](packet/claim-graph.md).

| When (UTC) | What | Result |
|---|---|---|
| 02:22 | APPROVAL.md v0.4, BRIEF.md, FAILURE_PREDICTION.md committed (course `60b636a8`), before the gate code | C-07 |
| 04:32–04:33 | `eval`, first `propose`, pre-registered `trigger` | eval: final skip rate 60%, 2 false positives (C-06); run 1: the planted posting was queued NOT REVIEWED and the gate allowed approval (C-08) |
| 21:17–21:23 | `propose`, the independent checker, owner `approve` | 10 postings proposed, all listed at verification; approved by Shubham Bagwe at 21:23:08 (C-01–C-04) |
| 21:31–21:40 | recovery `decide refuse`; `trigger --isolated`; `decide refuse` | the isolated run put the planted posting in the proposal; the checker found it missing and the gate refused (C-10) |
| 21:52 | full development-repository suite with a JUnit record | C-11 |
| 22:18–22:27 | fresh read-only review of course commit `0cd3c398` | ten findings, judged by the owner in [`packet/audit-note.md`](packet/audit-note.md) |

**After the review (not part of the supervised run):** Claude made post-review code and document
fixes at Shubham Bagwe's direction (course commits from `a5ee0d7e` on), disclosed in
[`SOURCES.md`](SOURCES.md). The run's records in `data/js5/` were not changed.

## Sign-off — Job-Search Agent 5

**Checked**

I reviewed the fresh review findings F1–F10 and recorded my own judgments and reasoning in `packet/audit-note.md`. I also compared my P1–P3 predictions against the review findings and assessed the six gaps in the Gap Account.

For F2, I inspected the gate implementation at course commit `0cd3c398`. My code inspection showed that recorded REFUSE, DEFER and ESCALATE decisions were not consumed by the approval gate. I also reviewed a scratch-copy experiment that Claude built and ran at my request. That experiment confirmed that an ESCALATE decision did not prevent approval and that a subsequent REFUSE did not invalidate an existing approval.

For F5, I compared the historical test-count claims in REGISTER at course commit `c18ff0c5` against the committed JUnit record in `data/js5/tests/pytest.xml` at course commit `69318f42`. The historical claim of 1,215 tests did not match the JUnit record of 1,223 tests. The claimed 28 passed was unsupported by that record. The comparison does not establish who ran the test suite.

I specified the T1–T10 acceptance tests in `APPROVAL.md` §6. Claude implemented them in `tests/js5/test_gate.py`. I do not claim to have independently coded those tests.

The decision log records my APPROVE decision for proposal `P-20261213T211731Z`, including its fingerprint, reason and expiry. The record establishes that approval was recorded in my name, but does not independently authenticate who physically operated the terminal.

**How**

I independently ran the full test suite in my development repository. The local session transcript records the 1,215-test run (21:13:43Z, 31.57 seconds). The later 1,223-test result, with zero failures, errors or skips, is recorded in the committed `data/js5/tests/pytest.xml`, not in the local session transcript. The course submission repository contains only the JS4/JS5 subset, not the full development test suite. My claim that I ran the suite is based on my own actions; the JUnit record itself does not identify who ran it.

I also performed manual checks by inspecting the gate code at course commit `0cd3c398`, reviewing the fresh review findings against the available evidence, comparing the historical REGISTER test-count claims with the committed JUnit record, and inspecting the approval and decision records.

I specified T1–T10 in `APPROVAL.md` v0.4 before Claude implemented the gate and corresponding tests. I did not personally code the T1–T10 test implementations.

I used Claude's assistance for evidence retrieval, the F2 scratch-copy experiment, gate and test implementation, local transcript searches, and audit-note wording. Claude also initiated a separate read-only reviewer at my request; I reviewed its findings and made my own judgments. I did not personally recompute the proposal fingerprint; that was performed by the automated checker.

Where records do not establish who physically operated the terminal or entered a command, I do not claim independent identity authentication.

**Cleared by**

**Human decisions:** The decision log records my APPROVE decision for proposal `P-20261213T211731Z` at 21:23:08Z, followed by two REFUSE decisions. I recorded the first REFUSE at 21:31:22Z for the original failure run, which occurred at 04:33:19Z, and the second at 21:40:03Z for the isolated diagnostic, which occurred at 21:36:22Z. These decisions are recorded under my name. The records do not independently authenticate who physically operated the terminal.

**Automated outcomes:** In the original controlled-failure run, the checker identified the missing stale posting, but because it was queued rather than included in the proposal, the gate still allowed approval. In the isolated diagnostic, the stale posting was included in the proposal and the gate refused approval. At the time of these runs, the gate did not consume the owner's REFUSE decisions when evaluating approval status.

**Not checked**

* Recovery completion: Recovery step 11 was partly completed: a fresh live fetch produced a later proposal with a new fingerprint that excluded the stale posting. However, no corrected proposal was generated from the planted failure fixture after my REFUSE decisions. Step 12 was not demonstrated live, and step 13 was not run.
* Post-review fixes: The fixes for F2, F3, F6 and F10(a)–(c) have test coverage, but I did not conduct a new supervised end-to-end run after those changes. Documentation-only corrections for F4 and F10(d)–(f) were not independently exercised in a supervised run.
* Command and terminal identity: The records do not independently establish who physically entered each command or operated the terminal. The terminal check is not identity authentication.
* Reviewer independence: I cannot establish complete reviewer independence because the reviewer had limited exposure to my audit material and prior commit context.
* Current external state: I did not independently verify that the course repository matches the final Canvas submission or that the relevant job postings remain unchanged beyond their recorded verification time.

**Not claiming**

* Approval is not a suitability verdict: An approved proposal means the postings are worth my review, not that I should apply. C4 experience mismatches were explicitly acknowledged, and C5 sponsorship remains UNKNOWN until independently confirmed.
* The skip-rate target was reached only because of the delisting: The recorded 60% skip rate (3 of 5) met the 50% target numerically, but one skip was caused by §5.3 being delisted. Without that delisted posting, the rate would have been 40%, below the target.
* The original prediction was not cleanly confirmed: The original run queued the stale posting instead of including it in the proposal. The isolated diagnostic later demonstrated blocking under a different setup; it does not replace the original result.
* The gate is not proven generally reliable: One supervised run across four boards and one planted stale posting does not establish that the gate generalizes to other boards, postings or operating conditions.
* The agent does not take external actions: This project does not demonstrate or authorize applying for jobs, emailing or messaging employers, logging into accounts, or contacting recruiters. Those actions remain outside its scope.

**Signed or withheld**

Signed — Shubham Bagwe, December 13, 2026.
