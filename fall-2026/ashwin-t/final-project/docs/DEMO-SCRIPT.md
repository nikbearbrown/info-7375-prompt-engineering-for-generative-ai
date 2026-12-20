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

**It fits, with 64 seconds of slack.** The narration below is **236 seconds** at 150 words a
minute; the rest of the five minutes is typing, command output and pauses. Per beat:
24s / 12s / 76s / 80s / 28s / 16s. The gate beat and the console beat are the two that will run
long if you ad-lib — the others have room. If you overrun, cut the second half of the
`change-demo` beat, not the result.

---

## Before you hit record

```bash
python3 scripts/verify_freeze.py        # UNCHANGED
python3 -m unittest                     # 1047 tests, OK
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

Show `contracts/CONTRACT.md` §5 on screen for two seconds. Say it was written before the code.

---

## 0:40 — 1:40 · The agent, offline

```bash
python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 --scenario-id stale-cache-01
```

Point at `evidence_count: 8`, `proposal_id: pr-0001`, `exit_code: 0`. Then:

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
python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06
```

> A diagnosis, the claims behind it, one action — `revert_deploy dp-0002` — and a fingerprint,
> `1840cf23…`. That fingerprint is a hash of the diagnosis, the action, the evidence the agent
> cited, and the deploy history it saw.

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

Browser. **Overview** first — scroll to **Not measured** and leave it on screen:

> What this project doesn't know gets the same space as what it does. Both human passes closed
> today — 35 of 35 claims, 30 of 30 verdicts. Held-out still reads `partial`, and that's not an
> oversight: experiment A's baseline truncated on all seven runs, so there's no comparison to
> make.

**Evaluation** next. Split → **Held-out**. Then **Version**: **Corrected · C-023** (point at the
model-call count going 108 → 42), then **Scored**, then back to **Frozen original**.

> Twelve reports: two splits, two experiments, three versions each. The harness is frozen, so
> two reporting defects I found in it were fixed in a companion file, never in place. The frozen
> original still says what it said on the eighteenth. The scored one is the same runs again — no
> model re-ran; a person judged them.

Then the three number panels. **Say the result out loud. Do not soften it.**

> Citation validity, computed: 35 of 35 claim records, 92 references, every one resolving to the
> bytes it names. Claim support, judged by me: 2 of 11 on held-out. Diagnosis accuracy, judged by
> me: **zero of fourteen.**
>
> Five of those were real answers I marked wrong. Four were wrong by rule, two produced nothing,
> and two were correct abstentions. And on two scenarios the plain single-prompt baseline named a
> cause the agent didn't, while the reverse never happened. One scenario each — it proves nothing
> statistically, and the tools still bought no visible advantage.

---

## 4:20 — 4:45 · The failure that was predicted, and the one that was not

```bash
python3 -m tracecase change-demo dev-stale-cache-01-live-06 --status
```

> **Corrected 2026-12-19.** This line used to read `python3 -m tracecase change-demo` with no
> argument, which is an argparse usage error — `run_id` is required and nothing is planted. It is
> `--status` on camera because `--status` reports the two fingerprints and changes nothing;
> planting for real belongs in a rehearsal on a copy, which
> [RECORDING-PLAN.md](RECORDING-PLAN.md) §7 sets out.

> I predicted this in `packet/premortem.md` before the system existed: a person approves fix A,
> the evidence changes, and the release goes out against something nobody looked at. Caught.

Then the honest half:

> What I didn't predict: hashing the cited evidence wasn't enough, because an uncited deploy
> still changes the world. That's C-001. And when I first started the demo service I found three
> defects in it — six audit findings, every one ruled by me.

---

## 4:45 — 5:00 · Close

> The agent didn't work. Every number saying so is in the repo, the console and the README —
> because a system built to stop you shipping an unverified claim is worthless if I exempt my
> own results from it.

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
