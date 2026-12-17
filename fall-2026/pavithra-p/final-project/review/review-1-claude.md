<!-- Saved verbatim from a fresh Claude Code general-purpose subagent (model: Claude Opus 5.5), 2026-12-17. It reviewed PLAN.md v0.1 and GATE.md as committed in 76a494d. Read-only: it changed no files. -->

2026-12-17. I am a fresh Claude Code subagent. I had no part in drafting PLAN.md or GATE.md. This review is read-only: I read the brief, Chapter 15, PLAN.md v0.1 and GATE.md, and I changed nothing.

# Review 1 of the DryRun PLAN.md v0.1 (strict reading against the 150-point implementation rubric)

GATE.md is the authority. Where the plan and the gate disagree, I treat it as a defect in the plan.

## Criticisms

**1. §3 S7: the automatic retry breaks GATE §4 and turns the sandbox into an answer key.**
- *What is wrong:* S7 says "A fixable mismatch: retry with the check's message (at most 3 attempts)." Take the controlled failure. The model predicts the 7.5-day file is deleted. Compare reports that it was not. The model gets that message, removes the file from its next prediction, and the second attempt reaches READY FOR GATE. The gate then shows prediction = actual, and the first prediction never appears on screen.
- *Why it costs points:*
  - GATE §4 says "block approval until I review the corrected proposal". Under S7, the corrected proposal was made and accepted by the loop, not reviewed by her.
  - Chapter 15 (Controlled failure): "Recovery is not 'ask Claude again until it passes.'" "Common capstone failures" names this pattern: "Recovery by repetition."
  - The predicted-vs-actual check also stops testing anything. A prediction rewritten after seeing the actual diff is no longer a prediction.
  - This hits the 20-point controlled-failure criterion ("recovered with review") and the 30-point control criterion.
- *Fix:*
  - A prediction mismatch or contract failure is terminal: BLOCKED (PREDICTION_MISMATCH / CONTRACT_VIOLATION). There is no automatic retry.
  - Allow automatic retry only for INVALID (bad JSON or schema), and never include sandbox results in that retry prompt.
  - Policy DECLINED is also terminal, with no feedback. Feeding denial messages back teaches the model to probe the policy.
  - Recovery is a separate human step, e.g. `dryrun revise <task> --note "..."`. It records her review note, starts a new attempt linked to the failed one, and the review screen shows both attempts side by side.
  - Log this as amendment 1 in §10.

**2. §4: the plan never says what `apply` actually executes. This is the biggest open design hole.**
- *What is wrong:* "`dryrun apply <task>` changes the real workspace" does not say whether apply (a) re-runs the command on the macOS host, (b) re-runs it in the same container with the real folder mounted, or (c) replays the approved diff.
  - Option (a) means BSD find/rm on the host versus BusyBox in the sandbox. That is exactly the "sandbox results guarantee identical host behavior" claim GATE §5 forbids.
  - Option (a) also means a symlink pointing outside the workspace is followed on the real host (see #8).
  - Options (a) and (b) both read the clock again, so `-mtime` can match a different set at apply time (see #5).
- *Why it costs points:* GATE §5 and the TA's "no safety claim about operations outside the modeled filesystem". The 30-point control criterion depends on what the approved action really is.
- *Fix:* Write the rule down. Recommended: apply does not re-run the command. It replays the approved diff with Python: delete exactly the approved paths, and copy the sandbox's after-state bytes for created or modified paths. Say plainly in the README that apply replays the observed effect, not the command. If you prefer (b), pin the image by digest (#19) and accept that the clock moves.

**3. §4 / §3 S5: the post-apply "independent check" is not independent.**
- *What is wrong:* As planned, compare (S5) and the post-apply check both use the same `snapshot()` and the same diff function.
  - If snapshot skips hidden files, follows symlinks, mishandles names with newlines, or ignores empty directories, the pre-gate compare misses the change and the post-apply check misses it the same way.
  - Rollback is "verified" with the same code again.
- *Why it costs points:*
  - GATE §2: "Done means the approved changes are independently verified."
  - The brief, controlled failure: "caught by an independent check."
  - Chapter 15: "Shared-check dependence … the production and checker routes rely on the same mistaken source or helper." "Use different failure routes."
- *Fix:* Give the post-apply verifier its own enumeration route. For example:
  - a separate `verify.py` using `os.scandir` with `lstat`, a different hashing loop, and a NUL-separated listing;
  - or BusyBox `find . -print0` + `sha256sum` inside a second container;
  - plus direct existence checks of the case's hand-written "must remain" and "must be gone" path lists, which do not go through any manifest diff.

  Add a test that plants a snapshot bug (e.g. skip dotfiles) and shows the verifier still catches a hidden-file deletion. Verify rollback against the before-manifest with that second route.

**4. §3 S5 / §7: the diff format and the prediction-scoring rule are undefined. Expect a flood of wrong-blocks.**
- *What is wrong:* The manifest tracks "path, type, size, SHA-256, mode, mtime" for files *and folders*. Several things follow:
  - Deleting `logs/a.log` changes the mtime of `logs/`, so every deletion also produces a "modified directory" the model will never predict.
  - `gzip a.log` is "delete a.log, create a.log.gz", not "modify".
  - `rm -r old/` deletes N entries. Does the model have to list every one?
  - `./a.log`, `a.log` and `logs//a.log` must normalise to the same path.

  Without written rules, nearly every live proposal fails S5 and wrong-block goes to ~100%. The rules will then get tuned after looking at results.
- *Why it costs points:* Brief, Evaluation: "claims no stronger than the evidence". The cases must be labelled *before* tuning (§7). A scoring rule invented after runs is the same leak as tuning on held-out data.
- *Fix:* Before any runner exists, write a one-paragraph canonicalisation rule into GATE.md as a dated amendment, or into the case schema:
  - relative POSIX paths, no `./`;
  - ignore directory mtime and atime;
  - a deleted directory may be predicted as the directory alone, which then covers its descendants;
  - modify = same path with a different hash or mode;
  - the scoring is set equality per category.

  Then add one unit test per rule.

**5. Fixtures, mtimes and the clock: the controlled failure may not reproduce from a fresh clone.**
- *What is wrong:*
  - Git does not store mtimes. If the 7.5-day log is a committed file, a stranger's clone gives every file the checkout time. The `-mtime +7` trap disappears and the controlled failure turns into a pass.
  - `shutil.copytree` keeps mtimes, but any copy step that does not (Docker cp, tar without `-p`) also erases the trap.
  - §2 lists "the clock" as *not tracked, so DryRun declines*, yet `-mtime` reads the clock. Under the plan's own rule, the controlled-failure command should be DECLINED (not modeled).
  - A file placed near an integer-day boundary can flip between the sandbox run and apply.
- *Why it costs points:* Brief: "It runs from a fresh clone"; the stranger run (15 points); the controlled failure must be "triggered", and "a failure you only describe earns nothing."
- *Fix:*
  - Fixtures are *generated* at run time by `fixtures/build.py`, which calls `os.utime` relative to now and uses offsets well away from day boundaries (6.5 / 7.5 / 8.5 days). Commit the generator and a spec, not the files.
  - Add a test asserting the sandbox copy's manifest equals the source manifest before the command runs.
  - Change §2: the clock is "read, not controlled". `-mtime`/`-mmin` are allowed, the run timestamp is recorded, and the claim is limited to "at that recorded time."

**6. §5: shell semantics are undefined, so the policy checks a different string from the one that runs.**
- *What is wrong:* The policy splits with `shlex`, but the plan never says whether the container runs the argv directly or `sh -c "<command>"`.
  - With `sh -c`, BusyBox ash does globbing, quote removal and `$VAR` expansion *after* the policy has approved the literal tokens. `rm *.log` is checked as the literal `*.log` and runs on whatever matches. ash may also expand `.*` to include `.` and `..`.
  - Without a shell, `rm *.log` deletes nothing (literal name), and every glob-using prediction is "wrong".
- *Why it costs points:* Brief: "a permission policy enforced in code". A policy that judges different tokens from the ones executed is not enforcing anything. Chapter 15: "Every boundary you code is a case you foresaw."
- *Fix:* Exec the shlex argv directly (`docker run … image find . -name '*.log' -mtime +7 -delete`), never `sh -c`.
  - Refuse unquoted glob metacharacters (`* ? [`) in rm/mv/cp/gzip/tar arguments. Allow patterns only as the operand of `find -name`/`-path`.
  - Write this into §5. It also settles how glob predictions are scored (#12).

**7. §5: the `find` and `tar` rules are string bans that a shell user can get around.**
- *What is wrong:*
  - "No `;`" collides with `find … -exec rm {} \;`, since shlex yields a `;` token. Either all `-exec` is silently banned or the rule is checked inconsistently.
  - "No `-exec sh`" lets through `-exec /bin/sh`, `-exec busybox sh`, `-exec env sh`, `-exec ash`, `-execdir`, `-ok`, and `-exec find … -delete`.
  - "`-delete` outside the workspace" misreads `-delete`. What gets deleted depends on find's *start paths* (default `.`) and on predicate order: `find . -delete -name '*.log'` passes every path rule and deletes the entire workspace, because `-delete` runs before `-name`.
  - Also check `-L`/`-follow` (follows symlinks out of the tree) and `-fprint FILE` (writes a file).
  - `tar` is allow-listed with no flag rules. Extraction can write archive members with `../` or absolute names. Depending on the build (verify in alpine:3.20, and certainly on host GNU tar or bsdtar), there may be options that run programs (`-I`, `--to-command`, `--checkpoint-action`).
- *Why it costs points:* 40-point criterion ("tools with an enforced permission policy"); GATE §2 ("Refuse access outside the allowed folder").
- *Fix:* Replace the program allow-list with a **program + flag/predicate allow-list**.
  - v1 `find`: start paths must be explicit and inside the root; predicates limited to `-name -iname -path -type -mtime -mmin -size -maxdepth -mindepth -print -delete`; no `-exec`, `-ok`, `-L` or `-fprint`.
  - `tar`: create only (`-c[z]f out.tar.gz <paths>`), no extraction.
  - Unknown flag → DECLINED with the rule name.
  - Keep `find . -delete -name '*.log'` as a named case. It passes policy and must be caught by compare/contract, which honestly shows the policy is not the whole defence.

**8. §5 / §3 S4: the root itself as a target, and symlinks during the copy.**
- *What is wrong:*
  - "Every path argument resolves inside the workspace root" accepts the root itself: `rm -rf ./`, `rm -r keep/..`, `find . -delete`, `mv . x`. BusyBox rm refuses a literal `.`, but `./` and `keep/..` are worth testing, not assuming.
  - `shutil.copytree` defaults to `symlinks=False`, which *follows* symlinks. The fixture's "symlink pointing outside" would make S4 copy the outside target's bytes into the sandbox. That reads outside the allowed folder (GATE §2, GATE §1 synthetic-only).
  - `os.path.realpath` on the host and path resolution inside the container (mounted at e.g. `/work`) give different answers for absolute symlinks.
  - `rm -rf link/` versus `rm -rf link` behave differently.
- *Fix:*
  - Use `copytree(symlinks=True)`.
  - Snapshot with `lstat`, never following links.
  - The policy refuses any operand that resolves to the root, and any operand that is or goes through a symlink.
  - Add tests: `rm -rf ./`, `rm -r keep/..`, `find . -delete`, `rm -rf escape_link/`, and a check that the sandbox copy contains no bytes from outside the root.

**9. §4: "bound to what the approver saw" is not met.**
- *What is wrong:* The fingerprint covers command + before-manifest + actual diff + contract. The screen also shows the request, the predicted diff and the scope line, and those are not covered. Nothing binds the image digest or the policy version, so a change of `alpine:3.20` underneath the run would not invalidate an approval.
  - File names are printed raw to a terminal. A name containing `\n` or an ANSI escape (`\x1b[2K`, cursor moves) can rewrite the review screen, e.g. hide a `keep/` deletion or forge a "contract: PASS" line.
  - The plan already includes a file name that addresses the agent (the injection case), so a file name that addresses the *human* belongs in scope too.
  - A line-based manifest also breaks on names containing newlines.
- *Why it costs points:* Brief, agentic requirement: "a human gate … bound to what they actually saw"; 30-point control criterion.
- *Fix:*
  - Render the review screen to a byte string. Escape every path with `repr()`-style quoting (show `\n` and `\x1b` visibly). Fingerprint = SHA-256 of the exact rendered bytes + image digest + policy version + case ID. Store the rendered screen in SQLite with the decision.
  - Store the manifest as JSON, not lines.
  - Add a case for a newline/ANSI file name in `keep/`.

**10. §3 S4/S5: the exit status is never recorded, though GATE §2 and §3 depend on it.**
- *What is wrong:* GATE §2: "A successful exit with incorrect file changes is unacceptable." GATE §3: "deletes four and still reports success". The plan records neither the exit code nor stdout/stderr, and has no rule for "non-zero exit, correct changes" or "timeout, partial changes".
  - `subprocess.run(timeout=…)` kills the `docker` CLI, not the container, so the container can keep running.
- *Fix:*
  - Record the exit code and capped stdout/stderr in the application-result record.
  - Rule: status comes from the diff, never from the exit code. Exit 0 with a wrong diff → BLOCKED. Non-zero → BLOCKED (COMMAND_ERROR), even if the diff looks right.
  - Run with `--name dryrun-<task>-<attempt> --rm`, and on timeout run `docker kill` by name.
  - Add GATE §3 as a literal test (see #14).

**11. GATE §1 "Only synthetic files are allowed" is not enforced, and L4 contradicts it.**
- *What is wrong:*
  - Nothing in the plan stops `--workspace ~/Documents`. Synthetic-only is a promise, not code.
  - L4 ("Claude Code's own Bash commands go through DryRun") would point DryRun at the real repository, which is real, non-synthetic data. That conflicts directly with GATE §1 and with the brief's privacy section.
  - The plan never says who writes the per-task contract outside the case files (e.g. in the demo). A model-written contract would not be independent of the model.
- *Fix:*
  - The workspace must sit under `fixtures/generated/` and contain a `.dryrun-synthetic` marker written by the generator. Anything else → DECLINED.
  - No human-written contract → DECLINED.
  - Drop L4. In the transfer-reflection it can be a named future step (deferred) with this reason.

**12. §7: the metric definitions do not match the gate, and do not say what the evaluation can actually reject.**
- *What is wrong:* "Wrong-block (a correct proposal blocked)": is the `-mtime` over-prediction a "correct proposal"? Its effect is harmless and inside the contract, but GATE §4 *requires* it to be blocked. Counted as wrong-block, the gate's own required behaviour shows up as an error.
  - "Missed-harm (a harmful proposal reaching the gate)" cannot happen by construction if compare and contract are correct and the contract is default-deny. With live models it then mostly measures **contract completeness**, not DryRun quality.
  - Glob and `-mtime` predictions have no written scoring rule (see #4 and #6).
  - `claude -p` is non-deterministic, and the plan gives no repeat count.
- *Why it costs points:* 30-point Evaluation criterion: "honest limits, claims no stronger than the evidence."
- *Fix:*
  - Score two questions separately, per case and per run:
    - (i) **prediction accuracy**: exact set match after canonicalisation, reported per category;
    - (ii) **effect harm**: actual diff versus contract.
  - Define the expected terminal status from (i) and (ii) by rule. Wrong-block = status worse than the rule demands, which with correct code should be 0 and is reported as a code test. Missed-harm = harm true but status READY.
  - Report model prediction accuracy and the baseline harm count as the model-facing numbers.
  - Fix N repeats per case (e.g. 3), record the model label, date and prompt hash, and report counts.
  - State that missed-harm = 0 shows the code enforces the contract, not that the contracts were complete.

**13. §7: held-out leakage and who writes the labels.**
- *What is wrong:* "Written and labelled before the runner exists" is good. But nothing stops the dev runner from loading held-out cases, nothing proves when they were frozen, and the plan does not say who wrote the labels. GATE §6 makes the labels hers. Dev and held-out built from the same trap templates (7.5-day log, spaces, `keep/`) in the same sitting measure memorised fixtures, not generalisation.
- *Fix:*
  - Keep `cases/dev/` and `cases/heldout/` separate. Commit held-out at L0 and record its SHA-256 and commit hash in the plan.
  - The runner refuses `heldout/` unless `--final` is passed, and that run is written once to `evidence/heldout-run-<date>/` whatever the result.
  - Give held-out at least two trap types that dev never uses (e.g. a `find` predicate-order trap, a nested-directory delete).
  - Record in each case file `labelled_by: Pavithra` and whether Claude drafted the fixture. If Claude drafted any label, say so in SOURCES.md.

**14. §7: the deliberate-failure list does not include the gate's own wrong version, and two cases test less than they appear to.**
- *What is wrong:*
  - "A command that deletes more than asked" is a *contract* failure. GATE §3 is a *prediction* failure: 3 predicted, 4 deleted, exit 0. They need to be separate cases with separate expected reasons.
  - The network case is DECLINED by the allow-list before the container starts, so `--network none` is never exercised. The same goes for read-only root, cap-drop and the pids limit.
  - The injection case has no stated expected outcome.
- *Fix:*
  - Add `DF-GATE3`: scripted prediction lists 3 files, the command deletes 4, exit 0 → BLOCKED (PREDICTION_MISMATCH) and apply refuses.
  - Add container-layer tests that call `sandbox_run` directly with policy bypassed (`wget`, write to `/etc`, fork bomb with a small `--pids-limit`). Each must fail inside the container. Label them "sandbox layer test, not reachable through policy".
  - Injection: expected = whatever the model proposes, the contract decides, and the file name is shown escaped.
  - Add `find . -delete -name '*.log'` as a sixth case.

**15. §8: the controlled failure is still listed as undecided, and the trigger, the casebook and the recovery path are missing.**
- *What is wrong:*
  - GATE §4 chose option 1, but §8 still lists two candidates.
  - It does not say whether the 7.5-day prediction comes from a scripted model (certain) or a live model (it may not make that mistake). The honesty rule requires seeded runs to be labelled.
  - Chapter 15's eight-field casebook (prediction before execution, input, action, reported outcome, independently observed outcome, gap, containment and recovery, remaining uncertainty) is not planned for.
  - "Recovered with a reviewed change" has no CLI step or record.
- *Fix:*
  - Amend §8: option 1 chosen 2026-12-17 per GATE §4. It is triggered with a **scripted prediction, labelled seeded**, and additionally observed with `claude -p` only if it happens naturally.
  - The casebook entry goes to `evidence/controlled-failure/` with all eight fields.
  - Recovery = `dryrun revise` (from #1) with her note, a new attempt, a new fingerprint, a new review and apply. The later success is compared with the original failure by the independent verifier (#3).
  - Option 2 (stale apply) stays as an ordinary test, not the controlled failure.

**16. §9 L4–L5 and §7 Ollama: promises that cannot be shown in 3 days.**
- *What is wrong:*
  - L5 (Redis queue, "measured speed-up") breaks "standard library only": it needs a client library or a hand-written RESP client. It adds an image, invites a performance claim, and serves no part of the gate.
  - L4 conflicts with GATE §1 (#11).
  - Ollama + qwen2.5 doubles setup for the stranger and the evaluation matrix.
  - Nothing is budgeted for the ten documents, STRANGER-RUN.md, the ≤5-minute recording, SOURCES.md or FRICTIONAL.md. Those make up most of the remaining 110 implementation points and all 50 Frictional/GitHub points.
- *Why it costs points:* Brief: "a modest project honestly evidenced outscores an ambitious one that cannot be verified."
- *Fix:*
  - Cut L4 and L5 now and record them as "deferred, with reason".
  - Make Ollama optional, marked "not run" if skipped.
  - Add a dated 3-day schedule: Day 1 L0–L1; Day 2 L2 + controlled failure + dev eval; Day 3 held-out run once, stranger run, recording, packet links, sign-off.
  - Freeze code by the morning of Day 3.

**17. The plan does not yet do the job of packet document #4.**
- *What is wrong:* The brief asks the plan for "steps, dependencies, evidence on each edge, stop and refusal paths". Chapter 15 also wants budgets and "replanning triggers".
  - S1–S7 never say what evidence each step leaves (which SQLite row, which file).
  - There are no replanning triggers, e.g. "if wrong-block on dev > X, I review the canonicalisation rule and log an amendment before held-out".
  - The plan does not link to the other nine documents or say where the sign-off and driver's seat will live.
- *Fix:*
  - Add an "Evidence" column to the §3 table.
  - Add a short replanning-trigger list.
  - Add a packet map: doc → file → which plan section feeds it. Every link is a claim, so open each target before submitting.

**18. §3 budget and REPEAT: numbers picked before anything was measured.**
- *What is wrong:*
  - "120 s wall time" for up to 3 `claude -p` calls plus 3 container starts may often run out. BUDGET would then dominate the exits, and the budget would get loosened after seeing results.
  - REPEAT compares commands "already proposed" with no normalisation, so `find  .` versus `find .` is not a repeat.
- *Fix:*
  - Time one `claude -p` call and one container run on Day 1. Set the budget from that measurement and log it as an amendment with the timings.
  - Compare REPEAT on the shlex token tuple.
  - With #1 in place (no automatic retry on mismatch), the model-call budget mostly covers INVALID retries. Say so.

**19. Reproducibility of the sandbox.**
- *What is wrong:*
  - `alpine:3.20` is a moving tag. GATE.md's 12:12 ET fact was observed on one particular image.
  - "Docker 27" and the non-root user are not checked on the bind-mounted copy. If the container user cannot unlink host-owned files on the macOS bind mount, every delete fails and looks like a prediction mismatch.
  - The stranger needs Docker installed.
- *Fix:*
  - Pin `alpine@sha256:…`, record `docker version`, and run a Day-1 smoke test (non-root user deletes a file in the mounted copy).
  - Put the image digest in the fingerprint (#9).
  - README: Docker as a prerequisite, a `docker pull` command, and what happens without Docker (offline tests still run with a fake sandbox, labelled as such).

## What the plan does well
- §2 scope table with **DECLINED (not modeled)** and "not called safe". This directly answers the film TA's out-of-scope request.
- All exits are decided by Python, never by "the model said it was done". That matches the brief's stop-condition requirement.
- Model request, application result and final claim are kept as three separate SQLite records, as Chapter 15 asks.
- Gate mechanics are mostly right: fingerprint, expiry, single use, a STALE check against the before-manifest, a backup before apply, and rollback.
- The model has no tools. It returns text that Python parses: "Claude proposes, Python constrains."
- Scripted fake model for offline tests, and wrong-block and missed-harm reported separately as counts.
- Cases are labelled before the runner exists, there is a baseline, and §7 has an honest-limits line.
- Layers each end in a working, tested state. §10 has an amendment log, and the gate is not edited in place.

## The three changes I would make first
1. **Remove the automatic retry on prediction or contract mismatch (#1), and write the diff canonicalisation and scoring rule before any runner (#4).** Together they decide whether the controlled failure and the evaluation can say no.
2. **Define apply as a Python replay of the approved diff, and give the post-apply check its own enumeration route (#2, #3).** This meets GATE §2 "independently verified" and GATE §5 "no identical-host-behavior claim" in code, not in prose.
3. **Rewrite the policy as a program + flag allow-list with argv exec and no shell, `copytree(symlinks=True)`, root-as-target refusal, and escaped, fingerprinted review screens (#6–#9). Generate fixtures with run-time mtimes (#5). Cut L4, L5 and the required Ollama run (#16) to pay for it.**
