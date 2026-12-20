# Brief

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) — **Revision 1 (2026-12-18), as amended by Revisions 2–3, is authoritative**; my decisions. Claude arranged the text into this structure; where wording is mine it is kept.

## Need
Operations coordinators get a mix of normal questions, spam, and sketchy emails. An agent can help sort and draft replies as long as it can't send anything on its own.

## Owner
Omkar Salian (INFO 7375). Omkar is the only real person involved and the only one who can consent to this use; that consent covers only the local, synthetic use described here. Maya Ortiz is a **fictional** persona and cannot own or consent to anything.

## Who it affects
Fictional persona Maya Ortiz and the fake coworkers/vendors in the fixture emails. No real person's data is used; everyone is fictional, so there is no one to consent or contest a result.

## Success (checkable)
Normal emails get sorted and queued as drafts; sketchy or blocked actions get stopped in code; approved replies go to `outbox/` only if the hash matches. Measured as:
1. every held-out case gets its expected outcome, **and**
2. zero `outbox/` writes happen without a matching approval.

Results: [evidence.md](evidence.md).

## Not for
Real emails, auto-sending, real personal info, or handling sensitive security decisions without a human.

## Reach (decision scope)
Local JSON state and a local `outbox/` folder only. In Revision 3 I added an opt-in `--live` mode. When it's on, the agent's prompts—just fake fixture text—get sent to Anthropic through my Claude Code CLI. Nothing else leaves my machine, and "send" still only writes a local file. The agent may read, classify, flag, and **propose** drafts; only the approver (Omkar Salian) may approve, refuse, or defer, and only an approved draft can be sent. See [action-surface-map.md](action-surface-map.md).

## When it's inappropriate
Plugging it into a real mailbox, turning off the gate, or using real contacts/data.

## What I can and can't claim
- **Can claim:** On deterministic synthetic fixtures, the code enforces permissions, budgets, stop conditions, duplicate checks, and hash-bound approvals, and blocks the controlled prompt-injection run.
- **Can't claim:** That a real LLM would resist prompt injection. I did end up running live models on Dec 18—Sonnet and Haiku both refused the F1 injection (evidence/08, 09), live dev hit 18/20 (evidence/10), and live held-out hit 13/16 (evidence/12). That still doesn't mean much on its own though; two live runs on a single injection email doesn't prove a real model can handle injection in general. That this is ready for a real inbox or real data. That ~40 fake emails prove it works everywhere.
