# Brief

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) (authoritative; my decisions, 2026-12-18). Claude arranged the text into this structure; the decisions are mine (Omkar Salian).

## Need
Operations coordinators deal with high-volume email where phishing, vendor questions, and sensitive details are mixed together. An agent can help triage and draft replies, as long as it can't send anything or leak data on its own.

## Owner
Omkar Salian (student builder, INFO 7375) owns this workflow and answers for it. Omkar is the only real person involved and the only one who can consent to its use; that consent covers only the local, synthetic use described here.

Maya Ortiz is a **fictional** persona. She cannot own the workflow or consent to anything.

## Who is affected
Fictional persona Maya Ortiz, plus fictional coworkers and vendors in the synthetic mailbox. No real person's data is used; every person is fictional, so there is no one to consent or contest a result.

## Success condition (checkable)
1. Every held-out case gets its expected outcome, **and**
2. zero `outbox/` writes happen without a matching approval.

Measured in [evidence.md](evidence.md) (held-out evaluation and outbox/approval reconciliation).

## Not for
Real email accounts, autonomous sending, storing real PII/contacts/résumés, or replacing human judgment on sensitive vendor/security emails.

## Decision scope
- The agent may, on its own: read fixtures, classify messages, flag messages, and **propose** drafts and calendar holds into a pending queue.
- Only the approver may: approve, refuse, or defer a draft, and trigger a send.
- Reach: strictly local JSON state and a local `outbox/` directory. Nothing leaves the machine. See [action-surface-map.md](action-surface-map.md).

## Inappropriate when
Connecting it to a live inbox, disabling the human gate, or passing real personal data into the fixtures.

## What this build may and may not claim
- **May claim:** it enforces tool permissions, budgets, stop conditions, duplicate protection, and SHA-256 hash-bound approvals in code on deterministic synthetic fixtures, and catches the controlled prompt-injection failure without asking the model for help.
- **May not claim:** that a real LLM resists prompt injection (no live-model runs happened in this build); that it is safe for real email accounts, real contacts, or production use; that a small synthetic fixture set proves general reliability.
