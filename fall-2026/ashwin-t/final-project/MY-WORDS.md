# My words

Ashwin Thankachan · INFO 7375 · TraceCase final project.

Everything in this file is mine. Claude Code transcribed it and added the evidence links; the
judgements, the predictions and the reasoning are my own. Where Claude wrote something and I only
agreed to it, this file says so rather than letting it pass as mine.

This file exists because of a specific failure. An earlier draft of
[packet/audit-note.md](packet/audit-note.md) presented four items as predictions written before a
critique, when no such record existed — they had been composed after the findings were known. My
reviewer caught it. The correction is in audit-note §1, and this file is the practice that stops it
happening again: predictions get written down and committed **before** the review they are about, so
git timestamps them independently of anything I or Claude later claim.

---

## 2026-12-16 — predictions for the next independent review

**Pre-registered. Recorded before the review ran, committed on its own so the ordering is provable.**
These are predictions about the *upcoming* review only. They are not retroactive, and they must not be
edited after the review reports. If I am wrong, the wrongness stays on the page.

### P-R1 · I trust the gate more than the agent

I trust the approval gate more than the investigation agent, because the gate's behaviour is governed
by explicit rules — a fingerprint, a window, a comparison — and the agent's is not.

But I expect edge cases where a valid proposal still recommends an incorrect action. Valid and correct
are different things, and I think the review will find somewhere that gap is still open.

*Relevant evidence when this is scored:* [docs/CONTRACT-CHANGES.md](docs/CONTRACT-CHANGES.md) C-004,
which added an existence check on the action target but explicitly does **not** check correctness;
[evidence/runs/demo-integration/FAILED-RUN.md](evidence/runs/demo-integration/FAILED-RUN.md), the run
that proposed reverting a deploy that was never there.

### P-R2 · The model will struggle to tell similar symptoms apart, and to say "I don't know"

My main concern is whether the model can distinguish between similar failure symptoms, and whether it
can recognise when there is not enough evidence to reach a conclusion at all.

I expect the ambiguous scenarios to be the hardest ones. I expect it to prefer producing an answer over
abstaining.

*Relevant evidence when this is scored:* the three scenarios marked `answerable: false` in
[faults/catalogue.json](faults/catalogue.json) — `stale-cache-03`, `exhausted-connection-pool-03`,
`gc-pause-02` — where the only correct output is "I don't know yet"; and the five marked
`deliberate_failure: true`, which are built to make a confident agent wrong.

### P-R3 · Offline setup will be fine; Docker and the local model will not

I expect the offline parts to be straightforward for another person to run — standard library, no key,
one command.

I expect Docker and the local model configuration to be where a stranger gets stuck.

*Relevant evidence when this is scored:* [STRANGER-RUN.md](STRANGER-RUN.md) when it exists;
[service/README.md](service/README.md)'s verified / not-verified table, which currently records that no
container in `docker-compose.yml` has ever been started on this machine.

---

## Decisions I have made

Recorded as I make them, so the reasoning is not reconstructed later.

**2026-12-16 · Build TraceCase, not the job-search agent.** Claude proposed consolidating JS1–JS5 into
the final project, on the grounds that it already had 92 passing tests and a packet. I rejected that.
JS1–JS5 were separate graded coursework. TraceCase is the project I pitched in the film and it is the
one I want to build. Claude accepted this and did not raise it again.

**2026-12-16 · Install Ollama and run qwen2.5:7b locally.** Claude had asked three times about model
access and I had not answered. I chose the local model over API credits: it is free, it runs offline,
and it means the evaluation can be reproduced by anyone without an account. It also finally closes the
open question the November film left on screen — B18 said model access was unresolved, and it was still
unresolved a month later.

**2026-12-16 · A fictional approver identity in committed evidence.** Approval records carry a typed
name, and a gate log is append-only by design, so a real name once committed is in git history
permanently and cannot be removed by any later deletion procedure. Committed evidence therefore uses a
fictional on-call engineer. The person operating the gate is still me; the recorded identity is not.

### 2026-12-16, evening — rulings on the evaluation design

**Context size: 32768.** *"I would rather spend additional evaluation time than unnecessarily
disadvantage the baseline."* Verified reliable at 99.7 s per call. At that size the baseline still
reads only about 25% of a real bundle, which is worse than the ~42% Claude estimated when it put the
choice to me — the corrected measurements are in [C-007](docs/CONTRACT-CHANGES.md).

**Orientation: an inventory in the prompt, not a new tool.** The agent gets a read-only list of the
service names, trace ids and deploy count present in its run. Scenario names, fault families and
ground truth stay excluded. It is a directory listing, which is what an engineer sees on arrival.

**The tools already did what Claude said they could not.** Claude's diagnosis of the first failed live
run was that the agent had no way to discover what existed. I checked: `read_deploys` takes empty
arguments, `query_traces` discovers traces without an id, and `read_logs` defaults to `api`. All three
work with no arguments. The capability was always there — the prompt hid it, and its own schema example
taught the model to pass the literal string `service_name`. Claude verified this and corrected itself.
**The fix is to describe the tools honestly, not to add a fourth.**

**P-R2 is not confirmed by that run.** Claude told me the failed run confirmed my prediction about
ambiguous symptoms and abstention. It does not. It shows a tool-use failure — the model copying a
placeholder out of the prompt. My prediction was about distinguishing similar symptoms and knowing when
to abstain, and nothing has tested that yet. A prediction scored against the wrong evidence is worth
less than no prediction, and this is the second time a pre-registration in this project nearly got
marked against something it did not say.

**Experiment B keeps all 18 scenarios.** *"I don't want to exclude difficult cases simply because the
selection rule performs poorly on them."* Ten of the eighteen contain no error-level log lines at all,
so the selection rule's severity priority does nothing for them and the decisive evidence may be
sampled away. Those ten are reported separately from the other eight, and development stays separate
from held-out. Four groups, never averaged.

**Both arms get the same inventory in experiment B, derived only from the matched subset.** An
inventory listing services whose lines were sampled away would hand the agent knowledge the baseline's
evidence does not contain, which is the asymmetry B exists to remove.

**Timing: expose what the provider actually measures.** `load_duration`, `prompt_eval_duration`,
`eval_duration` and the token counts, with warm and cold recorded separately. Cold start has been
measured at both 55.1 s from disk and 7.0 s page-cached — the same figure varying eightfold — so a
single number for it would be misleading.

---

### 2026-12-17 — rulings on the context overflow

**Options 1 and 3, together. Budget the prompt, cut the step budget to 8. Keep all 18 scenarios.**
Raising `num_ctx` was on the table and I turned it down: it postpones the overflow rather than fixing
it, and it puts the two arms under different context limits, which stops them being a comparison. The
sample is not where I am buying time.

**The agent manages its context deliberately, and these four things are not droppable:** the
instructions, the available tools, the investigation history, and references to the evidence it has
collected but cannot quote. Deduplicate and prioritise *before* dropping anything. Keep the complete
raw evidence on disk, so anything left out of a prompt is still retrievable — if a run fails I want to
be able to ask whether the answer was in the part the agent was never shown.

**Stop the agent repeating a call when the evidence has not changed.** It should notice it has already
done that investigation and either try something else, conclude, or abstain. Four identical
`read_deploys` calls in one run is not a reasoning style, it is a waste of my evening.

**Record per step:** prompt size, actual input tokens, omitted evidence, model latency, truncation
status. The last run's failure was invisible in its own evidence, which is why it cost 68 minutes to
notice.

**Investigate the 68 minutes rather than patching around it.** We agreed a 900-second budget. One call
ran 2904 seconds. I want it verified that the budget binds individual blocking model calls and not
only the loop between them, and the remaining time enforced properly.

**Do not attribute the repeated calls or the `noop` steps to truncation without experimental
evidence.** Claude's explanation was plausible and covered both symptoms, which is exactly when I stop
trusting it. The early repeated deployment queries happened when the prompt was short. Verify what
actually happened.

**Both unsuccessful live runs are preserved as development evidence.** They are not embarrassments to
be cleaned up; they are the only record of how this failed.

**P-R2 stays pending.** Neither live run tested what P-R2 is about.

**Development first, one scenario to verify the changes, then the rest. Freeze everything before the
held-out evaluation. Comparable context constraints across both arms, with any difference documented.
Nothing is pushed yet.**

---

## 2026-12-17 — my gate review of dev-stale-cache-01-live-06

I ran `gate show` and then `gate evidence` in my own terminal and read the records behind both
claims before deciding anything.

**My words:**

> I reviewed both claims and the additional evidence. The cache hit and TTL increase are supported,
> but the strongest evidence of the pricing discrepancy was ev-0057, which the agent collected but
> never cited. It also missed all 39 warning-level records. I consider reverting dp-0002 a
> reasonable temporary mitigation because it reduces the stale cache window from an hour to a
> minute. However, the evidence does not establish why the cache remained stale after the price
> update, so I would not consider this a complete fix. I also noticed that dp-0003 occurred after
> dp-0002, so the diagnosis should have specified the latest API deployment. Preserve these
> observations as my gate review. I am willing to consider approval strictly as a temporary
> mitigation within the sandbox.

Kept in full, with each finding checked against the run, in
[evidence/approvals/gate-review-dev-stale-cache-01-live-06.md](evidence/approvals/gate-review-dev-stale-cache-01-live-06.md).

**This is not an approval.** Item 5 below stays pending until I type it at a terminal myself.

---

## 2026-12-18 — I ran the recovery sequence myself, and what it settled

I restored the planted evidence at my own terminal and re-tested the gate. Claude supplied the
commands in [docs/CONTROLLED-FAILURE-RECOVERY.md](docs/CONTROLLED-FAILURE-RECOVERY.md) and ran
none of them.

**My words:**

> I personally completed the recovery sequence. All four files were restored, the original
> fingerprint returned, and both citations verified again. The approval_is_spent check returned
> True, and attempting release again correctly refused ap-0001 with exit code 2.
>
> My takeaway is that restoring the original evidence and restoring authorization are two separate
> things. Once the system detects a change after approval, I want that approval to remain invalid
> even if the original evidence is restored. Otherwise, the requirement for fresh human review
> could be bypassed.

**This is a requirement, not an observation.** It is the rule C-015 already implements, now stated
by the person the rule exists to protect, after watching it hold. Recorded here so that if anyone
later proposes making a spent approval recoverable — which would be the natural "fix" if someone
met this behaviour without context and read it as a bug — the decision to refuse that is on the
record with a reason attached.

### What the run folder shows, checked against the above

| | |
|---|---|
| files restored | 4 of 4, every `sha256` matching the pre-plant value, `mismatched: []` |
| fingerprint after restore | `1840cf232a7c3086…` — identical to the approved one |
| citations | `ev-0055` and `ev-0052` both `verified` again |
| `ap-0001` standing | **`spent`**, `permanent: true`, with `fingerprint_matches: true` and `changed: []` |
| refusal events | **two, both kept** — `fingerprint_changed` at 17:11:38Z, `approval_spent` at 01:38:11Z |

The second refusal is the one that matters. Its reason is **not** `fingerprint_changed` — by then
the fingerprint matched — it is `approval_spent`, and it names the timestamp of the first refusal
as what spent it. The authorization was refused on its own history, not on the state of the files.

This is also the first time `spent` and `fingerprint_matches: true` have been true together.
Everywhere that pairing was previously impossible, the console was free to describe spent as "the
evidence moved". It no longer is, and C-018 is that correction.

Restoration history: `evidence/controlled-failure/dev-stale-cache-01-live-06/history.jsonl`
(append-only, both the plant and the restore).
Ruling: [evidence/controlled-failure/dev-stale-cache-01-live-06/RULING.md](evidence/controlled-failure/dev-stale-cache-01-live-06/RULING.md).

---

## Still mine to do

These are the parts of the rubric that require my own participation, and that nobody may write for me.
Tracked here so they do not get quietly absorbed.

| # | What | Where | Status |
|---|---|---|---|
| 1 | Rulings on each review finding: genuine or false positive, with my reason | [packet/audit-note.md](packet/audit-note.md) §2 | pending |
| 2 | Gap Account sign-off — what I am claiming not to know | [packet/audit-note.md](packet/audit-note.md) §4 | pending |
| 3 | Human scoring pass: claim support, against the frozen rubric | [eval/RUBRIC.md](eval/RUBRIC.md), labels in `eval/labels/` | pending |
| 4 | Diagnosis verdicts for each scored run | `eval/labels/` | pending |
| 5 | A real gate decision at a real terminal — approve or refuse, in my words | `evidence/approvals/gate-log.jsonl` | pending |
| 6 | Ship / narrow / defer / stop, with reasons | [packet/transfer-reflection.md](packet/transfer-reflection.md) | pending |
| 7 | The sign-off: what I checked, how, what I did **not** check, what I am not claiming | `SIGNOFF.md` | pending |
| 8 | My own reflections in [FRICTIONAL.md](FRICTIONAL.md) | FRICTIONAL.md | pending |
| 9 | Confirm the premortem reads as mine | [packet/premortem.md](packet/premortem.md) | pending |
| 10 | The stranger run: find a person, watch them, write what happened | [STRANGER-RUN.md](STRANGER-RUN.md) | pending |
