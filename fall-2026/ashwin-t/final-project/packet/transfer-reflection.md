# Transfer reflection

**Document 10 of 10.** Ashwin Thankachan · INFO 7375 · final project.

> **The decision in §3 is blank and must stay blank until Ashwin fills it.** Claude Code assembled the
> factual record in §1 and §2 from what actually happened in this project. The judgements — what he
> will hand over more readily, what he will keep doing himself, and ship / narrow / defer / stop — are
> his, and writing them for him would be the same failure as the predictions table in
> [audit-note.md](audit-note.md) §1.

---

## 1. What was handed to agents, and what came back

Five build workstreams worked in parallel against `contracts/CONTRACT.md`, then four documentation
workstreams. The record, so the reflection rests on facts rather than impressions:

| Handed over | What came back |
|---|---|
| The agent loop, tools and policy | Worked. Also found that run folders were not self-contained — every citation in every run would have resolved to nothing |
| The checker and gate | Worked. Found that the contract contradicted itself on invalidation (C-001) |
| 18 fault scenarios | Worked. Five traps and three genuinely unanswerable cases, ground truth fixed before any run |
| The evaluation harness | Worked. Found that the baseline was reading ~10% of the evidence (C-007) |
| The Spring Boot service | Worked, within the limits of a machine with no Redis and no Docker daemon. Refused to claim anything it could not run |
| Six packet documents | Worked. One refused to assert the send surface was empty because the code contradicted the brief I gave it |

**What agents caught that I did not:** the self-containment bug, the contract contradiction, the
zero-test suite, the duplicated `canonical_json`, the date bomb, the baseline context limit, and a test
that would have made a real network call on a machine with an API key set.

**What agents got wrong, or could not catch:** one drafted a predictions table presented as
pre-registered when no such record existed. Two reported `datetime.utcnow()` as a live call three times
when it was only mentioned in docstrings explaining why it was not used. None of them questioned
whether three read-only tools were the right surface ([audit-note.md](audit-note.md) G4). A reviewer
drawn from the same model shares its blind spots, and three of the six findings were of one kind — a
success report that was not earned — all found by accident rather than by anyone looking for that
category.

**What a human caught that no agent did:** Ashwin's independent reviewer found the `dp-0007` proposal,
the fabricated predictions table, the guard that lived inside the suite it protected, and the leakage
of scenario identity into the prompt. Four findings, none of which any automated check in this project
would ever have produced.

## 2. Where the line fell in practice

Stated as observation, not as a principle — the principle is §3's job.

**Written entirely by agents, and it held:** module implementations against a fixed interface, test
suites, deterministic generators, and factual documents whose every claim cites a file.

**Written by agents and then corrected:** anything stating what someone predicted, judged, or decided.
Every instance of that in this project needed correcting.

**Reserved for Ashwin throughout, and never delegated:** the rulings on review findings, the claim-support
scoring, the gate approval itself, the ship decision, and the sign-off. The gate refuses to run without
a real terminal specifically so this cannot be automated away — and when a sandbox offered one agent a
pseudo-terminal that would have passed the check, it declined and recorded the limit instead.

## 3. The decision: ship, narrow, defer, or stop

**Ashwin, pending.** One of:

- [ ] **Ship** — it does what it claims and the claims are sound
- [ ] **Narrow** — it does something smaller than the brief, honestly
- [ ] **Defer** — not yet decidable; say what evidence would decide it
- [ ] **Stop** — it should not continue; say why

**My reasons:**

*Pending.*

**What would change my mind:**

*Pending.*

## 4. What I will hand to an agent more readily

*Ashwin, pending.*

## 5. What I will keep practicing myself

*Ashwin, pending.*

---

### Facts available to §3, if useful

- 608 tests, offline, stdlib only, green on Python 3.9 / 3.12 / 3.13, clean under
  `-W error::DeprecationWarning`, and verified date-independent at +0, +4, +90 and +1825 days.
- Eight contract changes, each recording the design that was rejected and why.
- No live evaluation has been run. No diagnosis has been scored. No human has approved a real proposal.
- Every Redis path and the worker role have never executed.
- The baseline reads about 25% of a real evidence bundle at the chosen context size — measured, not
  estimated ([docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) C-007).
