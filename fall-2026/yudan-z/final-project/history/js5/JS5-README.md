# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-13

## Executive summary

This builds on JS4 (GitHub `737cc90`) and adds three things:
- **an approval gate** between the agent's shortlist and anyone acting on it;
- **a register** of data, owners, the never-list and the people involved;
- **one supervised live run**, with a controlled failure and an outside review.

**What happened today**
- The agent evaluated 1,426 live postings and skipped 90.6% of them.
- It proposed 10. **I refused the proposal**: 3 of the 10 were wrong for Mira, including one that was live but already closed to applications.
- A failure I predicted in writing was triggered on purpose and refused by the gate.
- A separate Claude session reviewed the documents and found 26 problems. I judged 22 of them genuine, and 4 were fixed in code.

**My decision for my own use is: narrow** (`DECISION.md`).

Mira is a **fictional persona** (`persona/resume.json`). No real résumé, contact or tracker is in this folder.

| Read | For |
|---|---|
| `APPROVAL.md` | the gate: proposal, predicate, fingerprint, refusal/deferral/escalation, attention budget, evaluation set (written before the code) |
| `REGISTER.md` | data, owners, never-list, people and consent, the deferral case |
| `FAILURE.md` | the controlled failure: predicted (before the code), triggered, caught, recovered |
| `EVAL.md` | skip rate; what fooled the agent |
| `REPORT.md`, `CLAIMS.md` | the final report and its claim-to-evidence graph |
| `packet/01…10` | the ten Chapter-15 documents, linking to everything above and to JS3/JS4 |
| `AUDIT-NOTE.md` | prediction, the review, my judgement of each finding, the Gap Account |
| `DECISION.md` | narrow, and the transfer reflection |
| `FRICTIONAL.md`, `SOURCES.md` | what went wrong; data, code, and what Claude contributed |
| `JS4-*.md`, `PLAN.md`, `EVIDENCE.md`, `PREMORTEM.md`, `WORKERS.md`; `JS3-*.md`, `FILTER.md`, … | earlier assignments, unchanged |

## Language and toolchain

- **Python 3.14.2**, standard library only. Windows 11.
- **Claude Code CLI 2.1.314**, model `claude-opus-5-5`, used once in this assignment for the document review (`claude -p --tools "" --output-format json`).
- Git. Environment variables: `PYTHONUTF8=1`, `PYTHONDONTWRITEBYTECODE=1`.

## Exact commands (run from this folder)

```
python -m unittest discover -s tests                                   # 155 tests
python -m agent.js4 --run day3-live-20261213 --mode live               # live fetch, memory v2 -> v3 (network)
python -m agent.gate propose --run day3-live-20261213                  # proposal.json, up to 15 lookups (network)
python -m agent.evalset                                                # evaluation set (network: lookups)
python -m agent.gate propose --run day3-live-20261213 --from-memory runs/state/history/memory-v2.json --seed-dead greenhouse/databricks/6866549002 --out proposal-from-memory.json
python -m agent.gate check --proposal runs/day3-live-20261213/proposal-from-memory.json --recheck   # the controlled failure
python -m agent.gate decide --proposal runs/day3-live-20261213/proposal.json --as yudan --decision refuse --confirm a5243cb60dc5 --note "..."   # run by me
python -m agent.gate check --proposal runs/day3-live-20261213/proposal.json
python -m agent.claimcheck                                             # writes CLAIMS.md
python -m agent.linkcheck                                              # checks every packet link
python runs/audit/verify_findings.py                                   # tests the reviewer's findings on copies (offline)
```

Running the network commands again fetches again and writes **memory v4**. It does not replay my run.

## What ran, and when (2026-12-13; UTC, EST = UTC − 5)

| UTC | What | Result | Where |
|---|---|---|---|
| 20:45 | APPROVAL.md, FAILURE.md §1–3 committed, before any gate code | — | `89f7d2d` |
| 20:47:45 | gate code and tests committed, before any JS5 run | — | `81dce39` |
| 20:47:46 | live fetch (JS4 agent) | 1,426 listed; memory v3 | `runs/day3-live-20261213/`, `runs/terminal/day3-summary.md` |
| 20:48 | `gate propose` | 10 proposed, 1,292 skipped, 124 queued; 8 lookups | `proposal.json`, `runs/terminal/day3-propose.txt` |
| 20:49 | evaluation set | 15 of 17 caught | `runs/eval/`, `runs/terminal/eval.txt` |
| 20:49:39–49 | controlled failure | REFUSED; seeded posting 404 | `runs/terminal/controlled-failure.txt` |
| 21:02:34 | **my decision: refuse** (I ran the command) | REFUSED | `runs/approvals/` |
| 21:03 | fingerprint demo on a copy | REFUSED (P1) | `runs/terminal/fingerprint-demo.txt` |
| 21:06:57 | review by a separate Claude session | 26 findings | `review/js5-review-*` |
| 21:2x | findings tested on copies; 4 fixes | before/after | `runs/audit/` |

## Sign-off — Job-Search Agent 5

**Checked** (properties, and the tests that show them):

| Property | Tests and runs |
|---|---|
| an approval is bound to the exact proposal | `test_approval_bound_to_fingerprint`, `test_changed_posting_text_changes_fingerprint`; `runs/terminal/fingerprint-demo.txt` |
| only a listed approver, with the fingerprint typed back | `test_wrong_confirm_writes_nothing`, `test_agent_cannot_approve` |
| expiry, revocation, refuse/defer/escalate | `test_expired`, `test_revoked`, `test_finding10_revoke_by_prefix`, `test_refuse_defer_escalate`, `test_no_decision_is_deferred` |
| dead, foreign or excluded postings never reach a proposal | `test_dead_posting_is_skipped_not_proposed`, `test_location_and_citizenship_skipped`, `test_memory_proposal_is_refused`; the controlled failure; the evaluation set |
| an approval forces a fresh liveness check | `test_recheck_catches_posting_that_died_after_approval`, `test_finding2_approval_forces_recheck` |
| escalation | `test_escalation_rules`, `test_opt_inside_a_word_is_not_escalated`, `test_finding22_auth_words` |
| attention budget | `test_attention_budget_and_queue` |
| report numbers and packet links | `agent/claimcheck.py` (12 claims supported, 2 removed), `agent/linkcheck.py` (48 links, 0 bad) |

**How:** with Claude's help, in these parts:
- Claude wrote the gate, the tests, the evaluation set and the checkers. It ran every command except my decision.
- **By hand:** I reviewed the 10-item proposal, mainly through a table of facts Claude extracted from the postings, and recorded the refusal myself. I judged each of the 26 review findings from evidence Claude produced on copies.
- **By recomputation:** every number in REPORT is recomputed from the run's files (CLAIMS.md), and every packet link is opened and checked (linkcheck).
- **No test was written by me before reading Claude's code.**
- **What I did myself after the run:** I re-ran the test suite on 2026-12-13 (155 tests, OK), and read `runs/terminal/controlled-failure.txt` and `runs/terminal/fingerprint-demo.txt`.

**Cleared by:**

| Gate | Cleared by | Outcome |
|---|---|---|
| APPROVAL.md and FAILURE.md before the code | commit order (`89f7d2d` before `81dce39`) | — |
| the proposal (`a5243cb6`) | **me**, 21:02:34 UTC | **refused** |
| the controlled failure | the gate (P4, P6, lookup 404) | refused |
| the document review | a separate Claude session, then **me** (judgements) | 22 genuine, 1 partly, 3 false positive |
| which review findings to fix now | **me** (2, 10, 18, 22) | fixed and tested |

**Not checked:**
1. **Who typed the decision.** Any process at my keyboard can record `--as yudan` (AUDIT-NOTE #1). Claude did so on a copy.
2. **Whether a posting changed on the board after the proposal.** The recheck reads only the status code, not the text (#3).
3. **Whether an application is still open.** Item 9 returned 200 but had closed. There is no deadline rule.
4. **Ashby postings' liveness**, beyond being in the day's listing.
5. **Claims, score and escalation in the fingerprint** (#4).
6. **Work-authorisation meaning.** Whether "currently legally authorized to work" or an export-control clause excludes Mira; that needs the international student office.
7. **The JS4 code's writes** do not go through the policy's write check (JS4 R7).

**Not claiming:**
- that the agent finds jobs Mira should apply to: today 3 of its 10 were wrong, and I missed 2 escalations;
- that the gate's rules did much today: 1 of 1,292 skips was theirs alone;
- that the evaluation set is hard: its 12 real cases were easy, and 2 of 5 fixtures beat it;
- that the review was independent of the author: the same model wrote and reviewed;
- that the lookup was independent of the listing: same vendor, same code.

**Signed:** Yudan Zhou, 2026-12-13 — with the limits stated above, above all that I reviewed the proposal mainly through Claude's extracted table (AUDIT-NOTE #13) and that the approver identity is not enforced (Not checked 1).

## Driver's seat

| Decision | Who | Why it stays there |
|---|---|---|
| continue from JS4; live data; a Claude reviewer; no Madison | me | scope choices |
| approving or refusing a proposal | **me**, by running `decide` myself | the gate's whole point; Claude is refused by name (but see Not checked 1) |
| judging each review finding; which to fix | me, from evidence Claude produced | the reviewer and the author are the same model |
| what to escalate, and to whom | the rule proposes; **a person decides** | the agent cannot know immigration rules |
| ship / narrow / defer / stop | me | it is my job search |
| code, tests, evaluation set, documents' first drafts, running commands | Claude | see SOURCES.md |
| applying, e-mailing, messaging, logging in | nobody | never-list |

## What is not in the upload

- Raw board responses (`runs/*/evidence/`, `runs/replay-source/*.json`): not committed. Their hashes are in the traces.
- The GitHub folder leaves out the largest run files (`worker-*.json` and memory history files); `runs/LARGE-FILES.md` lists them. They are in the Canvas zip.
- No caches, credentials or real résumé.
