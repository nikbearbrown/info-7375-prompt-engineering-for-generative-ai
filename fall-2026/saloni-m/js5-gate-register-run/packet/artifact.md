# 8. Artifact

Previous: [evidence](evidence.md). Next: [audit-note](audit-note.md).

**The usable output is the approved tracker file**, `out/tracker/approved-<proposal>.csv`: one row per
approved posting (uid, title, location, URL, who approved, the approval record, its fingerprint, and
when A9 last verified it). It exists only if an approval counted at the moment of export
([gates](gates.md) G3 + G4). I apply from it by hand.

**Status on 2026-12-13, 20:04 ET:** the tracker is
`out/tracker/approved-P-20261214T005858Z-recovery-1.csv`: 3 OpenAI postings from proposal
`P-20261214T005858Z-recovery-1` (fingerprint `0f9a7e215b7f…`), approved by Saloni at 01:02:57 UTC and
exported after A9 found all 3 live at 01:03:50 UTC. The path there (escalation, two refusals, the
`--only` shortlist, the controlled failure) is in [evidence](evidence.md).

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
