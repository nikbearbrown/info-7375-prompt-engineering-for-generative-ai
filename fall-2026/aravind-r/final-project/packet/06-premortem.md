# 06 · Premortem

I kept the original [premortem](../PREMORTEM.md) as a record that precedes the judge, loop and gate implementation at `73d370db3`. Its dated results appendix compares each prediction with what was observed or remains untested. The separate [planted forecast](../PREDICTIONS.md) was committed at `2cf3b5f3a` before live planted scoring.

In the INJECTED FIXTURE run, the quote check returned `quote_not_found` at seq 36, quarantined the fabricated verdict at seq 37 and retried once. On Dec 20, 2026, at 10:26 EST, I compared the scripted retry with the ES2007a transcript. “Could you s take it off?.” occurs at 00:00:44, but the opening remark does not support C2. I rejected the recovered pass and left the pair incomplete for review. This was separate from Codex's earlier relevance check of the same retry at 08:22:38 EST. The fixture ledger still records the automatic pass. The independent review also found that A's pass at seq 33–34 cites the same opening remark. My 10:26 review was of B's retry. The two scripted passes are not evidence of sound C2 grading. The system has no ledger event for rejecting a verdict after review. [Audit note](09-audit-note.md). [Ledger, seq 35–41](../evidence/controlled-failure/injected/ledger.jsonl).

The LIVE baseline stopped with no card after a C4 self-flip. The LIVE SEEDED test later showed a fresh C5 self-flip. I use these observations to show how the run exercises the noise rule. The baseline C4 regrade was cached across planted runs and counts as one observation. [Model output](07-evidence.md).

[← Previous: Gates](05-gates.md) | [Next: Evidence →](07-evidence.md)
