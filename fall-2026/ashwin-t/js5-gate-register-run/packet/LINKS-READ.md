# Link reads

`python3 -m agent5 claimcheck` checks that every relative link resolves. When the packet was written (`c3d13f2c`)
it counted 65 links in the top-level, `packet/` and `claims/` files, 0 broken. It now counts every Markdown file in
the folder; last run: 102 links project-wide, 0 broken; `packet/` alone: 80 links, 0 broken. See `claims/CHECK.md`.
Reading what a target says is a separate check:

- **Claude Code, 2026-12-13:** wrote every link description in packet/ after opening the target in this session
  (the JS5 files it wrote or ran; from earlier assignments: JS1 CONTRACT.md and action-surfaces/COMPARISON.md,
  JS2 GATE.md, JS3 FILTER.md and SHORTLIST.md, JS4 PLAN.md, MY-DECISIONS.md (Part B), EVIDENCE.md and README.md).
  For the earlier files it read their headers and section headings, not every line.
- **Ashwin, 2026-12-13 (my words, typed shortly before 17:00 ET, pasted verbatim by Claude Code):** I opened all
  five targets myself (my answer to Claude Code's question). The same results were also reported by the
  independent verification at `56f280f9`. My REGISTER.md result was written before the remaining classifications
  were added.

  - **APPROVAL.md — Yes.** The scope, fingerprint, expiry and approval rules match.
  - **REGISTER.md — Partial.** The governance rules match, but some file classifications were missing.
  - **CONTROLLED-FAILURE.md — Yes.** The failure, blocked release and recovery are documented.
  - **eval/RESULT-v2.md — Yes.** The evaluation results and limitations match.
  - **claims/CHECK.md — Yes.** The supported and unsupported claims and removed orphan are documented.
