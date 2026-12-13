# 07 · Evidence
*Written by Claude Code from the files it links (facts only). Every link names a phrase its target must contain; `python3 tools/check_links.py` opens each target and confirms it.*

- **The claim-to-evidence graph for the final report:** [out/claims/graph.md](../out/claims/graph.md), which says: "Claim-to-evidence graph". 12 claims, each traced to the record that supports it.
- **The orphan claim** (planted by Claude Code in the draft with `--draft`, so the checker had something to flag; the final report leaves it out): in the draft, [out/draft/claims_draft/graph.md](../out/draft/claims_draft/graph.md), which says: "The approved job is a good fit for Nadia's skills". It is marked **UNSUPPORTED** there and is absent from [out/report/report.md](../out/report/report.md), which says: "Final report (JS5)".
- **The evaluation (the agent against my blind labels):** [out/eval/result.md](../out/eval/result.md), which says: "Agent skip rate". My labels, frozen by hash first: [eval/candidates.frozen.sha256](../eval/candidates.frozen.sha256), which says: "eval/candidates.md".
- **The live run of 2026-12-13 stopped at its last step (S11) and wrote no run log.**
  - **What happened:** [logs/run_dec13_STOPPED_AT_S11.txt](../logs/run_dec13_STOPPED_AT_S11.txt), which says: "STOPPED at S11".
  - **The S11 recount, run afterwards on the saved files:** [logs/06_recount_dec13_after_stop.txt](../logs/06_recount_dec13_after_stop.txt), which says: "real digest mismatches" (it lists none).
