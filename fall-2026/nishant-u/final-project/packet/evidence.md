# evidence — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. Each item says
what kind of evidence it is. The claim-level map is [CLAIMS.md](../CLAIMS.md#the-graph). JS4's
claim-to-check design is [EVIDENCE-MATRIX.md](../EVIDENCE-MATRIX.md#evidence-matrix--job-search-agent-4-chapter-11).

## Kinds of evidence in this project
| Kind | Example here | What it can show |
|---|---|---|
| Code inspection | `agent4/policy.py` `ALLOWED`; `agent5/gate.py` `check` | what the code would do |
| Deterministic fixture output | the unittest suite (constructed 2099 fixtures) | that the code does it on those inputs |
| Model output | None in the agent's runtime path; the agent calls no model. **But:** Claude drafted FINAL-REPORT, CLAIMS, EVALUATION, the CONTROLLED-FAILURE Results and every packet page; Claude ran `propose`, `evaluate`, the tests, the offline rebuild, the link check, the B8 check and the D4 demo; and the audit review is model output ([audit-note.md](audit-note.md#reviewer-and-what-they-looked-at)). | what Claude wrote or ran, which Nishant U must check |
| Human observation | Nishant U's terminal output of `apply` d-01, reported in [CONTROLLED-FAILURE](../CONTROLLED-FAILURE.md#results-written-after-the-trigger) | what was printed, as reported |
| External product behavior | live board responses in `runs/2026-12-12-r7-live/W-*/raw/` | what the boards returned at 15:31Z on 2026-12-12 |

## Commands and observed results
| Command | Run by, when | Observed |
|---|---|---|
| `python -m unittest discover -s tests -t .` | Claude, 2026-12-12, Python 3.12, Windows 11 | `Ran 464 tests`, `OK (skipped=1)`. The skip is JS2's real-symlink case on Windows. |
| `python -m agent5 evaluate --keys … --cases runs/2026-12-12-eval/E5-CONSTRUCTED.candidates.json` | Claude, offline | 7 of 12 skipped ([EVALUATION: "7 skips of 12"](../EVALUATION.md#skip-rate)); results in `runs/2026-12-12-eval/results.json` |
| `python -m agent5 propose --run-id 2026-11-29-r6-live` (twice) | Claude, 15:13Z and 15:26Z | proposal `c89a63d6a944` (its batch included faire:8623235002 as entry 8: EVALUATION's "today's first review batch"); after the refusal, proposal `e278d802d205`, without it |
| `python -m agent5 refuse … --entries greenhouse:faire:8623235002` | Nishant U, 15:21:59Z | `approved/outcomes.jsonl` line 1 (before `--by` existed, so no `decided_by`) |
| `python -m agent5 approve` d-2026-12-12-01 on `e278d802` | Nishant U, recorded 15:30:29Z | `approved/decisions/d-2026-12-12-01.json`: the batch CONTROLLED-FAILURE calls "today's first review batch" |
| `python -m agent5 run --live --run-id 2026-12-12-r7-live` | Nishant U, own Git Bash | memory v6 → v8, exit `incomplete`, 57 unchecked (`runs/2026-12-12-r7-live/report.md`) |
| `python -m agent5 apply --decision d-2026-12-12-01` | Nishant U | refused, reasons `["fingerprint"]` ([CONTROLLED-FAILURE: "refused by the gate"](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)) |
| offline rebuild of the d-01 batch from memory v8 | Claude | same fresh fingerprint `d0279f09…` ([CONTROLLED-FAILURE: "gives the same fresh fingerprint"](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)) |
| `python -m agent5 propose --run-id 2026-12-12-r7-live` | Claude | proposal `f915046f2508`, 22 entries, 1 excluded |
| `approve` d-2026-12-12-02, then `apply` | Nishant U | `approved/d-2026-12-12-02.md`, 15:40:25Z |
| `python -m agent5.linkcheck packet --root . --out packet/LINK-CHECK.md` | Claude | [LINK-CHECK.md](LINK-CHECK.md) |
| `python -m agent5 revoke --decision-id d-2026-12-12-01` | Nishant U, 16:16:16Z | `approved/outcomes.jsonl`, outcome `revoke` |
| `python runs/2026-12-12-eval/authorization_check.py` | Claude | 22 of 22 entries of f915046f checked, 0 restrictions (`runs/2026-12-12-eval/authorization-check-f915046f.json`) |
| `python runs/2026-12-12-d4-sandbox/demo.py` | Claude | sandbox: control 77cf7f64…; one title edited → 6741485e…; apply refused `["fingerprint"]` (`runs/2026-12-12-d4-sandbox/output.json`) |

The test count includes the 9 apply-log tests and the 21 link-checker tests added on 2026-12-12.

## Byte-level checks
The r7 list bodies in git hash to the sha256 recorded in their meta files (f1f2d702…, b1ca6f61…,
3aff09c5…), thanks to the `-text` rule in `.gitattributes`. The evaluation files match the hashes
recorded in [EVALUATION](../EVALUATION.md#what-ran).

## Where checks agree but share a source
Pay and sponsorship checks read the same text as their producers
([EVIDENCE-MATRIX: "LIMIT:"](../EVIDENCE-MATRIX.md#evidence-matrix--job-search-agent-4-chapter-11)).
Agreement there is weaker than the per-job liveness check, which asks a different endpoint.

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **A13.** Before: "Model output: none in the JS4/JS5 path." That is true of the agent's runtime only, not of this packet.
- **C1.** Added the r6 proposals, the refusal and the d-01 approval, and said which batch each document means by "first review batch". Also added the revoke, the B8 record and the D4 demo.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

Commands and observed results in the final project (run by Claude Code unless stated):

| Command | When | Observed |
|---|---|---|
| `python -m heldout.capture --capture C1/C2 … --live` | 2026-12-17 23:46:51–53Z | 5 GETs, all 200, no retries ([heldout/LOG.md](../heldout/LOG.md)) |
| `python -m heldout.kit check` | after Nishant U's labels | 20 of 20 labelled, all "not fit"; labels committed by Nishant U as `37d9ce5c` |
| `python runs/2026-12-17-deliberate/run_cases.py` | 2026-12-18T00:44:04Z | 7 of 10 as expected (`runs/2026-12-17-deliberate/results.json`) |
| `python -m heldout.evaluate_final --guess 2 --labels-commit 37d9ce5c` | 2026-12-18T00:48:45Z, once | 20 of 20 agree; skip × not fit = 20 ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)) |
| controlled-failure dry run in a temporary copy (SIMULATED approval and replay) | 2026-12-18 | refused `recheck_gone` after the whitespace fix; before it, a false `changed: title` ([CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md)) |
| `python -m agent5 apply --decision d-2026-12-17-01 --live` | Nishant U, 2026-12-18T04:46:21Z | **approved**: 2 live GETs, both 200, `same` (`runs/2026-12-18-controlled-failure/apply-live.txt`, `approved/outcomes.jsonl`) |
| SIMULATED fallback and recovery in the snapshot | Claude Code, 2026-12-18 04:49–04:59Z; decisions by Nishant U | refused `recheck_gone` on a SIMULATED 404 (instacart 7793089, Nishant U's choice); recovery approved on a nothing-gone replay ([LABEL.md](../runs/2026-12-18-controlled-failure-SIMULATED/LABEL.md)) |
| `python -m unittest discover -s tests -t .` | 2026-12-18, at commit `e7076fd7`, in a clean clone | `Ran 610 tests`, `OK (skipped=1)` (the JS2 real-symlink case on Windows) |
| `python -m agent5.linkcheck packet --root .` | 2026-12-18, at commit `e7076fd7`, in a clean clone | 193 links, 193 ok, 0 broken; [LINK-CHECK.md](LINK-CHECK.md) is the working-copy run of the same day |
| clean clone and README commands | 2026-12-18, at `824aaa5a` and again at `e7076fd7` | [STRANGER-RUN.md](../STRANGER-RUN.md) |
| fresh read-only review, `claude -p --tools ""` | 2026-12-18 05:08–05:12Z, input committed at `b2ab7d50` | 41 findings, session `f98c7f18-…` ([review-final/README.md](review-final/README.md)); verdicts Nishant U's ([audit-note.md](audit-note.md#final-project-audit-2026-12-18)) |
| A3/D1 checks | 2026-12-18, at `7c7484e8` | [runs/2026-12-18-audit-checks/output.txt](../runs/2026-12-18-audit-checks/output.txt) |

*(Revised 2026-12-18, final audit D4, Nishant U's verdict: genuine, revise. Before: the test row said "`Ran 600 tests`" and the link row "183 links, 183 ok, 0 broken", with no commit hash.)*

- **Kinds.** Model output: Claude Code wrote the final-project code, tests and drafts, and ran the commands
  above. The agent's runtime still calls no model. Human: Nishant U wrote CONTRACT-FINAL.md, RUBRIC.md and the
  20 labels. External: the 2026-12-17 board responses.
- **What the held-out result can show:** wrong keeps only. Genuine fits appear only as development and known
  cases, never as held-out evidence ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)).
