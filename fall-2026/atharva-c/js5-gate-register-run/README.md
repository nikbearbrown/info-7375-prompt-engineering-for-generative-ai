# Job-Search Agent 5: The Gate, the Register, and the Supervised Run

My agent watches three public job boards and proposes a shortlist for a fictional new-grad engineer (Sam Rivera, `examples/persona.example.json`). JS5 treats that shortlist as a **proposal**. It cannot become an approved batch without a person's yes, bound to a fingerprint of the exact batch, inside a 24-hour window, after a fresh recheck of every item (`APPROVAL.md`). `REGISTER.md` holds the rules about data and people. `CONTROLLED_FAILURE.md` covers one live run with a failure triggered on purpose. `packet/` is the ten-document packet, and `SIGNOFF.md` the sign-off.

**The agent never applies, emails, messages or logs in.** Network access is `GET` only, to `boards-api.greenhouse.io` and `api.lever.co` (`agent/policy.py`).

## Starting point

Built from my JS4 (`../js4-plan-evidence-memory/`, commit `30d4891`):

- **Copied unchanged:** `agent/` (all JS4 modules), its 62 tests, `labels/`, `boards.json`, `budget.json`, `plan.json`, memory `state/` (v2), `notes/`, the Nov 23 seed, and the Nov 30 runs in `out/`.
- **Changed in JS5:** `policy.py` (`approved/` writable, `approvals/` not), `run.py` (refuses to start with a `PAUSE` file; passes every earlier run to verify), `verify.py` (v1.4 relisted recount, `--reverify`), and the persona (adds `work_authorization: "not stated"`).
- **New:** `fingerprint.py`, `screen.py`, `propose.py`, `recheck.py`, `gate.py`, `approve.py`, `evalset.py`, `gate_demo.py`, `claimgraph.py`, `linkcheck.py`; `owners.json`; `evalset/`.
- Not used: the Reallocation Engine and Madison. Nothing here writes about me, so there was no résumé source to verify.
- **Commit hashes:** the documents cite the hashes of my local repository. On GitHub the commits were copied with `git cherry-pick -x`, so their hashes differ; [`COMMIT_MAP.md`](COMMIT_MAP.md) maps each local hash to its GitHub commit.

## Toolchain

- Python 3.12.7, standard library only (no third-party packages)
- `unittest` on macOS (Darwin 27.2)
- Claude Code desktop (Opus 5.5) for drafting, code and the reviewer subagent (`SOURCES.md`)

## Commands

Run from inside `fall-2026/atharva-c/js5-gate-register-run`:

```bash
python3 -m unittest discover -s tests -t .
python3 -m agent.plan_check
python3 -m agent.run
python3 -m agent.propose out/<run>
python3 -m agent.gate out/<run> --batch 1 --recheck
python3 -m agent.approve out/<run> --batch 1 --approver atharva
python3 -m agent.gate out/<run> --batch 1
python3 -m agent.verify out/run-20261207-045410Z --reverify
python3 -m agent.evalset
python3 -m agent.gate_demo
python3 -m agent.claimgraph
python3 -m agent.linkcheck
```

What each one does, in order:

1. The tests.
2. The JS4 plan check.
3. A **live** run: 3 board GETs and up to 20 liveness GETs. It writes `out/run-<UTC>/` and a new memory version.
4. Builds the proposal (no network).
5. Rechecks batch 1 (≤ 8 GETs) and decides.
6. **The human step:** read each item, type the fingerprint, approve or reject.
7. Decides with that approval.
8. Re-verifies the Dec 7 run with verify v1.4.
9. The evaluation set (no network).
10. The **seeded** fingerprint demo (no network).
11. The claim-to-evidence graph.
12. The link check.

To pause the agent, create a file named `PAUSE` in this folder. The run and the gate both refuse while it exists. Re-running `agent.run` writes new memory and notes versions, so to reproduce from scratch, check out the commit first. A live run's numbers will differ from mine.

## What ran (UTC)

| When | What | Result | Record |
| :--- | :--- | :--- | :--- |
| Dec 6–7 | 31 gate tests committed before the gate code | failing on import, then 31/31 | `3ef9edf` → `d44f6b1` |
| Dec 7 | Evaluation set, 85 should-skip postings (no network) | JS4 pipeline 79 skipped, with gate 82 | `out/evalset/report.md` |
| Dec 7 | Seeded fingerprint demo | approved → one planted edit → `REFUSED`, names the posting | `out/gate-demo/demo.md` |
| Dec 7 | Controlled-failure prediction committed | — | `9db43ff` |
| 04:54:10 | **Live** run | 422 postings; verify **WITHHELD** (relisted gap) | `out/run-20261207-045410Z/` |
| 04:54:57–04:55:03 | Proposal (18 in 3 batches, 2 escalated), control recheck, gate | 8/8 live, unchanged; `REFUSED` (P8) | same folder |
| 04:55:15–45 | **Trigger:** Nov 30 list + simulated old yes | `REFUSED`: expiry; on today's list P2/P3/P4/P5 | `CONTROLLED_FAILURE.md` |
| Dec 7 | verify v1.4 (tests first), re-verification | 151/151; batch 1 → `DEFERRED` (awaited my review) | `40d7375` → `1b27160` |
| Dec 7 | Claim graph, orphan removed; packet; link check | 19/19 supported; links checked | `CLAIM_GRAPH.md`, `out/linkcheck.txt` |
| Dec 7 | Claude reviewer subagent (fresh context) | 9 findings | `review/`, `AUDIT_NOTE.md` |
| 05:56:59–05:57:41 | **My real approval** of batch 1 (`agent.approve`, 8/8 reviewed, about 25 min, estimated), then the gate | `APPROVED` (v1.2) → `approved/480573eeaf24….json` | `76aff54` |
| Dec 11 | My finding-4 prediction committed, then the trigger I ran (simulated approval and clock, no network): same batch, only `--persona` differs | run A `ESCALATED` (P10), run B `DEFERRED` (P10 gone) | `ff018a1` → `bf37643`, `CONTROLLED_FAILURE.md` |
| Dec 11 | My rulings on the 9 findings; my decision (narrow) and transfer reflection; my re-run of tests, claim graph and link check | all 9 genuine; tests OK, 19/19 claims, 87/87 links | `cea3231`, `ce7992d`, `051915d` |

## Requirement map

| Requirement | Where |
| :--- | :--- |
| Gate: proposal, predicate, fingerprint, refuse/defer/escalate, evaluation set, skip rate, attention budget | `APPROVAL.md`; `agent/gate.py`, `propose.py`, `fingerprint.py`, `screen.py`, `recheck.py`, `approve.py`; `tests/test_gate.py` |
| Register | `REGISTER.md`, `owners.json` |
| Controlled failure | `CONTROLLED_FAILURE.md`; `out/controlled-failure/`; the `gate-decisions.jsonl` files |
| Claim-to-evidence graph | `CLAIM_GRAPH.md`, `evidence/claims.json`, `agent/claimgraph.py` |
| Ten-document packet | `packet/` (index: `packet/README.md`) |
| Audit note and Gap Account | `AUDIT_NOTE.md`, `review/` |
| Decision and transfer reflection | `packet/10-transfer-reflection.md` |
| Sign-off | `SIGNOFF.md` |
| Sources, friction log | `SOURCES.md`, `FRICTIONAL.md` |
