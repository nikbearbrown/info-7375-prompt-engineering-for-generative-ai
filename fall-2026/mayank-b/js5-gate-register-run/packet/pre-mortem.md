# pre-mortem

Packet document 6 of 10 (Ch15 L122). What actually happened to each entry is in [audit-note.md](audit-note.md#what-the-pre-mortem-predicted-and-what-happened).

**When this was written.**
- **PM1**, the lead entry and the failure triggered on purpose, was locked at JS5-CP1 `58b2c9e4`, before any run ([notes/F1-PREDICTION.md](../notes/F1-PREDICTION.md)).
- **PM2–PM8** were compiled into this page by Claude Code on 2026-12-10, **after** the run. Their sources were written before the run:
  - [APPROVAL.md](../APPROVAL.md) §5, §6 and §8 (CP1);
  - JS4's premortem, [PLAN.md §7](../../js4-plan-evidence-memory/PLAN.md).
- They are a compilation, not a prediction-lock.

| # | Failure | Detection | Owner | Response | Residual risk |
|---|---|---|---|---|---|
| **PM1 (lead, F1)** | **Stale approval:** a yes given on saved data rides on postings that died or changed | fresh fingerprint at the effect boundary ([F1-PREDICTION](../notes/F1-PREDICTION.md)) | Mayank | refuse, show the changed fields, rebuild, review again | the check shares text normalization with the builder |
| PM2 | Invalid call: a decision that is not exactly an approval ("no", 1, blank, "Claude") | `gate.predicate` conditions 1–3 | Mayank | refuse | a person could type Mayank's name: the name is checked, not the person |
| PM3 | Injection: posting text that fakes sponsorship ("Visa sponsorship is available") | rule 5 → defer (an unqualified positive claim) | Mayank (reads), OGS (escalation) | hold for a person | other phrasings; Claude is not in the loop, so instruction-voice injection has no reader to fool (JS4 P2-A) |
| PM4 | Duplicate action: one approval used twice, or two workers racing | O_EXCL consumption | — | refuse the second | per repository copy |
| PM5 | Privacy exposure: a real résumé or another person's data in the repo | REGISTER Never 5–6; scan before push | Mayank | do not push | person names in posting text were not scanned |
| PM6 | Misleading success: "every shortlisted job is live" stated without a record | claim-to-evidence graph | Mayank | narrow or remove the claim | a claim true at 10:03Z read as permanent |
| PM7 | Keyword-only match on the list ("Recruiter, Applied AI"; JS4 kept 48 on topic words) | rules 3–4; eval E6/E7 | Mayank | skip | new title shapes the rules do not name |
| PM8 | Stale state: the replay data read as today ([JS4 P3 "fresh is not true"](../../js4-plan-evidence-memory/PLAN.md)) | the REPLAYED label on the review sheet; PM1's check | Mayank | read the label | a person skims past the label |
