# Stranger run, 2026-12-19: evidence index

The files in this folder are byte-for-byte copies of what Aditya placed in
`~/Desktop/Daythread Stranger Run proof/testing screenshots and proof/` on 2026-12-19. They were
copied unchanged; [SHA256SUMS](SHA256SUMS) lists their hashes, which match the originals. Claude
(Opus 5.5, in Aditya's development session) indexed them and read every image. The account of
the run is in [STRANGER-RUN.md](../../../STRANGER-RUN.md).

The run had two phases, and the evidence comes from both:

- **Phase A, automated (13:23:49 to about 13:26 EST).** A separate Claude Code session on the
  tester's Mac ran the installation, the model check, the four test suites and the server start. It
  also wrote the observations report. It took no dashboard action.
- **Phase B, manual dashboard workflow (13:41:30 to 13:51:14 EST, 18:41:30Z to 18:51:14Z).**
  By Aditya's account, the tester did this in the browser himself. The audit trail records each
  action and the typed reviewer label. It cannot show who clicked.

Before phase A, at 13:18:16 EST, a short diagnostic was run in the tester's terminal from his
home folder, before any clone existed. It is visible on the right of screenshots 03, 04a, 04b and
06 (see "Pre-installation diagnostic" in STRANGER-RUN.md).

| # | File | Phase | What it shows |
|---|---|---|---|
| 1 | [STRANGER-RUN-OBSERVATIONS.md](STRANGER-RUN-OBSERVATIONS.md) | A | The report written by Claude Code on the tester's machine: environment, commands, install, model checksum, 122 test results, server start, seven README issues. It states that it did no dashboard action. |
| 2 | [01-installation-tests.png](01-installation-tests.png) | A | That Claude Code session: the prompt at 1:23 PM, the summary at 1:26 PM (macOS 26.6.2, Apple M4 Pro, Python 3.12.13 in `.venv`, revision `abcb45e1…` "snapshot of d5ebf11c", model checksum OK, 19/67/28/8 = 122 passed, dashboard at 127.0.0.1:8765 with HTTP 200), and the README gaps it recorded. |
| 3 | [02-dashboard-overview.png](02-dashboard-overview.png) | A→B | Overview in the tester's browser: "Fine-tuned checker loaded", revision `…daythread-ft-20261218T193357Z`, threshold 0.05; 0 sessions, 0 receipts, 0 events; database under `/Users/kshitij/Desktop/DayThread-Test/…/var/daythread.sqlite`. This confirms visually what phase A could not see. |
| 4 | [03-controlled-failure.png](03-controlled-failure.png) | B | Controlled Failure Lab after **Run the forced omission**: full summary → `fall`; damaged summary → "no concern surfaced"; raw sentence → report complete, model score shown as 1.000 against 0.050, model flagged it, no rule, final `concern`; session `lab-aaa354ca`; **Review ri-0001**. Right: the 13:18:16 EST diagnostic. |
| 5 | [04a.png](04a.png) | B | Review queue, `ri-0001` approved: "Recorded approve as dec-0001, bound to request req-0001"; `prop-0001` v1, created 2026-12-19T18:41:30Z, expires 2026-12-20T18:41:30Z; the client's exact words, highlighted. |
| 6 | [04b.png](04b.png) | B | Same item, scrolled: the exact proposed action (`schedule_follow_up` to `internal:care-team-queue`, `due_day` 2026-11-03), digest `59cbc4db…79011`, snapshot request `req-0001` at 18:42:53Z, reviewer label "Independent Tester (fictional coordinator…". |
| 7 | [05-superseded-approval.png](05-superseded-approval.png) | B | After a revision (form shows Due day 2026-12-19): "Executor refused prop-0001: superseded_proposal (no receipt written)"; the item back to `pending`; decisions disabled until a new snapshot is displayed. |
| 8 | [06-successful-recovery.png](06-successful-recovery.png) | B | "Executed prop-0002: local simulated receipt rcpt-0001 (nothing was sent)"; `prop-0002` v2, created 18:46:32Z; item `executed`. |
| 9 | [07-audit-trail.png](07-audit-trail.png) | B | The audit trail, 14 events from 18:41:30Z to 18:51:14Z, transcribed below. |
| — | [SHA256SUMS](SHA256SUMS) | — | SHA-256 of the nine files above. |

## Audit trail, transcribed from 07-audit-trail.png

| Seq | Time (UTC) | Kind | Ref | Detail (abridged) |
|---:|---|---|---|---|
| 1 | 18:41:30 | session_ingested | lab-aaa354ca | 3 turns |
| 2 | 18:41:30 | observation_stored | obs-0001 | chars 0–85, "automatic: sentence flagged by run_checks" |
| 3 | 18:41:30 | review_item_created | ri-0001 | concern_type fall, obs-0001 |
| 4 | 18:41:30 | proposal_created | prop-0001 | version 1 |
| 5 | 18:41:30 | checks_run | lab-aaa354ca | status complete, 1 sentence, review item ri-0001 |
| 6 | 18:42:53 | snapshot_requested | req-0001 | digest `59cbc4db9b38985fabd9580a57be34c1b1d80ef7d61d85675d6ab36120479011`, prop-0001 |
| 7 | 18:43:46 | decision_recorded | dec-0001 | approve, same digest, prop-0001, req-0001, reviewer "Independent Tester (fictional coordinator)" |
| 8 | 18:46:32 | proposal_revised | prop-0002 | supersedes prop-0001, version 2 |
| 9 | 18:46:39 | execution_refused | prop-0001 | `superseded_proposal` |
| 10 | 18:48:11 | snapshot_requested | req-0002 | digest `b798fd914bc0c9c087e4470424b525cf36558711d24bd38c304769834c30eb33`, prop-0002 |
| 11 | 18:48:35 | execution_refused | prop-0002 | `no_decision` |
| 12 | 18:49:22 | decision_recorded | dec-0002 | approve, digest `b798fd91…0eb33`, prop-0002, req-0002, same reviewer label |
| 13 | 18:49:29 | receipt_written | rcpt-0001 | dec-0002, prop-0002, `simulated: true` |
| 14 | 18:51:14 | execution_refused | prop-0002 | `already_executed` |

## Not in this folder

- The tester's database and server log. They stayed on his machine and were not provided, so the
  events above are read from the screenshot, not from a database copy.
- The phase A logs the report cites (`~/Desktop/DayThread-Test/.stranger-run-log/`). They were not
  provided.
- The Git bundle itself (`DayThread-d5ebf11c.bundle`). It is not in this repository.
