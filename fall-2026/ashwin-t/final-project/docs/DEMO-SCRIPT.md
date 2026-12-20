# The five-minute demonstration

> **This file is the narrative — why each beat is here and what the point of it is.** The
> operational plan is [RECORDING-PLAN.md](RECORDING-PLAN.md): the exact commands in order, the
> pages to open, the expected output of each command, the recovery steps, the final checklist and
> a rehearsal procedure that touches neither the preserved evidence nor the gate log. **If the two
> files disagree about a command, the plan is the one that was executed.**

**Ashwin records this. Claude cannot and must not.** The narration below is a structure, not a
script to read out: say it in your own words, because a recording that sounds recited is worth
less than one that sounds like someone who built the thing.

Every command here was run on 2026-12-19 and the output quoted is what came back. If a command
behaves differently on the day, say so on camera rather than cutting — that is the whole posture
of this project.

**Revised 2026-12-19 after Ashwin found five errors in the first operational plan.** The target
is now **4:30 against a 5:00 ceiling**, the beats and their contents have changed, and
[RECORDING-PLAN.md](RECORDING-PLAN.md) §8 lists each correction. The timings below are the old
five-minute cut and are kept for the reasoning; **take the running order from the plan.**

---

## Before you hit record

```bash
python3 scripts/verify_freeze.py        # UNCHANGED
python3 -m unittest                     # 1051 tests, OK
python3 -m api.server --port 8787 &     # the read-only adapter
npm --prefix web run dev                # the console on 5173
```

Open `http://localhost:5173` — **`localhost`, not `127.0.0.1`**; Vite binds IPv6 only. Have a
terminal and the browser side by side. Close everything else.

Four things that will cost you the take if you skip them: the adapter does not reload, so restart
it if you have touched `api/`; the console takes a second to settle on first load; the queue
backlog demo needs the stack up and this walkthrough does not use it; and `approve` will refuse if
your terminal is not interactive.

---

## 0:00 — 0:40 · What it is, and the one claim

> TraceCase investigates a failure from logs, traces and deploy history, proposes one fix, and
> releases nothing until a person approves that exact proposal. The claim I am defending is
> narrow: **every reference the agent gives you resolves to bytes that are still there, and
> whether those bytes actually support what it said is a separate number that a machine never
> computes.**

Show `contracts/CONTRACT.md` §5 on screen for two seconds. **Do not say it was written before the
code** — git cannot show that: the contract, the first implementation and the tests landed together
in `59f58b24`. What is independently dated earlier is the *prediction*, in `814c7d20` (2026-10-13)
and `c997c6ec` (2026-11-23), neither of which contains any TraceCase code. Say that instead, and
`packet/premortem.md` §1 says the same.

---

## 0:40 — 1:40 · The agent, offline

```bash
python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 --scenario-id stale-cache-01 \
  --evidence-root /tmp/tracecase-demo
```

`--evidence-root` is not optional for a recording: without it this command writes a new folder into
`evidence/runs/`, which is submitted evidence and must stay at 61 folders.

Point at `evidence_count: 8`, `proposal_id: pr-0001`, `exit_code: 0`.

**Say what this run is, and what it is not.** It is a *replay* against a test fixture — no model
call, deterministic — and its draft action is `revert_deploy dp-0007`, which in
`tests/fixtures/run-stale-cache-01` is a **real** deploy (`dp-0005`, `dp-0006`, `dp-0007`). That is
a different thing from the preserved `demo-integration` run, where the agent proposed `dp-0007`
against a scenario holding only `dp-0001`–`dp-0003` and the gate refused it, and a different thing
again from the live investigation, which proposes `dp-0002`, the deploy that raised the cache TTL.
**Narrate the transition** rather than letting a viewer assume one run.

Then:

```bash
python3 -m agent tools --call rm_rf --args '{}'
```

> `REFUSED: tool 'rm_rf' refused: not in the v1 allow-list ('query_traces', 'read_deploys',
> 'read_logs')` — exit 2.

> Three read-only tools. The allow-list is checked in code, not asked of the model.

---

## 1:40 — 3:00 · The gate, and the two refusals

This is the centre of the demonstration. Do not rush it.

> **Why the commands say `gate_sandbox.py`.** Approved by Ashwin, 2026-12-19.
>
> **What the sandbox is, stated exactly.** `scripts/gate_sandbox.py` executes **the real gate
> implementation** — the same `agent/gate.py` that ships, reached by symlink rather than copied,
> so it cannot drift from the frozen original — against **a temporary copy of the preserved
> evidence**. Nothing is mocked, stubbed or reimplemented. The run folder and the approvals
> directory are copied into a throwaway directory, the gate reads and writes there, and the
> directory is deleted afterwards. The proposal, the fingerprint, the refusal reasons and the exit
> codes are the real ones, verified byte-identical against the real tree.
>
> **The one difference, which is the whole point.** The real commands append to
> `evidence/approvals/gate-log.jsonl`, which is submitted evidence. Recording this demonstration
> with them would put three more entries in that log minutes before the repository is pushed, and
> they would look exactly like a person reviewing a proposal. That is the contamination C-025 is
> about, and it has already happened once. The sandbox writes those entries into the copy instead,
> and verifies by sha256 on exit that the real log did not move.
>
> **Say this on camera, near the start of this section.** It is the honest disclosure and it is
> also the best thing you can say about the project:
>
> > *"These run the real gate against a temporary copy of the evidence — same code, same exit
> > codes, nothing stubbed. I am using the copy because the real command writes to the audit log
> > I am about to submit, and yesterday the project caught itself doing exactly that seven times.
> > Those seven entries are still in the log, annotated rather than deleted."*
>
> If you would rather demonstrate the real command, run it and add the entries to
> `evidence/approvals/gate-log-provenance.json` afterwards.

```bash
python3 scripts/gate_sandbox.py show demo-integration
```

> The ungrounded proposal, preserved. Every citation in it verified and the thing it wanted to act
> on did not exist: the refusal names `dp-0007`, every source searched, and what each one does
> contain — `dp-0001`, `dp-0002`, `dp-0003`. This is why there is an existence check (C-004).

```bash
python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06
```

> Now the live investigation — a real model, a real run, proposing `dp-0002`, the deploy that
> raised the price-cache TTL from sixty seconds to an hour. **Say plainly that this is not the root
> cause.** The cause is the missing Redis eviction after the database write; the TTL increase
> prolonged the stale price rather than causing it, so reverting `dp-0002` is a **temporary
> mitigation** — which is how the approval statement in `ap-0001.json` describes it, and the agent
> never explained the missing eviction. A diagnosis, the claims behind it, one action —
> `revert_deploy dp-0002` — and a fingerprint, `1840cf23…`. That fingerprint is a hash of the
> diagnosis, the action, the evidence the agent cited, and the deploy history it saw.

```bash
python3 scripts/gate_sandbox.py release dev-stale-cache-01-live-06
```

> `refused: approval ap-0001 was already refused for a changed fingerprint and cannot be used
> again, even though the state now matches.` Exit 2.

Tell the story behind that sentence, because it is the best thing in the project:

> I approved this. Then an unrelated deploy landed, the world version moved, and the release was
> refused — the approval no longer matched what I had looked at. Then I put the evidence back,
> byte for byte, and tried again. It refused a second time, for a different reason: **restoring
> evidence is not restoring authorization.** A person approved a thing that no longer exists;
> the fix is to look again, not to find a state where the old approval fits.

Then:

```bash
python3 scripts/gate_sandbox.py approve dev-stale-cache-01-live-06 < /dev/null
```

> `refused: approve needs an interactive terminal; stdin is not a tty.` A script piping the word
> APPROVE is exactly the failure this gate exists to prevent, so the check is on the channel, not
> on who claims to be using it. The terminal check blocks this pipe. It cannot prove who is at the keyboard.

---

## 3:00 — 4:20 · The console, the three numbers, and the result

*Rewritten 2026-12-19 once both scoring passes closed. It previously described eleven unscored
claims, five outstanding verdicts and eight reports; all three are now wrong.*

Browser, three tabs: `/`, `/evaluation` and **`/audit`** — the audit route is `/audit`, not
`/audit-history`. **Overview** first — scroll to **Not measured** and leave it on screen:

> What this project doesn't know gets the same space as what it does. Both human passes closed
> today — 35 of 35 claims, 30 of 30 verdicts. Held-out still reads `partial`, and that's not an
> oversight: experiment A's baseline truncated on all seven runs, so there's no comparison to
> make.

**Evaluation** next. Split → **Held-out**, Experiment → **A**. Then **Version** in this order:
**Frozen original** → **Corrected · C-023** (point at the model-call count going 108 → 42) →
**Scored · human passes**, and **stay on Scored**. Then switch Experiment → **B**, still on Scored.

Both held-out experiments, because A's baseline truncated on all seven runs and B's is the only one
that survived — that is what makes "held-out reads partial" visible rather than asserted. End on
Scored: it is the report the submission's numbers come from, and the frozen original still shows
claims as unjudged.

> Twelve reports: two splits, two experiments, three versions each. The harness is frozen, so
> two reporting defects I found in it were fixed in a companion file, never in place. The frozen
> original still says what it said on the eighteenth. The scored one is the same runs again — no
> model re-ran; a person judged them.

Then the three number panels. **Say the result out loud. Do not soften it.**

> Citation validity, computed: 35 of 35 claim records, 92 references, every one resolving to the
> bytes it names. Claim support, judged by me: 2 of 11 on held-out. Diagnosis accuracy, judged by
> me: **zero of fourteen.**
>
> Seven were wrong. Five abstained — two of those correctly, on scenarios the evidence cannot
> answer. Two produced no answer at all. And on one scenario per split the plain single-prompt
> baseline named a cause the agent didn't, while the reverse never happened. One scenario each
> proves nothing statistically, and the tools still bought no visible advantage.

*(Corrected 2026-12-19. The previous wording mixed two different breakdowns. The counts above are
the ones in `results/held-out-{A,B}-scored.json`: **0 correct, 7 incorrect, 5 abstentions — 2
correct and 3 incorrect — and 2 no-answer**, fourteen runs in total.)*

---

## 4:20 — 4:45 · The failure that was predicted, and the one that was not

```bash
python3 -c "import json; [print(i, e['at'], e['event'], e.get('reason','')) for i, e in ((i, json.loads(l)) for i, l in enumerate(open('evidence/approvals/gate-log.jsonl'), 1)) if i in (21, 22, 23)]"
```

> Entry 21, my approval. Entry 22, a minute later, refused — `fingerprint_changed`. Entry 23, eight
> hours later after I restored the evidence, refused again — `approval_spent`. **That is the whole
> arc: mismatch, restoration, and an authorization that stays dead.** It is read out of the
> append-only log, not re-staged for the camera — it happened on 2026-12-17 and 2026-12-18.

```bash
python3 -m tracecase change-demo dev-stale-cache-01-live-06 --status
```

> Today both fingerprints match and both cited records verify — and the approval is still spent.
> That is what makes entry 23 the interesting one.

> **Corrected 2026-12-19.** `--status` on its own shows only the restored state, which is why the
> three log entries are shown first; Ashwin raised that on the day.
> This line used to read `python3 -m tracecase change-demo` with no
> argument, which is an argparse usage error — `run_id` is required and nothing is planted. It is
> `--status` on camera because `--status` reports the two fingerprints and changes nothing;
> planting for real belongs in a rehearsal on a copy, which
> [RECORDING-PLAN.md](RECORDING-PLAN.md) §7 sets out.

> I predicted this failure before the system existed: a person approves fix A, the evidence
> changes, and the release goes out against something nobody looked at. **The prediction is in a
> commit from October, 62 days before the first line of TraceCase code** — `814c7d20`, restated on
> camera in November in `c997c6ec`. What git does *not* show is that the contract preceded the
> implementation; those landed in the same December commit, and `packet/premortem.md` §1 says so.
> `packet/premortem.md` itself was written on 2026-12-16, after the code, and does not claim
> otherwise.

Then the honest half:

> What I didn't predict: hashing the cited evidence wasn't enough, because an uncited deploy
> still changes the world. That's C-001. And when I first started the demo service I found three
> defects in it — six audit findings, every one ruled by me.

---

## 4:45 — 5:00 · Close

> I signed this off as **narrow**: supervised investigation, evidence verification and proposal
> review — not autonomous remediation, and not production. The agent didn't diagnose well. Every
> number saying so is in the repo, the console and the README, because a system built to stop you
> shipping an unverified claim is worthless if I exempt my own results from it.

---

## If you have thirty seconds spare

The single most persuasive moment in the project is fault 1 on the live service: the API returns
`27.00` from cache while Postgres holds `99.99`, with zero errors, normal latency and every health
check green. It needs the stack up (`scripts/service-up.sh`), so it does not fit a five-minute cut
— but it is the best answer to "why not just use a dashboard."

---

## Afterwards

- Keep the MP4 **out of git**. Put its filename and `shasum -a 256` output in the repository, and
  the link in the Canvas submission. The six fields and the order they must be done in are
  [RECORDING.md](RECORDING.md) and [RECORDING-PLAN.md](RECORDING-PLAN.md) §6.
- Say on camera, or in the description, which commit you recorded against.
