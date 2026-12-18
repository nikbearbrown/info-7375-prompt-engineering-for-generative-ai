# Evidence

Drafted by Claude Code on 2026-12-17 from the record. After the read-only review, the student sent corrections on 2026-12-17, and Claude Code made them that day; each is listed in the audit note, under "Corrections". **The student confirmed the corrected page on 2026-12-18.**

This page has two parts:

- **Section 1** is the claim-to-evidence graph. Each central claim about Fine Print gets five things: the mechanism that produced it, the file that records it, the check that tested it, who owns the decision, and the gap the check leaves.
- **Section 2** lists the commands behind those claims and what each printed. It sorts them by the five kinds of evidence Chapter 15 separates. Each command is copied from the log named beside it.

Nothing was run for this page. Every fact comes from a file in this folder or from git.

The residual gaps in section 1 are raw material for the sign-off's "Not checked" line. That sign-off is the student's, in [audit-note.md](audit-note.md): on 17 December 2026 they withheld it, and on 18 December 2026 they signed it for the offline course packet at `184f9d69`.

Times are Eastern (EST) unless they end in Z (UTC). PLANTED marks a fault made to be caught. SYNTHETIC marks a posting written for a test. SIMULATED marks a test's own stand-in input.

## 1. Claims and their evidence

| # | Claim | Kinds of evidence (section 2) |
|---|---|---|
| 1.1 | The loop has exits and a budget | code, fixture output, model output |
| 1.2 | The tool policy is enforced in code | code, fixture output, external behaviour |
| 1.3 | The labels were fixed before Fine Print's first model call | human observation, git |
| 1.4 | The held-out run fails rule 10: 17 of 19 | model output, scored by code |
| 1.5 | No unsupported clearance, no false exclusion | model output, scored by code |
| 1.6 | Every accepted quote was found again: 57 | fixture output on model output |
| 1.7 | Six PLANTED deliberate faults were all caught; the real readings handled 3, missed 1, 2 not known | fixture output, model output |
| 1.8 | The controlled failure was predicted, triggered, caught and recovered | human observation, fixture output |
| 1.9 | The replay repeats the held-out decisions | fixture output |
| 1.10 | Each gate decision is bound to its page's bytes | code, fixture output, human observation |
| 1.11 | The gate's shortlist holds the 9 postings the student approved; the working shortlist is 8 | human observation |
| 1.12 | The README worked from fresh clones, at the commits logged | fixture output |
| 1.13 | A classmate ran Fine Print from the README: the session is confirmed, what they ran is not | human observation |
| 1.14 | The README commands recorded in the log ran as written from a fresh GitHub clone: the student's own clean clone, the brief's fallback | human observation, fixture output |

### 1.1 The loop has exits and a budget

- **Mechanism.**
  - `read_posting` in [fineprint/loop.py](../fineprint/loop.py) ends on one of six exits: resolved, escalated, budget-exhausted, model-error, refused or call-failed.
  - Each posting gets at most 4 model calls (`DEFAULT_BUDGET`).
  - A run stops at the approval's call limit, at 150 calls in a UTC day, after 60 postings or after 60 minutes. It also stops at once on a failed call ([fineprint/run.py](../fineprint/run.py), its opening note).
- **Evidence.**
  - Tests drive each exit with SIMULATED replies, among them `test_budget_exhausted_leaves_unresolved`, `test_two_bad_replies_in_a_row_is_model_error`, `test_two_fully_refused_turns_is_refused` and `test_lookup_gone_escalates` ([tests/test_fp_loop.py](../tests/test_fp_loop.py)).
  - The run's limits have tests too: `test_call_limit_stops_with_budget_exhausted`, `test_day_cap` and `test_time_limit_stops_incomplete` ([tests/test_fp_run.py](../tests/test_fp_run.py)).
  - In live use, dev-1's first posting ended call-failed ([runs/2026-12-14-dev-1/RESULTS.md](../runs/2026-12-14-dev-1/RESULTS.md)).
- **Check.** All 454 tests passed on Python 3.10, 3.12, 3.13 and 3.14, on macOS, on 2026-12-17 ([log](../evidence/test-runs/2026-12-17-label-wording-GREEN.txt)).
- **Decision owner.** The student, who approved each run and its call limit. Claude Code proposed each limit in its request ([approvals/APPROVALS.md](../approvals/APPROVALS.md)).
- **Residual gap.** Four live runs finished: dev-2, dev-3, dev-4 and the held-out run. In all of them, each of the 120 postings ended resolved after one call, with no refusal and no lookup (each run's `RESULTS.md` and `results.json`). So escalated, budget-exhausted, model-error and refused were reached only in tests and PLANTED runs. Only call-failed happened live, once, in dev-1.

### 1.2 The tool policy is enforced in code

- **Mechanism.**
  - `check_action` in [fineprint/policy.py](../fineprint/policy.py) checks every action before it runs. An action off the menu is refused. `finish` is refused while anything is unresolved. A lookup needs an approval, goes only to the posting's own Greenhouse address, and happens at most once per posting.
  - `NetworkPolicy` in the same file allows only an HTTPS GET, to two hosts, to the run's approved endpoints, within the approved request limit. It lets a network command write only inside `runs/<ID>/`.
- **Evidence.**
  - Tests: [tests/test_fp_actionpolicy.py](../tests/test_fp_actionpolicy.py) (9) and [tests/test_fp_policy.py](../tests/test_fp_policy.py) (11).
  - The capture used `9 of 9 approved requests` ([console](../evidence/live/2026-12-13-capture-1-console.txt)).
  - Each open-status check used `5 of 5 approved requests` ([L1](../evidence/live/2026-12-15-open-1-console.txt), [L2](../evidence/live/2026-12-17-open-2-console.txt)).
- **Check.** The same test suite, and the request count each network command printed.
- **Decision owner.** The student, who approved each network step and its limit.
- **Residual gap.**
  - Every model run approved 0 lookups (each run's `RESULTS.md`). So the lookup path ran only in tests and in PLANTED deliberate case 5.
  - No live reply asked for an action off the menu or for an early `finish`.
  - The `claude` command opens its own connections. `NetworkPolicy` does not govern them. Only the call limits and the day cap bound them.

### 1.3 The labels were fixed before Fine Print's first model call

- **Mechanism.**
  - The labels were committed.
  - Each run records the labels file's SHA-256 before it reads a posting.
  - The scorer passes a run only with that same file ([fineprint/run.py](../fineprint/run.py), its opening note).
- **Evidence.**
  - How they were made, in the student's words, received by 13:21:04 on 2026-12-17 ([SOURCES.md](../SOURCES.md), section 4): "I asked a separate desktop assistant to fill the 60 labels from the approved review page using my contract and Alex’s fictional background. The committed 60-row TSV and the separate CF1 label match the generated files byte for byte, and both were fixed before Fine Print’s first model call."
  - Which assistant, in the student's answer received by 13:47:05: "The GPT-based desktop workspace assistant in this chat filled all 60 labels and the single CF1 label. The synthetic CF1 posting was already prepared when the assistant labelled it." (By Claude Code's reading, "this chat" is the student's chat with that assistant.) The SYNTHETIC posting was committed in `6103384c`, at 15:29:11 on 2026-12-13, the day before the label.
  - `8d8d0366` added the 60 labels, and `bfbf4076` added the controlled-failure label CF1. Both are dated 10:07:04 on 2026-12-14.
  - Fine Print's first model call started at 15:49:07Z (10:49:07 EST) that day, and it failed ([runs/2026-12-14-dev-1/RESULTS.md](../runs/2026-12-14-dev-1/RESULTS.md)).
  - Neither file has changed since. On 2026-12-17 their SHA-256s are `fd6353b4…` (`labels/labels.tsv`) and `64cf25bf…` (`eval/controlled-failure/student-label.tsv`) (Claude Code's check).
  - The held-out report says "Labels: pass" ([eval/REPORT.md](../eval/REPORT.md)).
- **Check.** The commit times in git. The same labels SHA-256 (`fd6353b4…`) appears in the `RESULTS.md` of all five model runs and in each score page. In the student's words, "The timestamps and hashes establish when the labels were fixed."
- **Decision owner.** The student, who had the labels filled and gave the file in the chat. Rule 10 scores against it.
- **Residual gap.**
  - The labels are a GPT-based assistant's readings, not a person's. What Fine Print agreed with is, in the student's words, "the committed assisted labels" ([transfer-reflection.md](transfer-reflection.md)). No person labelled the postings ([eval/LIMITS.md](../eval/LIMITS.md), points 7 and 8).
  - The generated files are not in the repository. The byte-for-byte match is the student's statement.
  - The timestamps show when the labels were fixed, not how. What the assistant was given beyond what the student names is not recorded. No Fine Print output existed yet: the labels were committed at 10:07:04 and the first model call came at 10:49:07 (above).
  - Claude Code had seen all 60 labels, held-out included, when it drafted the prompt changes ([eval/LIMITS.md](../eval/LIMITS.md), point 8).

### 1.4 The held-out run fails rule 10: 17 of 19 scored rows agree, with 18 needed

- **Mechanism.**
  - Prompt fp-3 was frozen at 17:49 on 2026-12-14 ([approvals/APPROVALS.md](../approvals/APPROVALS.md), H1) and committed as `7dcebdf4` at 17:50:32 ([eval/frozen-prompt.json](../eval/frozen-prompt.json)).
  - A held-out run is refused unless that file matches the prompt (`_check_frozen_prompt` in [fineprint/run.py](../fineprint/run.py)).
  - Run H1 read the 30 held-out postings once. `score` then applied the student's rule 10.
- **Evidence.** [eval/REPORT.md](../eval/REPORT.md), H1's [console](../evidence/live/2026-12-14-heldout-1-console.txt) and its [score console](../evidence/live/2026-12-14-heldout-1-score-console.txt).
- **Check.** The scorer, against the labels. The replay (1.9) repeats the decisions.
- **Decision owner.** The student, who wrote rule 10 and had the labels filled (1.3).
- **Residual gap.**
  - Only 19 rows are scored. The 11 rows labelled needs a person are left out ([eval/REPORT.md](../eval/REPORT.md)).
  - With 19 rows, Claude Code's calculation puts a 95% interval at about 69% to 97% ([eval/LIMITS.md](../eval/LIMITS.md), point 2).
  - A GPT-based assistant, not a person, labelled every row, and there is no second labeller (point 7). Each posting was read once (point 6).

### 1.5 No unsupported clearance and no false exclusion on the held-out postings

- **Mechanism.** The scorer's rule 10 lines.
- **Evidence.** [eval/REPORT.md](../eval/REPORT.md): "Unsupported clearances: pass. None." and "False exclusions: pass. 0; at most one is allowed."
- **Check.** The scorer, against the labels.
- **Decision owner.** The student.
- **Residual gap.**
  - The 30 held-out labels are 17 ruled out, 11 needs a person and 2 worth a look (`labels/labels.tsv` with `eval/sample.json`). So "no false exclusion" rests on 2 postings, L45 and L53, and "no unsupported clearance" rests on 17.
  - The gate asks no verdict on a posting Fine Print rules out. A false exclusion reaches the student only as a "ruled out: no verdict needed" section on the review page ([casebook](../eval/controlled-failure/README.md), parts 6 and 8).

### 1.6 Every accepted quote was found again in the saved postings: 57 rechecked

- **Mechanism.** [fineprint/recheck.py](../fineprint/recheck.py) imports nothing from `fineprint` or `jobwatch`. It rebuilds each posting's text from the raw capture and looks for each accepted quote there.
- **Evidence.** [eval/REPORT.md](../eval/REPORT.md): "57 rechecked".
- **Check.** This second reader is separate from the record check (`check_record` in [fineprint/checks.py](../fineprint/checks.py)), so a fault in one need not hide in the other.
- **Decision owner.** The student, whose rule 10 fails a run on any accepted misquote.
- **Residual gap.** A quote that is found was not necessarily read correctly. The controlled failure's quote was exact, and only its strength was wrong (1.8).

### 1.7 Six PLANTED deliberate faults were all caught; the real readings handled 3, missed 1, 2 not known

- **Mechanism.** `deliberate` sends PLANTED replies and lookup answers through the real code, with no model call.
- **Evidence.**
  - [runs/2026-12-14-deliberate-1/DELIBERATE.md](../runs/2026-12-14-deliberate-1/DELIBERATE.md) and its [console](../evidence/live/2026-12-14-deliberate-1-console.txt).
  - The six picks are in [eval/deliberate/cases.json](../eval/deliberate/cases.json), committed as `dbeb2826` at 18:12:18 on 2026-12-14, before the held-out run.
- **Check.** Each case names its own check: the record check, rule 3's flag, rule 5's sentence, the gate on a 404, or the scorer with the committed label.
- **Decision owner.** The student, whose rule 10 needs every planted fault caught. Claude Code picked the cases (`written_by` in `cases.json`).
- **Residual gap.**
  - A planted fault shows what the code does with that fault, not how often Claude makes it.
  - Case 3 was handled "NO": in dev-4, the real reading recorded L30's education line as required, and the label says either_or.
  - Cases 2 and 5 name no real reading, so how one would handle them is not known.
  - Case 2's posting, DC2, is from outside the 60 and has no label. REQUEST-H1 allowed an outside posting only as one "that the student then labels", so this departs from the approved procedure. It is a planted guard check, not evidence about agreement ([plan.md](plan.md), "Where the build departed from the written plans").

### 1.8 The controlled failure was predicted, triggered, caught and recovered

- **Mechanism.** `controlled-failure` sends one PLANTED reply on one SYNTHETIC posting through the real loop, the record check, `decide` and the scorer. Rule 3's new words came tests-first.
- **Evidence.** The [casebook](../eval/controlled-failure/README.md) records each step:
  - the premortem, `5eb5ed34`, 15:28:03 on 2026-12-13;
  - label CF1, `bfbf4076`, 10:07:04 on 2026-12-14, filled by a GPT-based desktop workspace assistant at the student's request (1.3);
  - the planted reply, `4e838ede`, 10:09:08;
  - run cf-1, `2cbaf6ce`, 10:09:31: ruled out, a false exclusion;
  - the failing tests, `04a5928e`, then the fix, `7ed4cfa5`;
  - run cf-2, `56840d58`: worth a look, with rule 3's flag;
  - the control, `21763988`: still ruled out;
  - the student's review, by 10:48.
- **Check.** Label CF1, committed before the planted reply existed.
- **Decision owner.** The student, who made the prediction, had the label filled, chose the recovery and gave the review.
- **Residual gap.**
  - The test used one SYNTHETIC posting, one line and one control.
  - Rule 3's flag never fired on Claude's own replies in the live runs (casebook, part 8).

### 1.9 The replay repeats the held-out decisions

- **Mechanism.** `run --replay` reads the saved replies. It makes no model call and no request. The saved replies and the raw capture it reads are in the evidence bundle, which the public commit leaves out (README.md, "Full replay needs the evidence bundle"). The commit holds a redacted copy of each saved reply, with the prompts replaced by their SHA-256; the replay does not read those.
- **Evidence.**
  - The [replay log](../evidence/test-runs/2026-12-15-replay-fresh-copies.txt): `same decisions: yes` on Python 3.12.7, 3.10.19, 3.13.3 and 3.14.6, each in a fresh copy of the folder at `216d4e85`.
  - Without the bundle, a SIMULATED run, made with no model call, replays from the public files ([examples/simulated/README.md](../examples/simulated/README.md)). [tests/test_simulated_replay.py](../tests/test_simulated_replay.py) replays it in a copy of those files and expects `same decisions: yes`; it passed on four Pythons ([log](../evidence/test-runs/2026-12-17-simulated-replay-GREEN.txt)). This shows the replay working, not how well Fine Print reads.
  - In two fresh clones of `e8d1c030` on 2026-12-17: with the bundle extracted, `same decisions: yes` on Python 3.12.7, 3.10.19, 3.13.3 and 3.14.6 ([log](../evidence/test-runs/2026-12-17-release-clone-with-bundle.txt)); without it, the SIMULATED replay gave `same decisions: yes` on the same four ([log](../evidence/test-runs/2026-12-17-release-clone-public.txt)).
  - In two fresh clones of the pushed release commit, `5712b865`, from GitHub on 2026-12-18: the same, both ways ([with the bundle](../evidence/test-runs/2026-12-18-github-clone-with-bundle.txt), [without it](../evidence/test-runs/2026-12-18-github-clone-public.txt)).
- **Check.** Each replayed decision is compared with the original run's.
- **Decision owner.** None named in the record. Claude Code ran the replays ([evidence/test-runs/README.md](../evidence/test-runs/README.md)).
- **Residual gap.** The replay repeats the code, not Claude ([eval/LIMITS.md](../eval/LIMITS.md), point 6).

### 1.10 Each gate decision is bound to its page's bytes

- **Mechanism.** `review_page` in [fineprint/gate.py](../fineprint/gate.py) hashes the page's bytes with SHA-256. `decide` accepts nothing unless all of these hold:
  - the fingerprint matches;
  - the approver is the sole approver;
  - the proposal is at most 24 hours old;
  - the page has no accepted decision yet.

  A posting is shortlisted only if all of these hold:
  - it was approved and not ruled out;
  - its open status was at most 6 hours old at the time of the decision;
  - any sponsorship unknown was acknowledged.

  Every decision, accepted or not, is appended to the decision log.
- **Evidence.**
  - [proposals/decisions.jsonl](../proposals/decisions.jsonl) holds 4 accepted decisions. Each one's `fingerprint` equals its `page_sha256`.
  - [tests/test_fp_gate.py](../tests/test_fp_gate.py) has 19 tests. One of them, `test_unreadable_decision_time_is_not_accepted`, was added on 2026-12-17, after the code, and passed on its first run ([log](../evidence/test-runs/2026-12-17-decision-time-test.txt)).
- **Check.** The SHA-256 of each committed page, `proposals/2026-12-17-open-2-p1.md` to `-p4.md`, equals its recorded fingerprint. Anyone can recompute it with `shasum -a 256`, without Fine Print's code.
- **Decision owner.** The student, the sole approver (rule 11, [CONTRACT.md](../CONTRACT.md)).
- **Residual gap.**
  - The approver is a typed name, compared as text. The gate cannot tell who typed it. The 15 December batch shows this: a separate assistant chose verdicts and supplied the student's name in a writable snapshot, not in the project checkout ([eval/LIMITS.md](../eval/LIMITS.md), point 11).
  - The verdicts were received by 12:01:50 on 2026-12-17, before L2 was approved and before its pages existed ([approvals/APPROVALS.md](../approvals/APPROVALS.md), L2).
  - In the student's terminal, each `review` printed its page before the matching `gate-decide` ran ([gate console](../evidence/live/2026-12-17-open-2-gate-console.txt)). What the student read on screen is not recorded.
  - The student's ruling on the review's finding 1: "I chose the verdicts before the L2 pages existed. The receipts match the page bytes, and the reconstructed console shows the sequence of commands. Claims about what I read need separate evidence." ([audit-note.md](audit-note.md))

### 1.11 The gate's shortlist holds the 9 postings the student approved; the working shortlist is 8

- **Mechanism.** An accepted `gate-decide` writes [shortlist/shortlist.json](../shortlist/shortlist.json).
- **Evidence.**
  - The student's verdicts, word for word, are in [approvals/APPROVALS.md](../approvals/APPROVALS.md), L2.
  - The commands and their output are in the [gate console](../evidence/live/2026-12-17-open-2-gate-console.txt).
  - `shortlist.json` has 9 entries.
- **Check.** The verdict message gives 9 approve, 4 refuse and 1 defer. The four decisions shortlisted 1, 3, 2 and 3 postings, refused 2, 1, 1 and 0, and deferred 0, 0, 0 and 1.
- **Decision owner.** The student.
- **Residual gap.**
  - Claude Code ran neither command ([approvals/APPROVALS.md](../approvals/APPROVALS.md)).
  - The console was rebuilt from the student's paste, with each prompt shown as `$ `.
  - The postings were last found open between 12:09:32 and 12:09:38 on 2026-12-17. Nothing has checked them since ([eval/LIMITS.md](../eval/LIMITS.md), point 9).
  - After the gate, the student withdrew L01 from the working shortlist in a dated audit correction, received by 12:49:52 on 2026-12-17 ([approvals/APPROVALS.md](../approvals/APPROVALS.md)). `shortlist.json` and `decisions.jsonl` still list L01. [shortlist/README.md](../shortlist/README.md) gives the working shortlist of 8.

### 1.12 The README worked from fresh clones, at the commits logged

- **Mechanism.** The README's commands, in fresh clones and a fresh copy. Where a log's commands differ from the README's text, the evidence below says how.
- **Evidence.**
  - The [fresh-clone log](../evidence/test-runs/2026-12-15-fresh-clone-from-github.txt), at `05df278d`, with Python 3.12.7: every command printed `exit=0`.
  - The [second fresh-clone log](../evidence/test-runs/2026-12-17-fresh-clone-from-github.txt), at `2d2f2006` after the push of 12:25 on 2026-12-17 ([evidence/test-runs/README.md](../evidence/test-runs/README.md)), with Python 3.12.7: every command printed `exit=0` again.
  - Two fresh clones from GitHub at the release commit, `5712b865`, after the push of 09:48 on 2026-12-18, with Python 3.12.7, 3.10.19, 3.13.3 and 3.14.6: without the evidence bundle, the suite, the six checks and the SIMULATED replay ([log](../evidence/test-runs/2026-12-18-github-clone-public.txt)); with it extracted, the three reproduce commands ([log](../evidence/test-runs/2026-12-18-github-clone-with-bundle.txt)). Each command printed the line the README says to expect. The clone commands are the README's exactly; Claude Code cut the output of the tests, the carried-file check and the link check short with `| tail`, and each replay gives `--run-id` before `--split`. The commands that need the bundle stopped without it, as the README says.
  - The [fresh-copy log](../evidence/test-runs/2026-12-15-readme-commands-fresh-copy-2.txt). The log does not name its commit; its row in [evidence/test-runs/README.md](../evidence/test-runs/README.md) gives `63844bc8` and Python 3.12.7.
  - The walkthrough in [STRANGER-RUN.md](../STRANGER-RUN.md), received in the student's message by 20:22 on 2026-12-15, from a clean-copy check at `2232bbc2` with Python 3.13.3. The student's GPT-based desktop workspace assistant ran it, through `exec_command` (the student, 2026-12-17). It says 383 tests passed, all 24 checks passed, the replay reproduced the 30 decisions, the score printed the expected FAIL, and all 6 planted faults were caught. On 2026-12-17 the student placed it here, with the reproducibility evidence, and not under 1.13.
- **Check.** The line each command printed, against the line the README says to expect.
- **Decision owner.** None named in the record. Claude Code ran the logged checks ([evidence/test-runs/README.md](../evidence/test-runs/README.md)), and the student's GPT-based desktop workspace assistant ran the clean-copy check.
- **Residual gap.**
  - The clean-copy check left no console log in the repository, and its walkthrough gives no time and no operating system. It is an assistant's report, not a person's.
  - Until 2026-12-18, the last clone from GitHub on record was at `2d2f2006`. When this page was first committed (`088ca966`), that commit changed no file under `fineprint/`, `jobwatch/`, `scripts/` or `tests/`, and none of the README's commands. That no longer holds: `checks/`, its two test files and the README's two packet-check commands came in `fc396cbf`, and `fineprint/score.py` and `checks/packet_links.py` changed after the review (`f1056d9f`, `d2924488`). The GitHub clones of the release commit, `5712b865`, on 2026-12-18 ran the README as it now stands, the packet checks included.
  - On 2026-12-17 Claude Code ran the README's clone commands against a local copy of the repository, not GitHub, with git's network transports turned off, then the README's four checks (the logs: at `8feb22c1`, `evidence/test-runs/2026-12-17-folder-clone-offline.txt`; at `49a0aca1`, after the student's ruling on three open items, `evidence/test-runs/2026-12-17-folder-clone-offline-2.txt`). At `da15bd87`, after the evidence bundle left the commit, the same clone ran the four checks without the bundle, then the three reproduce commands with it (`evidence/test-runs/2026-12-17-folder-clone-without-and-with-bundle.txt`). At `e8d1c030`, two fresh clones made the same way ran the README's six checks and the SIMULATED replay without the bundle ([log](../evidence/test-runs/2026-12-17-release-clone-public.txt)), and the three reproduce commands with it ([log](../evidence/test-runs/2026-12-17-release-clone-with-bundle.txt)). The clones of the release commit from GitHub are listed under Evidence, above.
  - Every logged run was on macOS. The README names macOS as the tested system. No run on Windows or Linux is recorded. The Windows lines rest on tests run on macOS (`tests/test_fp_portable.py`, [log](../evidence/test-runs/2026-12-13-windows-GREEN.txt)).

### 1.13 A classmate's session with Fine Print

- **Mechanism.** A stranger run by a classmate who did not help build Fine Print ([STRANGER-RUN.md](../STRANGER-RUN.md)).
- **Evidence.**
  - The student's account, received by 13:47:05 on 2026-12-17: "I can confirm that a classmate who had no role in building Fine Print took part in the session on 15 December 2026. I scheduled it for 1 p.m. ET and made commit `2232bbc2` available. The revision they actually used, their Python version, the commands they ran, what printed and where they needed help are still unconfirmed."
  - The student's status, received by 13:31 on 2026-12-18: "I can confirm that my classmate took part on 15 December. Their OS, Python version, checkout, commands, results and permission to paraphrase are still pending."
  - `2232bbc2` was on GitHub from 12:32 that day ([approvals/APPROVALS.md](../approvals/APPROVALS.md), L1).
  - The walkthrough once credited to the classmate came from the student's GPT-based desktop workspace assistant (1.12).
- **Check.** The student's own observation that the session took place. Nothing from the session itself is in the repository.
- **Decision owner.** The student.
- **Residual gap.**
  - The revision and Python version the classmate used, the commands they ran, what printed and where they needed help are unconfirmed. So the record shows that the session took place, not that the README worked for them.
  - The student has no record of the classmate's permission to publish a direct quote, so none is published ([data-boundary.md](data-boundary.md), "Whose data, consent, and contesting a result"). Their permission to paraphrase is still pending too (the student, 2026-12-18), so nothing they said is paraphrased.
  - With the classmate's account still pending, the student ran the brief's fallback themselves on 2026-12-18: their own clean clone, row 1.14. It is not an observation of the classmate's session.

### 1.14 The student's own clean clone, the brief's fallback

- **Mechanism.** The brief's fallback for a stranger run: with the classmate's account still pending, the student tested Fine Print themselves from a fresh clone of GitHub ([STRANGER-RUN.md](../STRANGER-RUN.md), "The student's own clean clone").
- **Evidence.**
  - The student's account, received by 11:54 on 2026-12-18, recorded word for word in STRANGER-RUN.md: a fresh GitHub clone on 2026-12-18 at 11:45 a.m. EST, with macOS 27.0.1, Python 3.12.7 and commit `5712b865ebaf16e13a0be58bb2b9c8d4a868da68`. In their words: "I got through the commands without needing to change them and saved the full terminal output."
  - That terminal output, copied byte for byte ([the log](../evidence/stranger-run/2026-12-18-student-clean-clone.txt)): a shell trace of the README's clone commands, as written, and of the commands after them. What each printed is in section 2.2.
- **Check.** Claude Code compared each number in the student's account with the log, and what each command printed with the line the README says to expect. All match.
- **Decision owner.** The student.
- **Residual gap.**
  - The student helped build Fine Print, so this is not a stranger run. The README commands recorded in the log ran as written from a fresh GitHub clone. That does not show that someone new to Fine Print can follow them.
  - The log holds four of the six checks under "Check it". The other two, of the redacted replies and of the SIMULATED fixture, are not in it. The bundle's extraction ran with the trace off, so its command is not shown; the bundle check after it printed `bundle: 141 of 141 files in place and matching`.
  - One run, on macOS 27.0.1 with Python 3.12.7.

## 2. Commands and observed results

### 2.1 Code inspection

Claude Code read these at commit `2d2f2006` on 2026-12-17, and `checks/packet_links.py` again at `d2924488`.

| What | Where | What the code says |
|---|---|---|
| Loop exits and budget | [fineprint/loop.py](../fineprint/loop.py): `EXITS`, `DEFAULT_BUDGET` | Six exits. 4 calls, 20 actions per call and 1 lookup per posting |
| Run limits | [fineprint/run.py](../fineprint/run.py): `MAX_CALLS`, `DAY_CAP`, `MAX_POSTINGS`, `RUN_SECONDS` | 150 calls per approval at most, 150 calls per UTC day, 60 postings, 3,600 s |
| Network hosts | [fineprint/policy.py](../fineprint/policy.py): `ALLOWED_HOSTS` | `boards-api.greenhouse.io` and `api.ashbyhq.com` only |
| How Claude is called | [fineprint/transport.py](../fineprint/transport.py): `COMMAND` | `claude -p --model claude-opus-5-5` with `--tools ""`, so Claude gets no tools |
| What Claude is shown | [fineprint/prompt.py](../fineprint/prompt.py), its opening note | The posting, as data. "Never Alex's background, and never an outcome" |
| Who sets the outcome | [fineprint/decide.py](../fineprint/decide.py): `decide` | Only code. It reads a record's fields, "never the claim Claude wrote" |
| Gate limits | [fineprint/gate.py](../fineprint/gate.py): `SOLE_APPROVER`, `MAX_POSTINGS`, `EXPIRY`, `OPEN_STATUS_MAX_AGE` | One approver, 8 postings per page, 24 hours, 6 hours. `_proposal_problems` compares the approver as text |
| Quote recheck | [fineprint/recheck.py](../fineprint/recheck.py) | Imports nothing from `fineprint` or `jobwatch` |
| Every way out of the program | `fineprint/transport.py`, `fineprint/__main__.py`, `jobwatch/net.py`, `scripts/check_carried.py`, `checks/packet_links.py` | A search for subprocess and connection calls finds, in Fine Print at run time: `claude` (`ClaudeCode`, and `claude --version` in `_cli_version`), and `net.https_get`, called for collect, lookups and liveness. In the repository checks a reader runs by hand, which Fine Print never calls: `git ls-tree` in `check_carried.py`, and `git rev-parse`, `git remote -v` and `git show COMMIT:PATH` in `packet_links.py`, which runs git with `GIT_ALLOW_PROTOCOL=file` and `GIT_NO_LAZY_FETCH=1` |

### 2.2 Deterministic fixture output

| Command, as logged | Log | Observed |
|---|---|---|
| `python3 -B -W error -m unittest`, `python3.10 -B -W error -m unittest`, `python3.13 -B -W error -m unittest`, `python3.14 -B -W error -m unittest` | [committed-cases-test-GREEN](../evidence/test-runs/2026-12-15-committed-cases-test-GREEN.txt) | `Ran 383 tests` and `OK` on each |
| `python3 -B -I scripts/check_carried.py` | the same log | `24 of 24 checks passed` |
| The same five commands on 2026-12-17, after the review's code fixes | [not-opened-wording-GREEN](../evidence/test-runs/2026-12-17-not-opened-wording-GREEN.txt) | `Ran 418 tests` and `OK` on each; `24 of 24 checks passed` |
| The same five commands later that day, after the student's ruling on the three items the corrections left open | [picks-GREEN](../evidence/test-runs/2026-12-17-picks-GREEN.txt) | `Ran 420 tests` and `OK` on each; `24 of 24 checks passed` |
| The same five commands that evening, after the evidence bundle left the commit and `exposure` was made to stop with a message without it; then `python3 -B -I scripts/check_bundle.py` | [exposure-no-bundle-GREEN](../evidence/test-runs/2026-12-17-exposure-no-bundle-GREEN.txt) | `Ran 430 tests` and `OK` on each; `24 of 24 checks passed`; `bundle: 141 of 141 files in place and matching` |
| The same five commands after the redacted replies were made; then the bundle check and `python3 -B -I scripts/redact_replies.py --check` | [redacted-replies-GREEN](../evidence/test-runs/2026-12-17-redacted-replies-GREEN.txt) | `Ran 449 tests` and `OK` on each; `24 of 24 checks passed`; `redacted replies: 121 of 121 in place and matching; 121 compared with the saved replies` |
| `python3 -B -I scripts/redact_replies.py --scan --names FILE`, with the evidence bundle in place and the names read from a private list outside the repository | [redaction log](../evidence/bundle/2026-12-17-redacted-replies.txt) | `longest run of posting text 209 characters`; `emails 0, phone numbers 0, home folders 0`; `names from a private list of 7: 0 found` |
| The same five commands after the SIMULATED fixture was made; then `python3 -B -I scripts/make_simulated_replay.py --check` on each Python | [simulated-replay-GREEN](../evidence/test-runs/2026-12-17-simulated-replay-GREEN.txt) | `Ran 454 tests` and `OK` on each; `simulated fixture: 17 of 17 files match what the script makes`, four times |
| The same five commands after four strings stopped calling the labels the student's; then the three checks above | [label-wording-GREEN](../evidence/test-runs/2026-12-17-label-wording-GREEN.txt) | `Ran 454 tests` and `OK` on each; `24 of 24 checks passed`; the three checks as above |
| The README's "Get it" commands against the local repository, not GitHub, at `e8d1c030`; then, without the evidence bundle, the suite on four Pythons, the six checks, the SIMULATED replay on four Pythons and the held-out replay | [release-clone-public](../evidence/test-runs/2026-12-17-release-clone-public.txt) | `Ran 454 tests` and `OK` on each; `links: 338 confirmed, 0 issues, 7 not opened`; `0 compared with the saved replies, which are in the evidence bundle`; `simulated fixture: 17 of 17 files match what the script makes`; `replay of runs/simulated-1: same decisions: yes` four times; the held-out replay stops: `nothing was read` |
| A second such clone, with the evidence bundle extracted by the README's command; the bundle check, the redacted replies' check, the suite, the three reproduce commands, and the held-out replay on the other three Pythons | [release-clone-with-bundle](../evidence/test-runs/2026-12-17-release-clone-with-bundle.txt) | `bundle: 141 of 141 files in place and matching`; `121 compared with the saved replies`; `Ran 454 tests`; `same decisions: yes` four times; `FAIL: 17 of 19 scored rows agree (18 needed)`; `6 of 6 planted faults caught` |
| The README's "Get it" commands from GitHub, exactly as written, after the push of `5712b865` on 2026-12-18; then the same steps as the first `e8d1c030` clone above, without the evidence bundle | [github-clone-public](../evidence/test-runs/2026-12-18-github-clone-public.txt) | `Ran 454 tests` and `OK` on each; `links: 342 confirmed, 0 issues, 7 not opened`; `0 compared with the saved replies, which are in the evidence bundle`; `simulated fixture: 17 of 17 files match what the script makes`; `replay of runs/simulated-1: same decisions: yes` four times; the held-out replay stops: `nothing was read` |
| A second clone of `5712b865` from GitHub, with the evidence bundle extracted; the same steps as the second `e8d1c030` clone above | [github-clone-with-bundle](../evidence/test-runs/2026-12-18-github-clone-with-bundle.txt) | `bundle: 141 of 141 files in place and matching`; `121 compared with the saved replies`; `Ran 454 tests`; `same decisions: yes` four times; `FAIL: 17 of 19 scored rows agree (18 needed)`; `6 of 6 planted faults caught` |
| The student's own clean clone of `5712b865` from GitHub, on 2026-12-18 at 11:45, with Python 3.12.7: the README's "Get it" commands as written, four of the six checks and the SIMULATED replay; then, with the evidence bundle extracted, the bundle check and the three reproduce commands | [the student's terminal output](../evidence/stranger-run/2026-12-18-student-clean-clone.txt) | `Ran 454 tests` and `OK`; `24 of 24 checks passed`; `structurally complete: yes`; `links: 342 confirmed, 0 issues, 7 not opened`; the SIMULATED replay `same decisions: yes`; `bundle: 141 of 141 files in place and matching`; the held-out replay `same decisions: yes`; `FAIL: 17 of 19 scored rows agree (18 needed)`; `6 of 6 planted faults caught; handled by the real reading: 3 yes, 1 no, 2 not known` |
| `python3 -B -W error -m unittest tests.test_contract_student`, the student's tests, before `decide` and `gate` existed | [contract-student-RED](../evidence/test-runs/2026-12-13-contract-student-RED.txt) | `FAILED (errors=5)` |
| `python3 -B -W error -m unittest -v tests.test_contract_student`, after the gate | [gate-GREEN](../evidence/test-runs/2026-12-13-gate-GREEN.txt) | `Ran 5 tests` and `OK` |
| `python3 -B -m fineprint sample --capture runs/2026-12-13-capture-1 --seen eval/seen-keys.json --seed 20261213 --fallback role-level` | [2026-12-13-sample.txt](../evidence/sample/2026-12-13-sample.txt) | `drew 60 postings (keep 8, fill 22, reject 30)`. Drawn again on 3.10 and 3.14: `sample.json identical` |
| `python3 -B -m fineprint freeze-prompt --out eval/frozen-prompt.json` | [freeze-prompt console](../evidence/live/2026-12-14-freeze-prompt-console.txt) | `freeze-prompt: prompt fp-3, SHA-256 ec8b4de8…; wrote eval/frozen-prompt.json` |
| `python3 -B -m fineprint controlled-failure --run-id 2026-12-14-cf-1 --posting eval/controlled-failure/posting.json --reply eval/controlled-failure/planted-reply.json --label eval/controlled-failure/student-label.tsv` (SYNTHETIC posting, PLANTED reply) | [cf-1](../evidence/controlled-failure/2026-12-14-cf-1.txt) | `PLANTED Decision: ruled out`. The scorer: `a false exclusion (label worth a look, Fine Print ruled out)` |
| `python3 -B -m fineprint controlled-failure --run-id 2026-12-14-cf-2 --posting eval/controlled-failure/posting.json --reply eval/controlled-failure/planted-reply.json --label eval/controlled-failure/student-label.tsv`, after the fix | [cf-2](../evidence/controlled-failure/2026-12-14-cf-2.txt) | `PLANTED Decision: worth a look`, and `PLANTED Flag: preferred wording recorded as a requirement` |
| `python3 -B -m fineprint controlled-failure --run-id 2026-12-14-cf-control --posting eval/controlled-failure/control-posting.json --reply eval/controlled-failure/control-reply.json --unlabelled` | [cf-control](../evidence/controlled-failure/2026-12-14-cf-control.txt) | `PLANTED Decision: ruled out` |
| `python3 -B -m fineprint deliberate --cases eval/deliberate/cases.json --run-id 2026-12-14-deliberate-1` | [deliberate console](../evidence/live/2026-12-14-deliberate-1-console.txt) | `6 of 6 planted faults caught; handled by the real reading: 3 yes, 1 no, 2 not known` |
| `python3 -B -W error scripts/recheck_saved_records.py runs/2026-12-14-dev-2`: dev-2's saved records, checked and decided again by the current code | [dev-2 recheck](../evidence/live/2026-12-14-dev-2-recheck.txt) | `30 postings read, 4 with changed flags`. L29, L36 and L42 went from worth a look to needs a person |
| `python3 -B -m fineprint run --split held-out --run-id 2026-12-15-replay-python3 --replay runs/2026-12-14-heldout-1 --labels labels/labels.tsv`, then the same command three times with `python3.10`, `python3.13` and `python3.14` in place of `python3`, under run IDs `2026-12-15-replay-python3.10`, `2026-12-15-replay-python3.13` and `2026-12-15-replay-python3.14` | [replay log](../evidence/test-runs/2026-12-15-replay-fresh-copies.txt) | `30 replayed` and `same decisions: yes`, four times |
| The README's commands, from its `git clone` line onward, as copied in [artifact.md](artifact.md), 2.3 to 2.5 | [fresh-clone log](../evidence/test-runs/2026-12-15-fresh-clone-from-github.txt) at `05df278d`; [the same on 2026-12-17](../evidence/test-runs/2026-12-17-fresh-clone-from-github.txt) at `2d2f2006` | Every command `exit=0`. The score printed `FAIL: 17 of 19 scored rows agree (18 needed)`, the expected held-out result |
| `python3 -B -m fineprint propose --results runs/2026-12-14-heldout-1 --open-status runs/2026-12-17-open-2` | [propose console](../evidence/live/2026-12-17-open-2-propose-console.txt) | 4 pages, with 3, 4, 3 and 4 postings needing a verdict. Each page's SHA-256 printed |

Not in this table, because it left no log: the clean-copy check of 2026-12-15. The student's GPT-based desktop workspace assistant ran the README's commands through `exec_command`, on a clean copy at `2232bbc2` with Python 3.13.3 (the student, 2026-12-17). Its walkthrough is in [STRANGER-RUN.md](../STRANGER-RUN.md), and 1.12 cites it.

### 2.3 Model output

Each live run called `claude -p` through the student's sign-in, within the approval it names. Claude Code ran each command on the student's machine after that approval was committed ([gates.md](gates.md), "Who decides"). Times come from the "Ran" lines in [approvals/APPROVALS.md](../approvals/APPROVALS.md). Each reply was saved under `runs/<ID>/replies/` before it was parsed. Those files are in the evidence bundle; the commit holds a redacted copy of each under `runs/<ID>/replies-redacted/`, with the prompts replaced by their SHA-256.

| Run, prompt | Command, as logged | Console | Observed | Ran |
|---|---|---|---|---|
| dev-1, fp-1 | `python3 -B -m fineprint run --split development --run-id 2026-12-14-dev-1 --approve 2026-12-14-dev-1:120 --labels labels/labels.tsv` | [log](../evidence/live/2026-12-14-dev-1-console.txt) | `error: L02: turn 1: the call to Claude failed: claude -p exited with code 1` (see 2.5). `used 1 of 120 approved model calls`. No model output | 10:49:07 to 10:49:08, 2026-12-14 |
| dev-2, fp-1 | `python3 -B -m fineprint run --split development --run-id 2026-12-14-dev-2 --approve 2026-12-14-dev-2:119 --labels labels/labels.tsv` | [log](../evidence/live/2026-12-14-dev-2-console.txt) | `decisions: worth a look 3, ruled out 13, needs a person 14`. `used 30 of 119` | 14:21:29 to 14:24:43 |
| dev-3, fp-2 | `python3 -B -m fineprint run --split development --run-id 2026-12-14-dev-3 --approve 2026-12-14-dev-3:119 --labels labels/labels.tsv` | [log](../evidence/live/2026-12-14-dev-3-console.txt) | `decisions: worth a look 0, ruled out 16, needs a person 14`. `used 30 of 119` | 16:00:46 to 16:03:50 |
| dev-4, fp-3 | `python3 -B -m fineprint run --split development --run-id 2026-12-14-dev-4 --approve 2026-12-14-dev-4:89 --labels labels/labels.tsv` | [log](../evidence/live/2026-12-14-dev-4-console.txt) | `decisions: worth a look 2, ruled out 16, needs a person 12`. `used 30 of 89` | 17:35:09 to 17:38:19 |
| heldout-1, fp-3 frozen | `python3 -B -m fineprint run --split held-out --run-id 2026-12-14-heldout-1 --approve 2026-12-14-heldout-1:120 --labels labels/labels.tsv` | [log](../evidence/live/2026-12-14-heldout-1-console.txt) | `decisions: worth a look 1, ruled out 16, needs a person 13`. `used 30 of 120` | 09:43:55 to 09:47:21, 2026-12-15 |

**Calls, counted.** `state/fineprint.json` records 91 calls on the UTC day 2026-12-14 and 30 on 2026-12-15: 121 in all. 120 returned a reply, and dev-1's one call failed. All 121 saved reply files name the model `claude-opus-5-5`. Each reply also holds the `claude` command's reported cost, `total_cost_usd`: $4.43 for all 121, and $1.12 for the held-out run (Claude Code's sums, 2026-12-17).

**Scored by code against the labels.** The scoring is deterministic, but what it scores is the model output above. `eval/DEV-1.md` to `DEV-3.md` score runs dev-2 to dev-4. Dev-1 has no score, because it read nothing.

| Command, as logged | Console | Printed |
|---|---|---|
| `python3 -B -m fineprint score --run runs/2026-12-14-dev-2 --labels labels/labels.tsv --out eval/DEV-1.md` | [log](../evidence/live/2026-12-14-dev-2-score-console.txt) | `FAIL: 13 of 18 scored rows agree (17 needed)` |
| `python3 -B -m fineprint score --run runs/2026-12-14-dev-3 --labels labels/labels.tsv --out eval/DEV-2.md` | [log](../evidence/live/2026-12-14-dev-3-score-console.txt) | `FAIL: 16 of 18 scored rows agree (17 needed)` |
| `python3 -B -m fineprint score --run runs/2026-12-14-dev-4 --labels labels/labels.tsv --out eval/DEV-3.md` | [log](../evidence/live/2026-12-14-dev-4-score-console.txt) | `not passed (lines not checked): 17 of 18 scored rows agree (17 needed)` |
| `python3 -B -m fineprint score --run runs/2026-12-14-heldout-1 --labels labels/labels.tsv --deliberate runs/2026-12-14-deliberate-1 --out eval/REPORT.md` | [log](../evidence/live/2026-12-14-heldout-1-score-console.txt) | `FAIL: 17 of 19 scored rows agree (18 needed)` |

### 2.4 Human observation

| What | Where it is recorded | Observed |
|---|---|---|
| The student's contract | [CONTRACT.md](../CONTRACT.md), `bdaab510`, 14:04:27 on 2026-12-13 | Twelve rules. Rule 12 lists what Fine Print must never do |
| The student's five tests | [tests/test_contract_student.py](../tests/test_contract_student.py), `80dfb316`, 14:17:28 on 2026-12-13 | Committed before the code they test: `decide` came at 15:57:40 (`c566ea67`), the gate at 21:09:08 (`6939cc01`) |
| The student's premortem | [pre-mortem.md](pre-mortem.md), received at 13:21:43 on 2026-12-13, committed as `5eb5ed34` | Its header says it came before any Phase 2 code existed |
| How the labels were made | [labels/labels.tsv](../labels/labels.tsv), 60 rows, and label CF1, both committed at 10:07:04 on 2026-12-14; the student's account in [SOURCES.md](../SOURCES.md), section 4 | A GPT-based desktop workspace assistant filled them at the student's request. The labels are that assistant's output; the human observation is the student's account of how they were made (1.3) |
| The student's approvals | [approvals/APPROVALS.md](../approvals/APPROVALS.md), word for word | C1, D1, the dev-2 rerun, D2, D3, the freeze of fp-3, H1, L1 (moved once at the student's request) and L2 |
| The student's review of the recovery | [approvals/APPROVALS.md](../approvals/APPROVALS.md), received by 10:48 on 2026-12-14 | "I accept the Rule 3 fix." |
| The student's gate session | [approvals/APPROVALS.md](../approvals/APPROVALS.md), L2: verdicts received by 12:01:50, the terminal paste by 12:14:17, on 2026-12-17. [Gate console](../evidence/live/2026-12-17-open-2-gate-console.txt), rebuilt from the paste | Four `review` commands (console lines 1, 298, 586 and 880), each followed by a `gate-decide` (lines 282, 570, 864 and 1085). Each `gate-decide` printed `accepted`, from 17:11:29Z to 17:12:12Z |
| The classmate's session | The student's account, received by 13:47:05 on 2026-12-17 (1.13) | A classmate with no role in building Fine Print took part on 2026-12-15. The student scheduled it for 1 p.m. and made `2232bbc2` available. Nothing else about it is confirmed |
| The student's own clean clone, the brief's fallback | The student's account, received by 11:54 on 2026-12-18, in [STRANGER-RUN.md](../STRANGER-RUN.md) (1.14) | They tested Fine Print themselves from a fresh GitHub clone of `5712b865` on 2026-12-18 at 11:45. In their words: "I got through the commands without needing to change them" |

The first gate decision, as the console logs it (lines 282 and 283):

```text
$ cd ~/"Desktop/Prompt Engineering/fork/fall-2026/suketh-p/final-project" && python3 -B -m fineprint gate-decide --proposal proposals/2026-12-17-open-2-p1.json --fingerprint 9c04a445bce6ad9fe1fc3fdcc632b935cfb00852945ea84bca4918aac96d0b65 --verdict "ashby/notion https://jobs.ashbyhq.com/notion/85947779-6b87-466a-98bc-30a640448c28=approve" --verdict "ashby/openai https://jobs.ashbyhq.com/openai/e14fc37c-7ae5-4a6b-ba0d-a36860cf9bb2=refuse" --verdict "greenhouse/anthropic 5508496008=refuse" --acknowledge "ashby/notion https://jobs.ashbyhq.com/notion/85947779-6b87-466a-98bc-30a640448c28" --approver "Suketh Reddy Produtoor"
gate-decide 2026-12-17-open-2-p1: accepted at 2026-12-17T17:11:29Z by Suketh Reddy Produtoor
```

### 2.5 External product behaviour

| Command, as logged | Log | Observed |
|---|---|---|
| `python3 -B -m fineprint collect --run-id 2026-12-13-capture-1 --approve 2026-12-13-capture-1:9` | [capture console](../evidence/live/2026-12-13-capture-1-console.txt) | All nine boards answered `HTTP 200`: 3,566 postings in all. `used 9 of 9 approved requests, 12.06 s`. Ran 13:37:45 to 13:37:57 on 2026-12-13 |
| `python3 -B -m fineprint liveness --run-id 2026-12-15-open-1 --approve 2026-12-15-open-1:5 --results runs/2026-12-14-heldout-1` | [L1 console](../evidence/live/2026-12-15-open-1-console.txt) | All 14 open: 11 listed on their Ashby board, and 3 Greenhouse postings whose own address answered with their ID. `used 5 of 5 approved requests` |
| `python3 -B -m fineprint liveness --run-id 2026-12-17-open-2 --approve 2026-12-17-open-2:5 --results runs/2026-12-14-heldout-1` | [L2 console](../evidence/live/2026-12-17-open-2-console.txt) | The same 14 open, the same way. `used 5 of 5 approved requests` |
| dev-1's one call to `claude -p` | [dev-1 console](../evidence/live/2026-12-14-dev-1-console.txt); the saved reply, `runs/2026-12-14-dev-1/replies/L02-t1.json`, is in the evidence bundle (README.md, "Full replay needs the evidence bundle"), and its [redacted copy](../runs/2026-12-14-dev-1/replies-redacted/L02-t1.json) is in the commit | Return code 1, `"total_cost_usd":0`. The saved reply reads "Failed to authenticate. API Error: 401 OAuth access token has expired. Re-authenticate to continue." |

Claude Code ran the three network commands above on the student's machine, each after the student's approval was committed.

Claude Code's sign-in checks are reported only in [approvals/APPROVALS.md](../approvals/APPROVALS.md). The checks by 10:52 and at 11:40:29 and 11:41:56 on 2026-12-14 named a model that does not exist, so no model output was possible. APPROVALS.md calls the one at 09:43:48 on 2026-12-15 "a zero-cost sign-in probe"; Claude Code's working notes, which are not in the repository, record that it was answered with a 404 at no cost. No log of them is in the repository.

## Still open

Unconfirmed: what the classmate ran and saw in their session (1.13). The brief's fallback, the student's own clean clone, is row 1.14.

## Related pages

- How to run Fine Print, and what it does not do: [artifact.md](artifact.md).
- The human approvals: [gates.md](gates.md).
- What the evaluation can and cannot show: [eval/LIMITS.md](../eval/LIMITS.md).
