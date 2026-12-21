# Readback evaluation plan and status

I froze the split and pass bar before planted scoring. This is what I planned, what ran and what remains open.

| Check | My design | Status |
|---|---|---|
| Freeze and separation | Four dev and six held-out meetings. No held-out input used to design the plants. [Split](data/ami/split.json). | Frozen in `73d370db3`. |
| Live dev baseline | Score C1–C5 on four AMI recaps with two models in one family. Compare pass/fail, evidence and regrades. | LIVE: 40 additional calls after two smoke calls. C4 flipped and produced no card. [Ledger, seq 130–131](out/dev-live-1/ledger.jsonl). |
| Detection and false flags | Five deliberately vague clauses and five meaning-preserving controls. A hit needs a WORDING card on the seeded clause. Pass requires 5/5 hits and 0/5 new flags. [Frozen cases](eval/planted-cases.json). | LIVE, SEEDED: all ten cases completed. 1/5 hits, 0/5 false flags and 89 calls. **FAIL**. [Saved result](out/planted-dev/result.json). |
| Controlled failure | Inject a fabricated quote and attempt one recovery. | INJECTED FIXTURE: the quote check returned `quote_not_found` and quarantined the verdict. On Dec 20, 2026, at 10:26 EST, I compared the scripted retry with the ES2007a transcript. “Could you s take it off?.” occurs at 00:00:44, but the opening remark does not support C2. I rejected the recovered pass and left the pair incomplete for review. This was separate from Codex's earlier relevance check of the same retry at 08:22:38 EST. The fixture ledger still records the automatic pass. [Ledger](evidence/controlled-failure/injected/ledger.jsonl). |
| Held-out comparison | I approved reading A on the vague C2 variant and compared it with the approved rewrite on six held-out meetings. | LIVE, SEEDED-base: 24 calls in one locked run. C2 agreement fell from 6/6 to 4/6 on six held-out meetings. Coverage stayed 6/6 for each version. [Result](out/heldout-eval/result.json). |

I designed the plants from dev examples, so I do not treat the score as a detection estimate on new rubrics. I used only five controls. I did not run a C1 human-agreement measurement or a cross-provider test. [Predictions](PREDICTIONS.md) · [Audit note](packet/09-audit-note.md).
