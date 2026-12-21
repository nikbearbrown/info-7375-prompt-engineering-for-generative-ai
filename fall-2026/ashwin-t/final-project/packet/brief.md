# Brief

**Document 1 of 10.** Ashwin Thankachan · INFO 7375 · final project · 2026-12-16.

> Claude Code drafted this brief. I confirmed the scope on 2026-12-19 (§6.1).
> **I rewrote §1 and §6 myself on 2026-12-20**, after the evaluation, replacing
> the drafted wording. No AI assistance was used for either.

---

## 1. The need

When a customer sees an old price, I want to know what changed and whether the
proposed fix addresses the cause. TraceCase brings the deployment history, logs
and request traces together so I can check the explanation against the evidence.

I need to be able to reject a plausible fix. In the stale-price case, rolling back
the cache lifetime from an hour to a minute would shorten the problem. The update
would still leave the old price in the cache. That distinction is why I kept the
release decision with the reviewer.

## 2. Who owns it

Ashwin Thankachan, as a course project and a portfolio piece. There is no team, no user base and no
operator other than me. Nobody else is depending on it, which is the main reason it is safe to let it
be as limited as it is.

## 3. Who is affected

| Who | How |
|---|---|
| The person at the gate | Reads a proposal and approves or refuses it. Their name and statement are recorded permanently |
| Whoever runs the demo service | Only the service in `service/`. TraceCase cannot touch anything else |
| A reviewer or grader | Opens the packet and tries to reproduce it from a fresh clone |
| Nobody else | No customer data, no third party, no live production system. See [data-boundary.md](data-boundary.md) |

The approver is the one with real exposure, and it is reputational rather than technical: their name
goes next to a decision. That is the point — a gate whose record cannot be traced to a person is not a
gate — but it is also why committed evidence uses a declared fictional identity
([DATA-POLICY.md](../docs/DATA-POLICY.md) §4).

## 4. What success looks like

Success is **not** "the agent diagnoses correctly most of the time." A 7B model reading synthetic logs
will be wrong often, and a project that needed it to be right would be a project built on a hope.

Success is that **you can tell when it is wrong, before acting on it**:

1. Every claim cites a locator, and the checker can prove the locator still resolves to the same bytes.
2. A proposal whose action names something that does not exist is refused, not shown to a person.
3. An approval binds to one exact proposal. If the evidence or the world moves, release refuses.
4. "I don't know yet" is an available answer, and counts as correct only on scenarios labelled
   unanswerable *before* any tuning.
5. The three numbers — citation validity, claim support, diagnosis accuracy — are reported separately
   and never merged into one figure.

Point 5 is the one I would defend hardest. Merging them produces a single number that looks like
competence and hides which part failed.

## 5. What it is not for

- **Not for production.** It has been run against synthetic scenarios and one local service.
- **Not an autofixer.** It proposes; it never applies. The release record says `"applied": false`.
- **Not a monitoring tool.** It does not watch anything. It is pointed at a failure that already
  happened.
- **Not a judge of its own reasoning.** The checker verifies that a citation resolves, never that the
  evidence supports the conclusion. That split is deliberate and is the project's central claim.
- **Not general.** Three read-only tools — logs, traces, deploys. A cause living in configuration,
  metrics or database state is invisible to it by construction
  ([audit-note.md](audit-note.md) G4).

## 6. What would make it inappropriate

I would stop using TraceCase if reviewers approved proposals without checking the
evidence, or if a wrong diagnosis could trigger a change before anyone verified it.
A gate that constantly blocks harmless changes also gives reviewers a reason to
bypass it. That risk informed [C-001](../docs/CONTRACT-CHANGES.md).

I would also stop if the evidence included data I had no permission to send.
The local adapter keeps prompts on the machine. The `anthropic` adapter sends
them outside it ([data policy](../docs/DATA-POLICY.md) §1).

On December 16, I had no live scores to support a claim about diagnosis quality.
The evaluation gave me a specific limit. The agent produced one correct diagnosis
in 22 development runs and none in 14 held-out runs. I would use it to collect
evidence and review proposals under supervision.

### 6.1 Ashwin's confirmation, 2026-12-19

Recorded in his own words, unedited, and reproduced from [MY-WORDS.md](../MY-WORDS.md).

> R1 — Confirmed, with one refinement.
>
> Section 1 accurately describes what I set out to build. My objective was to investigate service
> failures using observable evidence while retaining human control over consequential actions. The
> investigation is useful, but the ability to challenge a recommendation and refuse an unsafe action
> is the most important part of TraceCase.
>
> Section 6 still reflects the conditions under which I would withdraw the system.
>
> I would add that the evaluation has changed what I am willing to trust it with. Zero correct
> diagnoses across fourteen held-out agent runs and only two fully supported claims out of eleven
> demonstrate that resolving citations is insufficient to establish diagnostic correctness.
>
> I would retain TraceCase for supervised investigation, evidence collection and proposal review. I
> would withdraw it from autonomous remediation or any environment where an incorrect recommendation
> could be acted upon without meaningful independent verification.
>
> I remain responsible for the final decision.

**What the results show.** Across the evaluation, all 92 references in 35 claims
resolved. On the held-out set, only 2 of 11 claims were fully supported. Of the
14 held-out agent runs, seven produced incorrect diagnoses, five abstained and
two returned no answer. Two abstentions were appropriate because the cases were
unanswerable. [Final results](../eval/FINAL-RESULTS.md) separate those outcomes.

**Scope, as confirmed:** supervised investigation, evidence collection and proposal review — **not**
autonomous remediation, and not any setting where a wrong recommendation could be acted on without
independent verification. This did not pre-empt R4, the ship / narrow / defer / stop decision in
[transfer-reflection.md](transfer-reflection.md) §3, which was taken separately later the same day and
agrees with it: **NARROW**.

## 7. What exists today

A working agentic system — budgeted loop, three read-only tools behind an allow-list enforced in code,
a citation checker, an approval gate with fingerprint invalidation and an action-groundedness check —
plus 18 fault scenarios with ground truth fixed before any run, an evaluation harness that keeps three
numbers apart, and a Spring Boot demo service.

**What did not exist when this was drafted, 2026-12-16:**

> What does not exist: a completed evaluation, a human scoring pass, a real approval, and any Redis path
> or the worker role. [evidence.md](evidence.md) separates what was run from what was only inspected.

**All four of those have since happened. Corrected 2026-12-19;** the sentence above is kept because
it was true when written and a brief that quietly updates itself is worth less than one that shows
what moved.

| Claimed missing | Status on 2026-12-19 | Where to check |
|---|---|---|
| a completed evaluation | run — all 18 scenarios, both arms, both experiments, against `qwen2.5:7b` through ollama | [eval/FINAL-RESULTS.md](../eval/FINAL-RESULTS.md) |
| a human scoring pass | closed — **35 of 35** claims labelled, **30 of 30** diagnosis verdicts recorded | `python3 scripts/scoring_progress.py` |
| a real approval | granted — one `approve` in a 30-entry gate log, then release refused `fingerprint_changed` and `approval_spent` | `evidence/approvals/gate-log.jsonl`, [gates.md](gates.md) |
| any Redis path or the worker role | executed — the whole stack ran in Docker on 2026-12-19, and three defects only a live run could find were fixed | [docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md) |

[evidence.md](evidence.md) still separates what was run from what was only inspected, as of its own
date of 2026-12-16. §4 of that document and §7 of [artifact.md](artifact.md) carry the same
reconciliation.

**What still does not exist**, on 2026-12-19: a second rater for the scoring pass, a run on any
machine but this one ([audit-note.md](audit-note.md) G6), and any contact between the agent and
evidence a real service produced — the 18 scenarios are generated, not recorded.
