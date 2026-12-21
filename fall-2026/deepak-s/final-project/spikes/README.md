# spikes/

## The four Meta API spike scripts: do not run them

`meta_common.py`, `spark_spike.py`, `sam_spike.py` and `voice_spike.py` are the pre-event Gate A
spikes (tasks d1-5 to d1-7 in `TRACKER.html`). They were written from Meta's docs on Oct 24, 2026
(commits `77a1695`, `451fae2`, `d46d678` and `ad1d29f`), before the build began on Oct 27.

They call the Meta API directly, with their own `httpx` client, when run without `--dry-run`
and with the key in `services/api/.env`. So they bypass the permission table
(`services/api/app/meta/permissions.py`), the budget stop and the ledger
(`eval/live/ledger.jsonl`), which only `LiveCaller` in `services/api/app/meta/live.py` applies.

They are kept only so the Gate A notes in this folder (`muse-spark.md`, `sam.md`,
`muse-voice.md`) can be traced to the requests they describe. Don't run them. The Gate A latency
numbers of Oct 29 were measured through `services/api/app/meta/latency_spike.py`, which goes
through `LiveCaller` (`muse-spark.md:34`, `muse-voice.md:36`, `sam.md:77`).

No make target, hook, CI workflow, eval script or `make final-verify` step runs them
(`packet/action-surface-map.md`, "Gap: direct calls outside the live client"). A static test,
`services/api/tests/test_allowlist.py`, names them as its only exception.

`tracking/` is a different spike, the touch test, and is run by the pre-commit hook and CI.
