# What Ch13–15 require for JS5 (extracted by a Claude Code subagent, 2026-12-10)

Read with `git show origin/main:chapters/1{3,4,5}-*.md`; line numbers approximate (±1). This is a working note, not a source: open the chapter line before citing it.

Note: "skip at least half" is in the brief only, not the chapters. Nearest: Ch13 ~L68 "At least one case should require refusal, or a system that always proceeds can appear perfect"; ~L221 "boundary and refusal cases whose correct outcome is to stop".

## Ch13 — gate (APPROVAL.md)
- Proposal fields (L35-48): action, target, reason, effects, evidence, rollback. Rollback must admit "no complete rollback" (L201). "Filling every field is structural validity" (L52).
- Scope (L193-199): one execution / environment / time window / data set / max effect; single-use needs decision ID + consumption state, consumed atomically at the effect boundary. Bind only identities whose change should force reconsideration (a judgment).
- Expiry (L197): explicit time basis + zone; new evidence can invalidate early; revocation records who/authority/which proposal/in-flight handling. Pass `now` into the check (L209).
- Predicate (L209): authorizes one bounded attempt iff approved is exactly True, approver nonblank, recorded fingerprint == fresh fingerprint at the effect boundary, not expired, not revoked, not used. "Absence, silence, a timeout, a model's confidence, and a favorable automated score authorize nothing. Refusal and deferral are recorded outcomes, not errors." Reference predicate L113-121; True = shape + content binding, not consent (L125).
- Wrong versions tests must catch (L211): (1) fingerprint only named fields (extra `"environment":"production"` ignored); (2) truthiness on approved ("no" approves); (3) two-step check-then-mark consumption.
- Fingerprint (L74-106, L127): json.dumps(sort_keys=True, separators=(",",":")) → SHA-256 hex. Not a signature (L106). Bind content (hash), scope+time (code), person (no code can). Bind the representation the person saw (L246). On mismatch: show changed fields, return to review; never let the model argue the old approval still applies (L246).
- Refuse/defer/escalate as genuine choices, no dark patterns (L244); deferral example L272; escalation without impersonating an approver (L246, L418). "If every decision is yes, ask whether reviewers have real options" (L264).
- Eval set (L219-238): lock expected outcomes before running; record exclusions (L68); include one structurally complete but substantively weak case; no percentage from a tiny fixture; graders sharing assumptions are not a second opinion (L238); separate metrics task success / invalid action rate / reviewer burden (L70, L310).
- Attention budget (L248-264): volume trap; labelled capacity assumption, not measured; policy chosen before the model labels its own work urgent; report simulated count, capacity, blocked, escalation rule; "Timeout, absence, and queue delay are not approval."; "Safe throughput is lower than agent production" is a design finding.
- Who decides (L205-217): resolved identities, re-decision identities, a decision owner as a role that can be asked, review budget — "These are your choices. No model produced them." Claude can attack the gate, cannot write it (L217).
- Write before running: one dated failure sentence (L213). Claim limit (L215): binding, expiry, single use under fixture clock + simulated approver; not that a person reviewed/understood/was authorized.
- Simulated reviewer decision = "a labeled fixture and not a decision" (L337).

## Ch14 — register
- Five human decisions (L33-35): Owner (what they may stop), Threshold (signal + response), Retention (copies, duration, deletion check), Consultation (who, what it could change, pending), Recourse. "Claude can draft all five … cannot accept any of them for you." Unaccepted → "unresolved" + constraint (L43).
- Validator fields (L59-68): owner, purpose, data_classes, retention_days, approver, evaluation, incident_contact; allowlist public/synthetic/internal else review-required; `isinstance(days,int)` lets True pass (L47).
- Data (L212-218): why, minimum, access, clock start, deletion method + check; trace every copy (prompt, fixture, log, provider, cache, export, repo history, backup). "'Removed from this dictionary' is not 'erased everywhere.'" Labels by real policy (Ch15 L122).
- Owners (L198-204): "A mitigation without an owner is a wish…"; pause authority; escalation if owner unavailable; agent never nominates itself.
- People (L226-238, L262): consultation counts only if it could change something; "invented agreement is not consent"; five recourse questions; contestability = genuine reconsideration.
- Deferral (L266-268): when to defer; record why + what would justify reconsideration; "A register that can only say 'go' is a rubber stamp with a form attached."
- Decision note (L304-306): what Claude proposed, what a person added/corrected, evidence, interests, named human recommendation; highlight sentences that only repeat Claude.
- Verb ladder (L176): listed / confirmed / exercised / verified. Failure names (L274): Complete form absent responsibility; Mitigation mismatch; Unobservable threshold; Consent by simulation; Compliance theater; Permanent pilot.
- Claude as challenger prompt (L291-295); mark lines Claude drafted vs changed (L333-343).

## Ch15 — supervised run
- Controlled failure (L166-191): predicted before (lead pre-mortem entry, L144), prediction-lock never edited (L178); casebook 8 items: prediction, sanitized input+provenance, action, system-reported outcome, independently observed outcome, gap, containment/recovery decision, remaining uncertainty. Recovery is not re-asking Claude; changed proposal goes through the gate again; preserve failed output.
- Independence (L96, L174, L368): "fails differently"; two Claude prompts sharing context aren't independent; failure name Shared-check dependence (L340).
- Claim graph (L211-240): columns Claim | Producing mechanism | Evidence | Decision owner | Residual gap; orphans removed/narrowed/pending; circular support; contradiction pass; freeze review candidate by digest.
- Ten docs (L57-72, L120-128): brief, data-boundary, action-surface-map, plan, gates, pre-mortem (hyphen), evidence, artifact, audit-note, transfer-reflection; contents per L120-128; required cross-links L128 (brief success→evidence; data boundary→action map; plan→gates; pre-mortem→audit-note failure; transfer-reflection→controlled recovery). Validator: in-root, file, ≥40 chars — ten files of `x` pass.
- Audit note (L193-209): predict 3 located findings (one naming two artifacts), critique without edits, table finding / located / genuine-FP / reasoning / action (Revise / Defend / Acknowledge); score predictions. Gap Account: contingent miss vs structural gap for this review (relationship, unstated domain experience, stakes asymmetry); name evidence/person who can close it. Halt test (L398).
- Decision (L280-316): compare ship/narrow/defer/stop on same criteria; human supplies weights; sensitivity tests (L292); recommendation contents (L294) incl. one sentence of epistemic restraint; Memo A/B (L298). Transfer: one delegated, one practiced, one retained, each with transcript line (L316); thin-sentence test (L402). AI must not invent consent/approvals/decisions/reflection (L408-410).
- Sign-off (L258-278): Cleared by = named person per gate or "SIMULATED, not a person"; verbs recorded/computed/tested/inspected/reviewed.

## Prerequisites
- frictional.md: dated entries; attempts, friction (don't invent), human/AI contributions (accepted/changed/rejected), learning/uncertainty, traceability (commits/prompts/tests). Never fabricate timestamps.
- github-submission.md: folder (repo uses fall-2026/), README with commands + credits, push, Canvas gets folder link + final hash, upload matches, no credentials/private conversations.
- relative-quartile.md: specificity, execution & evidence ("Never represent a simulation as a live run"), understanding, refinement.
