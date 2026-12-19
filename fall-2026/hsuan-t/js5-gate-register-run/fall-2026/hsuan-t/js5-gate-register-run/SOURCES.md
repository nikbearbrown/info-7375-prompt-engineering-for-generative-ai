# SOURCES — who made what in JS5

- Drafting: Claude (model `claude-opus-5-5`, run through the author's agent-loop tool) drafted
  all JS5 documents and code in Features F1–F5 and F7. The run logs record this model for every
  Feature. None of it is Isaac's own wording unless marked so. An earlier version of this file
  said Codex drafted everything; the reviewer flagged it (R6 in
  [audit/REVIEW_TABLE.md](audit/REVIEW_TABLE.md)) and Isaac judged it a real issue.
- Review: Claude reviewed the folder ([audit/reviewer-raw.txt](audit/reviewer-raw.txt)).
  Codex suggested a verdict for each of the eight comments; Isaac accepted all eight and wrote
  the reasons in the Why column.
- Final check (2026-12-13): Claude ran `verify.py`, fixed one test that read the wrong column of
  the review table, corrected this file, and wrote [FRICTIONAL.md](FRICTIONAL.md) from Isaac's
  decisions. In [docs/10-transfer-reflection.md](docs/10-transfer-reflection.md) the ideas are
  Isaac's; Claude put them into English.
- Four steps are done by Isaac himself, never by an agent:
  1. Approval — filling Cleared by and the Approved fingerprint in [APPROVAL.md](APPROVAL.md).
  2. Review judgement — marking each reviewer comment Real issue or False positive in
     `audit/REVIEW_TABLE.md`.
  3. Decision — ship, narrow, defer or stop in the [README sign-off](README.md).
  4. Sign — Cleared by and Signed or withheld in the same sign-off.
- Commit authors are not used to tell who filled a field (charter N5); this file and
  [FRICTIONAL.md](FRICTIONAL.md) record the split.
- Earlier work referenced, not copied: [repository SOURCES.md](../../../SOURCES.md).
