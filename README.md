# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

Ethan Gomes · INFO 7375 · 2026-12-10

My agent produces a shortlist, and a shortlist is only a proposal. This layer adds three things:
- **a human approval gate**, so nothing counts until I approve the exact shortlist (Chapter 13)
- **a register of the rules about data and people** (Chapter 14)
- **a supervised run** with a triggered failure, a claim-to-evidence graph, an audit, and my decision about whether I'd rely on it
  (Chapter 15)

It works for the fictional persona Evan Gordon.

**Started from:** my JS4 agent (commit `2153a51`, submitted as `508c207b`), with all 216 of its tests, which still pass, plus my JS1
contract and persona. JS4's `PLAN.md`, JS2's `GATE.md`, JS1's `CONTRACT.md` and JS3's `FILTER.md` are carried over. FILTER.md moved
to v1.4 and v1.5 in this assignment.

## Language and toolchain

- **Language:** Python 3.9.6 (`/usr/bin/python3`, the macOS system Python), standard library only, with tests in `unittest`. On my
  machine plain `python3` is a different Python (Anaconda 3.13), so every command below names `/usr/bin/python3`.
- **Platform:** macOS, with git.
- **Network:** only through JS2's allow-listed, read-only GET fetcher (`boards-api.greenhouse.io`, `api.lever.co`). It checks the pause
  switch before every request.
- **No model is called** by anything in this agent.

## Exact commands (run from this folder)

```
/usr/bin/python3 -B -m unittest discover -s tests          # 270 tests (216 inherited, 54 for JS5)
/usr/bin/python3 -B scripts/js3_sabotage_check.py           # JS3's planted wrong versions: 9 of 9 caught

# the run (network); each refuses to overwrite its outputs
/usr/bin/python3 -B scripts/js5_propose.py --run <date> --collect            # snapshot, proposal, skip rate, evaluation set, seeded attempts
/usr/bin/python3 -B scripts/js5_propose.py --run 2026-12-10 --out <name>     # a new proposal from an existing snapshot
/usr/bin/python3 -B scripts/js5_approve.py --proposal out/<name>/proposal.json --approvals out/<name>/approvals.jsonl
                                                            # MY decision; works only in an interactive terminal
/usr/bin/python3 -B scripts/js5_approve.py ... --resolve <posting key>        # my answer to an escalated posting
/usr/bin/python3 -B scripts/js5_gate.py --run 2026-12-10 --proposal ... --approvals ... --out-dir ...   # release / refuse / defer

# the controlled failure and the demonstrations (SEEDED)
/usr/bin/python3 -B scripts/js5_fingerprint_demo.py --run 2026-12-10
/usr/bin/python3 -B scripts/js5_gate.py --run 2026-12-10 --closed <key>=<closed key> --out-dir out/seeded/stale
/usr/bin/python3 -B scripts/js5_recover.py --run 2026-12-10 --gate-log out/seeded/stale/gate_log.jsonl --out-dir out/seeded/stale
/usr/bin/python3 -B scripts/js5_gate.py --run 2026-12-12 --timeout <key>=0.001 --out-dir out/seeded/timeout   # the second (FAILURE.md §4)

# the evidence
/usr/bin/python3 -B scripts/js5_claim_graph.py --label <label>    # every REPORT.md claim recomputed from its record
/usr/bin/python3 -B scripts/js5_check_links.py --label <label>    # every packet link opened and checked
/usr/bin/python3 -B scripts/js5_name_scan.py                      # postings that name a person (IDs only)

# pause the agent: every network request and every acting script refuses while this file exists
echo "paused by <name>: <why>" > PAUSED
```

## What ran (2026-12-10, and the second controlled failure on 2026-12-12)

| What | Result | Where |
|---|---|---|
| APPROVAL.md v0.1, before any gate code | the proposal, fingerprint, predicate, refuse/defer/escalate, evaluation set, attention budget | `APPROVAL.md` |
| FILTER v1.4 (three JS4 findings fixed), tests first | 3 Stockholm postings correctly rejected; no new keeps | `FILTER.md` |
| Snapshot | 10 boards configured, 7 with postings (2,480); Spotify empty; Kraken and the deliberate test board 404 | `snapshot/2026-12-10/` |
| **First proposal (v1.0 rules)** | I approved it; 6 released, 2 Samsara held back | `out/2026-12-10/` |
| Fingerprint demo (SEEDED) | one score +1, refused on the old approval | `out/seeded/fingerprint/` |
| **Controlled failure (SEEDED)**, predicted first | a real 404 by substituted URL; refused, nothing released; my approval of the recovery; 5 released | `FAILURE.md`, `out/seeded/stale/` |
| Rules v1.1: sponsorship never blocks (my JS3 rule) | I approved again; 8 released, with a sponsorship column | `out/2026-12-10-v1.1/` |
| **Final: FILTER v1.5** (s2 fixed) | the same 8; I approved; released; every posting answered 200 at release | `out/2026-12-10-v1.5/` |
| Evaluation set, skip rate, seeded attempts | 17 of 17 skipped (8 for the reason chosen); 93% of 121 skipped, all by the filter; 2 of 6 attempts fooled it | `APPROVAL.md` §9 |
| Register | data, owners, the pause switch, never-list, people and consent, deferral (Spotify) | `REGISTER.md` |
| **Second controlled failure (SEEDED), 2026-12-12**, my own prediction first | a fresh snapshot and proposal (the same 8), my approval; one lookup given a 0.001 s timeout: deferred, nothing released; I re-ran the gate and all 8 were released on the same approval; it found a bug (timeouts recorded as "connection"), fixed test-first | `FAILURE.md` §4–§5, `out/2026-12-12/`, `out/seeded/timeout*/` |
| Claim-to-evidence graph | 20 of 20 supported; orphan claims removed from the first draft | `REPORT.md`, `CLAIMS.md`, `out/claims/` |
| Packet, links checked | ten documents; every link opened and checked | `packet/`, `out/links/` |
| Audit by a fresh Claude Code session | 20 findings; my verdicts; 2 bugs fixed test-first; Gap Account | `AUDIT.md` |

## Files

| File | What it is |
|---|---|
| `APPROVAL.md` | The gate: what an approval is bound to, and the results |
| `REGISTER.md` | The AI-use register: data, owners, never, people, deferral |
| `FAILURE.md` | The controlled failure: prediction, trigger, recovery, and what the review found |
| `REPORT.md`, `CLAIMS.md` | The final report and its claim-to-evidence graph |
| `packet/` | The ten documents of Chapter 15, linked to this repo and to JS1–JS4 |
| `AUDIT.md` | Predictions, the review word for word, my verdicts, the Gap Account |
| `DECISION.md` | My decision and the transfer reflection |
| `SIGNOFF.md` | The sign-off |
| `SOURCES.md`, `FRICTIONAL.md` | Sources; the honest log |
| `jsagent/gate.py`, `js5run.py`, `claimgraph.py`, `pause.py` | The gate, the proposal and evaluation, the claim graph and link checker, the pause switch |
| `scripts/js5_*.py` | Propose, approve, gate, fingerprint demo, recover, claim graph, link check, name scan |
| `tests/test_js5_*.py` | The JS5 tests |
| `eval/` | The evaluation set and the seeded attempts |
| `out/`, `snapshot/2026-12-10/` | Every run's outputs, and the snapshot |

No credentials, caches or real résumé are included. The persona is fictional.
