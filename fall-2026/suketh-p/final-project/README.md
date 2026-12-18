# Fine Print

Fine Print reads new-grad machine learning job postings for **Alex Morgan**, a fictional F-1 student. It sorts each posting into one of three outcomes: **worth a look**, **ruled out** or **needs a person**.

- **Claude reads** the posting and picks one action at a time from a fixed menu.
- **Code decides** the outcome, using the student's written rules.
- **A person approves.** Nothing reaches the shortlist until the student approves it at a gate. Each decision must name the SHA-256 fingerprint of the review page it applies to, which ties it to that page's bytes.

Final project for INFO 7375 (Fall 2026), "An Agentic System You Choose". Built by Suketh Reddy Produtoor with Claude Code. Written in Python, standard library only.

## Where it stands (2026-12-17, 19:24 EST)

**Ran:**
- **Tests.** The whole test suite passes on Python 3.10, 3.12, 3.13 and 3.14, on macOS: 420 tests ([log](evidence/test-runs/2026-12-17-picks-GREEN.txt)). Every run's log is in [evidence/test-runs/](evidence/test-runs/README.md).
  - One test failed from 18:12 EST on 2026-12-14 until 10:09 EST on 2026-12-15. It still expected the deliberate cases file to be unfilled, but the cases had been filled at 18:12. Running this README's commands in a fresh copy found it ([log](evidence/test-runs/2026-12-15-readme-commands-fresh-copy-1.txt)). The test was rewritten; nothing under `fineprint/` changed.
- **Capture.** One approved capture of nine public job boards ran on 2026-12-13 at 13:37 EST: 9 requests, 3,566 postings. The data is in [runs/2026-12-13-capture-1/](runs/2026-12-13-capture-1/), and the approval is in [approvals/APPROVALS.md](approvals/APPROVALS.md).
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
  - What this result can and cannot show, including how few postings tested each line: [eval/LIMITS.md](eval/LIMITS.md), Claude Code's draft, corrected as the student asked on 2026-12-17 and not yet confirmed by them.
- **Replay.** The held-out run replays with the same decisions on all four Pythons, each from a fresh copy of this folder ([the log](evidence/test-runs/2026-12-15-replay-fresh-copies.txt)).
- **This README's commands, at the commits logged.** Run as written on macOS, each printed what the README of that commit said it should:
  - in a fresh copy of this folder at commit `63844bc8` ([log](evidence/test-runs/2026-12-15-readme-commands-fresh-copy-2.txt); the commit is in [its row](evidence/test-runs/README.md));
  - from a fresh clone of GitHub at commit `05df278d`, starting with the clone commands below ([log](evidence/test-runs/2026-12-15-fresh-clone-from-github.txt)), and again at commit `2d2f2006` on 2026-12-17 ([log](evidence/test-runs/2026-12-17-fresh-clone-from-github.txt)).
  - Those runs came before the two packet checks under "Check it" (added in `fc396cbf`) and before the changes made after the review (`f1056d9f`, `d2924488`, `3582bd3b`). On 2026-12-17 Claude Code ran this README's clone commands against a local copy of the repository, not GitHub, with git's network transports turned off: at `8feb22c1` ([log](evidence/test-runs/2026-12-17-folder-clone-offline.txt)), and again at `49a0aca1`, after the student's ruling on three open items ([log](evidence/test-runs/2026-12-17-folder-clone-offline-2.txt)). A clone of the release commit from GitHub is not yet recorded.
- **Clean-copy check.** On 2026-12-15 the student's GPT-based desktop workspace assistant followed this README from a clean local copy at commit `2232bbc2` with Python 3.13.3, through `exec_command`. By its own walkthrough, which the student passed on, every command printed what the README says; no log of that run is in this folder. Running the replay again with the same run ID was refused, as designed, so the README now shows which value to change for a second run. Its walkthrough was first credited to the stranger run; the student corrected that on 2026-12-17 ([STRANGER-RUN.md](STRANGER-RUN.md)).
- **Stranger run.** A classmate who did not help build Fine Print took part in a session on 2026-12-15, which the student scheduled for 1 p.m. ET with commit `2232bbc2` available. Which revision and Python they used, what they ran, what printed and where they needed help are unconfirmed ([STRANGER-RUN.md](STRANGER-RUN.md)). If that is still pending on 19 December, the student will run a fresh clone themselves, the brief's fallback, and record it separately.
- **Open-status checks.** Two, each approved by the student and limited to 5 read-only requests ([approvals/APPROVALS.md](approvals/APPROVALS.md)):
  - L1, on 2026-12-15 at 20:03 EST: all 14 postings that need a verdict were open ([runs/2026-12-15-open-1/open-status.json](runs/2026-12-15-open-1/open-status.json)). Its four review pages expired on 2026-12-16 at 20:03 EST with no decision.
  - L2, on 2026-12-17 at 12:09 EST: all 14 were still open ([runs/2026-12-17-open-2/open-status.json](runs/2026-12-17-open-2/open-status.json)). Fine Print then made four new review pages ([proposals/](proposals/)).
- **Gate session.** On 2026-12-17 the student chose a verdict for each of the 14 postings. The verdicts were received by 12:01 EST, before L2's four review pages existed (12:10 EST), and a script of Claude Code's mapped them onto the pages. The student then ran each page's `review` and `gate-decide` in their own terminal, from 12:11 to 12:12 EST. All four decisions were accepted: 9 postings shortlisted, 4 refused and 1 deferred ([shortlist/shortlist.json](shortlist/shortlist.json), [proposals/decisions.jsonl](proposals/decisions.jsonl)). Every shortlisted posting has a sponsorship unknown, which the student accepted. Each receipt in the decision log matches its page's bytes, and the console rebuilt from the student's paste shows the order of the commands. Neither shows what the student read: in their words, "Claims about what I read need separate evidence." Their verdicts, word for word, and how they reached the gate are in [approvals/APPROVALS.md](approvals/APPROVALS.md).
- **Audit correction.** Later on 2026-12-17 the student withdrew L01 from the working shortlist. They stand by its label, ruled out: the posting asks for a full-time start right away, and Alex can start on 15 January 2027. The gate's records still show the approval, as the student asked, and the held-out score is unchanged. The working shortlist is 8 postings ([shortlist/README.md](shortlist/README.md)).
- **Packet.** The Chapter 15 packet is in [packet/](packet/): the [brief](packet/brief.md), [data boundary](packet/data-boundary.md), [action-surface map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [premortem](packet/pre-mortem.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md), [audit note](packet/audit-note.md) and [transfer reflection](packet/transfer-reflection.md), with Claude Code's comparison of the options, [Memo A](packet/memo-a.md), and the [driver's seat](packet/drivers-seat.md).
  - The premortem and the transfer reflection are the student's words. The student decided to defer live use and keep Fine Print as an offline course prototype, and will review that decision on 15 January 2027.
  - Claude Code drafted the other seven from the record on 2026-12-17, after the build. After the review, the student sent corrections, which Claude Code made the same day; the audit note lists them. The student has not yet confirmed the corrected drafts.
  - The audit note holds the student's three predictions, committed before the review (`23ca0ef7`); the read-only review of `fc396cbf` ([its reply](evidence/packet/2026-12-17-review-reply.txt)); the student's rulings on its 16 findings, their prediction scores and their Gap Account; and their sign-off, withheld on 17 December 2026.
  - The driver's seat: for each task, what Claude did, what the student did, and the student's reason for keeping it or handing it over.
  - Two checks carried from the earlier agent (JS5) test the packet: each link's target holds the phrase recorded for it in `packet/links.json`, and the ten documents are there (see "Check it"). Neither judges whether a target supports its claim.
  - What Fine Print is built from, who wrote what, and the other assistants the student used: [SOURCES.md](SOURCES.md).
- **Not done yet:** the stranger run (the classmate's account, or the student's own clean-clone run as the fallback); the demo recording; the student's confirmation of the corrected drafts and their final sign-off; carrying out the student's decision about what stays public (see "Data and privacy"); and the push of the release commit, which the student will approve by its hash.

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
| Loop | `fineprint/loop.py` | For one posting: shows Claude the posting and what is settled so far, checks and applies its actions, records each turn, and stops on one of six exits: resolved, escalated, budget-exhausted, model-error, refused or call-failed. At most 4 model calls per posting. |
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

The course repository holds every student's work and is about 4 GB. These commands check out only this folder, whose files are about 16 MB. On GitHub, `--filter=blob:none` also skips downloading the other folders' files.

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

Use `python3` on macOS and Linux, and `py` on Windows.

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

### Reproduce the results

These read only files in this folder: no network, no Claude. Each `--run-id` and `--out` must name something that does not exist yet, so pick a new name if you run them twice.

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
| `exposure` | no network, no Claude | lists the captured postings that earlier work already names |
| `sample` | no network, no Claude | draws the seeded sample and its development and held-out split |
| `label-page` | no network, no Claude | builds the labelling page and the label template |
| `run --approve` | Claude, with an approval | reads one split live |
| `run --replay` | no network, no Claude | replays a run from its saved replies |
| `score` | no network, no Claude | scores a run against the committed labels |
| `freeze-prompt` | no network, no Claude | records the prompt's version and SHA-256 before the held-out run |
| `liveness` | the network, with an approval | checks that the postings awaiting a verdict are still open |
| `propose`, `review`, `gate-decide` | no network, no Claude | the human gate |
| `deliberate` | no network, no Claude | the six deliberate failure cases, with PLANTED replies |

## Data and privacy

- **Postings:** public job postings from nine employers, taken from their public Greenhouse and Ashby job-board APIs. They were captured once, with the student's approval, and saved exactly as the APIs returned them.
- **Alex** is fictional. Two of Alex's values, the degree and the location, are the student's own, kept only in a common form ([persona/alex_background.json](persona/alex_background.json), `sources`). The rest is made up or the student's stated assumption. No other real person's data is used, and the student's résumé is not in this repository.
- Fine Print never applies, emails, messages or signs in anywhere.
- **What Claude is sent:** the posting's text, with Fine Print's instructions and what is settled so far. Alex's background is never sent; code compares the extracted requirements with it on this computer ([packet/data-boundary.md](packet/data-boundary.md)).
- **What other assistants were given:** to fill the labels, a GPT-based desktop workspace assistant was given the labelling page, the student's contract and Alex's background ([SOURCES.md](SOURCES.md), section 4; [packet/data-boundary.md](packet/data-boundary.md)).
- **What stays public: decided, not yet carried out.** On 2026-12-17 the student decided to keep three things out of the public release: the boards' raw answers, the full-text labelling page, and the saved prompts that hold complete postings. Their reasons, and what the change would touch, are in [SOURCES.md](SOURCES.md), section 4. Those files are still in this folder and in the branch's history.
- **The release limit.** The documents say which of Alex's details are the student's own (above), next to the student's name. Six commits from 2026-12-13 hold test logs with the full home path, which names the computer's user account; later commits show it as `~`, but those six are in the pushed history ([evidence/test-runs/README.md](evidence/test-runs/README.md)). The student's ruling, 2026-12-17: "Review the release copy and the already published history together." ([packet/audit-note.md](packet/audit-note.md), finding 6)

## Folder map

- `fineprint/`: this project's code.
- `jobwatch/`: code carried over from the earlier job-search agent, with each file pinned in `CARRIED.json`.
- `CONTRACT.md`: the student's rules and test cases.
- `tests/test_contract_student.py`: the student's tests, written before the code.
- `INTERFACE.md`: the interfaces, with dated change notes.
- `persona/`: Alex.
- `contract/field-rules.json` and `labels/conventions.json`: the student's answers, as data the code reads.
- `runs/`: the capture, the controlled-failure runs, every live run with its saved replies, the deliberate cases' run and the two open-status checks.
- `state/`: which postings each split has read, and the model calls made each day.
- `eval/`: the sample, the controlled-failure casebook, the deliberate cases, the prompt log, the development scores (`DEV-1.md` to `DEV-3.md`), the frozen prompt, the held-out report (`REPORT.md`) and what the evaluation can and cannot show (`LIMITS.md`).
- `design/`: Claude Code's design and the build plans that the code cites, copied in on 2026-12-15 ([design/README.md](design/README.md)).
- `labels/`: the labelling page, the label template and the labels (`labels.tsv`), which a GPT-based desktop workspace assistant filled at the student's request.
- `approvals/`: each request and the student's approval for each live step.
- `proposals/`: the gate's review pages and the log of every decision (`decisions.jsonl`).
- `shortlist/`: the postings the student approved at the gate (`shortlist.json`), and the working shortlist after the audit correction ([shortlist/README.md](shortlist/README.md)).
- `STRANGER-RUN.md`: the stranger run: what the student confirms about the classmate's session, and the walkthrough from the GPT-based assistant's clean-copy check, word for word.
- `evidence/test-runs/`: every test run's log.
- `evidence/packet/`: the packet checks' logs, and the read-only review's brief and reply.
- `checks/`: the two packet checks carried from the earlier agent (JS5), `validate_packet.py` and `packet_links.py`. After the review on 2026-12-17, `packet_links.py` was changed so git cannot reach the network and a commit a shallow clone lacks is listed as not opened. The phrases it checks are in `packet/links.json`.
- `packet/`: the Chapter 15 packet. The audit note holds the student's predictions, the read-only review, the student's rulings, Gap Account and sign-off (withheld on 2026-12-17). The driver's seat is `drivers-seat.md`.
- `SOURCES.md`: what Fine Print is built from, what the student wrote and decided, what Claude contributed, and the licences.
- `FRICTIONAL.md`: the student's journal.
