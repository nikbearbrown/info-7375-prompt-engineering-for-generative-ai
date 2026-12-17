# Gates

Packet document 5 of 10. Previous: [plan.md](plan.md) · Next: [pre-mortem.md](pre-mortem.md)

The human approvals, each tied to what the approver saw.

## Gate 1: release an answer (in code)

| | |
|---|---|
| **When** | After an answer and its matching rows have been computed (`agent.py`, the "gate" step) |
| **Who** | The person running `python3 -m sponsorsql ask` (interactive), or a decision file written by that person (`--gate file`) |
| **What they see** | The full view built by `gate.build_view()`: the question, the source checksum, the model's interpretation and limits, the answer table, the SQL, the matching-row count, the first 20 matching rows, the evidence SQL, the count-versus-rows check, and the line "An LCA filing is not a job offer, a visa approval, or a promise of sponsorship." Then the view's SHA-256. |
| **Choices** | approve, refuse, or defer |
| **Bound to the view** | The decision records the view hash. `export_report()` writes the report only if the decision is *approve* **and** its hash equals the hash of the view now on screen. An approval file written for a different view becomes a deferral and writes nothing (test 8, failure case F9). |
| **What approval allows** | One local Markdown report in `outputs/answers/`. It contains the exact view, the approver, the note and the hash. Nothing is sent anywhere. |
| **Evaluation runs** | `--gate none`: answers are scored but never released. The stop reason is `answered_not_released`, so evaluation can't bypass the gate to export. |
| **Known limits** (independent review, finding 6) | The view includes SHA-256 values of the full answer and evidence rows, so rows past the display limit still bind the approval. But a file-mode approval is a JSON file anyone can write, isn't tied to a run id or a named person, and in file mode SponsorSQL doesn't display the view. Only the interactive mode shows the view to the approver. With the live adapter, a second run rarely reproduces the same view, so file mode is mainly useful with recorded replies. |

**Human observation evidence:** on 2026-11-23 the owner ran `ask --gate interactive` on the real data (D2, Boston, recorded Claude reply), saw answer 40 with its SQL and matching rows, and **approved**. Run `20261124T031329Z-4d8997` stopped `approved_and_exported` and wrote one report. Saved copies: [evidence/owner-gate-approve-2026-11-23.json](evidence/owner-gate-approve-2026-11-23.json) and [evidence/owner-gate-approve-2026-11-23-report.md](evidence/owner-gate-approve-2026-11-23-report.md); also in [evidence.md](evidence.md), section E. On 2026-12-17 the owner approved the same question again, on camera, in the demo recording: run `20261217T163503Z-6210d2`, same view SHA-256 `713713b8…`, saved as [evidence/owner-gate-approve-2026-12-17-demo.json](evidence/owner-gate-approve-2026-12-17-demo.json) and [evidence/owner-gate-approve-2026-12-17-demo-report.md](evidence/owner-gate-approve-2026-12-17-demo-report.md). Refuse and defer by a person are shown by tests and failure case F9 only.

## Gate 2: change the prompt contract or the answer keys (owner review, outside the agent)

| | |
|---|---|
| **When** | Before a new contract version is used for scoring, or before any change to a frozen key |
| **Who** | The owner |
| **What they see** | The diff between contract versions, and the development results before and after ([evidence.md](evidence.md)) |
| **Bound to** | The SHA-256 of each contract file, recorded in every results file (`contract_sha256`), and the key hashes in [evals/FREEZE.md](evals/FREEZE.md) |
| **Status** | **This gate was not followed.** Contract v2 was used for development round 2 and for the one-shot held-out run before the owner reviewed it (independent review, finding 1). The held-out set is therefore spent on a contract nobody approved. The owner reviewed v2 afterwards and **accepted** it on 2026-11-23 ([SIGNOFF.md](SIGNOFF.md)), so no new held-out set was frozen; the held-out score is still one taken before that review. The status line inside `evals/PROMPT-CONTRACT-v2.md` still says "awaiting owner review": the file is left unchanged because its SHA-256 is recorded in the results files. The owner checked the C1 table on 2026-12-17 (as run in the demo recording) and confirmed the numbers: the October query misses the key at levels I–III, and the recovery matches the key exactly. |

## Gate 3: ship, narrow, defer or stop (owner)

The final decision is the owner's, in [transfer-reflection.md](transfer-reflection.md) and [SIGNOFF.md](SIGNOFF.md). It's made from the evidence, not from a model's summary.
