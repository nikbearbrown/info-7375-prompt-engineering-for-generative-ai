# Premortem — prediction before trigger

2026-12-13. Codex predicts: after a reviewer says yes, one posting's pay changes but a caller reuses the old approval. A gate that checks only the word yes will release unreviewed content. Trigger: take a synthetic approved proposal, change its first item's title, retain the approval. Independent check: a separate Python standard-library SHA-256 implementation reads proposal and approval from disk and rejects the fingerprint. Save before/after, exit codes and stdout. Recovery: restore the original exact bytes, rerun both checks, mark the recovery machine-checked and human review pending. Never create a real owner's yes.

Related JS4 risks: an older API listing can revive a newer gone fact on a merge; instruction-like source text can become a grounded sponsorship claim. Regression tests must reproduce these before fixes. A conservative meaning checker may over-defer real prose; that is an accepted limitation requiring a person, not an instruction to guess.

See [controlled-failure record](../CONTROLLED-FAILURE.md), [evidence](evidence.md), and [audit](audit-note.md).

**After execution.** The predicted field in the opening example was pay. The trigger specified here and used in the experiment was the title. The owner accepted that restoration.
