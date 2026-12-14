# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

Varnika M · INFO 7375, Fall 2026 · 2026-12-13

My agent (JS2's loop, JS3's filter, JS4's checks) makes a shortlist of job postings for a fictional candidate, Aarav Patel.
**A shortlist is a proposal.** JS5 adds:

- **The gate** ([APPROVAL.md](APPROVAL.md), written before the gate code, plus `js5/gate.py`). My yes is bound to a fingerprint of
  the exact proposal, with a 24-hour expiry. I can approve, refuse, defer or escalate. A live re-check after my decision must
  pass before anything is written.
- **The register** ([REGISTER.md](REGISTER.md)): data, owners, the never-list, people and consent, and a deferral case.
- **The supervised run** of 2026-12-13:
  - three live fetches;
  - my decisions at my terminal;
  - an evaluation set that tried to embarrass the proposal ([eval/RESULTS.md](eval/RESULTS.md));
  - a controlled failure, predicted by me and triggered on purpose ([controlled-failure/](controlled-failure/README.md));
  - a claim-to-evidence graph ([CLAIMS.md](CLAIMS.md));
  - the ten-document packet ([packet/](packet/01-brief.md)).

What went wrong while building is in [FINDINGS.md](FINDINGS.md). Who did what is in [SOURCES.md](SOURCES.md). My log is
in [FRICTIONAL.md](FRICTIONAL.md).

## Language, toolchain, commands

| What | Version | Needed for |
|---|---|---|
| Python, standard library only | 3.9+ (run on 3.9.6, macOS) | everything |
| Network | the three allow-listed board APIs (HTTPS GET) | only the live fetches |
| A real terminal (TTY) | — | only `gate decide`, `gate revoke`, `gate resume` (A1) |
| Claude Code CLI (`claude`), logged in | 2.1.283 | only the read-only review (packet 09) |

**Offline, from a fresh clone** (they read the saved bodies, so they reproduce the record):

```bash
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/varnika-m/js5-gate-register-run

python3 -m unittest tests.test_gate -v                          # 16 tests, a constructed world in a temp folder
python3 -m js5.claims_check                                     # recomputes the 17 claims of CLAIMS.md from the records
python3 -m js5.links                                            # every relative link in the folder points to a real file
python3 -m js5.recheck 2026-12-14T004551Z 2026-12-14T012158Z    # the independent re-check against saved fetch 3
python3 -m js5.gate status 2026-12-14T004551Z                   # fingerprint now vs stored; the decision bound to it
python3 -m js5.gate show 2026-12-14T004551Z                     # the review sheet I read before deciding
```

**Live commands, as they were run on 2026-12-13.** Each live fetch was approved by me in chat first.
`decide` was typed by me at my own terminal.

```bash
python3 -m agent.loop --note "..."                               # a live fetch (JS2's loop, copied byte for byte)
python3 -m js5.propose RUN                                       # the proposal: batch of 10, queue, fingerprint; never rewritten
python3 -m js5.evalset RUN                                       # the evaluation set and skip rate
python3 -m js5.gate decide RUN [--previous DECISION]             # me, at a terminal
python3 -m js5.gate apply RUN --recheck LATER_RUN                # A2-A9; writes approved/apply-later-RUN.json once, or nothing
python3 -m js5.seed remove|recovery ...                          # the controlled failure (SEEDED)
```

## What ran (2026-12-13, Eastern)

| Time | What | Result | Record |
|---|---|---|---|
| 19:45:42 | APPROVAL.md, before any gate code | budget 10, expiry 24 h, A1–A9 | `c344c2b1` |
| 19:45:51 | **live fetch 1** (approved): 4 requests, 3.0 s | 718 + 309 + 30 = **1,057** postings; the deliberately missing board 404, as in JS2 | `jobs/runs/2026-12-14T004551Z.*` |
| 19:51:22 | proposal | filter kept 56, **skip rate 94.7%**; 44 shortlisted (all Palantir); **10 in review, 34 queued**; 7 of 10 flagged | [runs/2026-12-14T004551Z/](runs/2026-12-14T004551Z/review-sheet.md) |
| 19:53 | evaluation set | **25 of 25** real must-skip skipped; 7 of them only by the flag; 5 of 7 CONSTRUCTED fool attempts got through, as Claude Code predicted from reading the code | [eval/RESULTS.md](eval/RESULTS.md) |
| 20:02:01 | **my controlled-failure prediction**, before the trigger | — | `bc3bc13d` |
| 20:12:37 | **my decision** at my terminal | **3 approve, 7 escalate** | [decision](runs/2026-12-14T004551Z/decision-f7fa1cc0f5c7.json) |
| 20:13:39 | **live fetch 2** (approved): 4 requests, 4.8 s; re-check | all 10 unchanged | `runs/…/recheck-2026-12-14T011339Z.json` |
| 20:14 | **controlled failure (SEEDED)**: approved posting 3 removed from a copy of fetch 2 | old approval **refused on A7 (GONE)**, nothing written; the old yes cannot ride on the recovery proposal (A2) | [controlled-failure/](controlled-failure/README.md) |
| 20:21:30 | **my reviewed recovery decision** | 2 approve, 7 escalate, bound to `dcf10c20` | recovery decision |
| 20:21:58 | **live fetch 3** (approved): 4 requests, 2.9 s | — | `jobs/runs/2026-12-14T012158Z.*` |
| 20:22:01 | apply recovery (SEEDED) · **apply my real approval** · replay | SEEDED list (2) · **[approved/apply-later-2026-12-14T004551Z.json](approved/apply-later-2026-12-14T004551Z.json) (3)** · replay refused A9 | [gate-evidence/](gate-evidence/) |
| 20:22:11 | one posting changed in a copy of the real proposal | refused A2 | `gate-evidence/3-…` |

Network, in total: 3 fetches × 4 GET requests = 12 requests: 9 to the three allow-listed boards and 3 to JS2's deliberately missing board (404). APPROVAL.md said one fetch; it was amended in the open (v1.2, review finding 5).
No Claude call was made by the agent. The review call is listed in SOURCES.md.

## What is in this folder

| Path | What it is |
|---|---|
| `APPROVAL.md`, `js5/gate.py`, `js5/propose.py`, `js5/flags.py`, `js5/recheck.py` | the gate, its proposal, the escalation flag, the independent re-check |
| `REGISTER.md` | the AI-use register |
| `eval/` | the must-skip set, the CONSTRUCTED fool attempts (committed before the run), results |
| `controlled-failure/` | my prediction, the SEEDED trigger, the refusal, the recovery and my recovery decision |
| `gate-evidence/` | the real apply, the replay, the one-posting change, Claude's shell refused |
| `CLAIMS.md`, `js5/claims_check.py`, `claims-check.json` | the claim-to-evidence graph |
| `packet/` | the ten documents of Chapter 15 |
| `review/` | my predictions, the review prompt, the raw review, my judgments (packet 09) |
| `FINDINGS.md` | F1–F6: what went wrong while building |
| `agent/`, `js3/`, `js4/`, `config/`, `persona/`, `prompts/` | byte-identical copies from JS4 (commit `986ad3e3`) |
| `data/js4-day2/` | JS4's fetch and shortlist of 2026-12-06 (used for the dead posting) |
| `jobs/`, `runs/`, `state/`, `approved/` | the live fetches, the proposal and decisions, the gate log, the written list |
| `tests/test_gate.py` | 16 offline tests |

Left out: caches, credentials (there are none), my real résumé, and my Claude Code transcripts, which stay on my machine.

## Sign-off — Job-Search Agent 5

*(Drafted by Claude Code from the record. Varnika edits it, then signs or withholds below.)*

```text
Sign-off — Job-Search Agent 5
Checked:      (to be completed with Varnika after the review)
How:
Cleared by:
Not checked:
Not claiming:
Signed or withheld: ____________ (name, date)
```
