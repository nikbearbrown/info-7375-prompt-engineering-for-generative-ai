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

*Drafted by Claude Code from the record. I read it; my decision, withhold, and my reason are mine.*

```text
Sign-off — Job-Search Agent 5

Checked:
  - A yes is bound to the exact proposal: test_one_changed_posting_changes_the_fingerprint_and_key_order_does_not,
    test_a_posting_changed_after_my_yes_makes_the_old_yes_stop_counting; gate-evidence/3 (A2 on a copy of the real proposal).
  - Expiry and scope: test_expiry_boundary_one_second_before_counts_and_at_expiry_does_not; A4 on every apply.
  - A closed posting stops an old yes: the controlled failure (SEEDED), predicted by me first; test_a_posting_gone_at_the_recheck_is_refused...
  - A changed posting on the board stops it: test_a_posting_changed_on_the_board_after_my_yes_is_refused (added after review).
  - The re-check must come after my decision: test_a_recheck_from_before_my_decision_does_not_count.
  - No replay: test_a_full_approval_writes_the_list_once_and_a_replay_is_refused; gate-evidence/2 (A9).
  - No approve on a flagged item; no more than 10; pause: test_a_flagged_item_..., test_more_than_ten_items_..., test_paused_...
  - A SEEDED proposal never reaches approved/: test_a_seeded_proposal_never_reaches_the_real_list; gate-evidence/5.
  - Skip rate 94.7%, 25 of 25 real must-skip skipped, and every other number in the report: js5.claims_check (17 of 17).

How:
  - By recomputation: js5.claims_check rebuilds every claim from the saved records; recheck.py reads the raw bodies itself.
  - With Claude's help: Claude Code wrote all the code and tests, ran the fetches, the evaluation and every apply after my
    OK, drafted the documents, and ran the review.
  - By me: the choices, the controlled-failure prediction, both decisions at my terminal, the review predictions, the
    judgments, the Gap Account's structural gaps, the decision, and this signature.
  - Not "by a test I wrote before reading Claude's code": I wrote no tests.

Cleared by:
  - Each of the three live fetches: Varnika M, in chat, before it ran.
  - The shortlist gate (proposal f7fa1cc0): Varnika M, at her terminal, 20:12:37 (3 approve, 7 escalate).
  - The recovery gate (proposal dcf10c20, SEEDED): Varnika M, at her terminal, 20:21:30.
  - The review findings: Varnika M (1-4 chosen; 5-10 accepted from Claude Code's checked suggestion).
  - The 7 escalated postings: nobody. They need the candidate, who is fictional.

Not checked:
  1. Whether any approved job is actually open: "present" means only "in the board's list at 20:21:58".
  2. Whether my three approvals were good judgments for Aarav. I spent about a minute on each, and most of my reasons
     follow wording Claude Code suggested.
  3. The 34 queued postings: never reviewed by me, and never re-checked after fetch 1.
  4. Postings that lie in their fields: 5 constructed ones got through; real ones were not looked for.
  5. The fixes made after the review (c4ca1304 on) were not reviewed again.
  6. Who typed a decision: A1 is a terminal check at decide only; apply trusts the decision file.
  7. The employers' terms of use: not read.

Not claiming:
  - That the agent finds good jobs, or works for a real candidate, another board or another day.
  - That an empty queue of findings means a sound agent.
  - That deleting files removes the data: Git history keeps it.

Signed or withheld: WITHHELD — Varnika M, 2026-12-13
```

**Why I withheld, in my own words:** I would withhold the sign-off for now because the fixes made after the review have not
been reviewed independently. I also have not checked the queued postings or the employers' terms of use.
