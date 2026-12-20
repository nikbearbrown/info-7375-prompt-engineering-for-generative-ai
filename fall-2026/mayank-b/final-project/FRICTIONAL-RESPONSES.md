# Frictional self-audit responses

- Earlier audit: 2026-12-20 06:27 UTC, `frictional audit --mode instructor --run` (Frictional ad1df6f, 2026-12-04) on the working tree after FP-CP9. Report kept locally, not committed.
- Final submitted revision: *(filled at submission)*
- Final self-audit: *(filled at submission)*

| Question and locator | Response | Decision or change and why | Evidence / recheck at final revision |
|---|---|---|---|
| V-01: Can the reviewer reproduce the run in Frictional's container? (`run/receipt.json`: `stopped: network-not-off`, `network_check: failed`) | Tool limit on Docker Desktop for Mac; the same commands were run another way, offline | Setup passed. Frictional then stopped before running anything, because it accepts a container only when `ls /sys/class/net` shows nothing but `lo`. On Docker Desktop for Mac, a `--network none` container still lists kernel tunnel interfaces: `bonding_masters erspan0 gre0 gretap0 ip6_vti0 ip6gre0 ip6tnl0 ip_vti0 lo sit0 tunl0`. The cause is the Docker Desktop VM, not this project. So Claude Code ran the same `frictional-run.json` commands in `docker run --network none python:3.12-slim` on a `git archive` copy of the commit. On a Linux Docker host, Frictional's own runner should not hit this. *(Recorded by Claude Code at Mayank's request, 2026-12-20.)* | [evidence/2026-12-20T06-28-46Z-container-run-network-none.txt](evidence/2026-12-20T06-28-46Z-container-run-network-none.txt) (commit cc43d9b8): every command exits 0. Command: `python3 scripts/run_spec.py` inside the container. |
