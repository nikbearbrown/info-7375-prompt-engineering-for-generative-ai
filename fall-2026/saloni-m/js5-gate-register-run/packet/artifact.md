# 8. Artifact

Previous: [evidence](evidence.md). Next: [audit-note](audit-note.md).

**The usable output is the approved tracker file**, `out/tracker/approved-<proposal>.csv`: one row per
approved posting (uid, title, location, URL, who approved, the approval record, its fingerprint, and
when A9 last verified it). It exists only if an approval counted at the moment of export
([gates](gates.md) G3 + G4). I apply from it by hand.

**Status on 2026-12-13 (before my review):** no tracker file yet. The latest proposal is
`out/proposals/P-20261213T151540Z-live2-1.json` (fingerprint `429e997efdf8…`), whose gate outcome is
**escalate**. The route to a tracker is [plan](plan.md) P5–P8.

## Reproduce (offline first)

```sh
cd fall-2026/saloni-m/js5-gate-register-run
python3 -m unittest discover -s tests -t . -v          # offline
python3 -m js5.evaluate --offline                      # offline; dead cases from JS4's record
python3 -m js5.propose --seeded ../js3-filter-tool-score/out/snapshots/20261126T162725Z
#  -> a SEEDED proposal from 2026-11-26 data: the gate refuses it (expired) and defers it (no liveness).
#     That is the expected behaviour offline, not a failure.
python3 -m js5.gate show out/proposals/<the seeded id>.json
python3 scripts/fingerprint_demo.py out/proposals/P-20261213T151540Z-live2-1.json
```

Live (public GETs only, three hosts): `python3 -m js5.evaluate`, `python3 -m js5.propose`, then
the gate, export and failure commands in the [README](../README.md).

**What a new person needs that is not in the repo:** Python 3.13 (stdlib only). For the two Claude
steps only, a logged-in Claude Code CLI (`claude -p`). No API key is stored or needed for anything
else.
