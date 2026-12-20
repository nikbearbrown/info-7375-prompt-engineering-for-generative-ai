# Controlled failure and reviewed recovery: Aditya's demonstration, 2026-12-18

**What this is.** The record of the controlled-failure demonstration that Aditya Raj ran in the dashboard on
2026-12-18. His account is his message of 2026-12-18 (EST; received after the demonstration and before commit
`a0d225d0`, 18:12 EST; date corrected 2026-12-20, R2-01): "I have completed my personal controlled-failure and
reviewed recovery demonstration in the dashboard." Claude (Opus 5.5) extracted everything below from the
application's own database and the server's console log, on 2026-12-18, after the demonstration. Nothing here
was typed in by hand. A step that is not in the records is marked as not recorded.

**What the records cannot show.** Who clicked. The reviewer name is a typed label, and the build has no
authentication ([gates §5.3](../../../packet/gates.md)). A snapshot request shows that the snapshot was requested
for display, not that anyone read it. The only evidence that Aditya was the reviewer is his statement above.

## Source and preservation

| Item | Value |
|---|---|
| Live database | `var/daythread.sqlite` (gitignored), 94,208 bytes, last written 2026-12-18 17:10:09 EST (the last event) |
| SHA-256 of the live file | `c8226cbad10773335980ed17ea4d7cc785312dea269b443abe36cdcfde832b94` |
| Preserved copy | byte-for-byte copy, read-only (mode 0400), same SHA-256, kept outside the repository in `_private/demo-evidence/` |
| Extraction | `.venv/bin/python -B -m eval.demo_evidence --db <copy> --out runs/demo/controlled-failure-20261218` opens a temporary copy only |
| Full export | [evidence.json](evidence.json): every table and event, the integrity checks and the step check |
| Server log | [server-log-api-lines.txt](server-log-api-lines.txt): the `/api/` request lines from the dashboard's console (no timestamps) |

Opening the live file read-only at 18:05 EST created empty `-wal` and `-shm` side files (0 bytes of WAL). The main
file's bytes and SHA-256 were unchanged.

## What happened (times UTC; EST = UTC − 5)

| # | Step Aditya asked to capture | Recorded? | Record |
|---|---|---|---|
| 1 | Damaged summary | **Not stored** (by design) | The Lab endpoint returns both summaries to the page and stores neither. The log shows one `POST /api/lab/forced-omission` (200). Re-running the same computation afterwards with the same checker gives: full summary → `fall`; damaged summary "I had porridge this morning." → no concern (`summary_reproduction` in evidence.json, labelled as a reproduction) |
| 2 | Raw model detection | yes | 21:34:05 session `lab-f986b77f`, client turn `t001` (the raw tumble sentence). Score **0.999779** against threshold **0.05**, model flag true, no rule fired, final `concern` (model `distilroberta-base@fb53ab880285+daythread-ft-20261218T193357Z`). This created observation `obs-0001`, review item `ri-0001` (fall) and proposal `prop-0001` (due 2026-11-03, expires 2026-12-19T21:34:05Z) |
| 3 | Original approval | yes | 22:00:56 snapshot request `req-0001` (digest `e6c6ff14…`). 22:02:52 decision `dec-0001`: **approve** `prop-0001`, bound to `req-0001` and that digest; reviewer label "Aditya Raj (fictional coordinator)", empty note |
| 4 | Material revision | yes | 22:06:02 `proposal_revised`: `prop-0002` (version 2) supersedes `prop-0001`. The only change is `due_day` 2026-11-03 → 2026-12-19. New 24-hour deadline 2026-12-19T22:06:02Z; `prop-0001` keeps its own |
| 5 | Superseded-proposal refusal | yes | 22:06:15 `execution_refused` on `prop-0001`, reason **`superseded_proposal`**. The approval `dec-0001` did not carry over; no receipt |
| 6 | Fresh approval | yes | 22:06:23 snapshot request `req-0002` (digest `016e61c2…`). 22:07:31 decision `dec-0002`: **approve** `prop-0002`, bound to `req-0002` |
| — | (not in the list; recorded) | yes | 22:07:41 `decision_refused`, code **`snapshot_request_consumed`**: a second approve with the already-used `req-0002` was rejected (HTTP 409 in the log). One snapshot request backs one decision |
| 7 | Simulated receipt | yes | 22:07:44 `rcpt-0001` for `prop-0002` from `dec-0002`: `simulated: true`, `delivered: false`, "local simulated receipt; nothing was sent" |
| 8 | Duplicate-execution refusal | yes | 22:10:09 `execution_refused` on `prop-0002`, reason **`already_executed`**; still one receipt |

## Independent checks on the copy

- Raw integrity: `verify_raw("lab-f986b77f")` → ok (every turn's SHA-256 recomputed).
- Digest chain: the snapshot digest recomputed now from the stored evidence and `prop-0002` equals the digest in
  `dec-0002` and in `rcpt-0001` (`016e61c28872…0ddf`).
- Receipts: 1, tied to an approve decision whose digest matches. No receipt for `prop-0001`.
- Events: 14, sequence 1–14 with no gaps.

## What this shows and does not show

Shows: on the record, the summary-only path lost the fall, and the raw-sentence check caught it independently.
The approval was bound to a specific snapshot. A material revision voided it. The executor refused the stale
proposal and the duplicate, and acted only on a fresh, bound approval, writing a simulated receipt.

Does not show: whether the person reading the snapshot understood it, or who that person was. Also not
shown: anything about wording other than this one sentence (one score is not an accuracy claim), or any real
delivery. Nothing is ever sent.
