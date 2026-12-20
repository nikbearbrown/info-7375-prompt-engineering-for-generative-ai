# R8 — the recording: the operational plan

**Ashwin records this. Claude cannot and must not.** Written 2026-12-19. Every command below was
executed on that date from the project root and the outputs quoted are what came back.

**Two files, and they do different jobs.** [DEMO-SCRIPT.md](DEMO-SCRIPT.md) is the narrative — why
each beat is in the recording and what the point of it is. **This file is the operational plan**:
the exact commands in order, the pages to open, the words with timestamps, what each command prints,
what to do when one does not, and a rehearsal that touches nothing. If the two ever disagree about a
command, this file is the one that was run.

---

## 1. What the rubric actually asks for, and where each sentence of the recording earns it

| rubric text | points | the beat that answers it |
|---|---:|---|
| *"The demo and the stranger run: **the recording shows what it claims**; a README that survives a stranger"* | **15** (A6, shared with R9) | all of it — and specifically the rule that nothing is narrated that is not on screen |
| *"a working agentic system: loop with exits and a budget, tools with an enforced permission policy"* | A1 context | beat 2 — `agent run` and the refused tool |
| *"the human gate bound to what the approver saw"* | A3 context | beat 3 — `show`, the fingerprint, the two refusals |
| *"honest limits, claims no stronger than the evidence"* | A2 context | beat 4 — the three numbers, said out loud, unsoftened |
| *"predicted first, triggered, caught by an independent check"* | A4 context | beat 5 — `change-demo` |
| *"the recording's link, filename, and checksum, and what you submit matches what is posted"* | **7** (GitHub posting) | not in the recording — it is [RECORDING.md](RECORDING.md), filled **before** the push |

**The ceiling is 5:00 and it is firm.** `package_canvas.py` rejects anything over 300 seconds and
rejects a file with no audio track. Both are checked by `ffprobe`, not by eye.

**The one rule that governs every beat:** say nothing that is not on screen. If a command behaves
differently on the day, say so on camera rather than cutting. That is the posture of the whole
project and a grader will notice it.

---

## 2. Every terminal command, in execution order

### Before you hit record — setup, not recorded

```bash
cd ~/Desktop/College/CSYE7375/info-7375-prompt-engineering-for-generative-ai/fall-2026/ashwin-t/final-project
```

```bash
python3 scripts/verify_freeze.py
```

```bash
python3 -m unittest
```

```bash
python3 -m api.server --port 8787 &
```

```bash
npm --prefix web run dev
```

Then open **`http://localhost:5173`** — `localhost`, **not** `127.0.0.1`. Vite binds IPv6 only here
and `127.0.0.1:5173` returns nothing. Put the terminal and the browser side by side and close
everything else.

Finally, confirm the tree is clean, because an untracked file left by a rehearsal will block
packaging later:

```bash
git status --porcelain
```

### Recorded, in this order

**Beat 2 — the agent, offline.**

```bash
python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 --scenario-id stale-cache-01 --evidence-root /tmp/tracecase-demo
```

```bash
python3 -m agent tools --call rm_rf --args '{}'
```

**Beat 3 — the gate.**

```bash
python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06
```

```bash
python3 scripts/gate_sandbox.py release dev-stale-cache-01-live-06
```

```bash
python3 scripts/gate_sandbox.py approve dev-stale-cache-01-live-06 < /dev/null
```

**Beat 5 — the predicted failure.**

```bash
python3 -m tracecase change-demo dev-stale-cache-01-live-06 --status
```

### Three things about those commands that will cost you the take

1. **`--evidence-root /tmp/tracecase-demo` is not optional.** Without it, `agent run` writes a new
   folder into `evidence/runs/`, which is submitted evidence. The count goes 61 → 62, the harness
   reports it as an unaccounted run under `RUN-POLICY.md` rule 4, and `git status` stops being
   clean. **Verified:** with the flag, `ls evidence/runs | wc -l` stays at **61**.
2. **`change-demo` takes a `run_id` and it is required.** `python3 -m tracecase change-demo` with no
   argument prints an argparse usage error and plants nothing. Use `--status`, which reports and
   changes nothing — see §5 for the full-plant variant and why it is a rehearsal-only command.
3. **Do not run the bare harness before packaging.** `python3 eval/harness.py …` writes
   `results/eval-all.json`, which is **not** in `.gitignore`, and `package_canvas.py` refuses to
   build while `git status --porcelain` is non-empty.

---

## 3. The frontend: exactly which pages, and what to show on each

Seven screens exist and all seven are covered by the Playwright suite. The recording uses **three**.
Do not tour the others — a tour costs 40 seconds and earns nothing.

| # | page | route | what to do, and what to say while it is up |
|---|---|---|---|
| 1 | **Overview** | `/` | Scroll to **Not measured** and leave it on screen for a beat. It is the section that gives what the project does not know the same space as what it does |
| 2 | **Evaluation** | `/evaluation` | Split → **Held-out**. Then Version → **Corrected · C-023** (point at the model-call count going 108 → 42), then **Scored**, then back to **Frozen original**. Then the three number panels |
| 3 | **Audit history** | `/audit-history` | Only if you have spare time. Show that 11 of 30 entries are annotated as not human-driven, and that nothing was deleted |

**Not in the recording:** Investigations, Investigation detail, Evidence explorer, Approvals. They
work, they are screenshotted in `docs/screenshots/`, and they are not what the fifteen points are
for.

**One thing to avoid on camera:** the browser's address bar will show `localhost:5173`. That is fine.
What must not appear is a file manager, a terminal tab with another project in it, or anything under
`/Users/<your name>/` that is not this repository — see §6.

---

## 4. The spoken script, with timestamps

236 seconds of narration against a 300-second ceiling, leaving **64 seconds** for typing, output and
pauses. Per beat: 24s / 12s / 76s / 80s / 28s / 16s. **Say it in your own words.** A recording that
sounds recited is worth less than one that sounds like the person who built the thing.

### 0:00 – 0:40 · What it is, and the one claim *(24s narration)*

> TraceCase investigates a failure from logs, traces and deploy history, proposes one fix, and
> releases nothing until a person approves that exact proposal. The claim I am defending is narrow:
> every reference the agent gives you resolves to bytes that are still there — and whether those
> bytes actually support what it said is a **separate** number that a machine never computes.

Show `contracts/CONTRACT.md` §5 for two seconds. Say it was written before the code.

### 0:40 – 1:40 · The agent, offline *(12s narration)*

Run `agent run`. Point at `evidence_count: 8`, `proposal_id: pr-0001`, `exit_code: 0`.

Run the refused tool.

> Three read-only tools. The allow-list is checked in code, not asked of the model. Exit 2.

### 1:40 – 3:00 · The gate, and the two refusals *(76s narration — the centre; do not rush)*

**Say the sandbox disclosure first.** It is the honest thing and it is also the best thing you can
say about the project:

> These run the real gate against a temporary copy of the evidence — same code, same exit codes,
> nothing stubbed. I am using the copy because the real command writes to the audit log I am about
> to submit, and this project caught itself doing exactly that seven times. Those seven entries are
> still in the log, annotated rather than deleted.

Run `show`.

> A diagnosis, the claims behind it, one action — revert `dp-0002` — and a fingerprint,
> `1840cf23…`. That is a hash of the diagnosis, the action, the evidence the agent cited, and the
> deploy history it saw.

Run `release`.

> I approved this. Then the evidence under it changed, and the release was refused. Then I put the
> evidence back, byte for byte, and tried again — and it refused a second time, for a different
> reason: **restoring evidence is not restoring authorization.** A person approved a thing that no
> longer exists. The fix is to look again, not to find a state where the old approval fits.

Run `approve < /dev/null`.

> A script piping the word APPROVE is exactly the failure this gate exists to prevent, so the check
> is on the channel. **It blocks the pipe. It cannot prove who is at the keyboard** — that is gap
> seven in my Gap Account, and I signed it as a limitation rather than a feature.

### 3:00 – 4:20 · The console, the three numbers, and the result *(80s narration)*

Overview → **Not measured**:

> What this project doesn't know gets the same space as what it does. Both human passes closed —
> 35 of 35 claims, 30 of 30 verdicts. Held-out still reads partial, and that's not an oversight:
> experiment A's baseline truncated on all seven runs, so there's no comparison to make.

Evaluation → Held-out → Corrected → Scored → Frozen original:

> Twelve reports: two splits, two experiments, three versions each. The harness is frozen, so two
> reporting defects I found in it were fixed in a companion file, never in place. The frozen
> original still says what it said on the eighteenth. The scored one is the same runs again — no
> model re-ran; a person judged them.

The three panels. **Say the result out loud. Do not soften it.**

> Citation validity, computed: 35 of 35 claim records, 92 references, every one resolving to the
> bytes it names. Claim support, judged by me: 2 of 11 on held-out. Diagnosis accuracy, judged by
> me: **zero of fourteen.**
>
> Five of those were real answers I marked wrong. Four were wrong by rule, two produced nothing,
> and two were correct abstentions. And on two scenarios the plain single-prompt baseline named a
> cause the agent didn't, while the reverse never happened. One scenario each — it proves nothing
> statistically, and the tools still bought no visible advantage.

### 4:20 – 4:45 · The failure that was predicted, and the one that was not *(28s narration)*

Run `change-demo … --status`. It prints the approved fingerprint, the live fingerprint and `match`.

> I predicted this before the system existed — a person approves fix A, the evidence changes, and
> the release goes out against something nobody looked at. The prediction is in a commit from
> October, 62 days before the first line of TraceCase code. Caught.

Then the honest half:

> What I didn't predict: hashing the cited evidence wasn't enough, because an uncited deploy still
> changes the world. That's contract change one. And when I first started the demo service it had
> three defects of its own — found by running it, fixed, and pinned by integration tests.

### 4:45 – 5:00 · Close *(16s narration)*

> I signed this off as **narrow**: supervised investigation, evidence verification and proposal
> review — not autonomous remediation, and not production. The agent didn't diagnose well. Every
> number saying so is in the repo, the console and the README, because a system built to stop you
> shipping an unverified claim is worthless if I exempt my own results from it.

---

## 5. Expected output, and what to do if it does not appear

Exact strings, captured 2026-12-19.

| command | expect | if it does not |
|---|---|---|
| `verify_freeze.py` | `UNCHANGED.` | **Stop.** Something touched a frozen file. Do not record; find it with `git status` and `git diff` |
| `python3 -m unittest` | `Ran 1047 tests … OK` | **Stop.** Record nothing while the suite is red |
| `agent run … --evidence-root /tmp/tracecase-demo` | JSON ending `"evidence_count": 8, "proposal_id": "pr-0001", "exit_code": 0` | If it writes into `evidence/runs/` you forgot the flag — `rm -rf` the new folder and check `ls evidence/runs \| wc -l` is 61 again |
| `agent tools --call rm_rf` | `REFUSED: tool 'rm_rf' refused: not in the v1 allow-list ('query_traces', 'read_deploys', 'read_logs')`, **exit 2** | It cannot fail; the allow-list is data in `agent/policy.py` |
| `gate_sandbox.py show` | JSON with `"target": "dp-0002"`, `evidence_version e782d565…`, `world_version af68632e…`, `fingerprint 1840cf232a7c…` | If the fingerprint differs, the evidence moved. `git status` and stop |
| `gate_sandbox.py release` | `refused: approval ap-0001 was already refused for a changed fingerprint and cannot be used again, even though the state now matches.` then `gate log: 31 entries in the sandbox, 30 in the real tree (+1 written here, 0 written there)` | Exit code 5 means **the real log moved** — that must never happen. Stop and check `shasum -a 256 evidence/approvals/gate-log.jsonl` against `418af619…` |
| `gate_sandbox.py approve < /dev/null` | `refused: approve needs an interactive terminal; stdin is not a tty (CONTRACT 3.4).` | — |
| `change-demo … --status` | `planted : no`, both fingerprints `1840cf232a7c…`, `match : yes`, then `ev-0055 trace_span verified` and `ev-0052 deploy_event verified` | If `planted : yes`, a rehearsal left the plant in. Run `--restore` (§7) before recording |

**If the console will not load:** the adapter does not hot-reload. Kill it and restart
`python3 -m api.server --port 8787`. If the page is blank, it is almost always `127.0.0.1` instead
of `localhost`.

**If you overrun:** cut the second half of the `change-demo` beat. **Never** cut the three numbers —
that beat is the submission's single most important claim and the rubric scores honesty about it.

**If a command genuinely misbehaves on the day:** say so on camera, in one sentence, and continue.
Do not re-record to hide it.

---

## 6. The final checklist, before the file leaves your machine

**Audio**

- [ ] The file has a real audio track. `package_canvas.py` runs `ffprobe` and **rejects a video with
      no audio**, by name: *"Both video and narration tracks are required."*
- [ ] Narration is audible over the whole run, not just the first beat.
- [ ] No system notification sounds. Turn on Do Not Disturb before recording.

**Duration**

- [ ] `ffprobe -v error -show_entries format=duration -of csv=p=0 <file>` ≤ **300.0**.
- [ ] The `Duration` row in `RECORDING.md` is **M:SS**, rounded from that number. The packaging
      script compares them and rejects a mismatch.

**Privacy — what must not be on screen**

- [ ] No other project's terminal tab, no file manager, no email or chat window.
- [ ] No path under your home directory except this repository. The repository's own output is
      already scrubbed: `api/reader.py` rewrites `/Users/<anyone>` to `~`, and
      `scripts/privacy_check.py` reports **CLEAN** over all 1,224 tracked files — but the **shell
      prompt** is yours and is not scrubbed by anything.
- [ ] Nothing containing your email address. The repository contains it only in commit authorship.

**Metadata — [RECORDING.md](RECORDING.md), and the order matters**

- [ ] Fill all six fields and **commit them before the push**, because `git archive` reads the
      commit and not the working tree.
- [ ] `Filename` — exactly the file's name.
- [ ] `Size in bytes` — `ls -l`, integer, no separators.
- [ ] `SHA-256` — `shasum -a 256 <file>`.
- [ ] `Duration` — M:SS.
- [ ] `Link` — must begin **`https://`**. An `http://` link is rejected. Set the sharing permission
      so a grader who is not signed in can open it, then check it in a private window.
- [ ] `Recorded against commit` — the **full 40 characters**, and it must be an ancestor of `HEAD`.

**Then, and only then**

```bash
python3 scripts/package_canvas.py ~/Desktop/tracecase-demo.mp4
```

It refuses on eleven separate conditions, including an unsigned sign-off, a dirty tree, an unpushed
commit, a tracked video and every metadata mismatch above. **Verified 2026-12-19:** a correct table
is accepted; a wrong hash, wrong size, wrong duration, an `http://` link, a short commit, an unknown
commit, a left-in placeholder and a silent video are each rejected by name.

---

## 7. Rehearsal, touching nothing

Rehearse the whole thing as often as you like. These are the three rules that keep a rehearsal out
of the submission, and each one is enforced by something, not just asked for.

**1. The gate goes through the sandbox.** `scripts/gate_sandbox.py` runs the real `agent/gate.py` —
reached by symlink, so it cannot drift — against a throwaway copy of the evidence. It verifies the
real log by sha256 on the way out and **exits 5**, outside the contract's range, if the real log
moved. Every rehearsal of beat 3 therefore leaves `evidence/approvals/gate-log.jsonl` at exactly
**30 entries** and `418af619…`.

**2. The agent writes somewhere else.** Always pass `--evidence-root /tmp/tracecase-demo`.

**3. If you want to rehearse the real plant, do it on a copy.** `change-demo` accepts `--root`:

```bash
rm -rf /tmp/cd-root && mkdir -p /tmp/cd-root && cp -R evidence /tmp/cd-root/evidence && ln -s "$PWD/agent" /tmp/cd-root/agent
```

```bash
python3 -m tracecase change-demo dev-stale-cache-01-live-06 --root /tmp/cd-root
```

**Verified 2026-12-19:** that reproduces the real behaviour exactly — live fingerprint
`21b4146f54ff7bde…` against approved `1840cf232a7c3086…` — and the real tree still reports
`planted : no, match : yes`. If you ever plant in the real tree by accident:

```bash
python3 -m tracecase change-demo dev-stale-cache-01-live-06 --restore
```

`--restore` is byte exact and `--status` will confirm it.

### After every rehearsal, three commands

```bash
git status --porcelain
```

```bash
shasum -a 256 evidence/approvals/gate-log.jsonl
```

```bash
ls evidence/runs | wc -l
```

Expect **no output**, `418af61901de9c55ff9cf39f2761b1140b07e6fb9a9bab9e1e23b9864a48e236`, and
**61**. If any of the three is wrong, fix it before recording — not afterwards.
