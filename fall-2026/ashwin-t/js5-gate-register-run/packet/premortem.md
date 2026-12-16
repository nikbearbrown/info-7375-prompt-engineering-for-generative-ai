# 6. Premortem

- **JS5 (my words):** [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md) F1–F5, committed (`15cf41ca`) before the
  trigger code (`64b073ec`) and before the supervised run. Predicted: an approved posting disappears before release
  while the fingerprint still matches; the independent per-job recheck at release should catch it.
- **Triggered (SIMULATED):** [trigger-result.json](../failure/simulated-404-8041054003-2026-12-13T19-13-34Z/trigger-result.json):
  caught, release exit 2, nothing released, real files untouched (C9, C10).
- **Recovered with review:** fresh live collection, new fingerprint, my new approval, live release (C11, C12); my
  review of the recovery is in CONTROLLED-FAILURE.md.
- **JS4:** my own premortem is [MY-DECISIONS.md Part B](../../js4-plan-evidence-memory/MY-DECISIONS.md); JS4's
  `PREMORTEM.md` was written by Claude Code and does not count as mine.
