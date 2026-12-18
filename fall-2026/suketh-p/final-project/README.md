# Fine Print

Fine Print reads new-grad machine learning job postings for **Alex Morgan**, a fictional F-1 student. It sorts each posting into one of three outcomes: **worth a look**, **ruled out** or **needs a person**.

- **Claude reads** the posting and picks one action at a time from a fixed menu.
- **Code decides** the outcome, using the student's written rules.
- **A person approves.** Nothing reaches the shortlist until the student approves it at a gate. Each decision must name the SHA-256 fingerprint of the review page it applies to, which ties it to that page's bytes.

Final project for INFO 7375 (Fall 2026), "An Agentic System You Choose". Built by Suketh Reddy Produtoor with Claude Code. Written in Python, standard library only.

## In two minutes

- **The result.** The held-out evaluation fails by the student's rule 10: 17 of 19 scored rows agree, and 18 are needed ([eval/REPORT.md](eval/REPORT.md)). All six planted faults were caught. A GPT-based desktop workspace assistant filled the labels at the student's request, so the score measures agreement with those labels, not with a person ([eval/LIMITS.md](eval/LIMITS.md)).
- **The decision is the student's:** "I defer live use and will keep Fine Print as an offline course prototype." They will review it on 15 January 2027 ([packet/transfer-reflection.md](packet/transfer-reflection.md)).
- **Try it.** "Get it", "Check it" and "Replay from the public files (SIMULATED)", below, need no Claude and no evidence bundle, and no network after the clone. The held-out replay, its score and the deliberate cases need the evidence bundle ("Full replay needs the evidence bundle").
- **The brief's three devices.** The gate, the contract and tests written before Claude implemented: the student's rules, [CONTRACT.md](CONTRACT.md), and their tests, [tests/test_contract_student.py](tests/test_contract_student.py), which failed before `fineprint/decide.py` and `fineprint/gate.py` existed ([log](evidence/test-runs/2026-12-13-contract-student-RED.txt)); the capture code came before the rules ([packet/plan.md](packet/plan.md), "The order was not clean"). The sign-off: the student's, in [packet/audit-note.md](packet/audit-note.md): withheld on 17 December 2026, then signed on 18 December 2026 for the offline course packet at `184f9d69`. The driver's seat: [packet/drivers-seat.md](packet/drivers-seat.md).
- **The packet:** the ten Chapter 15 documents, with Memo A and the driver's seat, in [packet/](packet/).
- **Not shown.** Every recorded run was on macOS. No live run used the lookup tool. The classmate's account of their session is pending; the student's own clean clone stands in, as the brief's fallback ([STRANGER-RUN.md](STRANGER-RUN.md)). The full status is in "Where it stands", after the commands.

## What changed since the October pitch

- **A fictional person.** Fine Print reads postings for Alex, a fictional persona, as the brief's privacy rule asks. Alex's experience was made up on the student's instruction ("Make them up"): 24 months of full-time work and a 12-month co-op. Alex's degree, an MS in Information Systems (December 2026), and location are the student's own, kept only in a common form, because the student's rules are written around them. See [persona/alex_background.json](persona/alex_background.json).
- **Claude chooses, code decides.** The student chose "Option 2: Claude chooses" on 2026-12-12.
  - Claude picks actions from a fixed menu: record, abstain, lookup, escalate or finish.
  - Code applies the student's twelve rules ([CONTRACT.md](CONTRACT.md)) to decide the outcome.
- **Assisted labels, not hand labels.** The pitch planned "a hand-labelled evaluation set of real public postings", and the November film's appendix had the controlled failure "caught by an independent check, the student's hand label". Instead, at the student's request, a GPT-based desktop workspace assistant filled all 60 labels and the controlled failure's label CF1, which the student submitted ([SOURCES.md](SOURCES.md), section 4). So agreement shows how far Fine Print matches those assisted labels, not how far it matches the student's reading or any person's. The controlled failure, too, was caught against another model's label, CF1, not a person's ([eval/LIMITS.md](eval/LIMITS.md), point 7).
- **A human gate.** Nothing is shortlisted without the student's verdict. Each decision names the SHA-256 fingerprint of the review page it applies to, which ties it to that page's bytes.
- **More boards, unseen postings.** The capture covers nine boards instead of the earlier agent's three, and the sample leaves out the 1,530 postings that earlier course work already names.
- **A planted controlled failure.** The failure the pitch predicted, a true quote read the wrong way, is triggered on purpose. It uses a SYNTHETIC posting and a PLANTED reply ([eval/controlled-failure/](eval/controlled-failure/README.md)), as the student's premortem ([packet/pre-mortem.md](packet/pre-mortem.md)) lays out. After it, rule 3 also counts "nice to have" as a preference ([CONTRACT.md](CONTRACT.md)).
- **Tuned on development, then frozen.** The prompt went from fp-1 to fp-3 on the development postings only ([eval/PROMPT-LOG.md](eval/PROMPT-LOG.md)).
  - fp-2: a heading that describes the ideal candidate lists requirements.
  - fp-3: experience asked for without a number is recorded as a kind of experience, or goes to a person when it asks for an amount.
  - The held-out postings were read once, with fp-3 frozen.

## The agentic parts, and where they live

| Part | Where | In short |
|---|---|---|
| Loop | `fineprint/loop.py` | For one posting: shows Claude the posting and what is settled so far, checks and applies its actions, records each turn, and stops on one of six exits: resolved, escalated, budget-exhausted, model-error, refused or call-failed. At most 4 model calls per posting. Live, each of the 120 postings read by the four runs that finished ended resolved after one call; the only other exit seen live was call-failed, once, in dev-1. The other exits and the lookup tool ran only in the tests and the PLANTED cases (in case 5, a lookup answering 404 ends escalated), and the SIMULATED run's S1 shows a second turn after the record check refuses a quote ([packet/evidence.md](packet/evidence.md), 1.1). |
| Tools and their permission policy | `fineprint/tools.py`, `fineprint/policy.py` | The menu is record, abstain, lookup, escalate and finish. Enforced in code: an action off the menu is refused; finish is refused while anything is unresolved; a lookup needs an approval, goes only to the posting's own Greenhouse address, and happens at most once per posting. Network requests go to two hosts only, within an approved budget, and a network command writes only inside its own run folder. |
| Checks | `fineprint/checks.py`, `fineprint/text.py` | A record's quote must appear in the posting word for word, and any years the record gives must appear in its quote. Rule 3's preference wording is flagged. |
| Decision | `fineprint/decide.py` | Code applies the student's rules 2 to 9. The model's own view of the outcome is never read. |
| State | `fineprint/state.py`, saved to `state/fineprint.json` | Which postings each split has read, and how many model calls were made each day (at most 150). |
| Runs | `fineprint/run.py` | Reads one split, either live within an approval (at most 150 model calls) or replayed from the saved replies with no model call. A run stops at its call limit, at the day cap, after 60 postings, or after 60 minutes. |
| Stop condition | the loop and the run | Not "the model said it was done": finish is refused while a category is unresolved, and budgets end every loop and every run. |
| Human gate | `fineprint/gate.py`, plus the `propose`, `review` and `gate-decide` commands | A proposal holds at most 8 postings. A decision must give the SHA-256 of the page it applies to, and the approver's name must be the student's, compared as typed text. A proposal expires after 24 hours, and each posting's open status must have been checked in the last 6 hours. |
| Evaluation | `fineprint/score.py`, `fineprint/recheck.py`, `fineprint/deliberate.py` | Scores a run against the committed labels by rule 10, rechecks every quote independently, and runs six deliberate failure cases. |

## Toolchain

- **Python 3.10 or newer**, standard library only. Tested with Python 3.10.19, 3.12.7, 3.13.3 and 3.14.6 on macOS.
- **git 2.27 or newer**, for the clone below.
- **Live runs only:** Claude Code's `claude` command, signed in. Each live run needs the student's dated approval, committed before it runs. Claude Code ran the recorded ones on the student's machine ([packet/gates.md](packet/gates.md)). Replaying a run, scoring it and running the tests need neither `claude` nor a network connection.

## Get it: this folder only

The course repository holds every student's work and is about 4 GB. These commands check out only this folder, whose files are about 6 MB. On GitHub, `--filter=blob:none` also skips downloading the other folders' files.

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

Every recorded run was on macOS. On Windows these commands should also work in PowerShell, Command Prompt or Git Bash, but no Windows or Linux run is recorded; the Windows lines rest on tests run on macOS (`tests/test_fp_portable.py`). The folder's `.gitattributes` keeps every file byte for byte, with no CRLF conversion. That matters because the replay and the scorer check files by SHA-256.

## Check it (no network, no Claude)

Use `python3` on macOS and Linux, and `py` on Windows. These six checks need only the files in the commit, not the evidence bundle.

```bash
python3 -B -m unittest
```

The last line should be `OK`.

```bash
python3 -B -I scripts/check_carried.py
```

The last line should be `24 of 24 checks passed`. This confirms that the 24 files carried over from the earlier job-search agent are unchanged. `-B` stops Python from writing `__pycache__` folders.

```bash
python3 -B -I checks/validate_packet.py packet
```

The first line should be `structurally complete: yes`: the ten packet documents are there and none is empty. A person still has to judge what they say.

```bash
python3 -B -I checks/packet_links.py packet
```

This opens each link in the packet and checks that its target holds the phrase recorded for it in `packet/links.json`. It does not judge whether the target supports the claim; a person still has to. It uses no network: git runs with its network transports turned off. In the clone above, the last line should end `0 issues, 7 not opened`. The seven are the pull request page, and six links pinned to the commits of the October pitch and the November film, which this shallow clone does not hold; open those on GitHub. In a full clone of the repository, with every branch, it opens those six too, and the last line ends `0 issues, 1 not opened`.

```bash
python3 -B -I scripts/redact_replies.py --check
```

The last line should be `redacted replies: 121 of 121 in place and matching; 0 compared with the saved replies, which are in the evidence bundle`. Each of the 121 saved replies listed in `evidence/bundle/SHA256SUMS` must have its redacted copy in the commit, naming that file's SHA-256 and holding no prompt ("Full replay needs the evidence bundle"). With the bundle in place, each copy is also compared with what the script makes from its saved reply, and the line ends `121 compared with the saved replies`.

```bash
python3 -B -I scripts/make_simulated_replay.py --check
```

The last line should be `simulated fixture: 17 of 17 files match what the script makes`. It builds the SIMULATED fixture of the next section again in a temporary folder and compares it with the committed files, byte for byte.

## Replay from the public files (SIMULATED)

The real replays need the evidence bundle (next section). This one does not. On the student's request of 2026-12-17, Claude Code made a SIMULATED run for it: three CONSTRUCTED postings, read by the real run code with CONSTRUCTED replies from a stand-in for `claude -p`, with no model call and no network ([examples/simulated/README.md](examples/simulated/README.md)). Its replay goes through the same code as the held-out replay: it rebuilds each prompt and checks its SHA-256 against the saved one, checks each saved reply's actions, decides each posting again and compares the decisions with the original run's.

```bash
python3 -B -m fineprint run --split development --run-id simulated-replay-1 --replay runs/simulated-1 --sample examples/simulated/sample.json --labels examples/simulated/labels.tsv
```

It should print `decisions: worth a look 1, ruled out 1, needs a person 1`, then `replay of runs/simulated-1: same decisions: yes`. To run it again, change the run ID, for example to `--run-id simulated-replay-2`. This shows that the replay works from the public files. It shows nothing about how well Fine Print reads real postings: the replies were written to exercise the replay, and the labels are SIMULATED. The held-out result is reproduced under "Full replay needs the evidence bundle".

## Full replay needs the evidence bundle

On 2026-12-17 the student decided to keep three kinds of files out of the public commit, because they hold the full text of other employers' job postings ([SOURCES.md](SOURCES.md), section 4):

- the boards' raw answers, from the capture and the two open-status checks: `runs/*/raw/`, 19 files;
- the saved prompts, each kept with Claude's reply, from the five live runs: `runs/*/replies/`, 121 files;
- the labelling page, with the full text of all 60 sampled postings: `labels/LABEL-POSTINGS.html`.

These 141 files, 11.2 MB, are the evidence bundle. The student keeps it, unchanged, on their own computer. [evidence/bundle/SHA256SUMS](evidence/bundle/SHA256SUMS) lists each file with its SHA-256, so any copy can be checked. The public files keep every run's record: each decision, its reason, and the quotes Claude cited, none longer than 209 characters. Since the student chose a forward-only release that evening, they also keep each saved reply, redacted: `runs/*/replies-redacted/` holds a copy of each of the 121, with the system and user prompts replaced by their SHA-256 and the rest as saved, Claude's reply included. A scan of the reply text in those copies against each posting found no run of posting text longer than 209 characters, and no email address, phone number, home folder or name from a private list ([the log](evidence/bundle/2026-12-17-redacted-replies.txt)). The replay does not read the copies: it reads the saved replies and the capture.

**Without the bundle.** Everything under "Check it" works, and so do the SIMULATED replay above, `freeze-prompt`, `propose` and `review`. The replay of a real run, `score`, `deliberate`, `exposure`, `sample` and `label-page` read the capture, so they stop before writing anything. The held-out replay, for example, prints `error: the capture runs/2026-12-13-capture-1 could not be read: ...; nothing was read`.

**How to request it.** Course staff, and reviewers they authorise, can ask the student for it through Canvas. The student will share it only as a private Canvas attachment, and only after course staff confirm that this is allowed. The bundle is not in the commit, and it is not part of the Canvas submission zip. Earlier commits on GitHub still hold the same files (see "Data and privacy").

**Where to place the files.** The bundle comes as one zip, `Produtoor_Suketh_INFO7375_FinalProject_evidence-bundle.zip`. Its paths start at this folder, so extract it into the folder that holds this README (`fall-2026/suketh-p/final-project/` in the clone above). Replace `PATH/TO/` with the folder where you saved the zip:

```bash
python3 -m zipfile -e PATH/TO/Produtoor_Suketh_INFO7375_FinalProject_evidence-bundle.zip .
```

Each file lands where Fine Print first saved it, for example `runs/2026-12-13-capture-1/raw/ashby-linear.body.gz`. In a git clone, `.gitignore` keeps these files out of `git status`.

**Which command to run.** First check that every file is in place and unchanged:

```bash
python3 -B -I scripts/check_bundle.py
```

The last line should be `bundle: 141 of 141 files in place and matching`. If some files are missing or changed, the check names them. `shasum -a 256 -c evidence/bundle/SHA256SUMS` on macOS, or `sha256sum -c evidence/bundle/SHA256SUMS` on Linux, gives the same answer. Then run the three commands below.

### Reproduce the results

These read only files in this folder, with the evidence bundle in place: no network, no Claude. Each `--run-id` and `--out` must name something that does not exist yet, so pick a new name if you run them twice.

```bash
python3 -B -m fineprint run --split held-out --run-id my-replay-1 --replay runs/2026-12-14-heldout-1 --labels labels/labels.tsv
```

It should end with `same decisions: yes`: the 30 held-out decisions come out the same from the saved replies. To run it again, change the run ID, for example to `--run-id my-replay-2`. A run ID that already exists is refused, and nothing is read.

```bash
python3 -B -m fineprint score --run runs/my-replay-1 --labels labels/labels.tsv --deliberate runs/2026-12-14-deliberate-1 --out eval/my-report.md
```

It should print `FAIL: 17 of 19 scored rows agree (18 needed)`, the result in [eval/REPORT.md](eval/REPORT.md). The report it writes differs from `eval/REPORT.md` in three lines: the first, which names the run; the agreement line, where the saved report says "Rows the student labelled needs a person" and the score command now says "Rows labelled needs a person"; and the deliberate line, which now also gives how the real readings handled the six patterns, marked as not part of rule 10. Both changed after the review; the saved reports are kept as printed. That FAIL is expected: it is this project's held-out result, so seeing it means the replay reproduced it. To score a second replay, change `--run` and `--out`, for example to `--run runs/my-replay-2` and `--out eval/my-report-2.md`. An existing report is never replaced.

```bash
python3 -B -m fineprint deliberate --cases eval/deliberate/cases.json --run-id my-deliberate-1
```

It should print `6 of 6 planted faults caught`. To run it again, change the run ID, for example to `--run-id my-deliberate-2`.

## Commands

Run each one as `python3 -B -m fineprint <command>`. Add `--help` to any command to see its options.

| Command | Needs | What it does |
|---|---|---|
| `collect` | the network, with an approval | one capture of the nine boards |
| `exposure` | no network, no Claude; the evidence bundle | lists the captured postings that earlier work already names |
| `sample` | no network, no Claude; the evidence bundle | draws the seeded sample and its development and held-out split |
| `label-page` | no network, no Claude; the evidence bundle | builds the labelling page and the label template |
| `run --approve` | Claude, with an approval; the evidence bundle | reads one split live |
| `run --replay` | no network, no Claude; the evidence bundle, except for the SIMULATED run | replays a run from its saved replies |
| `score` | no network, no Claude; the evidence bundle | scores a run against the committed labels |
| `freeze-prompt` | no network, no Claude | records the prompt's version and SHA-256 before the held-out run |
| `liveness` | the network, with an approval | checks that the postings awaiting a verdict are still open |
| `propose`, `review`, `gate-decide` | no network, no Claude | the human gate |
| `deliberate` | no network, no Claude; the evidence bundle | the six deliberate failure cases, with PLANTED replies |

## Where it stands (2026-12-18, 15:58 EST)

**Ran:**
- **Tests.** The whole test suite passes on Python 3.10, 3.12, 3.13 and 3.14, on macOS: 454 tests ([log](evidence/test-runs/2026-12-17-label-wording-GREEN.txt)). None of them needs the evidence bundle: in a fresh clone of `e8d1c030` without it, all 454 passed on each of the four Pythons ([log](evidence/test-runs/2026-12-17-release-clone-public.txt)). They passed again in a fresh clone of the pushed release commit, `5712b865`, from GitHub ([log](evidence/test-runs/2026-12-18-github-clone-public.txt)), and in a fresh copy of `184f9d69`, the commit the student's final sign-off names ([log](evidence/test-runs/2026-12-18-reviewed-commit-184f9d69.txt)). Every run's log is in [evidence/test-runs/](evidence/test-runs/README.md).
  - One test failed from 18:12 EST on 2026-12-14 until 10:09 EST on 2026-12-15. It still expected the deliberate cases file to be unfilled, but the cases had been filled at 18:12. Running this README's commands in a fresh copy found it ([log](evidence/test-runs/2026-12-15-readme-commands-fresh-copy-1.txt)). The test was rewritten; nothing under `fineprint/` changed.
- **Capture.** One approved capture of nine public job boards ran on 2026-12-13 at 13:37 EST: 9 requests, 3,566 postings. Its record is in [runs/2026-12-13-capture-1/](runs/2026-12-13-capture-1/), and the approval is in [approvals/APPROVALS.md](approvals/APPROVALS.md). The boards' raw answers are in the evidence bundle.
- **Sample.** 60 postings, drawn with a published seed (20261213) and split into 30 for development and 30 held out. Postings that earlier course work already names were left out. See [eval/SAMPLE.md](eval/SAMPLE.md).
- **Labels.** At the student's request, a GPT-based desktop workspace assistant filled the labels for all 60 postings from the labelling page, the student's contract and Alex's background ([SOURCES.md](SOURCES.md), section 4). They were committed on 2026-12-14 at 10:07 EST, 42 minutes before Fine Print's first model call, and have not changed since ([labels/labels.tsv](labels/labels.tsv)). The scores below measure agreement with these assisted labels, not with a person ([eval/LIMITS.md](eval/LIMITS.md), points 7 and 8).
- **Controlled failure.** The failure the premortem predicted was planted: a line under "Nice to have" recorded as required. Label CF1, fixed before the planted reply existed, caught the false exclusion. With the student's approval, rule 3 then gained "nice to have", and the same planted reply was flagged. See [eval/controlled-failure/](eval/controlled-failure/README.md).
- **Development runs.** Four live runs on the 30 development postings, each approved by the student in their own words ([approvals/APPROVALS.md](approvals/APPROVALS.md)).
  - The first stopped at its first call, on an expired sign-in.
  - The other three measured prompts fp-1, fp-2 and fp-3, which were changed between runs. Agreement was 13, 16 and 17 of 18 scored rows, with 17 needed ([eval/PROMPT-LOG.md](eval/PROMPT-LOG.md)).
- **Frozen prompt.** fp-3 was frozen on 2026-12-14, before the held-out run ([eval/frozen-prompt.json](eval/frozen-prompt.json)).
- **Deliberate failure cases.** Six planted faults on real postings, picked before the held-out run. All six planted faults were caught. The real readings of the same postings handled three of the patterns, missed one (in dev-4, L30's either/or education line was recorded as required) and, for two, it is not known ([runs/2026-12-14-deliberate-1/DELIBERATE.md](runs/2026-12-14-deliberate-1/DELIBERATE.md)). Case 2's posting, DC2, came from outside the 60 and has no label, a departure from the approved procedure ([packet/plan.md](packet/plan.md)).
- **Held-out run.** On 2026-12-15, Fine Print read the 30 held-out postings once, with the frozen prompt.
  - **FAIL** by rule 10, on agreement alone: 17 of 19 scored rows agree, with 18 needed. Both misses went to a person.
  - Every other line passes: no accepted misquote, no unsupported clearance, no false exclusion, and every planted fault caught ([eval/REPORT.md](eval/REPORT.md)).
  - What this result can and cannot show, including how few postings tested each line: [eval/LIMITS.md](eval/LIMITS.md), Claude Code's draft, corrected as the student asked on 2026-12-17 and confirmed by them on 2026-12-18.
- **Replay.** The held-out run replays with the same decisions on all four Pythons, each from a fresh copy of this folder ([the log](evidence/test-runs/2026-12-15-replay-fresh-copies.txt)). The replay reads the saved replies and the raw capture, which are now in the evidence bundle. In a fresh clone of `e8d1c030` with the bundle extracted, it did so again on all four Pythons, and the score printed the expected `FAIL: 17 of 19 scored rows agree (18 needed)` ([log](evidence/test-runs/2026-12-17-release-clone-with-bundle.txt)). A SIMULATED run, made for the purpose with no model call, replays from the public files alone ("Replay from the public files"): in a fresh clone of `e8d1c030` without the bundle, with the same decisions on all four Pythons ([log](evidence/test-runs/2026-12-17-release-clone-public.txt)). Both replays did the same again in fresh clones of `5712b865` from GitHub, after its push on 2026-12-18 ([without the bundle](evidence/test-runs/2026-12-18-github-clone-public.txt), [with it](evidence/test-runs/2026-12-18-github-clone-with-bundle.txt)).
- **This README's commands, at the commits logged.** Run as written on macOS, each printed what the README of that commit said it should:
  - in a fresh copy of this folder at commit `63844bc8` ([log](evidence/test-runs/2026-12-15-readme-commands-fresh-copy-2.txt); the commit is in [its row](evidence/test-runs/README.md));
  - from a fresh clone of GitHub at commit `05df278d`, starting with the clone commands under "Get it" ([log](evidence/test-runs/2026-12-15-fresh-clone-from-github.txt)), and again at commit `2d2f2006` on 2026-12-17 ([log](evidence/test-runs/2026-12-17-fresh-clone-from-github.txt)).
  - Those runs came before the two packet checks under "Check it" (added in `fc396cbf`) and before the changes made after the review (`f1056d9f`, `d2924488`, `3582bd3b`). On 2026-12-17 Claude Code ran this README's clone commands against a local copy of the repository, not GitHub, with git's network transports turned off: at `8feb22c1` ([log](evidence/test-runs/2026-12-17-folder-clone-offline.txt)), and again at `49a0aca1`, after the student's ruling on three open items ([log](evidence/test-runs/2026-12-17-folder-clone-offline-2.txt)). And at `da15bd87`, after the evidence bundle left the commit: first without the bundle, then with it extracted as "Full replay needs the evidence bundle" says ([log](evidence/test-runs/2026-12-17-folder-clone-without-and-with-bundle.txt)). And at `e8d1c030`, whose code and commands the release keeps (the commits after it change only documents and logs), in two fresh clones made the same way: one without the bundle, for the six checks and the SIMULATED replay ([log](evidence/test-runs/2026-12-17-release-clone-public.txt)), and one with it extracted, for the three reproduce commands ([log](evidence/test-runs/2026-12-17-release-clone-with-bundle.txt)). After the push of 2026-12-18, two fresh clones of the release commit, `5712b865`, made from GitHub with the clone commands under "Get it" exactly as written, printed the same ([without the bundle](evidence/test-runs/2026-12-18-github-clone-public.txt), [with it](evidence/test-runs/2026-12-18-github-clone-with-bundle.txt)). The logs from 2026-12-17 on are Claude Code's, and in some of them a command differs from the README's text in form: a check's output is cut short with `| tail`, or a replay gives `--run-id` before `--split`.
- **Clean-copy check.** On 2026-12-15 the student's GPT-based desktop workspace assistant followed this README from a clean local copy at commit `2232bbc2` with Python 3.13.3, through `exec_command`. By its own walkthrough, which the student passed on, every command printed what the README says; no log of that run is in this folder. Running the replay again with the same run ID was refused, as designed, so the README now shows which value to change for a second run. Its walkthrough was first credited to the stranger run; the student corrected that on 2026-12-17 ([STRANGER-RUN.md](STRANGER-RUN.md)).
- **Stranger run.** A classmate who did not help build Fine Print took part in a session on 2026-12-15, which the student scheduled for 1 p.m. ET with commit `2232bbc2` available. Which revision and Python they used, what they ran, what printed and where they needed help are unconfirmed ([STRANGER-RUN.md](STRANGER-RUN.md)). With that still pending, the student ran the brief's fallback: by their account, they tested Fine Print themselves from a fresh GitHub clone of the release commit, `5712b865`, on 2026-12-18 at 11:45 EST, with Python 3.12.7 on macOS 27.0.1. In their words: "I got through the commands without needing to change them". Their saved terminal output holds four of the six checks under "Check it", the SIMULATED replay and, with the evidence bundle extracted, its check and the three reproduce commands. Each printed what this README says it should, the score's expected FAIL included ([STRANGER-RUN.md](STRANGER-RUN.md), "The student's own clean clone"). The student helped build Fine Print, so this is not a stranger run.
- **Open-status checks.** Two, each approved by the student and limited to 5 read-only requests ([approvals/APPROVALS.md](approvals/APPROVALS.md)):
  - L1, on 2026-12-15 at 20:03 EST: all 14 postings that need a verdict were open ([runs/2026-12-15-open-1/open-status.json](runs/2026-12-15-open-1/open-status.json)). Its four review pages expired on 2026-12-16 at 20:03 EST with no decision.
  - L2, on 2026-12-17 at 12:09 EST: all 14 were still open ([runs/2026-12-17-open-2/open-status.json](runs/2026-12-17-open-2/open-status.json)). Fine Print then made four new review pages ([proposals/](proposals/)).
- **Gate session.** On 2026-12-17 the student chose a verdict for each of the 14 postings. The verdicts were received by 12:01 EST, before L2's four review pages existed (12:10 EST), and a script of Claude Code's mapped them onto the pages. The student then ran each page's `review` and `gate-decide` in their own terminal, from 12:11 to 12:12 EST. All four decisions were accepted: 9 postings shortlisted, 4 refused and 1 deferred ([shortlist/shortlist.json](shortlist/shortlist.json), [proposals/decisions.jsonl](proposals/decisions.jsonl)). Every shortlisted posting has a sponsorship unknown, which the student accepted. Each receipt in the decision log matches its page's bytes, and the console rebuilt from the student's paste shows the order of the commands. Neither shows what the student read: in their words, "Claims about what I read need separate evidence." Their verdicts, word for word, and how they reached the gate are in [approvals/APPROVALS.md](approvals/APPROVALS.md).
- **Audit correction.** Later on 2026-12-17 the student withdrew L01 from the working shortlist. They stand by its label, ruled out: the posting asks for a full-time start right away, and Alex can start on 15 January 2027. The gate's records still show the approval, as the student asked, and the held-out score is unchanged. The working shortlist is 8 postings ([shortlist/README.md](shortlist/README.md)).
- **Demo recording.** `Produtoor_Suketh_INFO7375_FinalProject_demo.mp4`, 3 min 55 s, SHA-256 `f093b66763ca5e1106a00ad525a2403f698f94d5502b6e5b9800887c7f5a2e90`. Link: <https://drive.google.com/file/d/1JZnR2UCkAk586rGrcJQvDcxWym0T0ue4/view?usp=sharing>. The MP4 is in the Canvas zip, not in GitHub.
  - On 2026-12-18, from 10:19 EST, Claude Code recorded the terminal in a fresh clone of `5712b865` from GitHub: the tests, the loop, the tools and their policy, a SIMULATED replay, the held-out result with the evidence bundle, the controlled failure and the human gate. `review` only prints a page, and `gate-decide` was not run: the acceptances on screen are the student's, from their console log.
  - The narration is the student's own voice, reading the text they sent. Claude Code cut five slips from their recording, shortened its long pauses and played it 1.28 times faster, so that the demo runs under four minutes, as the student asked; the end card says so. The student approved this cut on 2026-12-18. It replaces a first cut, approved that morning, in which a synthesized voice read the same text.
  - How it was made, beat by beat: [evidence/demo/README.md](evidence/demo/README.md).
- **Packet.** The Chapter 15 packet is in [packet/](packet/): the [brief](packet/brief.md), [data boundary](packet/data-boundary.md), [action-surface map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [premortem](packet/pre-mortem.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md), [audit note](packet/audit-note.md) and [transfer reflection](packet/transfer-reflection.md), with Claude Code's comparison of the options, [Memo A](packet/memo-a.md), and the [driver's seat](packet/drivers-seat.md).
  - The premortem and the transfer reflection are the student's words. The student decided to defer live use and keep Fine Print as an offline course prototype, and will review that decision on 15 January 2027.
  - Claude Code drafted the other seven from the record on 2026-12-17, after the build. After the review, the student sent corrections, which Claude Code made the same day; the audit note lists them. On 2026-12-18 the student confirmed them: "I confirm the corrected packet drafts, Memo A, evaluation limits, source notes and CF1 casebook."
  - The audit note holds the student's three predictions, committed before the review (`23ca0ef7`); the read-only review of `fc396cbf` ([its reply](evidence/packet/2026-12-17-review-reply.txt)); the student's rulings on its 16 findings, their prediction scores and their Gap Account; their sign-off, withheld on 17 December 2026; their confirmation of the corrected drafts, on 18 December 2026; and their final sign-off, signed on 18 December 2026 for `184f9d69`.
  - The driver's seat: for each task, what Claude did, what the student did, and the student's reason for keeping it or handing it over.
  - Two checks carried from the earlier agent (JS5) test the packet: each link's target holds the phrase recorded for it in `packet/links.json`, and the ten documents are there (see "Check it"). Neither judges whether a target supports its claim.
  - What Fine Print is built from, who wrote what, and the other assistants the student used: [SOURCES.md](SOURCES.md).
- **Course CI.** The course's own check, `scripts/validate_course.py`, reports nothing in this folder ([log](evidence/test-runs/2026-12-17-course-validator.txt)). It still fails on the repository as a whole, so the pull request's CI is red. There the Python 3.11 job stops at a `type` statement, Python 3.12 syntax, in another folder, and the 3.12 and 3.13 jobs were cancelled. Run here on Python 3.12, 3.13 and 3.14, the check reports 198 broken links, none in this folder; two are in the student's own Week 1 folder, unchanged since 2026-09-25 and not part of the pull request. No change in this folder can turn the CI green.
- **Not done yet:** the classmate's account of their session (the student's own clean clone, the brief's fallback, ran on 2026-12-18); the professor's answer on sharing the evidence bundle, still pending on 2026-12-18 ([SOURCES.md](SOURCES.md), section 4); and the final push, which the student will approve by its full hash. The release commit, `5712b865`, was pushed on 2026-12-18 at 09:48 EST, on the student's go-ahead ([approvals/APPROVALS.md](approvals/APPROVALS.md), "Pushes to GitHub"). The student chose a forward-only release, so the published history, which still holds the bundle's files, is not rewritten ("Data and privacy").

## Data and privacy

- **Postings:** public job postings from nine employers, taken from their public Greenhouse and Ashby job-board APIs. They were captured once, with the student's approval, and saved exactly as the APIs returned them.
- **Alex** is fictional. Two of Alex's values, the degree and the location, are the student's own, kept only in a common form ([persona/alex_background.json](persona/alex_background.json), `sources`). The rest is made up or the student's stated assumption. No other real person's data is used, and the student's résumé is not in this repository.
- Fine Print never applies, emails, messages or signs in anywhere.
- **What Claude is sent:** the posting's text, with Fine Print's instructions and what is settled so far. Alex's background is never sent; code compares the extracted requirements with it on this computer ([packet/data-boundary.md](packet/data-boundary.md)).
- **What other assistants were given:** to fill the labels, a GPT-based desktop workspace assistant was given the labelling page, the student's contract and Alex's background ([SOURCES.md](SOURCES.md), section 4; [packet/data-boundary.md](packet/data-boundary.md)).
- **What stays public.** On 2026-12-17 the student decided to keep three things out of the public release: the boards' raw answers, the full-text labelling page, and the saved prompts that hold complete postings. Their reasons are in [SOURCES.md](SOURCES.md), section 4. On their go-ahead that evening, these files left the commit and became the evidence bundle ("Full replay needs the evidence bundle"). The release keeps each run's record, the evaluation reports, the gate's receipts and, redacted, each saved reply.
- **Earlier commits still hold the original files.** The student then chose a forward-only release, "so PR #83 and the cited commits remain usable for grading" (their message, received by 20:32:15 EST on 2026-12-17; [SOURCES.md](SOURCES.md), section 4). The history is not rewritten. The branch's commits up to `3738c07e`, the last before these files left the commit (`688c83c3`), still hold the boards' raw answers, the labelling page and the saved prompts with their complete postings. They are on GitHub, and the open pull request to the course repository shows them too, so anyone can read them there.
- **The release limit.** The documents say which of Alex's details are the student's own (above), next to the student's name. Six commits from 2026-12-13 hold test logs with the full home path, which names the computer's user account; later commits show it as `~`, but those six are in the pushed history ([evidence/test-runs/README.md](evidence/test-runs/README.md)). The student's ruling, 2026-12-17: "Review the release copy and the already published history together." ([packet/audit-note.md](packet/audit-note.md), finding 6) The release copy was reviewed that evening: the saved prompts left it, and the reply text left in the redacted copies was scanned (above). Under the forward-only release, the published history keeps the six logs, as well as the original files.

## Folder map

- `fineprint/`: this project's code.
- `jobwatch/`: code carried over from the earlier job-search agent, with each file pinned in `CARRIED.json`.
- `scripts/`: `check_carried.py` (the 24 carried files), `check_bundle.py` (a copy of the evidence bundle), `redact_replies.py` (the redacted replies), `make_simulated_replay.py` (the SIMULATED fixture) and `recheck_saved_records.py` (a run's saved records, checked and decided again).
- `CONTRACT.md`: the student's rules and test cases.
- `tests/test_contract_student.py`: the student's tests, written before the code.
- `INTERFACE.md`: the interfaces, with dated change notes.
- `persona/`: Alex.
- `contract/field-rules.json` and `labels/conventions.json`: the student's answers, as data the code reads.
- `runs/`: the records of the capture, the controlled-failure runs, every live run, the deliberate cases' run and the two open-status checks. The boards' raw answers and the saved replies are in the evidence bundle; each live run's `replies-redacted/` holds its saved replies with the prompts replaced by their SHA-256. `runs/simulated-1/` is the SIMULATED run that "Replay from the public files" replays.
- `examples/simulated/`: the SIMULATED fixture's capture, sample and labels ([examples/simulated/README.md](examples/simulated/README.md)).
- `state/`: which postings each split has read, and the model calls made each day.
- `eval/`: the sample, the controlled-failure casebook, the deliberate cases, the prompt log, the development scores (`DEV-1.md` to `DEV-3.md`), the frozen prompt, the held-out report (`REPORT.md`) and what the evaluation can and cannot show (`LIMITS.md`).
- `design/`: Claude Code's design and the build plans that the code cites, copied in on 2026-12-15 ([design/README.md](design/README.md)).
- `labels/`: the label template and the labels (`labels.tsv`), which a GPT-based desktop workspace assistant filled at the student's request. The labelling page is in the evidence bundle.
- `approvals/`: each request and the student's approval for each live step.
- `proposals/`: the gate's review pages and the log of every decision (`decisions.jsonl`).
- `shortlist/`: the postings the student approved at the gate (`shortlist.json`), and the working shortlist after the audit correction ([shortlist/README.md](shortlist/README.md)).
- `STRANGER-RUN.md`: the stranger run: what the student confirms about the classmate's session; the student's own clean clone, the brief's fallback, in their words; and the walkthrough from the GPT-based assistant's clean-copy check, word for word.
- `evidence/test-runs/`: every test run's log.
- `evidence/packet/`: the packet checks' logs, and the read-only review's brief and reply.
- `evidence/bundle/`: `SHA256SUMS`, the evidence bundle's 141 files with their SHA-256, which `scripts/check_bundle.py` checks a copy against; and the log of how the redacted replies were made and scanned.
- `evidence/demo/`: the demo recording's record: the commands and their recorded output, the narration as the student sent it, the cards, the record of how the student's recording was edited, and the assembly ([evidence/demo/README.md](evidence/demo/README.md)). The MP4 is not here.
- `evidence/stranger-run/`: the terminal output of the student's own clean clone, as they saved it ([STRANGER-RUN.md](STRANGER-RUN.md)).
- `checks/`: the two packet checks carried from the earlier agent (JS5), `validate_packet.py` and `packet_links.py`. After the review on 2026-12-17, `packet_links.py` was changed so git cannot reach the network and a commit a shallow clone lacks is listed as not opened. The phrases it checks are in `packet/links.json`.
- `packet/`: the Chapter 15 packet. The audit note holds the student's predictions, the read-only review, the student's rulings, Gap Account and sign-offs (withheld on 2026-12-17, signed on 2026-12-18). The driver's seat is `drivers-seat.md`.
- `SOURCES.md`: what Fine Print is built from, what the student wrote and decided, what Claude contributed, and the licences.
- `FRICTIONAL.md`: the student's journal.
