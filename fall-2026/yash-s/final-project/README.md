# Final Project — A Job-Search Agent with an Evidence-Bound Human Gate

INFO 7375 · Yash Saraf · Final Project (250 points). Due Sunday 2026-12-20, 23:59 ET (my original target was 2026-12-17).

> **Status on 2026-12-19: the gate, the agent loop, the local review pages, the blind labeling tools, the reuse check, the evaluation, the deliberate failure cases D1–D5 and the rewording tool are built and tested offline. The development and one-time held-out evaluations, the controlled failure, the independent review and its corrections are done, the README's steps were run from a local clone (Claude Code's preflight), and after the push I ran my own clean-clone test from GitHub. No independent stranger run has happened. Nothing has run live, and no real (LIVE) decision has been made through the gate. Still to do: the demo recording, and my sign-off and decision.**
> - **Built and tested:**
>   - **The gate** (built 2026-12-16), with my decisions applied as amendments AM1–AM16 ([CONTRACT.md §15](CONTRACT.md)).
>   - **The agent loop** (`agent.py`).
>   - **The review pages** (`server.py`, `pages.py`, `app.py`).
>   - **The blind labeling tools and the evaluation script** (`evaluation/`).
>   - **The deliberate failure cases D1–D5** (`evaluation/failure_cases.py`) and **the authorization rewording tool** (`evaluation/rewording.py`).
>   - **The reuse check** (`check_reuse.py`).
> - **The tests:** 218 tests: my G01–G10 and Y01–Y03, unchanged, and 205 written by Claude Code. All 218 passed on 2026-12-19 on Python 3.9.6 and 3.13.5 with the network blocked, and 210 ran (8 skipped) in a copy of this folder alone. `wrong_versions.py` plants 109 wrong versions in copies of the project; the saved full run of 2026-12-19 caught all 109, and no known gap remains ([packet/evidence.md §7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)). WV108 (formerly the known gap GAP15) is caught by a test that simulates a delayed add; WV109 came from the preflight below. The saved runs against `3cd00945` (217 tests, 108 of 108) are in [§6](packet/evidence.md#6-saved-re-runs-after-the-audit-corrections).
> - **The reuse check:** `python3 -B check_reuse.py --strict` passed all 44 steps (2026-12-18, and on 2026-12-19 after each re-pinning; saved).
> - **The evaluation:** the sample was drawn on 2026-12-17 (`fa26a07c`); the 10 development labels were committed on 2026-12-18 (`bb84b5d1`) and the 30 held-out labels sealed the same day (`20cccf28`). Their initial preparation involved AI suggestions; I personally reviewed and finalized all 40.
>   - **Development:** 10 of 10 new cases and 53 of 53 JS5 regression cases agree, before and after the tuning. Rewording: 3 of 10, then 10 of 10 after tuning `proposal.py` (`04610dd0`).
>   - **Held-out, once, after unsealing (`113243cf`):** 21 of 30 agree: S1 0 of 8, S2 15 of 16, S3 6 of 6. Wrong keeps: 2 of 8 proposed. Misses: not measurable, because no held-out posting is labeled keep. Reasons with evidence: 30 of 30. The sample is deliberately enriched, so these results do not represent the job boards. Held-out rewording: 3 of 10 after the tuning (2 of 10 with JS5's patterns).
>   - **The deliberate failure cases** ([failure-cases-20261218T070659Z.json](evaluation/results/failure-cases-20261218T070659Z.json); again with the tuned code on 2026-12-19, with the same result for every case: [failure-cases-20261219T091457Z.json](evaluation/results/failure-cases-20261219T091457Z.json)): D1–D4 met their saved checks. D2's "skip" for H01–H08 comes from JS5's recorded liveness, not from agent code. **D5 is not fully met** in my judgment: the three keyword-only postings were skipped with a reason, but the reasons do not explain why the keyword overlap was insufficient, and for H18 the rules found no matching topics or skills ([evaluation/d5-evidence.md](evaluation/d5-evidence.md), [FRICTIONAL.md](FRICTIONAL.md)).
> - **The controlled failure** (2026-12-19, SIMULATED): a one-byte change to a raw posting file after its card was shown. The approval was refused (`card_changed`). The independent check confirmed the change and the restore; my recovery decision was `needs_advice` ([packet/pre-mortem.md](packet/pre-mortem.md)).
> - **The independent review** (2026-12-19): one Claude Opus 5.5 session with read-only tools, run once, after my predictions were committed (`2ca10c63`). It reported 11 findings. My verdicts: 8 genuine, 2 partially genuine, 1 false positive ([packet/audit-note.md](packet/audit-note.md)). The corrections that follow from them are dated in the files they changed (`3cd00945`).
> - **The preflight** (2026-12-19): Claude Code ran this README's steps from a partial, sparse clone of my own repository (not GitHub, because nothing was pushed yet), in an empty environment. It found two problems: `wrong_versions.py` cannot run in a sparse clone, although this README listed it there, and `check_reuse.py` failed in a partial clone instead of skipping step 5. The README now runs `wrong_versions.py` in the full run only, and `check_reuse.py` is fixed ([packet/evidence.md §7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)). It is not a stranger run ([STRANGER-RUN.md](STRANGER-RUN.md)).
> - **After the push** (2026-12-19, commit `a0ceb5c2`): my own clean-clone test from GitHub gave 218 tests, OK (skipped=8), and `check_reuse.py` 27 passed, 0 failed, 17 skipped (the skipped checks did not run). Claude Code ran the rest of the quick path and the full run's setup from GitHub, and rehearsed the demo again, with a recovery step: 20 of 20 ([packet/evidence.md §8](packet/evidence.md#8-after-the-push-checks-of-the-published-commit)). Neither is a stranger run.
> - **What those runs used:** synthetic postings, a fake board, 76 saved public postings from the JS5 run of 2026-12-12 ([fixtures/](fixtures/)), JS5's 53 cases, and the HISTORICAL postings of the evaluation sample. An offline run is **SIMULATED** and says so on every page.

## What it is

A local job-search agent for **Priya Nair, a fictional persona**. It reads public job listings from two job boards, **Anthropic and OpenAI**. It filters them and proposes postings for a shortlist. **It never adds anything to the shortlist by itself.** A person (me) approves, refuses or defers each proposal at a human gate.

Anthropic and OpenAI appear here **only as job boards**, read through their public listing endpoints. The running system calls **no model API**: not Claude, not OpenAI. Claude Code helps me write the code; the agent itself makes no model calls.

### The new part: an evidence-bound human gate

In JS5, an approval was bound to a fingerprint of the whole proposal. That proved *which file* I approved, but not *what I was shown*. In this project, each decision is tied to **the exact review card on my screen**:

- the **SHA-256 of the card's content**: title, company, location, the full posting text, and the agent's outcome, reasons and evidence;
- the **full posting text**, never cut short (JS5's `show` once cut it at 6,000 characters);
- a **reason I write myself**, required for every decision.

If the card changes after I see it, my decision stops counting and the item goes back for review. The rules are in [CONTRACT.md](CONTRACT.md), which I completed and committed (commit `7c1e2cd2`) before any gate code was written. My amendments of 2026-12-17 and 2026-12-18 are at the end of its §15. The questions behind them are in [CONTRACT-ISSUES.md](CONTRACT-ISSUES.md).

**What the gate does not do:** it does not authenticate the person. The approver is a typed name checked against the approver list, and the review page's Host, Origin and token checks stop requests forged by other websites, not a local program. This is a local human-review workflow, not an identity system.

## What changed since my October pitch

- **The pitch:** in October I pitched *actions-docs-qa* ([../final-project-film/](../final-project-film/)). On 2026-11-23 I changed the project to the job-search agent from JS1–JS5, because the pitch was not agentic in the way this brief requires ([../final-project-film-2/](../final-project-film-2/)).
- **The boards:** the film ([../final-project-film-2/SCRIPT.md](../final-project-film-2/SCRIPT.md)) promised three boards: Databricks, Anthropic and OpenAI. **This project uses Anthropic and OpenAI only. I dropped Databricks to save time.**
- **Kept from the film:**
  - a held-out set labeled before any tuning (sealed before tuning; initially prepared with AI assistance and personally reviewed). The film also promised relevant jobs in it; none of the held-out postings ended up labeled keep, so misses on new postings could not be measured;
  - measuring misses, wrong keeps, and whether every decision has a reason;
  - five deliberate failures: a nonexistent board, a removed posting, a non-US job, too much experience, and a keyword-only match;
  - no paid API.

## Scope, and what is built

| Brief requirement | Where it lives | Status on 2026-12-19 |
|---|---|---|
| A loop that observes, decides, acts, records and stops, with exits and a budget | [agent.py](agent.py): one listing per board, at most 14 GETs per run, at most 3 attempts per board | **Built.** Tested offline only. Adapted from JS5 `run_js5.py` and `js5_worker.py`, and JS4 `watcher.py`. With two boards and 3 attempts each, a run makes at most 6 requests, so the budget of 14 cannot run out today |
| Tools with a permission policy enforced in code | [policy.py](policy.py): HTTPS GET to two allow-listed hosts only, no redirects | **Built** (adapted from JS2). The network rules are enforced at run time. The file read and write limits are not: the `Policy` class copied from JS2 is not used; create-only opens and static tests of the source stand in for it |
| Memory or state | Proposals, the card snapshots, decisions, shortlist versions, the gate log, the run timeline. A later run compares contents with the shortlist (C9.3) | **Built.** JS4's shared memory was not carried over ([REUSE-MAP.md](REUSE-MAP.md)) |
| A stop condition that is not "the model said done" | Every board observed; or a pause, a failed board, or the request budget used up (no proposal is made from partial data) | **Built** |
| A human gate bound to what I saw | Review cards with card hashes, full text and my reasons | **Built** to [CONTRACT.md](CONTRACT.md) |
| A local web frontend | Python standard library `http.server`, bound to 127.0.0.1. Pages: the dashboard, each proposal, the review cards, the shortlist, the run timeline, and the evaluation status | **Built** ([server.py](server.py), [pages.py](pages.py), [app.py](app.py)) |
| Evaluation that can say no | Development and held-out sets, blind labels, at least 5 deliberate failure cases, authorization rewording tests | **Done.** Held-out, once: 21 of 30 (S1 0 of 8, S2 15 of 16, S3 6 of 6); misses not measurable (no keep labels); wrong keeps 2 of 8 proposed; rewording 3 of 10. Development: 10 of 10, JS5 53 of 53, rewording 3 → 10 of 10. D1–D4 met their saved checks; D5 not fully met. Results in [evaluation/results/](evaluation/results/) |
| A controlled failure | Predicted first, triggered on purpose, caught by an independent check, recovered with review | **Done** (2026-12-19, SIMULATED): my prediction ([FRICTIONAL.md 5a](FRICTIONAL.md)) and the procedure ([packet/pre-mortem.md](packet/pre-mortem.md)) were committed before the trigger. Refused `card_changed`; recovered; my decision `needs_advice` |
| The packet | The ten documents in [packet/](packet/) | **All ten written.** Claude Code drafted them; the audit note holds my predictions, verdicts and Gap Account. My decision and reflections in the transfer reflection are still to write |
| The three devices | The gate (my contract and tests), the sign-off, the driver's seat | The gate is built. The sign-off is drafted in [SIGNOFF.md](SIGNOFF.md) and the driver's seat in [DRIVERS-SEAT.md](DRIVERS-SEAT.md); my "why", my decision and my signature are not written yet |
| The stranger run, the demo, sources, the log | [STRANGER-RUN.md](STRANGER-RUN.md); a recording of at most 5 minutes, scripted in [DEMO-SCRIPT.md](DEMO-SCRIPT.md) (the MP4 stays out of GitHub); [SOURCES.md](SOURCES.md); [FRICTIONAL.md](FRICTIONAL.md) | SOURCES and my log are written. No independent stranger run; my own clean-clone test from GitHub is recorded. The recording is not made yet; the demo script was rehearsed in a browser |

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
| [packet/](packet/) | The Chapter 15 packet: [brief](packet/brief.md), [data boundary](packet/data-boundary.md), [action-surface map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [pre-mortem](packet/pre-mortem.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md), [audit note](packet/audit-note.md), [transfer reflection](packet/transfer-reflection.md) | Claude Code drafted them on 2026-12-18 and 2026-12-19 and corrected them after the audit. **The decisions, the predictions, the verdicts, the Gap Account and the judgments are mine** |
| [SIGNOFF.md](SIGNOFF.md) | The sign-off | Claude Code drafted it from the records. **My decision and the signature are mine** |
| [DRIVERS-SEAT.md](DRIVERS-SEAT.md) | The driver's seat: what Claude Code did, what I did, and the limits of AI assistance here | Claude Code drafted it from the records. **"Why this part stays mine" is mine** |
| [STRANGER-RUN.md](STRANGER-RUN.md) | The stranger run: the tester's instructions, the record, my own clean-clone test if nobody is available, and Claude Code's preflight | Claude Code wrote the instructions and the template. **The records are mine: my own clean-clone test is recorded; no independent stranger run** |
| [DEMO-SCRIPT.md](DEMO-SCRIPT.md) | The script for the recording (at most five minutes) | Claude Code drafted it and rehearsed it in a browser. **The narration and the recording are mine** |
| [CONTRACT-ISSUES.md](CONTRACT-ISSUES.md) | 16 interpretation questions found while building, my decision on each, and the status of the rules that were not yet implemented | Claude Code wrote it. **Each decision is mine** |
| [tests/test_essential_gate.py](tests/test_essential_gate.py), [tests/gate_test_support.py](tests/gate_test_support.py) | Ten essential gate tests, G01–G10, and their shared support. They read my expected values from my table | Claude Code wrote the scenarios and code. They contain no expected values |
| [tests/my-cases/g-expectations.csv](tests/my-cases/g-expectations.csv) | The table of expected outcomes for G01–G10 | **The 40 expected values are mine** |
| [tests/test_my_gate.py](tests/test_my_gate.py) | My three executable gate tests, Y01–Y03 | **I selected and approved the scenarios and expected outcomes (2026-12-16).** Claude Code wrote the test implementation, at my request |
| [tests/my-cases/README.md](tests/my-cases/README.md), [tests/my-cases/gate-cases.csv](tests/my-cases/gate-cases.csv) | The test guide, the 48-row coverage checklist, and an empty case file | **The cases are mine.** Claude Code writes none |
| [tests/test_gate_regressions.py](tests/test_gate_regressions.py), [tests/regression_support.py](tests/regression_support.py) | 72 regression tests: the amendments (AM16 included), the gaps listed on 2026-12-16, T4, the add-time check under a simulated delay (2026-12-19), the liveness check, and static checks: no sending, login or model API; network calls only in `liveness.py`; only the review page decides or revokes; record files opened create-only | **Written by Claude Code on 2026-12-17 to 2026-12-19. They are not my tests** |
| [tests/test_agent.py](tests/test_agent.py), [tests/test_pages.py](tests/test_pages.py), [tests/test_evaluation_tools.py](tests/test_evaluation_tools.py), [tests/test_evaluate.py](tests/test_evaluate.py), [tests/test_check_reuse.py](tests/test_check_reuse.py), [tests/test_failure_cases.py](tests/test_failure_cases.py), [tests/test_rewording.py](tests/test_rewording.py) | 21 tests of the agent loop, 21 of the review pages, 23 of the labeling tools, 18 of `evaluate.py`, 14 of `check_reuse.py`, 17 of the failure cases, 19 of the rewording tool | **Written by Claude Code on 2026-12-17 to 2026-12-19. They are not my tests** |
| [tests/gate_harness.py](tests/gate_harness.py), [tests/netguard/](tests/netguard/) | The test harness: the real modules with synthetic postings and a fake board; the network guard, copied from JS5 | Claude Code wrote them. They contain no expected values |
| [wrong_versions.py](wrong_versions.py) | 109 planted wrong versions that the tests must catch; no known gap remains. It needs the JS2–JS5 folders (see the full run below) | Claude Code wrote it, adapted from JS5 |
| [check_reuse.py](check_reuse.py), [reuse/](reuse/) | The reuse check: each copy against its source, each adaptation against its source and its full-context diff, and each source against git history. `reuse/PINS.json` holds the pins; `reuse/diffs/` holds the diffs | Claude Code wrote it on 2026-12-18, and fixed its partial-clone check on 2026-12-19 |
| [review_card.py](review_card.py), [gate.py](gate.py), [reasons.py](reasons.py), [liveness.py](liveness.py) | The card and its hash; the gate (decisions, revocation, verification, staleness, and marking changed entries); the reason and approver rules; the liveness check and its saved evidence. Built 2026-12-16, amended 2026-12-17 | Claude Code wrote them, to my contract. I review them |
| [agent.py](agent.py), [proposal.py](proposal.py) | The agent loop (2026-12-17) and the proposal: each posting's outcome (propose, skip or escalate), using the JS3 v1.2 rules unchanged. Authorization patterns were widened on 2026-12-18 for development variants RD01–RD05, RD08 and RD09 only (`04610dd0`) | Claude Code adapted them from JS5. I review them |
| [app.py](app.py), [pages.py](pages.py), [server.py](server.py) | The review page's request handling, the HTML pages, and the local server (2026-12-17) | Claude Code wrote them. I review them |
| [gate_cli.py](gate_cli.py) | Shortlist maintenance from the command line: show, the staleness pass, and one live verification | Claude Code wrote it. I review it |
| [pause.py](pause.py), [policy.py](policy.py), [fingerprint.py](fingerprint.py) | The pause (needs an approver since AM12), the request policy (only its network half is used), the canonical fingerprint | Adapted or copied from JS5 and JS2 ([REUSE-MAP.md](REUSE-MAP.md)) |
| [postings.py](postings.py), [job_filter.py](job_filter.py), [claims.py](claims.py), [rules/](rules/), [persona/](persona/) | Copied byte for byte from JS2, JS3 and JS4 | Copies ([REUSE-MAP.md](REUSE-MAP.md)) |
| [fixtures/](fixtures/) | 76 saved public postings for the offline run, all from outside the held-out pool, and the script that extracted them | Claude Code built them from the JS5 raw files |
| [evaluation/EVALUATION-DESIGN.md](evaluation/EVALUATION-DESIGN.md) | The development and held-out split, and the blind labeling workflow | Claude Code drafted it. **The sizes and the seed are mine.** The labels: see the next row |
| [evaluation/build_pool.py](evaluation/build_pool.py), [draw_sample.py](evaluation/draw_sample.py), [label.py](evaluation/label.py), [seal.py](evaluation/seal.py), [js5_agreement.py](evaluation/js5_agreement.py), [evaluate.py](evaluation/evaluate.py) | The pool (prints counts only), the seeded draw, the blind labeling page, the seal checks, a comparison with JS5's outcomes on the 1,090 excluded postings only, and the evaluation (the agent's outcomes against the saved labels; `--reread` shows a saved result's counts with the denominators corrected on 2026-12-19, without changing the file) | Claude Code wrote them on 2026-12-17 to 2026-12-19. **I ran the draw, the labeling and the seal.** I personally reviewed and finalized all 40 labels. Their initial preparation involved AI suggestions. Claude Code wrote none of them |
| [evaluation/failure_cases.py](evaluation/failure_cases.py), [evaluation/fixtures/](evaluation/fixtures/), [evaluation/d5-evidence.md](evaluation/d5-evidence.md) | The deliberate failure cases D1–D5: each expected outcome, quoted from §4 of the design, against what happens. D1's input is a SYNTHETIC 404 for a made-up board; D2–D5 use JS2–JS5's saved files. D2's gate part runs in a temporary folder with SYNTHETIC test decisions. `d5-evidence.md` holds the evidence for my D5 judgment | Claude Code wrote them on 2026-12-18 and 2026-12-19. **The expected outcomes and the D5 judgment are mine** |
| [evaluation/rewording.py](evaluation/rewording.py), [evaluation/rewording-dev.csv](evaluation/rewording-dev.csv) | The authorization rewording tests: a SYNTHETIC base posting, one inserted sentence per variant, the outcome with JS5's patterns (before) and with the current ones (after), by meaning group; the seal of my held-out variants | Claude Code wrote the tool and the 10 development sentences on 2026-12-18 (author `claude`). **Every expected outcome, and every held-out variant, is mine** |
| [evaluation/results/](evaluation/results/) | Every saved result: development and JS5 before and after the tuning, rewording, the one-time held-out results, D1–D5, and the re-read of the held-out counts | Written by the tools, create-only |
| [independent_check.py](independent_check.py) | The controlled failure's independent check: it recomputes the card's and the raw file's SHA-256 without the gate's code | Claude Code wrote it on 2026-12-18 |
| [simulated/](simulated/) | The controlled failure's SIMULATED records: the run, the card, the gate log, my recovery decision, the checks and the transcript | Written by the agent, the gate and the check; the recovery decision is mine |
| [review/](review/) | The independent review: the runner, the prompt, and the saved response and metadata | Claude Code wrote the runner and the prompt; the response is the reviewer's, saved verbatim |
| [verification/](verification/) | `record.py`, which saves a check's output with its command, commit and date; `check_links.py`, which checks the relative links in the Markdown files; the saved runs of 2026-12-19 (`results/`); the browser scripts as they ran, the preflight scripts and the demo rehearsal (`scripts/`) | Claude Code wrote them on 2026-12-19 |
| [config/approvers.json](config/approvers.json) | The approver list (CONTRACT C1.1): Yash Saraf | From my contract |
| [REUSE-MAP.md](REUSE-MAP.md) | The reuse plan of 2026-12-14, and what was actually copied or adapted | Claude Code drafted it; I check it |
| [SOURCES.md](SOURCES.md) | Sources, reused material, AI contributions and third-party licenses | Claude Code drafted it; I check it |

## The order of work

Each step waits for the one before it. The commit order in git is the evidence.

1. **Commit this preparation milestone.** Done: commit `e41db5d7`.
2. **I write my predictions** ([FRICTIONAL.md](FRICTIONAL.md)), **approve and sign the contract** ([CONTRACT.md](CONTRACT.md)), **fill in the expected outcomes of the ten essential tests** ([tests/my-cases/g-expectations.csv](tests/my-cases/g-expectations.csv)), **approve my three test scenarios and review their implementation** ([tests/test_my_gate.py](tests/test_my_gate.py)) and **make my evaluation decisions** ([evaluation/EVALUATION-DESIGN.md](evaluation/EVALUATION-DESIGN.md)), then commit them. **No gate or frontend code is written before this commit.** Done: commit `7c1e2cd2`.
3. I confirm the split sizes and the seed. The blind labeling tool is built and the samples are drawn. The held-out sample is **enriched** using the JS5 agent's earlier outcomes, so it does not represent the natural job distribution ([EVALUATION-DESIGN.md §3.2](evaluation/EVALUATION-DESIGN.md)). **I label it blind and seal the labels before any tuning.** They are unsealed only after the tuning is committed, and only then does this project compute any agent outcome for those postings. *Done: draw 2026-12-17 (`fa26a07c`); development labels 2026-12-18 (`bb84b5d1`); held-out labels sealed 2026-12-18 (`20cccf28`).*
4. The reused code is copied and checked. The review cards, the gate (written to my contract), the web UI and the evaluation are built. Claude Code encodes my test cases, and I review each encoding. *Done: the gate, the agent loop and the web UI on 2026-12-16 and 2026-12-17; the reuse check and `evaluate.py` on 2026-12-18; tuning (`04610dd0`), unsealing (`113243cf`) and the one-time held-out evaluation on 2026-12-18 (US time).*
5. One supervised live run (only with my approval), then my review at the gate. *Not run.*
6. The controlled failure, the evaluation on the held-out set, and the packet. *Done on 2026-12-18 and 2026-12-19.*
7. The stranger run, the audit, the sign-off, the demo, then the push and the Canvas upload. *The audit is done (2026-12-19), with my verdicts and the corrections that follow from them; Claude Code's preflight of this README is done, and so is my own clean-clone test from GitHub; the rest is to do.*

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

**Toolchain:** Python 3.9 or later, standard library only (tested on 3.9.6 and 3.13.5, on macOS); git 2.25 or later; any web browser. No `pip install`, no API keys and no network access for the offline path.

### The quick path: this folder alone (a few minutes)

The sparse clone downloads only this folder. The agent, the gate, the pages and the tests run without the sibling folders:

```bash
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai
git sparse-checkout set fall-2026/yash-s/final-project
cd fall-2026/yash-s/final-project
python3 -B -m unittest discover -s tests -v
python3 -B check_reuse.py
python3 -B agent.py --offline
python3 -B server.py --offline
```

Then open `http://127.0.0.1:8765/` in a browser. Ctrl-C stops the server. What you should see:

- **The tests:** `Ran 218 tests` and `OK (skipped=8)`. The 8 read the JS2–JS5 folders: `test_agent.py` (`Fixtures`) rebuilds the held-out pool, `test_evaluate.py` (`JS5Set`) reads JS5's 53 cases, and `test_failure_cases.py` (`RealCases`, 6 tests) runs D2–D5.
- **`check_reuse.py`:** `27 passed, 0 failed, 17 skipped`. Steps 1–4 run; step 5 (the sources in git history) says SKIPPED, because a partial clone does not have them. It downloads nothing.
- **`agent.py --offline`:** `FINISHED  run offline-…  requests 2 of 14`, with 76 evaluated, 36 proposed (10 in batch 1), 39 skipped and 1 escalated. Nothing is approved.
- **The page:** a dashboard marked SIMULATED, listing the new proposal and `prop-cf-1` (the controlled failure, kept as a record).

In this clone, `evaluation/failure_cases.py` runs D1 and reports D2–D5 as NOT RUN, and `wrong_versions.py` refuses to start, because its baseline must pass with nothing skipped. Both need the full run below.

(Claude Code ran these steps on 2026-12-19 from a local clone with the same options, and again from GitHub after the push; I ran the clone, the tests and the reuse check from GitHub myself: [packet/evidence.md §7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs), [§8](packet/evidence.md#8-after-the-push-checks-of-the-published-commit), [STRANGER-RUN.md](STRANGER-RUN.md).)

### The full run: with the JS2–JS5 folders (about 25 minutes more)

`wrong_versions.py`, the evaluation and D2–D5 read JS2–JS5's saved files. `wrong_versions.py` refuses to run while any test is skipped. From the folder above:

```bash
cd ../../..
git sparse-checkout add fall-2026/yash-s/js2-loop-tools-diff fall-2026/yash-s/js3-filter-tool-score fall-2026/yash-s/js4-plan-evidence-memory fall-2026/yash-s/js5-gate-register-run
cd fall-2026/yash-s/final-project
python3 -B -m unittest discover -s tests -v
python3 -B wrong_versions.py
python3 -B evaluation/failure_cases.py --print-only
```

What you should see: `Ran 218 tests` and `OK`, with nothing skipped; then, after about 20–25 minutes, `109 of 109 wrong versions caught; 0 of 0 known gaps still open`; and D1–D4 met, with D5 waiting for my judgment. `--print-only` writes nothing. In a full clone (without `--filter`), `python3 -B check_reuse.py --strict` also runs step 5: 44 of 44.

### If something goes wrong

- **`OK (skipped=8)` and `17 skipped` in the quick path are expected.** The skipped tests and checks did not run (they need the JS2–JS5 folders or their git history); they are not passes. The full run below runs them.
- **`wrong_versions.py` stops with "The baseline must pass with nothing skipped":** it was run in the quick path. Run it after adding the JS2–JS5 folders.
- **`git clone` does not know `--sparse` or `--filter`:** git is older than 2.25. Update git, or clone without both options (a full clone, much larger) and `cd` into `fall-2026/yash-s/final-project`.
- **`python3` is not found:** install Python 3.9 or later. On Windows the command may be `py`; Windows is untested.
- **Port 8765 is in use:** `python3 -B server.py --offline --port 8770`, then open `http://127.0.0.1:8770/` (checked on 2026-12-19 in a copy of `a0ceb5c2`).
- **New files under `simulated/` after `agent.py --offline`:** expected; each offline run adds its SIMULATED records there. Delete the clone when you are done.

### Notes

- **The offline path is SIMULATED.** `agent.py --offline` reads the saved listings in [fixtures/listings/](fixtures/listings/), and everything it writes goes under `simulated/`. Every page says SIMULATED, and nothing added there counts as live or reaches the real shortlist ([CONTRACT.md C10.4](CONTRACT.md)).
- **Other commands:** `python3 -B gate_cli.py show --offline` prints the simulated shortlist by status. Pausing: `python3 -B pause.py pause --by "Yash Saraf"` (a reason is optional). Resuming: `python3 -B pause.py resume --by "Yash Saraf" --reason "..."`, where the reason must be at least 20 characters. Both need a name on the approver list (AM12). `python3 -B evaluation/evaluate.py --reread evaluation/results/heldout.json --print-only` prints the held-out counts with the corrected denominators (21 of 30 agreements).
- **A live run** (`python3 -B agent.py --live --run-id ID`) is refused unless two things hold: the held-out labels have been unsealed, and `config/live-approval.json` records my approval of that run ID. It has never run.

## The demo recording

- **The script:** [DEMO-SCRIPT.md](DEMO-SCRIPT.md), at most five minutes. It shows the loop, the tools and their limits, an approval at the gate, a refused changed card, my recovery decision, the controlled failure's record and the held-out results. It was rehearsed on 2026-12-19 in headless Chrome, last on the pushed code with the recovery step: 20 of 20 ([saved output](verification/results/20261219T194505Z-demo-rehearsal-with-recovery.txt)).
- **To reproduce it offline:** run it in a fresh copy, so that the committed SIMULATED records stay unchanged. From the repository's root folder:

```bash
mkdir /tmp/fp-demo
git archive --format=tar HEAD:fall-2026/yash-s/final-project | tar -x -C /tmp/fp-demo
cd /tmp/fp-demo
python3 -B agent.py --offline --run-id demo-1
python3 -B server.py --offline
```

  Then follow DEMO-SCRIPT.md from "The human gate". Afterwards: `rm -rf /tmp/fp-demo`.
- **The recording:** A Brutalist-style OFFLINE / SIMULATED demonstration, created with Claude Code using real project captures, synthetic Kokoro narration and captions. My TA confirmed that generated narration is acceptable. The simulated approvals shown were submitted by a capture script in an isolated scratch copy, not manually by me.
  - Filename: `Saraf_Yash_INFO7375_FinalProject_demo.mp4`
  - Length: `4:20`
  - SHA-256: `bd35d344efd247184fa6f22e1c5a32f7267539c4440d30f51cd32eae19359087`
  - Link: [Watch the demo](https://drive.google.com/file/d/103euAYpAeWYee7km9HAwB799IUkS65dP/view?usp=sharing)

## The stranger run

[STRANGER-RUN.md](STRANGER-RUN.md) holds the instructions for someone who did not help build this and a record for their run. **No independent stranger run has happened.** It records my own clean-clone test from GitHub (2026-12-19, `a0ceb5c2`: the clone, the tests and the reuse check), and summarizes Claude Code's preflight and its checks of the pushed commit. None of these is a stranger run.

## Where the evidence is

- **[packet/evidence.md](packet/evidence.md):** every command and observed result, by kind. §6 holds the saved runs against `3cd00945`; §7 the preflight, its fix and the final saved runs; §8 the checks of the pushed commit from GitHub; §4 my own clean-clone test.
- **[verification/results/](verification/results/):** each saved run, with its command, commit, time and exit code, written create-only by `verification/record.py`. Failed runs are kept.
- **The final saved runs (2026-12-19):** 218 tests on Python 3.9.6 and 3.13.5; 210 run and 8 skipped in a copy of this folder alone; 109 of 109 wrong versions caught; reuse 44 of 44; the demo rehearsal 20 of 20; the documents' links, 631 of 631 hold; no personal data in the 167 files git commits (the last two after the push, [§8](packet/evidence.md#8-after-the-push-checks-of-the-published-commit)).

## Known limitations

- **Until 2026-12-18, the review page and the labeling tool refused every form sent from a real browser (fixed).** Both sent their pages with `Referrer-Policy: no-referrer`. Under that policy, a browser sends `Origin: null` with a form POST, and both servers refuse that Origin. The review page answered `bad_origin`; the labeling tool answered "This form did not come from this page." So before the fix, deciding, revoking and pausing worked only through the tests' request handler, not from a browser. The tests missed this because they set the Origin header themselves.
  - **The fix:** both now send `Referrer-Policy: same-origin`. A form's POST carries the page's own Origin, and no referrer goes to another site. The Host, Origin and token checks are unchanged, and `Origin: null` is still refused.
  - **Checked in headless Chrome 159 on SYNTHETIC data.** Before the fix, approving, refusing, revoking and pausing from the review page were all refused, with `Origin: null`. After it, all four were recorded. A pause form carrying the right token but posted from another local port, or from a `data:` page, was still refused with `bad_origin`. The labeling form was refused before its fix and saved after it.
- **Until 2026-12-19, the sparse clone in this README did not work as written (fixed).** `wrong_versions.py` was listed among the sparse-clone commands, but it refuses to run while tests are skipped; and `check_reuse.py` step 5 failed with `bad object` in a partial clone made by git 2.46, instead of saying SKIPPED, because it recognized only one of git's two marks of a partial clone. Claude Code's preflight found both. The README now runs `wrong_versions.py` in the full run only, and `check_reuse.py` recognizes both marks, with a test and WV109.
- **The tests model the browser; they do not run one.** `BrowserForms` in `tests/test_pages.py`, and the labeling tests in `tests/test_evaluation_tools.py`, work out the Origin a browser would send from the page's Referrer-Policy, following the rule in the Fetch standard. The real-browser checks above were one-off runs of scratch scripts, outside the suite, and only in Chrome; their output was printed, not saved. The scripts are kept as they ran in [verification/scripts/](verification/scripts/). Only the demo rehearsal of 2026-12-19 (an approval and a `card_changed` refusal in headless Chrome) was saved. Safari and Firefox were not tried.
- **Nothing has run against the real boards.** The network client (`liveness.live_get`) and `agent.py --live` are written but untested on real responses.
- **The gate does not authenticate the person.** The approver is a typed name. The Host, Origin and token checks stop requests forged by other websites, not a local program: in the controlled failure, Claude Code sent an approval through headless Chrome under my approver name. Every decision record says `via: review_page` whoever sent it, and a refusal's log line does not store the reason text.
- **The file limits are not enforced at run time.** CONTRACT.md §11 lists what each component may read and write. The network limits are enforced in code; the file limits are not, because the `Policy` class copied from JS2 is not used. Create-only opens and static tests of the source stand in for it.
- **The request budget cannot run out today.** A run allows 14 requests, but two boards at 3 attempts each make at most 6.
- **The add-time check under a real delay.** Every condition is checked again at the moment of adding, but in the real flow adding runs in the same request right after the first check. Until 2026-12-19, no test could see a version that skipped the second check (GAP15). A test now simulates a 25-hour delay and catches it (WV108); no real delay exists to test.
- **The controlled failure's independent check confirms the change, not the refusal.** Its exit code depends only on whether the raw file still matches the card. It reads the refusal from the gate's own log, its "shortlist unchanged" was trivially true, and it does not look at `decisions/`.
- **AM16 and an existing entry:** issue 16 left open what a refusal or `needs_advice` on a text-unavailable card does to an entry that is already on the shortlist. The code keeps C6.3 and AM9: the refusal removes the entry, `needs_advice` marks it, and neither adds anything. This was Claude Code's reading; I confirmed it on 2026-12-18 ([CONTRACT-ISSUES.md](CONTRACT-ISSUES.md), item 16).
- **A run is not a verification.** A later run can mark an entry `needs_re_review`. Only a live check (`gate_cli.py verify`) can restore an entry to approved.
- **The seal proves integrity, not secrecy.** The draw can be repeated from public files and a public seed, and each blind case shows its URL, which contains the posting ID. Blind labeling depends on my not looking.
- **The reuse check of adapted files is a command, not a test.** The test suite checks the copies and the diffs' sources. It does not compare each adapted file with its diff, because the planted wrong versions are in adapted files. After changing an adapted file, `python3 -B check_reuse.py pin` must be run and the diff reviewed.
- **Label authorship and review:** I personally reviewed all 40 postings and confirmed the final labels and explanations on 2026-12-18. Their initial preparation involved AI suggestions. The development label file is unchanged since `bb84b5d1`, and the held-out labels were sealed in `20cccf28` and unsealed unchanged in `113243cf`. The evaluation measures agreement with the finalized labels, not an evaluation independent of AI assistance. All 10 development labels are drop. Claude Code wrote none of the labels.
- **What the held-out evaluation could not show, and what it found.** No held-out or new development posting is labeled keep, so misses on new data could not be measured; only JS5's 53 cases (17 keep) measure misses. The agent proposed all 8 S1 postings, while I labeled 6 needs_advice and 2 drop: it cannot see seniority implied without a year count. It skipped B-28, which I labeled needs_advice. The authorization tuning fitted development wording: 3 of 10 held-out rewording variants agree. I did not tune after seeing the held-out results.
- **The saved held-out file's miss bounds mislead.** `heldout.json` divides misses and wrong keeps by all 30 cases and prints rule-of-three bounds (for example, misses "0 of 30 … up to about 10%"), although no case is labeled keep. The file is kept as computed; since 2026-12-19, `evaluate.py` uses the cases labeled keep and the proposed cases as denominators, and `--reread` shows the saved counts that way.
- **D5 is not fully met.** The keyword-only postings were skipped with a reason and evidence, but the reasons do not explain why the keyword overlap was insufficient, and for H18 the rules found no matching topics or skills.
- **D2 rests partly on JS5's records.** The "skip" for H01–H08 comes from JS5's recorded liveness, so no agent code runs for them. D2's gate part is a constructed scenario: the postings and the 404 bodies are saved HISTORICAL files, but the board "removing" them, and the approvals, are SYNTHETIC, in a temporary folder.
- **D3's HISTORICAL cases do not isolate the location rule.** Three of H09–H12 are also excluded for their role, seniority or experience. A SYNTHETIC check was added (labeled as an addition to §4): the rewording base posting, moved to London, is skipped by the location rule alone.
- **The first D1–D5 report predates the tuning.** It records the pre-tuning `proposal.py`. The saved run with the tuned code (2026-12-19) gives the same result for every case ([packet/evidence.md §6](packet/evidence.md#6-saved-re-runs-after-the-audit-corrections)).
- **No independent stranger run.** Only I (from a GitHub clone) and Claude Code (on my machine) have run the README; nobody who did not help build the project has.
- **Tested on macOS only.** Every run, the preflight included, was on macOS. Windows and Linux are untested; on Windows, `python3` may be called `py`.
- **A refused pause attempt is not logged.** It raises an error and changes nothing.
- **T24 is tested on the pages only.** No report exists yet ([tests/my-cases/README.md](tests/my-cases/README.md), Part C).
