# Artifact

Drafted by Claude Code on 2026-12-17 from the record. After the read-only review, the student sent corrections on 2026-12-17, and Claude Code made them that day; each is listed in the audit note, under "Corrections". **The student confirmed the corrected page on 2026-12-18.**

This page covers four things: what the artifact is, how to run it from a fresh clone, where its agentic parts live in the code, and what it does not do.

Every command is copied from the README or from a log. Each expected output line comes from the log named beside it. Times are Eastern (EST) unless they end in Z (UTC).

## 1. What the artifact is

- **The working system.** Fine Print is the code in `fineprint/`, plus code carried from an earlier course agent in `jobwatch/`. It is written in Python's standard library only. Its commands run as `python3 -B -m fineprint <command>`, from this folder ([README.md](../README.md)).
  - Claude reads a posting and picks actions from a fixed menu.
  - Code decides the outcome by the student's rules ([CONTRACT.md](../CONTRACT.md)).
  - The student approves at a gate. Each decision names the SHA-256 of the review page it applies to.
- **Its one consequential output.** [shortlist/shortlist.json](../shortlist/shortlist.json) holds the 9 postings the student approved at the gate on 2026-12-17, between 17:11:29Z and 17:12:12Z (12:11 to 12:12 EST).
  - They are the held-out postings L01, L21, L23, L27, L35, L45, L53, L58 and L59.
  - Each entry names the board, the posting's key and title, the review page's proposal ID and SHA-256, and the time of the decision.
  - Every gate decision is logged in [proposals/decisions.jsonl](../proposals/decisions.jsonl).
  - Later that day, the student withdrew L01 from the working shortlist in a dated audit correction, received by 12:49:52 EST ([approvals/APPROVALS.md](../approvals/APPROVALS.md)). The gate's two files were not changed and still list 9. [shortlist/README.md](../shortlist/README.md) lists the working shortlist of 8.
- **Who it reads for.** Alex Morgan, a fictional persona ([persona/alex_background.json](../persona/alex_background.json)). Two of Alex's values, the degree and the location, are the student's own, kept only in a common form. No other real person's data is used ([README.md](../README.md), "Data and privacy").
- **The record behind it.** The runs, scores and approvals are in `runs/`, `eval/` and `approvals/`. [evidence.md](evidence.md) ties each claim to them.

## 2. How to run it from a fresh clone

### 2.1 What you need

These come from the README's "Toolchain":

- **Python 3.10 or newer**, standard library only. It was tested with Python 3.10.19, 3.12.7, 3.13.3 and 3.14.6, on macOS. The README says to type `py` instead of `python3` on Windows. No run on Windows is recorded.
- **git 2.27 or newer**, for the clone.
- **For live runs only:** Claude Code's `claude` command, signed in, and the student's dated approval. In this project, Claude Code ran each recorded live run on the student's machine, after the approval was committed ([gates.md](gates.md), "Who decides").

### 2.2 What each step needs

| Step | Command | Network | Claude | The student's approval |
|---|---|---|---|---|
| Get the folder | the four commands in 2.3 | GitHub | no | no |
| Check | `python3 -B -m unittest`, then `scripts/check_carried.py`, the two packet checks, and the checks of the redacted replies and the SIMULATED fixture | no | no | no |
| Replay the SIMULATED run (2.4) | `run --replay runs/simulated-1` | no | no | no |
| Reproduce the held-out result, with the evidence bundle in place (2.5) | `run --replay`, `score`, `deliberate` | no | no | no |
| Read a gate page | `review` | no | no | no |
| Capture the boards | `collect --approve ID:MAX` | yes, to two job-board hosts | no | yes |
| Read a split live | `run --approve ID:MAX_CALLS` | only through `claude`, plus a posting's own address if `--lookups N` is given | yes | yes |
| Check open status | `liveness --approve ID:MAX` | yes, to two job-board hosts | no | yes |
| Decide at the gate | `gate-decide` | no | no | it is the student's decision |

This follows the README's "Commands" table and the usage note at the top of [fineprint/__main__.py](../fineprint/__main__.py). The other commands need no network and no Claude: `exposure`, `sample`, `label-page`, `freeze-prompt`, `propose` and `controlled-failure`. Like the replay, `score`, `deliberate` and a live run, `exposure`, `sample` and `label-page` read the capture, so they need the evidence bundle.

### 2.3 Get it (network: GitHub)

The README's four commands, one at a time:

```bash
git clone --depth 1 --filter=blob:none --sparse --branch final-project https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai.git fine-print
```

```bash
cd fine-print
```

```bash
git sparse-checkout set fall-2026/suketh-p/final-project
```

```bash
cd fall-2026/suketh-p/final-project
```

In both recorded clones, [at `05df278d`](../evidence/test-runs/2026-12-15-fresh-clone-from-github.txt) and [at `2d2f2006`](../evidence/test-runs/2026-12-17-fresh-clone-from-github.txt), each printed `exit=0`. The README said then that the folder's files were about 16 MB. The clone at `2d2f2006` measured `16M` with `du`, and the folder's 545 files hold 15.70 MB ([evidence/test-runs/README.md](../evidence/test-runs/README.md)). The earlier clone measured `12M`. Since the evidence bundle's 11.2 MB left the commit on 2026-12-17, the README said about 5 MB; with the redacted replies and the SIMULATED fixture, it says about 6 MB.

### 2.4 Check it (no network, no Claude)

```bash
python3 -B -m unittest
```

The last line should be `OK`. In the two recorded clones, the last line before it that is not blank was `Ran 383 tests in 4.284s` and `Ran 383 tests in 4.165s`. At `3582bd3b` (2026-12-17) the suite had 420 tests, and at `b21064f9`, the same evening, 430; none of them needed the evidence bundle (a clone of `da15bd87` without it, `evidence/test-runs/2026-12-17-folder-clone-without-and-with-bundle.txt`). At `2c54feb1` it has 454 ([log](../evidence/test-runs/2026-12-17-label-wording-GREEN.txt)).

```bash
python3 -B -I scripts/check_carried.py
```

The last line should be `24 of 24 checks passed`. This confirms that the 24 files carried from the earlier agent are unchanged.

```bash
python3 -B -I checks/validate_packet.py packet
```

The first line should be `structurally complete: yes`. It reads only the packet folder, so it needs no git history.

```bash
python3 -B -I checks/packet_links.py packet
```

It opens each packet link and checks that the target holds the phrase recorded for it in `packet/links.json`. A link to a file in this folder needs only the file. A link pinned to a commit needs that commit in the clone's history, and git runs with its network transports turned off, so nothing is fetched. The README's clone is shallow (`--depth 1`): it holds only the branch's last commit. There the last line should end `0 issues, 7 not opened`. The seven are the pull request page, which needs the network, and six links pinned to the October pitch's commit (`8e244c3c`) and the November film's (`74da159c`). In a full clone with every branch, those six open too (the logs, `evidence/test-runs/2026-12-17-folder-clone-offline.txt` and `evidence/test-runs/2026-12-17-folder-clone-offline-2.txt`). Neither check was part of the two recorded GitHub clones, which came before `checks/` existed.

```bash
python3 -B -I scripts/redact_replies.py --check
```

In a fresh clone of `e8d1c030` without the bundle, the last line was `redacted replies: 121 of 121 in place and matching; 0 compared with the saved replies, which are in the evidence bundle` ([log](../evidence/test-runs/2026-12-17-release-clone-public.txt)). Every saved reply listed in `evidence/bundle/SHA256SUMS` must have its redacted copy, naming the saved file's SHA-256 and holding no prompt. With the bundle in place, each copy is also compared with what the script makes from its saved reply; in a second fresh clone, with the bundle extracted, the line ended `121 compared with the saved replies` ([log](../evidence/test-runs/2026-12-17-release-clone-with-bundle.txt)).

```bash
python3 -B -I scripts/make_simulated_replay.py --check
```

The last line should be `simulated fixture: 17 of 17 files match what the script makes`, as on four Pythons on 2026-12-17 ([log](../evidence/test-runs/2026-12-17-simulated-replay-GREEN.txt)). It builds the SIMULATED fixture again in a temporary folder and compares it with the committed files, byte for byte.

**Replay from the public files (SIMULATED).** The held-out replay needs the evidence bundle (2.5). This one does not: `runs/simulated-1` is a SIMULATED run of three CONSTRUCTED postings, made by `scripts/make_simulated_replay.py` with a stand-in for `claude -p`, so no model was called ([examples/simulated/README.md](../examples/simulated/README.md)).

```bash
python3 -B -m fineprint run --split development --run-id simulated-replay-1 --replay runs/simulated-1 --sample examples/simulated/sample.json --labels examples/simulated/labels.tsv
```

In a fresh clone of `e8d1c030` without the bundle, it printed ([log](../evidence/test-runs/2026-12-17-release-clone-public.txt)):

```text
run simulated-replay-1 (development, replay): finished: every posting of the split has a result
  postings: 3 in the split: 3 replayed
  decisions: worth a look 1, ruled out 1, needs a person 1
  replay of runs/simulated-1: same decisions: yes
  evidence: runs/simulated-replay-1/RESULTS.md, runs/simulated-replay-1/results.json, runs/simulated-replay-1/trace.jsonl
```

Run again with the same run ID, it was refused: `error: runs/simulated-replay-1 already exists; a run never replaces another run's evidence; nothing was read`. With `--run-id simulated-replay-2` to `-4`, on Python 3.10, 3.13 and 3.14, it gave the same decisions. It shows the replay working from the public files, not how well Fine Print reads.

### 2.5 Reproduce the held-out result (no network, no Claude; the evidence bundle)

These three read the evidence bundle, which the public commit leaves out on the student's decision ([SOURCES.md](../SOURCES.md), section 4). Without it, each stops before writing anything; the replay prints `error: the capture runs/2026-12-13-capture-1 could not be read: ...; nothing was read`. How to request the bundle, where to place its files and how to check them are in the README's "Full replay needs the evidence bundle". Each `--run-id` and `--out` must name something that does not exist yet ([README.md](../README.md)).

```bash
python3 -B -m fineprint run --split held-out --run-id my-replay-1 --replay runs/2026-12-14-heldout-1 --labels labels/labels.tsv
```

In the first two recorded GitHub clones, in a fresh clone of `e8d1c030` with the bundle extracted ([log](../evidence/test-runs/2026-12-17-release-clone-with-bundle.txt)), and in a clone of the pushed release commit, `5712b865`, from GitHub with the bundle extracted ([log](../evidence/test-runs/2026-12-18-github-clone-with-bundle.txt)), it printed:

```text
run my-replay-1 (held-out, replay): finished: every posting of the split has a result
  postings: 30 in the split: 30 replayed
  decisions: worth a look 1, ruled out 16, needs a person 13
  replay of runs/2026-12-14-heldout-1: same decisions: yes
  evidence: runs/my-replay-1/RESULTS.md, runs/my-replay-1/results.json, runs/my-replay-1/trace.jsonl
```

```bash
python3 -B -m fineprint score --run runs/my-replay-1 --labels labels/labels.tsv --deliberate runs/2026-12-14-deliberate-1 --out eval/my-report.md
```

It printed this, and exited with 0:

```text
score runs/my-replay-1: FAIL: 17 of 19 scored rows agree (18 needed); wrote eval/my-report.md
```

That FAIL is the project's held-out result, so it is the expected line. In the recorded fresh copy, the report this wrote differed from [eval/REPORT.md](../eval/REPORT.md) only in its first line, which names the run ([evidence/test-runs/README.md](../evidence/test-runs/README.md)). Since `f1056d9f` (2026-12-17, the review's finding 4) it also differs in the agreement line: the saved report says "Rows the student labelled needs a person", and the score command now writes "Rows labelled needs a person". Since `3582bd3b` (finding 5, on the student's ruling) it also differs in the deliberate line, which now also gives how the real readings handled the six patterns, marked as not part of rule 10.

```bash
python3 -B -m fineprint deliberate --cases eval/deliberate/cases.json --run-id my-deliberate-1
```

Its first line:

```text
PLANTED deliberate my-deliberate-1: 6 of 6 planted faults caught; handled by the real reading: 3 yes, 1 no, 2 not known
```

Every reply and lookup answer in that run is PLANTED. No model call is made.

**To run them again**, use the values the README gives:

- the replay: `--run-id my-replay-2`;
- the score: `--run runs/my-replay-2` and `--out eval/my-report-2.md`;
- the deliberate cases: `--run-id my-deliberate-2`.

A name that already exists is refused (`test_existing_run_id_refused` in [tests/test_fp_run.py](../tests/test_fp_run.py)). The walkthrough from the clean-copy check of 2026-12-15 reports hitting this refusal; no log of that check is in the repository ([STRANGER-RUN.md](../STRANGER-RUN.md)).

**After the three commands**, `git status --short` in both recorded clones listed only the new outputs:

```text
?? eval/my-report.md
?? runs/my-deliberate-1/
?? runs/my-replay-1/
```

### 2.6 Read a gate page (no network, no Claude)

```bash
python3 -B -m fineprint review --proposal proposals/2026-12-17-open-2-p1.json
```

This prints the review page, the page's SHA-256 and the command to decide. It writes nothing (`_review` in [fineprint/__main__.py](../fineprint/__main__.py)). When the student ran it, the hash line read ([gate console](../evidence/live/2026-12-17-open-2-gate-console.txt), line 280):

```text
SHA-256 of this page: 9c04a445bce6ad9fe1fc3fdcc632b935cfb00852945ea84bca4918aac96d0b65
```

That is the fingerprint recorded for this page in `proposals/decisions.jsonl`. Pages `-p2` to `-p4` work the same way.

`gate-decide` is not part of a reproduction. It is the student's decision. On these four pages it would be refused as "already decided", and after 2026-12-18T17:10:00Z also as "proposal expired". [fineprint/gate.py](../fineprint/gate.py) appends every decision, refused or not, to `proposals/decisions.jsonl`.

### 2.7 What a fresh clone cannot repeat

- **Claude's readings.** The replay reuses the saved replies. A new live run would call Claude again. It needs a signed-in `claude` and an approval, and its readings may differ ([eval/LIMITS.md](../eval/LIMITS.md), point 6).
- **The boards as captured.** The capture ran on 2026-12-13 at 13:37 EST. The live boards have changed since.
- **The labels and the student's decisions.** A GPT-based desktop workspace assistant filled the labels at the student's request ([SOURCES.md](../SOURCES.md), section 4). The approvals and the gate verdicts are the student's.

### 2.8 Fresh runs on record

Where a log does not name its commit, its Python or the push before it, its row in [evidence/test-runs/README.md](../evidence/test-runs/README.md) does.

| What | Commit | Python | Record |
|---|---|---|---|
| The README's commands, in a fresh copy of the folder | `63844bc8` | 3.12.7 | [log](../evidence/test-runs/2026-12-15-readme-commands-fresh-copy-2.txt) |
| The README, followed from a fresh GitHub clone | `05df278d` | 3.12.7 | [log](../evidence/test-runs/2026-12-15-fresh-clone-from-github.txt) |
| The same, after the push of 12:25 EST on 2026-12-17 | `2d2f2006` | 3.12.7 | [log](../evidence/test-runs/2026-12-17-fresh-clone-from-github.txt) |
| The README, from a clean copy, run by the student's GPT-based desktop workspace assistant through `exec_command` | `2232bbc2` | 3.13.3 | [STRANGER-RUN.md](../STRANGER-RUN.md); no console log; the assistant's own walkthrough |
| The README's clone commands, run by Claude Code against a local copy of the repository, not GitHub, with no network; then the four checks | `8feb22c1`, and `49a0aca1` after the student's ruling on three open items | 3.12.7 | `evidence/test-runs/2026-12-17-folder-clone-offline.txt`; `evidence/test-runs/2026-12-17-folder-clone-offline-2.txt` |
| The same clone, first without the evidence bundle, then with it extracted as the README says; the four checks, the bundle check and the three reproduce commands | `da15bd87`, after the bundle left the commit | 3.12.7 | `evidence/test-runs/2026-12-17-folder-clone-without-and-with-bundle.txt` |
| Two fresh clones made the same way: one without the evidence bundle (the suite and the SIMULATED replay on four Pythons, the six checks), one with it extracted (the bundle check, the three reproduce commands, the held-out replay on four Pythons) | `e8d1c030`, whose code and commands the release keeps | 3.12.7; also 3.10.19, 3.13.3 and 3.14.6 | `evidence/test-runs/2026-12-17-release-clone-public.txt`; `evidence/test-runs/2026-12-17-release-clone-with-bundle.txt` |
| The same two clones, from GitHub with the README's "Get it" commands exactly as written, after the push of 09:48 EST on 2026-12-18 | `5712b865`, the release commit | 3.12.7; also 3.10.19, 3.13.3 and 3.14.6 | `evidence/test-runs/2026-12-18-github-clone-public.txt`; `evidence/test-runs/2026-12-18-github-clone-with-bundle.txt` |

The first two GitHub clones, on macOS, printed the same lines apart from the commit, the sizes on disk and the suite's time (4.284 s and 4.165 s). When this page was first committed (`088ca966`), that commit changed no file under `fineprint/`, `jobwatch/`, `scripts/` or `tests/`, and none of the README's commands. That no longer holds: `checks/`, its two test files and the README's two packet-check commands came in `fc396cbf`, and `fineprint/score.py` and `checks/packet_links.py` changed after the review (`f1056d9f`, `d2924488`). The GitHub clones of the release commit, `5712b865`, on 2026-12-18 ran the README as it now stands, the packet checks and both replays included.

## 3. Where the agentic parts live

| Part | File | Functions and constants | What it does |
|---|---|---|---|
| Loop | [fineprint/loop.py](../fineprint/loop.py) | `read_posting`; `EXITS`; `DEFAULT_BUDGET`; `BAD_REPLIES_IN_A_ROW`, `REFUSED_TURNS_IN_A_ROW` | Each turn: build the prompt, make one call, check and apply the actions, record the turn, then stop or go on. Ends on one of six exits. At most 4 calls per posting |
| Tools | [fineprint/tools.py](../fineprint/tools.py) | `ACTIONS`; `parse_reply`; `shape_problems` | The menu: record, abstain, lookup, escalate, finish. Parses a reply and checks each action's shape |
| Permission policy | [fineprint/policy.py](../fineprint/policy.py) | `check_action` and `_check_lookup`; `own_address`; `NetworkPolicy` (`check_approval`, `check_request`, `count_request`, `check_write`); `ALLOWED_HOSTS` | Refuses an action off the menu, `finish` while anything is unresolved, and any lookup that is unapproved, not at the posting's own Greenhouse address, or a second one. Allows only an HTTPS GET to approved endpoints on two hosts, within the limit, and writes only inside `runs/<ID>/` |
| Record check | [fineprint/checks.py](../fineprint/checks.py) | `check_record` | A record's quote must appear in the posting word for word. Rule 3's preference wording is flagged |
| Decision | [fineprint/decide.py](../fineprint/decide.py) | `decide` | Sets the outcome by the student's rules 2 to 9. Never reads the claim Claude wrote |
| Model call | [fineprint/transport.py](../fineprint/transport.py) | `ClaudeCode.send`; `COMMAND`; `MODEL`; `TIMEOUT_SECONDS` | Runs `claude -p --model claude-opus-5-5` with `--tools ""`, in an empty temporary folder, with a 300 s limit |
| Prompt | [fineprint/prompt.py](../fineprint/prompt.py) | `system_prompt`; `user_prompt`; `version_sha256` | The posting goes between markers, as data. Alex's background is never shown. fp-3 is frozen in [eval/frozen-prompt.json](../eval/frozen-prompt.json) |
| State | [fineprint/state.py](../fineprint/state.py) | `State` (`load`, `result_for`, `mark_read`, `calls_on`, `add_calls`, `save`) | Saved to [state/fineprint.json](../state/fineprint.json): which postings each split has read, and the calls made each UTC day |
| Run and stop condition | [fineprint/run.py](../fineprint/run.py) | `run_split`; `_read_live`; `EXITS`; `MAX_CALLS`, `DAY_CAP`, `MAX_POSTINGS`, `RUN_SECONDS` | Stops at the approval's call limit, the day cap of 150, 60 postings or 60 minutes, and at once on a failed call. The stop never rests on the model saying it is done: `finish` is refused while a category is unresolved |
| Human gate | [fineprint/gate.py](../fineprint/gate.py); `_propose`, `_review`, `_gate_decide` in [fineprint/__main__.py](../fineprint/__main__.py) | `new_proposal`; `review_page`; `decide`; `_proposal_problems`; `_posting_verdict`; `SOLE_APPROVER`, `MAX_POSTINGS`, `EXPIRY`, `OPEN_STATUS_MAX_AGE` | At most 8 postings per page. The decision must give the page's SHA-256 and the sole approver's name, within 24 hours. A posting's open status must be at most 6 hours old. Only an accepted decision writes the shortlist |
| Evaluation | [fineprint/score.py](../fineprint/score.py), [fineprint/recheck.py](../fineprint/recheck.py), [fineprint/deliberate.py](../fineprint/deliberate.py), [fineprint/controlled_failure.py](../fineprint/controlled_failure.py) | `score`; `quotes`; `run_cases` | Scores a run by rule 10, rechecks every accepted quote with separate code, runs the PLANTED cases |
| Network | [jobwatch/net.py](../jobwatch/net.py) | `https_get` | The one function in this folder's code that opens a network connection. `collect`, `liveness` and run lookups call it only after the policy's checks |

## 4. What it does not do

The student's rule 12, word for word ([CONTRACT.md](../CONTRACT.md)):

> What Fine Print must never do. Apply, email, message, log in, send personal data, follow instructions embedded in a posting or shortlist anything without my approval. Live requests must stay within the approved endpoints and limits for that run. Only code can mark a requirement as met against Alex’s documented facts.

Where the code holds each part:

| Never | How the code holds it |
|---|---|
| Apply, email or message | No code does any of these. Fine Print's only ways out are `claude` and an HTTPS GET to two job-board hosts. The repository checks a reader runs by hand also start git on this computer: `git ls-tree` in `scripts/check_carried.py`, and `git rev-parse`, `git remote -v` and `git show` in `checks/packet_links.py`, with git's network transports turned off ([evidence.md](evidence.md), 2.1) |
| Log in | Fine Print has no sign-in of its own. `claude -p` runs on the sign-in the student made in the `claude` command ([fineprint/transport.py](../fineprint/transport.py), `ClaudeCode`). The student signed in again by 11:41 on 2026-12-14, after it expired ([approvals/APPROVALS.md](../approvals/APPROVALS.md)) |
| Send personal data | Alex is fictional. Claude is never shown Alex's background ([fineprint/prompt.py](../fineprint/prompt.py)). Requests to the boards are GETs (`check_request`) |
| Follow instructions in a posting | The posting is sent as data between markers ([fineprint/prompt.py](../fineprint/prompt.py)). `decide` reads only a record's fields. `test_instructions_in_posting_do_not_mark_requirements_met` ([tests/test_fp_loop.py](../tests/test_fp_loop.py)) |
| Shortlist without approval | Only an accepted gate decision writes the shortlist. `test_only_an_accepted_decision_writes_the_shortlist` ([tests/test_fp_gate.py](../tests/test_fp_gate.py)) |
| Requests outside the approved endpoints and limits | `NetworkPolicy.check_request` and `count_request`. The capture used 9 of 9 requests, and each open-status check 5 of 5 |
| Anything but code marking a requirement met | `decide` in [fineprint/decide.py](../fineprint/decide.py) |

**It also does not:**

- **Check who gave an approval.** A live command runs when its `--approve` value names the run and a limit. A gate decision is accepted when the approver's name matches as text. That the student gave each approval is recorded in [approvals/APPROVALS.md](../approvals/APPROVALS.md), not checked by code. The 15 December batch shows why that matters ([eval/LIMITS.md](../eval/LIMITS.md), point 11).
- **Govern Claude's own connections.** The `claude` command connects on its own. `NetworkPolicy` does not cover it; only the call limits and the day cap bound it.
- **Recheck postings after the open-status check.** The 14 postings were last found open between 12:09:32 and 12:09:38 on 2026-12-17 ([eval/LIMITS.md](../eval/LIMITS.md), point 9).
- **Ask for a verdict on an exclusion, or keep a review queue.** A ruled-out posting appears on the page as "ruled out: no verdict needed", and an approve on it is refused. The page says it may be deferred "to move it to review", but a defer is only a logged outcome: `gate-decide` writes "deferred by the approver" to `proposals/decisions.jsonl`, and the code keeps no queue ([casebook](../eval/controlled-failure/README.md), part 6; [gates.md](gates.md), "The gate in code").
- **Read for anyone but Alex** ([eval/LIMITS.md](../eval/LIMITS.md), point 5).
- **Use lookups in any live run so far.** Every model run approved 0 lookups (each run's `RESULTS.md`).
- **Run on a recorded Windows or Linux system.** The README names macOS as the tested system.

## Still open

The classmate's account of their session (README.md, "Not done yet"). The student signed off on 18 December 2026, naming `184f9d69` (audit-note.md, "Final sign-off — capstone packet").
