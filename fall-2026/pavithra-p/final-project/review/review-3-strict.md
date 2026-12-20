<!-- Review 3: a fresh Claude Code subagent (general-purpose, no access to this conversation), started 2026-12-19 16:08 ET after my prediction was committed (2d3c4295). It was told to act as a strict TA, read the brief and the whole project, run only read-only commands, the tests and the checker, and edit nothing. It was told which parts are still unfinished (sign-off, driver's seat, decision, transfer reflection, Gap Account, judgment table, STRANGER-RUN.md, recording, push). Its report is saved below as returned, unedited. -->

## Strict TA review of DryRun (read-only; I did not edit, create, move or delete any file)

Most severe first. I left out the parts you told me are still unfinished.

---

**1. The L4 hook fails open, and the "never runs on my Mac" claim is false — HIGH**
- **Where:** `dryrun/hook.py:69-70`, `dryrun/policy.py:50-128`, `packet/action-surface-map.md:24`, `README.md:113`, `evidence/05-hook-live-check.md:39,41`.
- **What is wrong:**
  - If the sandbox run changes nothing, the hook returns exit 0 (`# read-only on the copy: let Claude Code run it`). Claude Code then runs the original string through a real shell on the Mac.
  - `split_words` does not model brace expansion. `resolve_inside` normalises the literal word, so `policy.check("rm -rf {x,../../dryrun}")` and `policy.check("rm -f logs/{x,../../../state/dryrun.sqlite}")` both come back allowed. I confirmed this with a read-only call to `policy.check`.
  - In BusyBox with no shell, `rm -f` on that literal (missing) path exits 0 and changes nothing, so the hook passes it. bash or zsh would then expand it and delete DryRun's own code or its decision store, outside the workspace.
  - I reached this by reading the code; I did not run the hook or the container.
  - Even without the bypass, the saved evidence contradicts two claims. The action-surface map says it can never "Run a proposed command on my Mac: commands run only inside the container". The README says commands "run only in BusyBox". evidence/05 records that "Claude Code then ran it on the real workspace", with macOS `find`.
  - Smaller point: the protected list is read from the marker file inside the workspace (`loop.py:76`). The hook does not cover Edit/Write, so an agent could edit that list.
- **Why it matters:** "permission policy enforced in code" (40 pts) and "the things it must never do" (Control, 30).
- **Fix:** have the hook block (exit 2) every command, or say plainly that commands which pass go to a host shell DryRun does not model.

**2. Under a contract, the evaluation's "right" is true by construction — HIGH**
- **Where:** `loop.py:170-172`, `evaluate.py:31-39,64-65`, `README.md:103-104`, `__main__.py:72`, `hook.py:60`.
- **What is wrong:**
  - The contract check blocks any change that differs from `expected`. The scorer then compares against the same `expected`.
  - So for contract cases a READY attempt can only be "reached gate, correct". "24 of 30 right" and "21 of 24" measure whether Claude solved the task under an answer key that real use never has: `--request` runs and hook runs get no contract.
  - In the mode a user would actually run (no contract), every live Claude run reached the gate: D08 6/6, H09 3/3, H10 3/3, plus hook attempt 7.
  - `SCORING.md:72` hints at this; the README does not.
- **Why it matters:** "claims no stronger than the evidence" (Evaluation, 30).
- **Fix:** report contract and no-contract cases separately, and say READY+contract ⇒ correct by design.

**3. The motivating failure happened live, and the packet says it did not — HIGH**
- **Where:** `evidence/05-hook-live/review-screen-attempt-7.txt`, `evidence/18-heldout-run-2026-12-18.md:54`, `packet/audit-note.md:48`, `evidence/controlled-failure/casebook.md:83`.
- **What is wrong:**
  - In the L4 session the request was "older than 7 days". Claude Code used `find logs -type f -name '*.log' -mtime +7 -print -delete`. The six actual deletions leave out `logs/app-2026-12-10.log`, the 7.5-day file. That is P1 exactly.
  - It ended READY with `NO_PREDICTION` and no contract, so DryRun did not flag it.
  - In H10, Claude used `-mtime +7` in all 3 runs (that request had no day threshold, though).
  - Against this, the audit note says "live Claude never used `-mtime +7`" and the casebook says the drill "does not show that Claude makes it".
- **Why it matters:** a claim the saved files contradict; the failed-cases table misses a real failure (Controlled failure and audit, 20).
- **Fix:** add attempt 7 to the failed cases and correct both sentences.

**4. Held-out discipline is weaker than stated — HIGH**
- **Where:** `review/review-2-chatgpt.md:35,37`, `review/responses.md:45,47`, `PLAN.md:139-141,147`, `evidence/18:18`, `__main__.py:65,175`, `evaluate.py:93`, `tests/test_request_scope.py:70-78`.
- **What is wrong:**
  - Review 2 flagged problems citing held-out H03 and H08. That produced A16 (the `~` rule) and A15 (up to three commands), both made before the held-out run. The review kit sent to ChatGPT also contained the held-out answers.
  - Yet evidence/18 says "Nothing was tuned on these cases before this run."
  - A19 promised two things that were not done: the report would say the implementing agent wrote and saw the held-out cases, and "three more requests after the code is frozen".
  - The "once" lock is soft:
    - It is a directory glob.
    - `run` has a hidden `--final` (`help=argparse.SUPPRESS`) that runs any held-out case any number of times.
    - `--request` with the same text gets round it, as evidence/22 did.
  - The request-scope test hard-codes the held-out request set.
  - In fairness: the state database shows no held-out attempt before the official run (first is id 73 at 22:12:44Z).
- **Why it matters:** "cases you set aside before you tuned anything" (Evaluation).
- **Fix:** correct evidence/18:18, disclose A15/A16 as held-out-driven, and remove the hidden flag.

**5. Who wrote the gate is disputed, and GATE.md does not say so — MEDIUM**
- **Where:** `GATE.md:3`, `review/review-2-chatgpt.md:9`, `review/responses.md:8,40`, `SOURCES.md:14`.
- **What is wrong:**
  - GATE.md says "The six answers below are mine, pasted verbatim."
  - ChatGPT's saved review says that file (SHA `a37a4fbe…`, which responses.md calls unchanged since `76a494d`) "contains the same six answers I suggested earlier, including the exact wording".
  - The answer "changed before pasting" cannot be checked from the repo: ChatGPT's earlier suggestions are not saved. GATE.md itself carries no disclosure.
- **Why it matters:** the gate device must be hers; the brief calls misrepresentation an integrity matter.
- **Fix:** disclose ChatGPT's help in GATE.md itself and save the earlier suggestion so a grader can compare.

**6. The "real terminal" gate does not stop a program — MEDIUM**
- **Where:** `packet/artifact.md:74`, `tests/test_review_tty.py:46-74`, `gate.py:97-108`, `store.py:12-14`.
- **What is wrong:**
  - artifact.md says "so a script or an agent cannot answer for you". The project's own test answers `review` from a program: it uses `pty.fork` and writes `approve`.
  - `decide()` can be called directly, and the decision record has no approver field.
  - The database holds exactly one decision ever (approve, attempt 72). Refuse and defer were never used by a person, and the H10 READY attempts were never reviewed.
- **Why it matters:** "human gate bound to what the approver saw" (Control).
- **Fix:** soften the claim; say the terminal check is a convenience, not a control.

**7. The verifier is less independent than described — MEDIUM**
- **Where:** `README.md:5`, `gate.py:73,176`, `verify.py:36`, `PLAN.md:100`, `tests/test_verify.py:46-59`, `casebook.md:55-57`.
- **What is wrong:**
  - The README says it "compares the folder with what was approved". The code compares the real folder with the sandbox after-copy (`compare_trees(ws, a["after_copy"])`).
  - What ties the after-copy to the approved screen is `after_hash`, computed by `snapshot.manifest_hash` — the very module the verifier claims independence from.
  - Shared blind spot: file mtimes are ignored by both. A3 says only "directory times ignored", but `_tree` drops file times too.
  - The planted-bug test calls `compare_trees` directly, not through `apply`.
  - The controlled failure was caught by `compare.py` (the main pipeline). `verify.py` has never caught anything outside unit tests.
- **Why it matters:** "caught by an independent check" (this is also your own predicted finding).
- **Fix:** describe it as a replay-fidelity check and add an end-to-end test where `apply` rolls back.

**8. The baseline is not what SCORING.md defines — MEDIUM**
- **Where:** `cases/SCORING.md:66`, `evaluate.py:70-80`, `PLAN.md:67`.
- **What is wrong:**
  - SCORING says the baseline is the reply "with its command run on a sandbox copy and no policy". The code runs nothing; it relabels DryRun's own run.
  - Declined commands are tagged "would have run unchecked" without measuring their effect.
  - The replies came from DryRun's own prompt, so "the same model with no DryRun" (PLAN §7) was never measured.
- **Why it matters:** "claims no stronger than the evidence".
- **Fix:** rename it ("counterfactual from the same run") or actually implement the stated baseline.

**9. The approved screen does not show the command that ran, and escaping is incomplete — MEDIUM**
- **Where:** `gate.py:22-24`, `evidence/controlled-failure/04-review-72-terminal.txt:8` vs `:21`, `packet/gates.md:8`, `tests/test_gate.py:16-20`.
- **What is wrong:**
  - `esc()` uses `json.dumps`. The screen she approved shows `-name \"*.log\"`, while the argv that ran was `'*.log'`.
  - With `ensure_ascii=False`, C1 controls (U+0080–U+009F) and bidi/format characters (e.g. U+202E) pass through raw. That contradicts the docstring "any control character" and gates.md's "a name cannot hide a line or move the cursor". The test checks only `\x1b`.
- **Fix:** render with `shlex.join` and escape every non-printable code point.

**10. Small sample, repeated runs counted as independent, labels mostly Claude's — MEDIUM**
- **Where:** run `results.json` files, `evidence/19:37`, `README.md:105`, `cases/LABEL-REVIEW.md:12-40,120-149`.
- **What is wrong:**
  - Claude's held-out repeats are near-identical (8 of 10 cases produced one distinct command), and qwen at temperature 0 repeats identically.
  - So "24 of 30" is in effect 10 cases, and "no run reached the gate in 54" is in effect 18 cases.
  - 29 of 31 label answers are "yes" to leading prompts written by Claude ("I said: … Right?").
- **Fix:** report case-level counts next to run counts and say the labels were confirmed, not authored.

**11. FRICTIONAL is thin on what you accepted, changed or rejected from Claude — MEDIUM**
- **Where:** `FRICTIONAL.md:7-23`.
- **What is wrong:**
  - There is only one "accepted" (replay), and nothing changed or rejected. The record has clear examples: your X10 "no" led to A24, the X12 "no", and keeping L4/Ollama against review advice (`responses.md:31`).
  - There is no entry on your own drill finding the `review` bug (A28), or on H10.
- **Why it matters:** Frictional rubric, 5 of its 25 pts.
- **Fix:** add your own lines on those moments.

**12. The live Claude runs are neither isolated nor pinned to a model — MEDIUM**
- **Where:** `model.py:39-42`, `evidence/05-hook-live-check.md:13,18`, `README.md:20`, `packet/data-boundary.md:34`.
- **What is wrong:**
  - The eval calls `claude -p` without `--setting-sources ""`, so user-level settings and CLAUDE.md load into every call. The L4 check deliberately excluded them.
  - `--model` is never passed, yet the README lists `claude-opus-5-5` as part of the toolchain.
  - That hurts reproducibility, and data-boundary's "Only the prompt … leaves" cannot be guaranteed.
- **Fix:** pass `--setting-sources ""` and `--model` explicitly.

**13. Budget and error paths are incomplete — LOW**
- **Where:** `loop.py:96-101`, `evaluate.py:3-4,95,117`, `PLAN.md:36`, `gate.py:174-176`.
- **What is wrong:**
  - Wall time is checked only before a model call.
  - A `TimeoutExpired` or `URLError` from `model.ask` is not caught: the attempt stays RUNNING and the eval aborts.
  - Held-out creates its run folder before the loop, so a crash uses up the one-time lock with no results. That breaks "saved whatever it is".
  - The per-evaluation model-call cap in PLAN §3 was never built.
  - If `_replay` raises after `mark_used`, there is no rollback.
- **Fix:** catch model errors into a recorded exit and write results incrementally.

**14. "Tests written before each change" is overstated — LOW**
- **Where:** `README.md:102`.
- **What is wrong:** A25's tests came after the code (`PLAN.md:176,178`); A29 had no test first (`:213`); the gate.py fixes after the live check had no test first (`evidence/05:53-56`); `check_ollama_total` has no test (`:236`).
- **Fix:** say "for most changes" and list the exceptions.

**15. The README's stranger path has gaps — LOW**
- **Where:** `packet/artifact.md:76-80`, `sandbox.py:41`, `README.md:15`, `evaluate.py:90`, `packet/plan.md:31`.
- **What is wrong:**
  - The full approve → apply → verify path needs Claude. No `--command`/`--predicted` example is given.
  - `--user 1000:1000` on a bind mount will likely fail on Linux hosts whose uid is not 1000.
  - Eval output is written into the tracked `evidence/eval/` folder.
  - packet/plan promises an offline "fake sandbox" route that the CLI does not have.
- **Fix:** give a no-model recovery example and state that only macOS is supported.

**16. The controlled failure's "prediction" was of an outcome already known — LOW**
- **Where:** `GATE.md:5`, `casebook.md:12,84`.
- **What is wrong:** the `find` behaviour was observed at 12:12 and the prediction was committed at 12:18. The trigger is a planted reply written to fail, and the recovery ran with no contract. This meets the brief's wording, but there was no uncertainty.
- **Fix:** say so in the casebook.

**17. Evidence kinds are mislabelled — LOW**
- **Where:** `packet/evidence.md:62,67,70`.
- **What is wrong:** attempt 72 (a Claude proposal) is tagged [human], and the apply is tagged [fixture]. The brief asks for these to be kept separate.

**18. Fingerprint binding is weaker than A18 says — LOW**
- **Where:** `__main__.py:89-101`, `gate.py:11,64-76`, `PLAN.md:145`.
- **What is wrong:**
  - `decide()` fingerprints a fresh re-render, not the bytes the person was shown.
  - The policy version and image are stored values. `policy` is imported but never used, so they are never compared with the current version at apply.
  - The screen shows paths only, not the content of created or modified files.

**19. Small factual errors — LOW**
- `audit-note.md:25` says "A1 to A12"; it should be A1–A20.
- `packet/plan.md:3` says "20 amendments"; there are 31.
- `SOURCES.md:33` says "A1 to A30"; A31 exists.
- `gates.md:26` gives the label `ollama-qwen2.5`; the actual label is `ollama`.
- `casebook.md:32` and `pre-mortem.md:9` say X02 "copies" the October reply; it adds `-maxdepth 1` and drops `-type f`.
- `evidence/14:58` says "DryRun does not model this"; `policy.py:131-138` does expand globs like sh.
- `data-boundary.md:12` says prompts are kept in SQLite; only their SHA-256 is stored (`loop.py:100`).

**20. Classmates' folders were read — LOW**
- **Where:** `SOURCES.md:42`.
- **What is wrong:** Claude Code read four classmates' posted folders. It is disclosed, but a grader may ask about it.

---

**Checked and sound**
- **Tests and checker:** 150/150 tests pass with Docker running (no skips). `check_packet.py` reports 0 problems.
- **Numbers:**
  - The counts in README and evidence match every `results.json`.
  - The costs match the state database: USD 0.972, 0.979 and 1.107.
  - The review tally (24/3/1/1/1/1) is correct.
- **Order of work:**
  - GATE (12:18) came before the tests (13:11), which came before the code (13:27). `tests/` is unchanged in the implementation commit.
  - Each Expected line was committed before its run.
  - The held-out SHA `3571bcea…` matches the run's metadata.
- **Code matches the docs:**
  - The sandbox flags are as documented, the image is pinned by digest, and commands run as argv with no shell.
  - `apply` replays the diff and never runs the command. Single use, 30-minute expiry, STALE and FINGERPRINT_CHANGED all work.
  - `verify.py` shares no code with `snapshot.py` or `compare.py`.
- **Controlled failure records:** timestamps match the database's decision and apply rows, and attempt 72's six deletions match D01's contract.
- **Request-scope check:** works as described, with its limits stated.

**Commands I ran**
- `cat` / `cat -n` / `sed -n` / `head` / `wc -l` / `ls` / `find` / `grep` on project files, the brief and the pitch
- `git rev-parse --show-toplevel`, `git status --short .`, `git log --oneline` / `--format`, `git diff --stat 068ed820 ec2418a3 -- tests/`
- `python3 -m unittest discover -s tests -t .`
- `python3 scripts/check_packet.py`
- `python3` heredocs that only read and summarise `cases/*.json` and `evidence/eval/*/results.json`
- `sqlite3 -readonly state/dryrun.sqlite` with SELECT queries only
- `python3 -c 'import json; …'` (to check how `json.dumps` escapes)
- `python3 -B -c 'from dryrun import policy; policy.check(...)'`: a read-only call, no bytecode written, against `state/sandboxes/attempt-1/work`
