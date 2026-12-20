# 08 Artifact

Packet document 8 of 10. The usable output, and how to reproduce it.

- **The apply-later list:** `state/approved/shortlist-20261213T215356Z-live.json`. Written once at 2026-12-13
  22:18:47 UTC by the gate (after the controlled failure and recovery) from my decision `804d81d5…`. One posting to apply to by hand:
  **Applied Data Scientist, Personalization & Machine Learning** (OpenAI, San Francisco; Remote). Two held for OGS:
  Applied AI Engineer, Enterprise; Applied AI Engineer, Mid-Market Enterprise. The gate log is
  `state/gate-log.jsonl` (every attempt, including the refusals).
- **The SEEDED recovery list:** `state/approved/shortlist-20261213T215356Z-live-SEEDED-recovery.json` (0 apply-later
  items). It exists only to show the recovery path; it is not a real list.
- **Reproduce offline** (from a fresh clone, no network): `python3 -m unittest discover -s tests -v`,
  `python3 tools/check_wrong_versions.py`, `python3 -m js5.cli eval`, and the controlled failure from the saved
  bodies:
  ```bash
  python3 tools/stage_failure.py --src runs/20261213T215356Z-live/recheck-20261213T221456Z-raw --dst /tmp/js5-cf \
      --board ashby:openai --id 5dce6671-9aa8-4c49-b263-b175a2a927f8
  python3 tools/rehash.py --proposal runs/20261213T215356Z-live/proposal.json \
      --before runs/20261213T215356Z-live/raw --after /tmp/js5-cf
  ```
  (The `apply` step writes into `state/`; to try it without touching the record, copy the folder first.)

Link back: the success condition in [01-brief.md](01-brief.md) asks for exactly this file plus the eval comparison.
