# JS5 supervised run

One run on the real, approved shortlist. The shortlist is read once into `snapshot.json`, the gate
checks that snapshot's fingerprint against APPROVAL.md `## Approved fingerprint`, and the run then
uses only the snapshot. It only sends GET requests to the Policy allow-list
(`boards-api.greenhouse.io`, `api.ashbyhq.com`); it never applies, mails, messages or logs in.

## Sub-features

- `runs/supervised-<UTC stamp>/snapshot.json`: the raw bytes of `shortlist/shortlist.json` at the start.
- `gate-decision.txt`: `decision: approve|refuse|defer|escalate`, the snapshot fingerprint and the approved fingerprint.
- `run.log`: first line `LIVE` or `SEEDED` (a SEEDED log says `reason: ...` on line 2), then one `GET https://...` line per request and one line per posting id.
- `check_order.py` line `approval-before-supervised-run: PASS|FAIL|PENDING`: PASS only when the first commit under `runs/supervised-*` descends from (and is not) the commit that filled Cleared by; FAIL exits 1.

## How to get to it (user POV)

The owner fills Cleared by and the Approved fingerprint in APPROVAL.md and commits that, then runs
the script once, reads the record, and commits the run folder in a later commit.

## Driving it

Preconditions: `docs/skills/verify-job-search-agent/SKILL.md` `## Launch` done; APPROVAL.md cleared less than 72 hours before the run (otherwise the gate refuses: expiry).

- Look at the committed run: `cat fall-2026/hsuan-t/js5-gate-register-run/runs/supervised-2026-12-14T012150Z/gate-decision.txt` — shows `decision: approve` and two equal 64-hex fingerprints.
- Order check: `python fall-2026/hsuan-t/js5-gate-register-run/check_order.py` — prints `approval-before-supervised-run: PASS` (exit 0 when no line is FAIL).
- Snapshot-only behaviour: `pytest -q fall-2026/hsuan-t/js5-gate-register-run/tests/test_supervised_snapshot.py` — `test_run_uses_gated_snapshot` rewrites the shortlist after the gate and the run still handles only the snapshot ids.
- A new run without network: `python fall-2026/hsuan-t/js5-gate-register-run/supervised_run.py --seeded "no network"` — writes a new `runs/supervised-<stamp>/` whose run.log starts with `SEEDED`; exit 0 on approve, 3 when the gate does not approve. Delete that folder afterwards unless you mean to keep it as a record.

## Gotchas

- The run writes into the repository's `runs/` folder, not into `<run>`; the evidence is the folder itself.
- Approval expires 72 hours after the clearance commit's time, so re-running later prints `refuse`.
- In a sandbox the network proxy may cut responses short; such postings are logged as `error (...)`, not as open or closed.

## Code

- `fall-2026/hsuan-t/js5-gate-register-run/supervised_run.py`
- `fall-2026/hsuan-t/js5-gate-register-run/check_order.py` (`supervised_run_status`)
