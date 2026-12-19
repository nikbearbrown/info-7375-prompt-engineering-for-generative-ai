# Frictional — JS5

**December 13, 2026. Owner entry.** After reviewing the changed title and the restored version in chat, Aravind gave this assessment of the saved results.

> Yes, I’d accept the restored proposal because its fingerprint matches exactly what was approved and the approval was still valid. If I kept the edited title, I’d review that version and give it a fresh approval.

Aravind described what the example confirmed for him.

> It confirmed that my approval only covers the version I reviewed. Even a title change means I’d need to review it again and give it a fresh approval.

[Controlled-failure evidence and recovery review](CONTROLLED-FAILURE.md)

On December 13, Aravind obtained a separate Claude review and evaluated its findings. The original recovery decision is recorded at local development commit 51876fb and the owner reflection at 7225049. [Controlled-failure test](tools/controlled-failure.mjs) · [Claude review and dispositions](packet/audit-note.md).

Codex activity is recorded in [development evidence](evidence/development.json) and red/green test logs. Codex wrote the new code, ran the experiment and assembled its records. Aravind supplied the two quoted statements after reviewing the results in chat and the review judgments below.


**December 13, 2026. Reproducing the refusal.**

> On December 13, I ran `node JS5-replay-sponsorship.mjs` myself. The earlier gate returned `REFUSE` for the refusal sentence alone, but adding the unrelated “If you need an accommodation…” sentence changed the result to `ESCALATE`. The final gate returned `REFUSE` for the same full text. This confirmed that the fix handles my example. Broader sponsorship wording remains untested.

[My terminal output](evidence/sponsorship-refusal-owner-replay.json) · [Replay command](JS5-replay-sponsorship.mjs) · [Audit judgment](packet/audit-note.md)

**December 13, 2026. Checking the prediction against the trigger.** Aravind opened the two documents side by side. That changed his assessment of the reviewer’s finding. He found that the premortem had already named the title edit as the trigger. He treated the salary example as a wording inconsistency because both fields contribute to the same fingerprint. [Plan](packet/plan.md) · [Premortem](packet/premortem.md) · [Run record](CONTROLLED-FAILURE.md)

**December 13, 2026. Reviewing the boundaries.** Aravind accepted the need to show each blocker so he can review all three postings without rereading the sources. He questioned the board configuration finding because an independent restriction could be intentional. He also classified the JS1 placeholder as a packaging issue because the archived file ships with the packet. Aravind is keeping the actual sponsorship check and live release decision for himself. [Audit judgments](packet/audit-note.md) · [Transfer reflection](packet/transfer-reflection.md)
