# Link reads

`python3 -m agent5 claimcheck` checks that every relative link resolves. When the packet was written (`c3d13f2c`)
it counted 65 links in the top-level, `packet/` and `claims/` files, 0 broken. It now counts every Markdown file in
the folder; last run: 96 links project-wide, 1 broken (`README.md` → `SIGNOFF.md`, not yet written); `packet/`
alone: 74 links, 0 broken. See `claims/CHECK.md`.
Reading what a target says is a separate check:

- **Claude Code, 2026-12-13:** wrote every link description in packet/ after opening the target in this session
  (the JS5 files it wrote or ran; from earlier assignments: JS1 CONTRACT.md and action-surfaces/COMPARISON.md,
  JS2 GATE.md, JS3 FILTER.md and SHORTLIST.md, JS4 PLAN.md, MY-DECISIONS.md (Part B), EVIDENCE.md and README.md).
  For the earlier files it read their headers and section headings, not every line.
- **Ashwin:** to come (my words).
