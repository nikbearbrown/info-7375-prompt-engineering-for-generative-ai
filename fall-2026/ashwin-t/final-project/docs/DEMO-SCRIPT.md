# The five-minute demonstration

**Ashwin records this. Claude cannot and must not.** The narration below is a structure, not a
script to read out: say it in your own words, because a recording that sounds recited is worth
less than one that sounds like someone who built the thing.

Every command here was run on 2026-12-19 and the output quoted is what came back. If a command
behaves differently on the day, say so on camera rather than cutting — that is the whole posture
of this project.

---

## Before you hit record

```bash
python3 scripts/verify_freeze.py        # UNCHANGED
python3 -m unittest                     # 1015 tests, OK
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
> on who claims to be using it. Nothing in this repository can manufacture an approval.

---

## 3:00 — 4:10 · The console, and the three numbers

Browser. **Overview** first — scroll to **Not measured** and leave it on screen:

> What this project does not know gets the same space as what it does. Eleven claims and five
> diagnosis verdicts on the held-out split have no human label. The harness calls that
> `unscored`, and unscored is not a pass.

**Evaluation** next. Change the Split selector to **Held-out**:

> Eight reports behind these three dropdowns: two splits, two experiments, and for each a frozen
> original and a corrected companion.

Point at the amber banner.

> The harness is inside the freeze, so two reporting defects I found in it could not be fixed in
> place. They are corrected in a separate file, and the console tells you which of the two you
> are reading. A corrected companion is always written *after* the report it corrects, so the
> obvious rule — show the newest — would have shown corrections under the frozen report's name
> every time. That was caught before it shipped.

Switch **Version** to **Corrected · C-023**, point at the agent model call count changing from
108 to 42, and switch back.

Then the three number panels:

> Citation validity: computed, 8 of 8. Claim support: hatched, no digit, because no person has
> judged these yet. Diagnosis accuracy: the same. Averaging the three would give me one
> impressive figure that means nothing.

---

## 4:10 — 4:50 · The failure that was predicted, and the one that was not

```bash
python3 -m tracecase change-demo
```

> I predicted this failure in `packet/premortem.md` before the system existed: a person approves
> fix A, the evidence under it changes, and the release goes out against something nobody looked
> at. It is caught, and you just saw it caught.

Then the honest half:

> What I did not predict: hashing the cited evidence was not enough, because a deploy that
> nothing cited could still change the world. That is contract change C-001 and the deploy list
> is in the fingerprint because of it.
>
> And on 2026-12-19 I started the demo service for the first time — Docker had never been
> running — and found three defects in it, including a fault that could not fire at all. Six
> findings in the audit note, every one of them ruled by me.

---

## 4:50 — 5:00 · Close

> Three numbers, never merged. One computed, two judged by a person, and the ones nobody has
> judged are reported as absent rather than as zero. That is the whole thing.

---

## If you have thirty seconds spare

The single most persuasive moment in the project is fault 1 on the live service: the API returns
`27.00` from cache while Postgres holds `99.99`, with zero errors, normal latency and every health
check green. It needs the stack up (`scripts/service-up.sh`), so it does not fit a five-minute cut
— but it is the best answer to "why not just use a dashboard."

---

## Afterwards

- Keep the MP4 **out of git**. Put its filename and `shasum -a 256` output in the repository, and
  the link in the Canvas submission.
- Say on camera, or in the description, which commit you recorded against.
