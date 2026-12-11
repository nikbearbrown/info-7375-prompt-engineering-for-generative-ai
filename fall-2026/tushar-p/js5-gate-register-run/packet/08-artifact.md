> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# 08 Artifact

**There is no approved shortlist.** Live approval not completed; the gate did not accept APPROVE with a mismatched value (`f724adeb…`, the Stripe source-file hash), recorded LATER. No second attempt. So `out/approved/shortlist-js5-live-amend1-r1.json` was never created ([LIVE-RUN.md](../evidence/live-run/LIVE-RUN.md#outcome)).

**What exists instead is the proposed artifact.** It is the exact output bytes that were shown for review, unapproved:

- `output_text` in [evidence/live-run/packets/js5-live-amend1-r1.json](../evidence/live-run/packets/js5-live-amend1-r1.json), sha256 `d4494760a2f56ea2487c551448e120772b67a22da50181b1df492d5a405978b9`.
- Five postings: Stripe `6042172` and `8128744`; Notion `297b4ece…`, `ca74504a…` and `e32799d2…`. Each is dated 2026-12-04 and labeled "Sponsorship unknown—verify manually before applying."

**Reproduction route (offline, from `js5-gate-register-run/`).** The JS3 and JS4 sibling folders must be present, because the packet reads their saved evidence.

```bash
.venv/bin/python -m pytest -q -p no:cacheprovider          # expect 97 passed
.venv/bin/python -m agent.gate build-hash                    # expect e1b5834d… 62 files
.venv/bin/python -m agent.gate propose --mode synthetic-test \
  --postings greenhouse/stripe/6042172,greenhouse/stripe/8128744,ashby/notion/297b4ece-765f-4eea-b1b8-46057cb6501f,ashby/notion/ca74504a-9b91-4ce3-b0df-97919b46e749,ashby/notion/e32799d2-8ef8-4803-8189-c72514afa816
```

The `propose` line is a suggested reproduction. Claude Code did not run it, so its output is not recorded here. A rebuilt packet gets a new run ID and proposal ID, so its fingerprint will differ from `da676ddd…`. Only a live packet plus my typed yes can create the real artifact ([05 Gates](05-gates.md)).
