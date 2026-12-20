# 07 · Evidence

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

- **Every claim the agent makes about a posting, and the check that is not its generator:** [JS4 EVIDENCE_MATRIX.md](../../js4-plan-evidence-memory/EVIDENCE_MATRIX.md) <!-- says: "## Every claim the agent makes about a posting that I would rely on" -->. JS5 uses the same checks, with a v2 sponsorship rule after four false friends found on real postings ([agent5/eligibility.py](../agent5/eligibility.py) <!-- says: "Sponsorship mentions, v2" -->).
- **The evaluation set that tried to embarrass the proposal:** 17 cases, 53% skipped, 15 of 17 decisions as my rules say, 16 of 16 component checks passed, 18 repeated Claude readings of the sponsorship fooling cases all matching the source ([out/eval/results_run2.json](../out/eval/results_run2.json) <!-- says: "decisions_as_expected" -->).
- **Every number in the final report, traced to its record:** [claims/GRAPH.md](../claims/GRAPH.md) <!-- says: "## Removed claims (orphans: no record supported them)" -->.
- **Memory that says only what it observed, and postings memory called live that were gone:** [JS4 memory report](../../js4-plan-evidence-memory/out/memory/REPORT.md) <!-- says: "## Fresh is not true" -->.
