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

**Decided by Ashwin, 2026-12-19. His words, unedited.**

- [ ] **Ship** — it does what it claims and the claims are sound
- [x] **NARROW** — it does something smaller than the brief, honestly
- [ ] **Defer** — not yet decidable; say what evidence would decide it
- [ ] **Stop** — it should not continue; say why

> **R4 — My decision is NARROW.**
>
> I would retain TraceCase as a supervised incident investigation, evidence verification and proposal
> review system. I would restrict its use to controlled environments and exclude autonomous
> remediation and production decision-making.
>
> The evaluation directly influenced this decision. All 35 Claim records passed citation verification,
> covering 92 citation references. However, only two of eleven held-out claims were fully supported,
> and the agent produced zero correct diagnoses across fourteen held-out runs.
>
> This distinction changed how I evaluate the system. I can establish that the evidence exists
> without establishing that the agent interpreted it correctly.
>
> The controlled failure demonstrated why I would retain the approval mechanism. I personally approved
> a temporary mitigation, deliberately changed the evidence, and observed the release being refused.
> Restoring the evidence did not restore the spent approval.
>
> I would not ship the unrestricted system because an incorrect recommendation can still appear
> credible. I would not stop the project because evidence collection, traceability and approval
> invalidation have demonstrated useful capabilities. Narrowing preserves those capabilities while
> limiting the consequences of incorrect reasoning.

**What would change my mind**, in his words:

> - Consistently demonstrated diagnostic improvement on a new, independently held-out evaluation.
> - Stronger claim support, particularly for causal and temporal assertions.
> - Independent human scoring with measured reviewer agreement.
> - Successful reproduction on other machines and across additional models.
> - Stronger reviewer authentication and coverage of relevant configuration changes outside
>   deployment history.
>
> I would establish acceptance thresholds before conducting a new evaluation.

### Every number in that decision, checked

Added by Claude Code so a reader can verify the decision against the repository rather than take it
on trust. Nothing here is his voice.

| his statement | where it is checked |
|---|---|
| "All 35 Claim records passed citation verification, covering 92 citation references" | [eval/FINAL-RESULTS.md](../eval/FINAL-RESULTS.md) — 35 of 35 Claim records, 92 of 92 references, 0 mismatched, 0 missing; computed by `agent.checker.verify()`, never by a person |
| "only two of eleven held-out claims were fully supported" | 2 supported, 3 partial, 6 unsupported across `results/held-out-{A,B}-scored.json`; eight of the eleven fail on rubric R5 |
| "zero correct diagnoses across fourteen held-out runs" | 0 correct. A person judged five of the fourteen against `true_cause` and none was right; four more were counted wrong mechanically, two produced nothing, and **two abstained correctly on `answerable: false` scenarios**, which are not failures |
| "I personally approved a temporary mitigation" | `ap-0001`, gate-log entry 21, 2026-12-17T17:10:24Z, on `dev-stale-cache-01-live-06` |
| "observed the release being refused" | entry 22, `fingerprint_changed`, 17:11:38Z |
| "Restoring the evidence did not restore the spent approval" | entry 23, `approval_spent`, 2026-12-18T01:38:11Z, naming entry 22's timestamp as what killed it — C-015 |

**Where the five conditions stand today**, so the decision records a distance and not just a wish:

| his condition | today |
|---|---|
| diagnostic improvement on a new independently held-out set | the current held-out set is spent — it has been seen. A new one would have to be built |
| stronger claim support on causal and temporal assertions | **rubric R5 is where eight of eleven held-out claims failed**, and R5 is the causal/temporal criterion |
| independent scoring with measured reviewer agreement | not started. One rater, no κ. Recorded as a limitation in [eval/FINAL-RESULTS.md](../eval/FINAL-RESULTS.md) and in Gap Account G2 |
| reproduction on other machines and models | a fresh clone runs under a different project root and HOME on **this** Mac, and on 2026-12-20 the **offline half** (suite, claimcheck, frontend) ran on a second Mac -- [../STRANGER-RUN.md](../STRANGER-RUN.md) §4. Docker, the live service, Ollama and the gate remain single-machine, which is what Gap Account G6 still covers. Another **model** is untested -- only `qwen2.5:7b` has ever driven a run |
| reviewer authentication, and configuration outside deploy history | **Gap Account G7 and G5.** Neither is fixable inside the freeze; both are named as future work |

### Consistency with R1 and R3

The three decisions say the same thing from three directions and none of them contradicts another:

| | decision | scope |
|---|---|---|
| **R1** ([brief.md](brief.md) §6.1) | the brief is confirmed | retained for supervised investigation, evidence collection and proposal review; withdrawn from autonomous remediation |
| **R3** ([audit-note.md](audit-note.md) §5) | the Gap Account is signed off | the sign-off "does not authorize production deployment or autonomous remediation" |
| **R4** (here) | **NARROW** | controlled environments only; autonomous remediation and production decision-making excluded |

R1 narrowed what he will *trust* it with, R3 bounded what the *review establishes*, and R4 is the
decision those two imply. **Narrow is not a hedge between ship and stop here** — it is the only
verdict consistent with 35 of 35 citations verified and 0 of 14 diagnoses correct, which is the
single finding this project exists to make legible.

## 4. What I will hand to an agent more readily

**Ashwin, 2026-12-19. His words, unedited.**

> I would delegate repetitive evidence collection, structured organization of logs and traces,
> regression test generation, documentation consistency checks and comparison of recorded system
> states.
>
> I would also use agents to propose alternative explanations and identify missing evidence, provided
> I can independently inspect the material behind their conclusions.

*Observation, not his:* §2 above says the same line fell in the same place during the build. Every
document whose claims cite a file was written by an agent and held; `scripts/claimcheck.py` is
documentation consistency checking handed to an agent and then run as a check; the Java regression
tests in `LiveDefectRegressionTest.java` are regression test generation after a live run found three
defects. The proviso in his second paragraph is the one the project tested hardest: three times an
agent offered a plausible explanation as a finding, and each time inspecting the material behind it
changed the answer.

## 5. What I will keep practicing myself

**Ashwin, 2026-12-19. His words, unedited.**

> I will retain responsibility for defining success criteria, designing evaluation boundaries,
> interpreting conflicting evidence, distinguishing symptoms from root causes and deciding whether a
> proposed action is justified.
>
> I will continue practicing independent debugging, system design, testing assumptions and reviewing
> failure recovery. The repeated corrections during this project showed me how easily a plausible
> explanation or passing test can create confidence that the underlying evidence does not justify.
>
> The final responsibility for accepting risk and authorizing an action remains mine.

*Observation, not his:* "distinguishing symptoms from root causes" is the distinction that produced
this project's sharpest result. On `dev-stale-cache-01-live-06` the citations were valid, the claims
were supported, and the diagnosis was still incomplete — reverting `dp-0002` cuts the stale window
from an hour to a minute without explaining why one key was never invalidated. A mitigation, not a
fix. No automated check in this repository can tell those apart, and §3's decision is what follows
from that.

---

### Facts available to §3, if useful

**Refreshed 2026-12-19.** Four of the six bullets here were written on 2026-12-16 and had gone
stale; the decision in §3 must not be taken against numbers that have moved. The superseded
versions are kept at the end of this section.

- **1,051 tests**, offline, stdlib only, green under Python 3.9.6 and 3.15.3, clean under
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
