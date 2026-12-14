# Controlled failure and recovery

Prediction was committed in [premortem](packet/premortem.md) and [plan](packet/plan.md) before implementation or trigger, initial commit ff551ba. Gate tests were written before gate implementation (af48edf). See development history for full hashes.

Command actually run: `node tools/controlled-failure.mjs`. This is a **synthetic approval and synthetic posting**, using a fixed evaluation time for reproducibility. Execution timestamp is separate in [record](evidence/controlled-failure/record.json).

| Stage | Evidence | Observed result |
|---|---|---|
| Exact proposal and simulated yes | [original](evidence/controlled-failure/original.json), [approval](evidence/controlled-failure/synthetic-approval.json) | Bound fingerprint establishes the baseline |
| Change first posting's title, reuse the yes | [mutated](evidence/controlled-failure/mutated.json) | JavaScript REFUSE: fingerprint changed; independent Python exits 2, matches=false |
| Restore exact original in a new file | [restored](evidence/controlled-failure/restored.json) | JavaScript APPROVE in synthetic mode; Python exits 0, matches=true |

The checker is independent in implementation: Python's standard library serializes and hashes the document; it does not import the JavaScript canonicalizer/gate or a model's answer. Both implementations were written by Codex, so authorship and conceptual mistakes may be correlated. The Python checker tests the fingerprint only, not whether an approver is human or a posting is true. Both checks are assertions in the actual trigger script, not only prose in this report.

**Owner recovery review, December 13, 2026.** Aravind Ravi reviewed the saved title change, fingerprint comparison and simulated approval interval in chat. He accepted the restoration for this experiment. His decision in his own words follows.

> Yes, I’d accept the restored proposal because its fingerprint matches exactly what was approved and the approval was still valid. If I kept the edited title, I’d review that version and give it a fresh approval.

An additional actual experiment uses two OS processes against synthetic observations: [two-process record](evidence/two-process-memory/record.json). Both read version 1; A commits gone at version 2; B's stale write is refused and its older listing merges to version 3 while status stays gone. The worker processes are real; employer events and observation times are constructed. This repairs the JS4 merge defect without calling the workers independent opinions.

The machine record predates Aravind’s recovery review and captures the status at execution. The signed decision above is later. The initial prediction used pay as its example, while the written trigger and recorded run changed the title. Only the title mutation was observed.
