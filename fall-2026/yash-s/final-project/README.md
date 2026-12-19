# Final Project — A Job-Search Agent with an Evidence-Bound Human Gate

INFO 7375 · Yash Saraf · Final Project (250 points). Due Sunday 2026-12-20, 23:59 ET; **my target is 2026-12-17.**

> **Status on 2026-12-18: the gate, the agent loop, the local review pages, the blind labeling tools, the reuse check, the evaluation script, the deliberate failure cases D1–D5 and the rewording tool are built and tested offline. Nothing has run live, and no real decision has been made through the gate. The sample was drawn on 2026-12-17 (commit `fa26a07c`), the 10 development labels were completed on 2026-12-18 (`bb84b5d1`), and the 30 held-out labels were completed and sealed on 2026-12-18 (the seal was committed in `20cccf28`). I personally reviewed and finalized all 40 labels on 2026-12-18.**
> - **Built and tested:**
>   - **The gate** (built 2026-12-16), with my decisions applied as amendments AM1–AM16 ([CONTRACT.md §15](CONTRACT.md)). AM16, of 2026-12-18, settles issue 16.
>   - **The agent loop** (`agent.py`).
>   - **The review pages** (`server.py`, `pages.py`, `app.py`).
>   - **The blind labeling tools and the evaluation script** (`evaluation/`).
>   - **The deliberate failure cases D1–D5** (`evaluation/failure_cases.py`) and **the authorization rewording tool** (`evaluation/rewording.py`).
>   - **The reuse check** (`check_reuse.py`).
> - **The tests:** the suite now has 213 tests: my G01–G10 and Y01–Y03, unchanged, and 200 tests written by Claude Code. All 212 existing tests passed on 2026-12-18 on Python 3.9.6 and 3.13.5 with the network blocked. After adding the authorization-wording display regression test on 2026-12-19, all 213 tests passed on both Python versions with the network blocked. `wrong_versions.py` plants 107 wrong versions in copies of the project. In its run on 2026-12-18 the tests caught all 107, each with at least one failed assertion (WV4 and WV12 also cause errors in other tests), with 0 network attempts. One known gap is listed that no test can catch (GAP15).
> - **The reuse check:** `python3 -B check_reuse.py --strict` passed all 44 steps on 2026-12-18. Every copied file equals its source, every adapted file equals its source plus its recorded diff, and every source hash matches the JS folders' git history.
> - **Development and held-out evaluation completed on 2026-12-18:** The agent agreed with all 10 new development labels and all 53 JS5 regression labels. Authorization rewording agreement improved from 3 of 10 to 10 of 10 after tuning `proposal.py` (commit `04610dd0`). All 212 automated tests passed, and 107 of 107 planted wrong versions were caught. GAP15 remains open. The held-out evaluation ran once after unsealing (`113243cf`): 21 of 30 agreements, 2 wrong keeps among 8 proposed postings, and reasons with evidence for all 30. No held-out posting was labeled keep, so misses could not be measured. By stratum: S1 0 of 8, S2 15 of 16, S3 6 of 6. The sample was deliberately enriched, so these results do not represent overall job-board accuracy. Held-out authorization rewording agreement was 3 of 10 after tuning, compared with 2 of 10 using JS5's original patterns.
> - **The deliberate failure cases, 2026-12-18** ([evaluation/results/failure-cases-20261218T070659Z.json](evaluation/results/failure-cases-20261218T070659Z.json)): D1–D4 met their expected outcomes ([EVALUATION-DESIGN.md §4](evaluation/EVALUATION-DESIGN.md)). D5 waits for my judgment: the three keyword-only postings are skipped with a reason, but whether the reason explains *why* keyword overlap is not enough is mine to judge. None of the 26 postings used is in the 532-posting pool. Three runs on Python 3.9.6 and 3.13.5 gave identical results. The rewording tool has not run: it refuses until I write the expected outcomes of the development variants.
> - **What those runs used:** synthetic postings, a fake board, 76 saved public postings from the JS5 run of 2026-12-12 ([fixtures/](fixtures/)), and JS5's 53 cases. An offline run is **SIMULATED** and says so on every page.
> - **Not built:** the controlled failure, the packet and the stranger run. Where this README describes them, it uses the future tense.

## What it is

A local job-search agent for **Priya Nair, a fictional persona**. It reads public job listings from two job boards, **Anthropic and OpenAI**. It filters them and proposes postings for a shortlist. **It never adds anything to the shortlist by itself.** A person (me) approves, refuses or defers each proposal at a human gate.

Anthropic and OpenAI appear here **only as job boards**, read through their public listing endpoints. The running system calls **no model API**: not Claude, not OpenAI. Claude Code helps me write the code; the agent itself makes no model calls.

### The new part: an evidence-bound human gate

In JS5, an approval was bound to a fingerprint of the whole proposal. That proved *which file* I approved, but not *what I was shown*. In this project, each decision is tied to **the exact review card on my screen**:

- the **SHA-256 of the card's content**: title, company, location, the full posting text, and the agent's outcome, reasons and evidence;
- the **full posting text**, never cut short (JS5's `show` once cut it at 6,000 characters);
- a **reason I write myself**, required for every decision.

If the card changes after I see it, my decision stops counting and the item goes back for review. The rules are in [CONTRACT.md](CONTRACT.md), which I completed and committed (commit `7c1e2cd2`) before any gate code was written. My amendments of 2026-12-17 are at the end of its §15. The questions behind them are in [CONTRACT-ISSUES.md](CONTRACT-ISSUES.md).

## What changed since my October pitch

- **The pitch:** in October I pitched *actions-docs-qa* ([../final-project-film/](../final-project-film/)). On 2026-11-23 I changed the project to the job-search agent from JS1–JS5, because the pitch was not agentic in the way this brief requires ([../final-project-film-2/](../final-project-film-2/)).
- **The boards:** the film ([../final-project-film-2/SCRIPT.md](../final-project-film-2/SCRIPT.md)) promised three boards: Databricks, Anthropic and OpenAI. **This project uses Anthropic and OpenAI only. I dropped Databricks to save time.**
- **Kept from the film:**
  - a held-out set labeled before any tuning, including relevant jobs (sealed before tuning; initially prepared with AI assistance and personally reviewed);
  - measuring misses, wrong keeps, and whether every decision has a reason;
  - five deliberate failures: a nonexistent board, a removed posting, a non-US job, too much experience, and a keyword-only match;
  - no paid API.

## Scope, and what is built

| Brief requirement | Where it lives | Status on 2026-12-17 |
|---|---|---|
| A loop that observes, decides, acts, records and stops, with exits and a budget | [agent.py](agent.py): one listing per board, at most 14 GETs per run, at most 3 attempts per board | **Built.** Tested offline only. Adapted from JS5 `run_js5.py` and `js5_worker.py`, and JS4 `watcher.py` |
| Tools with a permission policy enforced in code | [policy.py](policy.py): HTTPS GET to two allow-listed hosts only, no redirects | **Built** (adapted from JS2) |
| Memory or state | Proposals, the card snapshots, decisions, shortlist versions, the gate log, the run timeline. A later run compares contents with the shortlist (C9.3) | **Built.** JS4's shared memory was not carried over ([REUSE-MAP.md](REUSE-MAP.md)) |
| A stop condition that is not "the model said done" | Every board observed; or a pause, a failed board, or the request budget used up (no proposal is made from partial data) | **Built** |
| A human gate bound to what I saw | Review cards with card hashes, full text and my reasons | **Built** to [CONTRACT.md](CONTRACT.md) |
| A local web frontend | Python standard library `http.server`, bound to 127.0.0.1. Pages: the dashboard, each proposal, the review cards, the shortlist, the run timeline, and the evaluation status | **Built** ([server.py](server.py), [pages.py](pages.py), [app.py](app.py)) |
| Evaluation that can say no | Development and held-out sets, blind labels, at least 5 deliberate failure cases, authorization rewording tests | **Completed development and one-time held-out evaluation (2026-12-18):** The agent agreed with 21 of 30 held-out labels, including S1 0 of 8, S2 15 of 16 and S3 6 of 6. Held-out authorization rewording agreement was 3 of 10. Development results: 10 of 10 new cases, 53 of 53 JS5 regression cases, and rewording improvement from 3 of 10 to 10 of 10. D1–D5 ran with saved evidence; D5 still requires my judgment. I reviewed and finalized all 40 labels, initially prepared with AI assistance. Results are saved in [evaluation/results/](evaluation/results/) |
| A controlled failure | Predicted first, triggered on purpose, caught by an independent check, recovered with review | My prediction is committed ([FRICTIONAL.md 5a](FRICTIONAL.md)); the procedure is drafted in [packet/pre-mortem.md](packet/pre-mortem.md). Not triggered |
| The packet | The ten documents in [packet/](packet/) | 8 of 10 drafted by Claude Code on 2026-12-18. The audit note and the transfer reflection come after the review and my decision |
| The three devices | The gate (my contract and tests), the sign-off, the driver's seat | The gate is built. The rest is not started |
| The stranger run, the demo, sources, the log | `STRANGER-RUN.md`; a recording of at most 5 minutes (the MP4 stays out of GitHub); `SOURCES.md`; [FRICTIONAL.md](FRICTIONAL.md) | Not started, except my log |

Reused code is **copied into this folder** and traced to its source commit in [REUSE-MAP.md](REUSE-MAP.md). The project imports nothing from the JS1–JS5 folders, and those folders were not changed.

## What it will never do

- Apply for a job, contact an employer or any person, send a message or an email, or log in anywhere.
- Send any request other than an HTTPS GET to the two allow-listed board hosts, within a fixed budget.
- Load anything from outside this computer into the web pages. The local server binds to 127.0.0.1 only.
- Call a model API at runtime.
- Read or show a real résumé or any real personal data. Only the fictional persona is used.
- Approve anything by itself, or count a decision whose card has changed.

## The files

| File | What it is | Who writes what |
|---|---|---|
| [README.md](README.md) | This file | Claude Code drafted it; I check it |
| [FRICTIONAL.md](FRICTIONAL.md) | My log, with prompts for my predictions | Claude Code wrote the prompts only. **The answers are mine** |
| [CONTRACT.md](CONTRACT.md) | The human-gate contract, with my amendments AM1–AM16 (2026-12-17 and 2026-12-18) at the end of §15 | **Approval, signature and amendments are mine** |
| [packet/](packet/) | The Chapter 15 packet: [brief](packet/brief.md), [data boundary](packet/data-boundary.md), [action-surface map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [pre-mortem](packet/pre-mortem.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md). The audit note and the transfer reflection are not written yet | Claude Code drafted them on 2026-12-18 from the code, the contract and the evaluation design. **The decisions, the prediction in the pre-mortem and the judgments are mine** |
| [CONTRACT-ISSUES.md](CONTRACT-ISSUES.md) | 16 interpretation questions found while building, my decision on each, and the status of the rules that were not yet implemented | Claude Code wrote it. **Each decision is mine** |
| [tests/test_essential_gate.py](tests/test_essential_gate.py), [tests/gate_test_support.py](tests/gate_test_support.py) | Ten essential gate tests, G01–G10, and their shared support. They read my expected values from my table | Claude Code wrote the scenarios and code. They contain no expected values |
| [tests/my-cases/g-expectations.csv](tests/my-cases/g-expectations.csv) | The table of expected outcomes for G01–G10 | **The 40 expected values are mine** |
| [tests/test_my_gate.py](tests/test_my_gate.py) | My three executable gate tests, Y01–Y03 | **I selected and approved the scenarios and expected outcomes (2026-12-16).** Claude Code wrote the test implementation, at my request |
| [tests/my-cases/README.md](tests/my-cases/README.md), [tests/my-cases/gate-cases.csv](tests/my-cases/gate-cases.csv) | The test guide, the 48-row coverage checklist, and an empty case file | **The cases are mine.** Claude Code writes none |
| [tests/test_gate_regressions.py](tests/test_gate_regressions.py), [tests/regression_support.py](tests/regression_support.py) | 71 regression tests: the amendments (AM16 included), the gaps listed on 2026-12-16, T4, the liveness check, and static checks: no sending, login or model API; network calls only in `liveness.py`; only the review page decides or revokes; record files opened create-only | **Written by Claude Code on 2026-12-17 and 2026-12-18. They are not my tests** |
| [tests/test_agent.py](tests/test_agent.py), [tests/test_pages.py](tests/test_pages.py), [tests/test_evaluation_tools.py](tests/test_evaluation_tools.py), [tests/test_evaluate.py](tests/test_evaluate.py), [tests/test_check_reuse.py](tests/test_check_reuse.py), [tests/test_failure_cases.py](tests/test_failure_cases.py), [tests/test_rewording.py](tests/test_rewording.py) | 21 tests of the agent loop, 21 of the review pages, 23 of the labeling tools, 15 of `evaluate.py`, 13 of `check_reuse.py`, 17 of the failure cases, 19 of the rewording tool | **Written by Claude Code on 2026-12-17 and 2026-12-18. They are not my tests** |
| [tests/gate_harness.py](tests/gate_harness.py), [tests/netguard/](tests/netguard/) | The test harness: the real modules with synthetic postings and a fake board; the network guard, copied from JS5 | Claude Code wrote them. They contain no expected values |
| [wrong_versions.py](wrong_versions.py) | 107 planted wrong versions that the tests must catch, and one known gap | Claude Code wrote it, adapted from JS5 |
| [check_reuse.py](check_reuse.py), [reuse/](reuse/) | The reuse check: each copy against its source, each adaptation against its source and its full-context diff, and each source against git history. `reuse/PINS.json` holds the pins; `reuse/diffs/` holds the diffs | Claude Code wrote it on 2026-12-18 |
| [review_card.py](review_card.py), [gate.py](gate.py), [reasons.py](reasons.py), [liveness.py](liveness.py) | The card and its hash; the gate (decisions, revocation, verification, staleness, and marking changed entries); the reason and approver rules; the liveness check and its saved evidence. Built 2026-12-16, amended 2026-12-17 | Claude Code wrote them, to my contract. I review them |
| [agent.py](agent.py), [proposal.py](proposal.py) | The agent loop (2026-12-17) and the proposal: each posting's outcome (propose, skip or escalate), using the JS3 v1.2 rules unchanged. Authorization patterns were widened on 2026-12-18 for development variants RD01–RD05, RD08 and RD09 only (`04610dd0`) | Claude Code adapted them from JS5. I review them |
| [app.py](app.py), [pages.py](pages.py), [server.py](server.py) | The review page's request handling, the HTML pages, and the local server (2026-12-17) | Claude Code wrote them. I review them |
| [gate_cli.py](gate_cli.py) | Shortlist maintenance from the command line: show, the staleness pass, and one live verification | Claude Code wrote it. I review it |
| [pause.py](pause.py), [policy.py](policy.py), [fingerprint.py](fingerprint.py) | The pause (needs an approver since AM12), the request policy, the canonical fingerprint | Adapted or copied from JS5 and JS2 ([REUSE-MAP.md](REUSE-MAP.md)) |
| [postings.py](postings.py), [job_filter.py](job_filter.py), [claims.py](claims.py), [rules/](rules/), [persona/](persona/) | Copied byte for byte from JS2, JS3 and JS4 | Copies ([REUSE-MAP.md](REUSE-MAP.md)) |
| [fixtures/](fixtures/) | 76 saved public postings for the offline run, all from outside the held-out pool, and the script that extracted them | Claude Code built them from the JS5 raw files |
| [evaluation/EVALUATION-DESIGN.md](evaluation/EVALUATION-DESIGN.md) | The development and held-out split, and the blind labeling workflow | Claude Code drafted it. **The sizes and the seed are mine.** The labels: see the next row |
| [evaluation/build_pool.py](evaluation/build_pool.py), [draw_sample.py](evaluation/draw_sample.py), [label.py](evaluation/label.py), [seal.py](evaluation/seal.py), [js5_agreement.py](evaluation/js5_agreement.py), [evaluate.py](evaluation/evaluate.py) | The pool (prints counts only), the seeded draw, the blind labeling page, the seal checks, a comparison with JS5's outcomes on the 1,090 excluded postings only, and the evaluation (the agent's outcomes against the saved labels) | Claude Code wrote them on 2026-12-17 and 2026-12-18. **I ran the draw, the labeling and the seal.** I personally reviewed and finalized all 40 labels. Their initial preparation involved AI suggestions. Claude Code wrote none of them |
| [evaluation/failure_cases.py](evaluation/failure_cases.py), [evaluation/fixtures/](evaluation/fixtures/) | The deliberate failure cases D1–D5: each expected outcome, quoted from §4 of the design, against what happens. D1's input is a SYNTHETIC 404 for a made-up board; D2–D5 use JS2–JS5's saved files. D2's gate part runs in a temporary folder with SYNTHETIC test decisions | Claude Code wrote them on 2026-12-18. **The expected outcomes and the D5 judgment are mine** |
| [evaluation/rewording.py](evaluation/rewording.py), [evaluation/rewording-dev.csv](evaluation/rewording-dev.csv) | The authorization rewording tests: a SYNTHETIC base posting, one inserted sentence per variant, the outcome with JS5's patterns (before) and with the current ones (after), by meaning group; the seal of my held-out variants | Claude Code wrote the tool and the 10 development sentences on 2026-12-18 (author `claude`). **Every expected outcome, and every held-out variant, is mine** |
| [config/approvers.json](config/approvers.json) | The approver list (CONTRACT C1.1): Yash Saraf | From my contract |
| [REUSE-MAP.md](REUSE-MAP.md) | The reuse plan of 2026-12-14, and what was actually copied or adapted | Claude Code drafted it; I check it |
| `independent_check.py` | Independent SHA-256 verification for the controlled-failure experiment. Written by Claude Code and tested on simulated data. |
| `SOURCES.md` | Documents project sources, reused material, AI contributions, and third-party licensing information. Drafted by Claude Code. |

## The order of work

Each step waits for the one before it. The commit order in git is the evidence.

1. **Commit this preparation milestone.** Done: commit `e41db5d7`.
2. **I write my predictions** ([FRICTIONAL.md](FRICTIONAL.md)), **approve and sign the contract** ([CONTRACT.md](CONTRACT.md)), **fill in the expected outcomes of the ten essential tests** ([tests/my-cases/g-expectations.csv](tests/my-cases/g-expectations.csv)), **approve my three test scenarios and review their implementation** ([tests/test_my_gate.py](tests/test_my_gate.py)) and **make my evaluation decisions** ([evaluation/EVALUATION-DESIGN.md](evaluation/EVALUATION-DESIGN.md)), then commit them. **No gate or frontend code is written before this commit.** Done: commit `7c1e2cd2`.
3. I confirm the split sizes and the seed. The blind labeling tool is built and the samples are drawn. The held-out sample is **enriched** using the JS5 agent's earlier outcomes, so it does not represent the natural job distribution ([EVALUATION-DESIGN.md §3.2](evaluation/EVALUATION-DESIGN.md)). **I label it blind and seal the labels before any tuning.** They are unsealed only after the tuning is committed, and only then does this project compute any agent outcome for those postings. *The tools were built on 2026-12-17. I ran the draw on 2026-12-17 (`fa26a07c`) and committed the development labels on 2026-12-18 (`bb84b5d1`). The held-out labels are next.*
4. The reused code is copied and checked. The review cards, the gate (written to my contract), the web UI and the evaluation are built. Claude Code encodes my test cases, and I review each encoding. *The gate, the agent loop and the web UI were built on 2026-12-16 and 2026-12-17; the reuse check and `evaluate.py` on 2026-12-18. The evaluation itself waits for my labels.*
5. One supervised live run (only with my approval), then my review at the gate.
6. The controlled failure, the evaluation on the held-out set, and the packet.
7. The stranger run, the audit, the sign-off, the demo, then the push and the Canvas upload.

### The draw, the labels and the seal: my steps

These follow [EVALUATION-DESIGN.md §3.3](evaluation/EVALUATION-DESIGN.md). Claude Code ran none of them on the real data.

1. **Before the draw:** confirm that I have not previously reviewed or labeled any of the 532 eligible postings (§2). Record in [FRICTIONAL.md](FRICTIONAL.md) that I will not search the JS5 files for a case while labeling (§3.4). Commit.
2. `python3 -B evaluation/build_pool.py` must print 532, with S1 8, S2 187 and S3 337.
3. `python3 -B evaluation/draw_sample.py`: run once. It writes the blind case files into `evaluation/heldout/` and `evaluation/dev/`, and the key maps into `~/info7375-final-sealed/` (outside the repository), with their SHA-256 in `evaluation/`. Commit the four files in `evaluation/`. *Done on 2026-12-17 (`fa26a07c`).*
4. `python3 -B evaluation/label.py --set dev`, then open `http://127.0.0.1:8766/`. Label the 10 development cases and commit `evaluation/dev/labels.csv`. *Done on 2026-12-18 (`bb84b5d1`).*
5. `python3 -B evaluation/label.py --set heldout`. Label the 30 held-out cases. The labels are written to the sealed folder only. *Done on 2026-12-18.*
6. `python3 -B evaluation/seal.py labels`, then commit `evaluation/heldout/labels.sha256`. *Done on 2026-12-18 (`20cccf28`).*
7. **The rewording variants (§5):** write my expected outcome for each development variant in [evaluation/rewording-dev.csv](evaluation/rewording-dev.csv) (I may replace any sentence with my own, with author `yash`), and commit it. Write my 10 held-out variants in `~/info7375-final-sealed/rewording-heldout.csv`, run `python3 -B evaluation/rewording.py seal`, and commit `evaluation/rewording-heldout.sha256`. *Done on 2026-12-18 (`23729089`, `1f582733`).*
8. **The development key map:** copy `~/info7375-final-sealed/dev-key_map.json` to `evaluation/dev/key_map.json`, run `python3 -B evaluation/seal.py check`, and commit it. *Done on 2026-12-18 (`7f35e895`).*
9. Tuning on the development set only, checked with `python3 -B evaluation/evaluate.py --set js5`, `--set dev` and `python3 -B evaluation/rewording.py run --split dev`. Each pattern or rule change is committed and names the development case or variant behind it. *Done on 2026-12-18 (`04610dd0`).*
10. Unsealing, after the tuning commits: copy the held-out key map, the held-out labels and the held-out variants into `evaluation/` (`heldout/key_map.json`, `heldout/labels.csv`, `rewording-heldout.csv`), run `python3 -B evaluation/seal.py check` and `python3 -B evaluation/rewording.py check`, and commit them. *Done on 2026-12-18 (`113243cf`).*
11. `python3 -B evaluation/evaluate.py --set heldout` and `python3 -B evaluation/rewording.py run --split heldout`: once each. They refuse unless the seals match and the files are committed, and they write their results create-only. *Done once on 2026-12-18 ([heldout.json](evaluation/results/heldout.json), [rewording-heldout.json](evaluation/results/rewording-heldout.json)).*

`draw_sample.py` also seals the development key map. That is Claude Code's default, not a rule in the design. §3.3 seals only the held-out key map ([draw_sample.py](evaluation/draw_sample.py) explains why).

## Running it from a fresh clone

**Toolchain:** Python 3.9 or later, standard library only (tested on 3.9.6 and 3.13.5); git 2.25 or later; any web browser. No `pip install`, no API keys and no network access for the offline path.

The sparse clone downloads only this folder, which also shows that the project does not depend on its sibling folders:

```bash
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai
git sparse-checkout set fall-2026/yash-s/final-project
cd fall-2026/yash-s/final-project
python3 -B -m unittest discover -s tests -v
python3 -B wrong_versions.py
python3 -B check_reuse.py
python3 -B agent.py --offline
python3 -B server.py --offline
```

Then open `http://127.0.0.1:8765/` in a browser. Ctrl-C stops the server.

- **The tests:** in a sparse clone, 205 tests run and 8 are skipped, because they read the JS2–JS5 folders, which a sparse clone does not have: `test_agent.py` (`Fixtures`) rebuilds the held-out pool, `test_evaluate.py` (`JS5Set`) reads JS5's 53 cases, and `test_failure_cases.py` (`RealCases`, 6 tests) runs D2–D5. In a full clone, all 213 run. In a sparse clone, `evaluation/failure_cases.py` runs D1 and reports D2–D5 as NOT RUN.
- **`wrong_versions.py`** takes about 20 minutes, because it runs the whole suite once per wrong version.
- **`check_reuse.py`** in the sparse clone above: steps 1–4 run, and step 5 (the sources in git history) says SKIPPED, because a partial clone does not have them. It downloads nothing. In a full clone, `--strict` makes a skipped step fail.
- **The offline path is SIMULATED.** `agent.py --offline` reads the saved listings in [fixtures/listings/](fixtures/listings/), and everything it writes goes under `simulated/`. Every page says SIMULATED, and nothing added there counts as live or reaches the real shortlist ([CONTRACT.md C10.4](CONTRACT.md)).
- **Other commands:** `python3 -B gate_cli.py show --offline` prints the simulated shortlist by status. Pausing: `python3 -B pause.py pause --by "Yash Saraf"` (a reason is optional). Resuming: `python3 -B pause.py resume --by "Yash Saraf" --reason "..."`, where the reason must be at least 20 characters. Both need a name on the approver list (AM12).
- **A live run** (`python3 -B agent.py --live --run-id ID`) is refused unless two things hold: the held-out labels have been unsealed, and `config/live-approval.json` records my approval of that run ID. It has never run.

## Known limitations on 2026-12-18

- **Until 2026-12-18, the review page and the labeling tool refused every form sent from a real browser (fixed).** Both sent their pages with `Referrer-Policy: no-referrer`. Under that policy, a browser sends `Origin: null` with a form POST, and both servers refuse that Origin. The review page answered `bad_origin`; the labeling tool answered "This form did not come from this page." So before the fix, deciding, revoking and pausing worked only through the tests' request handler, not from a browser. The tests missed this because they set the Origin header themselves.
  - **The fix:** both now send `Referrer-Policy: same-origin`. A form's POST carries the page's own Origin, and no referrer goes to another site. The Host, Origin and token checks are unchanged, and `Origin: null` is still refused.
  - **Checked in headless Chrome 159 on SYNTHETIC data.** Before the fix, approving, refusing, revoking and pausing from the review page were all refused, with `Origin: null`. After it, all four were recorded. A pause form carrying the right token but posted from another local port, or from a `data:` page, was still refused with `bad_origin`. The labeling form was refused before its fix and saved after it.
- **The tests model the browser; they do not run one.** `BrowserForms` in `tests/test_pages.py`, and the labeling tests in `tests/test_evaluation_tools.py`, work out the Origin a browser would send from the page's Referrer-Policy, following the rule in the Fetch standard. The real-browser checks above were one-off runs of a scratch script, outside the suite, and only in Chrome. Safari and Firefox were not tried.
- **Nothing has run against the real boards.** The network client (`liveness.live_get`) and `agent.py --live` are written but untested on real responses.
- **AM16 and an existing entry:** issue 16 left open what a refusal or `needs_advice` on a text-unavailable card does to an entry that is already on the shortlist. The code keeps C6.3 and AM9: the refusal removes the entry, `needs_advice` marks it, and neither adds anything. This was Claude Code's reading; I confirmed it on 2026-12-18 ([CONTRACT-ISSUES.md](CONTRACT-ISSUES.md), item 16).
- **One known gap (GAP15):** a second content check at the moment of adding is not observable from outside, so no test catches its removal.
- **A run is not a verification.** A later run can mark an entry `needs_re_review`. Only a live check (`gate_cli.py verify`) can restore an entry to approved.
- **The seal proves integrity, not secrecy.** The draw can be repeated from public files and a public seed, and each blind case shows its URL, which contains the posting ID. Blind labeling depends on my not looking.
- **The reuse check of adapted files is a command, not a test.** The test suite checks the copies and the diffs' sources. It does not compare each adapted file with its diff, because the planted wrong versions are in adapted files. After changing an adapted file, `python3 -B check_reuse.py pin` must be run and the diff reviewed.
- **Label authorship and review:** I personally reviewed all 40 postings and confirmed the final labels and explanations on 2026-12-18. The development label file is unchanged since bb84b5d1, and the held-out labels remain sealed under 20cccf28. The evaluation measures agreement with the finalized labels, not an evaluation independent of AI assistance. All 10 development labels are drop. Claude Code wrote none of the labels.
- **What the held-out evaluation could not show, and what it found.** No held-out or new development posting is labeled keep, so misses on new data could not be measured; only JS5's 53 cases (17 keep) measure misses. The agent proposed all 8 S1 postings, while I labeled 6 needs_advice and 2 drop: it cannot see seniority implied without a year count. It skipped B-28, which I labeled needs_advice. The authorization tuning fitted development wording: 3 of 10 held-out rewording variants agree. I did not tune after seeing the held-out results.
- **D3's HISTORICAL cases do not isolate the location rule.** Three of H09–H12 are also excluded for their role, seniority or experience. A SYNTHETIC check was added (labeled as an addition to §4): the rewording base posting, moved to London, is skipped by the location rule alone.
- **D2's gate part is a constructed scenario.** The postings and the 404 bodies are saved HISTORICAL files, but the board "removing" them, and the approvals, are SYNTHETIC, in a temporary folder.
- **The rewording comparison shows no change yet.** "Before" (JS5's patterns) and "after" (the current patterns) are identical until a pattern change is committed. The tool refuses to run until I write the expected outcomes and commit `evaluation/rewording-dev.csv`.
- **A refused pause attempt is not logged.** It raises an error and changes nothing.
- **T24 is tested on the pages only.** No report exists yet ([tests/my-cases/README.md](tests/my-cases/README.md), Part C).
