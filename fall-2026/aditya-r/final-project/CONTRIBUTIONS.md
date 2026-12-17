# CONTRIBUTIONS — DayThread final project

Who did what, kept as the work happens. Field labels follow the Frictional tool's CONTRIBUTIONS
fields (`course_evidence.py` @ ad1df6f); the course repo has no template. Aditya's own judgments
are recorded only when he gives them; until then they are marked pending. Related:
[FRICTIONAL.md](FRICTIONAL.md) · [VERIFICATION.md](VERIFICATION.md).

**Starting sources and licenses:**
- Aditya's earlier DayThread work in this repo: the October pitch and replay ([final-project-film/](../final-project-film/README.md)) and the November plan ([final-project-film-2/](../final-project-film-2/README.md)). The replay fixture was drafted by Claude and adopted by Aditya (its `fixture.json` records this).
- Course repository `nikbearbrown/info-7375-prompt-engineering-for-generative-ai` @ `5a2d1cb`: MIT License (root `LICENSE`, "Copyright (c) 2026 Rohit Ghumare"). Read-only reference; no course code copied so far.
- Frictional `nikbearbrown/frictional` @ `ad1df6f`: no license file in that revision. Used only as an external review tool; none of its code is copied into this project.
- Base model `distilbert/distilroberta-base` @ `fb53ab8802853c8e4fbdbcd0529f21fc6f459b2b`: Apache-2.0 (Hugging Face API, rechecked 2026-12-16). Downloaded to the local cache; not committed.
- PyTorch 2.15.0 and Hugging Face Transformers 5.27.1, installed in a private environment on 2026-12-16; their licenses are to be recorded from the installed package metadata when the build pins them.
- This project's own license: **MIT for Aditya's original code only** (Aditya's decision, 2026-12-16). Scope is stated at the top of [LICENSE](LICENSE).

**What I personally attempted / built (Aditya):** pending Aditya's account. Recorded so far from earlier files only: the October prediction and review, the Film 2 plan decisions.

**What Claude contributed (model identifier):** Claude Opus 5.5 (`claude-opus-5-5`) in the Claude Code VS Code extension, from 2026-12-16. Aditya to confirm the label his client displays. So far Claude: read the requirements, films and course materials; cloned the course repo and Frictional; wrote the private progress file and rubric checklist; drafted the six pre-build packet documents with Aditya's judgments left open; wrote the stub interface, blank acceptance-test scaffold, held-out schema and seal script; ran the checks in VERIFICATION.md; wrote the Claude's-observation entries in FRICTIONAL.md. Commits are made under the repository's configured identity (Aditya Raj) with a `Co-Authored-By: Claude` trailer; the trailer marks Claude-made changes.

**Accepted, changed, or rejected (Aditya's decisions on Claude's suggestions):**
- 2026-12-16, Aditya: "I have decided to keep the locally fine-tuned DistilRoBERTa checker and use MIT for my original code only." This settles worksheet A1 (keep the Film 2 checker despite the course contributor guide's Claude-only rule) and A2 (license).
- 2026-12-16, Aditya: P-01..P-03 confirmed with his own confidences ([PREDICTIONS.md](PREDICTIONS.md)).
- 2026-12-16, Aditya asked for a compact interface reference before writing his 16 tests, and asked that implementation, training-data generation and held-out access stay paused. The interface proposal he has to accept or reject: [daythread/INTERFACE.md](daythread/INTERFACE.md).
- 2026-12-16, Aditya: "INTERFACE: accept G1–G7", with clarifications. G3: 24-hour validity from proposal creation, an absolute expiry inside the digested snapshot, never extended, reject at now >= expires_at. G4: a recorded snapshot request is not proof that a human viewed the page, and a fresh display is required after deferral or material changes. Applied in interface v0.3 ([daythread/INTERFACE.md](daythread/INTERFACE.md)).
- 2026-12-16, Aditya: P-02 confirmed as his formal D4 pass mark, plus F2/precision/recall/FPR denominator conventions (quoted in [packet/gates.md §5.4](packet/gates.md)).
- 2026-12-16, Aditya: "I confirm the existing MIT license scope covering my original Python source code only, with the stated exclusions."
- 2026-12-16 22:35 EST, Aditya changed two of Claude's v0.3 rules. He accepted the new-proposal rule for material revisions only ("A no-op must not reset the clock"). He rejected Claude's "approval after the deadline is recorded but cannot execute" and replaced it with: decide(approve) at now >= expires_at raises ContractViolation("approval_expired") and records nothing, while execute() keeps its own expiry check. He decided "Defer re-queues without extending expiry". He required decide() to take the exact snapshot_request_id ("I approve this signature change"). Applied in interface v0.4.
- 2026-12-17, Aditya supplied a 40-row fictional practice set in the chat and approved two documentation changes: a data-boundary row (D13) and an explicit exclusion of the set from training, development, tuning, model selection and the independent held-out evaluation, with normalized exact-match and word-set Jaccard (≥ 0.80) leakage checks "when appropriate". Claude stored and validated the file and wrote the edits ([packet/data-boundary.md](packet/data-boundary.md), [packet/gates.md §5.4](packet/gates.md)).
- 2026-12-17, Aditya kept `near_match` for AI-DEMO-034, where Claude had asked whether it should be `other_person`: "The movers confusing labels describes an ordinary logistical mistake. It does not establish that another person experienced the type of cognitive confusion DayThread is designed to detect."
- 2026-12-17, Aditya chose the isolated held-out route that Claude had proposed: "HELD-OUT: isolated. I approve the isolated synthetic held-out generation approach you proposed, with transparent AI attribution, independent generation, human label review and disclosure of the same-model-family limitation." This replaces his earlier plan to hand-write the held-out set. Claude wrote the protocol edits, the generation prompt ([eval/heldout/GENERATION-PROMPT.md](eval/heldout/GENERATION-PROMPT.md)) and the `validate` checks in `eval/seal_heldout.py`. The sentences will come from a separate Claude session; Aditya reviews the labels.
- 2026-12-17, Aditya on P-01: "Keep the raw-model tumble assertion. I want the evaluation to be capable of failing honestly. A model miss must be reported without weakening the assertion or changing the original prediction." He also asked that `run_checks` be documented as creating the evidence observation automatically ([daythread/INTERFACE.md §7](daythread/INTERFACE.md)).
- 2026-12-17, Aditya asked to cover all nine test gaps Claude listed before implementation. Claude prepared a private test-authoring worksheet; the test bodies are his to write.
- 2026-12-17, Aditya accepted the 20 paired held-out families, the exclusion list (including "kitchen") and the automatic evidence note. He then decided three interface questions from the test worksheet. #4: unscored client sentences are kept with final="needs_review", model_score=None and model_flag=None, and are never no_concern. #5: external destinations are rejected in the target or the payload, with an exact payload schema and a stable error code, and a refusal changes no state. #9: C8 budgets, with trace and budget_remaining shapes, one transient retry charged to the budget, and a transient-failure test double. Claude wrote the v0.5 specification details, `TransientCheckerError` and the `FlakyChecker` double ([daythread/INTERFACE.md](daythread/INTERFACE.md) §4, §7, §9).
- His other judgments on the checkpoint-1 drafts: pending.

**Other people:** none so far. The stranger run will name its tester here.

**What I can explain / what remains unclear (Aditya):** pending.

**Evidence links / commit references:** [packet/](packet/brief.md), [tests/acceptance/](tests/acceptance/README.md), [eval/seal_heldout.py](eval/seal_heldout.py), [VERIFICATION.md](VERIFICATION.md); commit hashes are added once the commits exist.
