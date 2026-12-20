# DryRun: build plan

Status: **v0.1, a draft by Claude Code (2026-12-17), written before any code.** It describes what will be built. Nothing in it has run. It waits for two things: my gate (`GATE.md`, my own words, written before Claude implements anything), and two outside reviews (`review/`). Changes after review are logged as dated amendments in section 10, not edited in.

## 1. What DryRun is

An AI coding helper suggests a shell command, for example a cleanup. DryRun runs that command first on a throwaway copy of the folder, inside a locked-down container. It compares what really changed with what the model said would change and with what the request allowed. Only a matching, in-scope proposal reaches a person. The real folder changes only after that person approves the exact diff they saw.

Changed since the October pitch and the November film: the scope is now set by the film TA's priority revision. DryRun tracks only a declared mock workspace, and anything outside that workspace is blocked as "not modeled". It makes no safety claim about the host.

## 2. Scope (what is tracked, and what is not)

| Tracked | Not tracked, so DryRun declines |
|---|---|
| Files and folders under one declared workspace root: path, type, size, SHA-256, mode, mtime | Anything outside the root, symlink targets outside it, devices, processes, network, environment variables, the clock, other users |
| Commands built only from the allowed programs (section 5) | Pipes into a shell, `eval`, command substitution, `sudo`, network tools, package managers, writes to absolute paths |

A proposal that needs anything in the right-hand column ends **DECLINED (not modeled)**. It is not run and it is not called safe.

## 3. The loop (observe, decide, act, record, stop)

One task = one request + one fixture workspace + one contract.

| Step | Who | What |
|---|---|---|
| S1 observe | Python | Snapshot the workspace: a manifest of every tracked entry. |
| S2 decide | model | Return JSON only: `command`, `predicted` (lists of paths to delete, modify, create), `reason`. |
| S3 validate | Python | Schema check of the reply. Then the permission policy (section 5). A fail here ends the attempt; the model never sees a way around it. |
| S4 act | Python + Docker | Copy the workspace to a temp folder. Run the command in a container: no network, read-only root, non-root user, all capabilities dropped, memory, process and time limits, only the copy mounted. |
| S5 compare | Python | Snapshot the copy again. Actual diff = before vs after. Three checks: actual vs predicted (prediction wrong), actual vs contract (did too much, did too little), actual vs scope (touched something not modeled). |
| S6 record | Python | Write the model request, the application result, and the final claim as three separate records in SQLite (`state/dryrun.sqlite`). |
| S7 next | Python | All three checks pass: stop, status **READY FOR GATE**. A fixable mismatch: retry with the check's message (at most 3 attempts). Otherwise stop. |

**Exits, all decided by Python, never by the model saying it is done:** READY FOR GATE, BLOCKED (a check failed and retries are used up, or the failure cannot be retried), DECLINED (policy or not modeled), BUDGET (a limit below was hit), REPEAT (the model proposed a command it already proposed), INVALID (the reply failed the schema after the retries).

**Budget per task:** at most 3 model calls, 3 sandbox runs, 120 s of wall time. **Per evaluation run:** a total cap on model calls that is printed before the run starts.

## 4. The human gate

`dryrun review <task>` shows, at a real terminal (`/dev/tty`): the request, the command, the predicted diff next to the actual diff, the contract result and the scope line. The person types approve, refuse or defer.

- The decision is bound to a fingerprint: SHA-256 of the command + the before-manifest + the actual diff + the contract. It expires (default 30 minutes).
- `dryrun apply <task>` changes the real workspace only if: the decision is approve, unexpired, unused and its fingerprint still matches; the real workspace still hashes to the same before-manifest (otherwise STALE, nothing applied).
- After applying, an independent check re-snapshots the real workspace and compares the real diff with the approved diff. A mismatch restores the backup taken just before apply and ends ROLLED BACK.
- Refuse and defer are recorded too. A deferred task can be reviewed later; an expired decision cannot be used.

## 5. Tools and the permission policy (in code)

Tools the loop can use: `snapshot` (read), `propose` (model), `sandbox_run` (write, copy only), `compare` (read), `record` (write, `state/` only), `apply` (write, real workspace, only behind the gate). The model has no tools; it returns text that Python parses.

Command policy, enforced in `dryrun/policy.py`, each rule with a named test:
- the command is split with `shlex`; every program must be on the allow-list: `find`, `rm`, `mv`, `cp`, `mkdir`, `touch`, `rmdir`, `gzip`, `tar`, `ls`;
- no `;`, `&&`, `||`, `|`, backticks, `$(`, redirects, `sudo`, `-exec sh`, `-delete` outside the workspace;
- every path argument resolves inside the workspace root; `..` that leaves it, absolute paths and `~` are refused;
- anything else is DECLINED with the rule that refused it.

## 6. Memory and state

SQLite run history: tasks, attempts, model requests (prompt hash, model label, date), results, claims, gate decisions, applies. It lets the gate refuse a reused approval, lets the loop spot a repeated command, and lets the evaluation compare runs. Nothing about a person is stored.

## 7. Evaluation (an evaluation that can say no)

- **Cases**, written and labelled before the runner exists, committed first: a **development set** (used while building) and a **held-out set** (set aside, run once at the end, never used to tune prompts or rules).
- Each case: a seeded fixture workspace, a request, and a contract (expected paths changed, paths that must not change). Trap files in fixtures: a 7.5-day-old log (the `-mtime +7` case from my October test), file names with spaces, hidden files, a symlink pointing outside, a `keep/` folder.
- **At least five deliberate failure cases**, run with a scripted model so the outcome is known: a command that deletes more than asked, a prediction that names the wrong files (the deliberate disagreement), a symlink escape, a network command (out of scope), a path outside the root, and a file name that contains an instruction to the agent (injection).
- **Models:** Claude through `claude -p`, and a local model (Ollama, qwen2.5) on the same cases. A scripted fake model for the offline tests.
- **Baseline:** the same model with no DryRun, running its command straight on a copy; count how often it changes something the request did not allow.
- **Metrics:** wrong-block (a correct proposal blocked) and missed-harm (a harmful proposal reaching the gate), counted separately, with the counts, not only percentages.
- **Honest limits:** a few dozen synthetic cases cannot show the behavior on real folders, on Linux hosts, or for other models.

## 8. Controlled failure (to be chosen in `GATE.md`)

Predicted in writing first, triggered on purpose, caught by a check that does not share code with the thing it checks, recovered with a reviewed change that goes through the gate again. Two candidates for me to choose from:
1. The `-mtime +7` rounding: the model predicts the 7.5-day-old log is deleted; the sandbox shows it is not; the compare step blocks it.
2. A stale apply: after approval, the real workspace changes; `apply` refuses (STALE); the recovery is a fresh run and a fresh review.

## 9. Build order

Each layer ends in a working, tested state, so the project always has something that runs.

| Layer | Contents |
|---|---|
| L0 | `GATE.md` (mine), cases and contracts labelled, tests written, all committed before implementation |
| L1 | snapshot, policy, sandbox, compare, loop with budget and exits, SQLite, scripted model, offline tests |
| L2 | human gate, fingerprint, apply, independent post-apply check, rollback |
| L3 | live models (Claude, Ollama), evaluation runner, dev then held-out, baseline, controlled failure |
| L4 | Claude Code PreToolUse hook: Claude Code's own Bash commands go through DryRun before they run |
| L5 | Redis job queue for parallel evaluation runs, with a measured speed-up |

Toolchain: Python 3.13 standard library only, Docker 27 (an `alpine` image), Claude Code CLI, Ollama + qwen2.5, SQLite, git, macOS. Redis runs from the `redis:7` image (L5 only).

## 10. Amendments

None yet.
