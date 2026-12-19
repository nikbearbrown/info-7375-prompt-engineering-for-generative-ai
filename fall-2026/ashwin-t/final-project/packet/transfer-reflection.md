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
success report that was not earned.

*Corrected 2026-12-19.* This paragraph used to end "— all found by accident rather than by anyone
looking for that category," and [audit-note.md](audit-note.md) G3 establishes that this is wrong.
Checked against `FRICTIONAL.md`, `docs/CONTRACT-CHANGES.md` and the git log: **F2** was found by a
cross-module test written to prove something else, which is the accident; **F4** announced itself
when a test written on 2026-12-14 turned the suite red on 2026-12-16, which is not an accident but
a date bomb going off; and **F3's discovery route is not recorded anywhere**, so claiming it was
found by accident asserts something nothing establishes. Two of the six discovery routes are not
written down at all, which is itself the honest finding.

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

**Refreshed 2026-12-19.** Four of the six bullets here were written on 2026-12-16 and had gone
stale; the decision in §3 must not be taken against numbers that have moved. The superseded
versions are kept at the end of this section.

- **1,047 tests**, offline, stdlib only, green under Python 3.12.x and 3.15.3, clean under
  `-W error::DeprecationWarning`, and verified date-independent at +0, +4, +90 and +1825 days.
- **28 contract changes** (C-001 to C-028), each recording the design that was rejected and why.
- **The evaluation has run and both human passes are closed.** All 18 scenarios against
  `qwen2.5:7b` through ollama, both experiment arms; **35 of 35** applicable claims labelled against
  the rubric; **30 of 30** applicable diagnosis verdicts recorded against ground truth.
- **The result is poor, and it is the central fact §3 has to weigh.** **1 correct diagnosis of 22**
  on dev, **0 of 14** held out. Of the eleven held-out claims scored, **2 are supported**, 3 partial,
  6 unsupported — eight of the eleven failing on rubric R5. The machinery worked: **35 of 35 Claim
  records verified clean** by the checker, which is exactly the gap between citation validity and
  claim support that this project exists to show.
- **A person approved a real proposal and the gate refused the release.** One `approve` on
  `dev-stale-cache-01-live-06` at 2026-12-17T17:10:24Z, then `fingerprint_changed`, then
  `approval_spent` — the second refusal standing after the original evidence was restored.
- **The service ran.** Whole stack in Docker on 2026-12-19; every Redis path and the worker role
  executed; three defects only a live run could surface, found and fixed.
- The baseline reads about 25% of a real evidence bundle at the chosen context size — measured, not
  estimated ([docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) C-007).

> *Superseded, written 2026-12-16:*
>
> - 608 tests, offline, stdlib only, green on Python 3.9 / 3.12 / 3.13, clean under
>   `-W error::DeprecationWarning`, and verified date-independent at +0, +4, +90 and +1825 days.
> - Eight contract changes, each recording the design that was rejected and why.
> - No live evaluation has been run. No diagnosis has been scored. No human has approved a real proposal.
> - Every Redis path and the worker role have never executed.
