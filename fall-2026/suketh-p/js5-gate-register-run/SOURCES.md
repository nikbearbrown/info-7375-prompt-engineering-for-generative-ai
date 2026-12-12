# Sources · Job-Search Agent 5

Claude Code drafted this file on 2026-12-11, and the student checks it.

## Course material

- **The brief:** `assignments/assignment-js5-the-gate-the-register-and-the-supervised-run.md` in the course repository (last changed in `408a8fac`, 2026-10-11).
- **Chapter 13:** `chapters/13-evaluation-and-approval-gates.md`. Its approval request names action, target, reason, effects, evidence and rollback; APPROVAL.md asks every proposal to record those six.
- **Chapter 14:** `chapters/14-governance-and-ethics.md`, behind the team-style AI-use register in REGISTER.md.
- **Chapter 15:** `chapters/15-supervised-capstone.md`: the ten artifacts and what each holds, and the miniature casebook entry in `packet/evidence.md`. Its reference validator, `lessons/15-supervised-capstone/code/main.py`, is what `checks/validate_packet.py` extends.
- This branch starts from `ff332b40`; the three chapters last changed in `d286a61a`.
- **The course AI policy and video,** linked from the brief.

## Code and data this builds on

- **JS4 at `75a49e4a`,** copied byte for byte in `54df5207`: the code, the tests, the Nov 8 and Nov 24 captures, the JS4 replay memory, the fixtures, the fictional persona and JS3's labels and records. JS4's own documents, and JS1's to JS3's, are linked at their final commits.
- **The public board APIs:** on 2026-12-11, under the student's approvals, R3 read the Greenhouse job-board lists of Anthropic and Databricks and the Ashby list of Linear (the three addresses are in `jobwatch/boards.py`), and R4 to R6 read single Greenhouse postings at their own addresses. Every answer is saved under `runs/`.

## Who did what

| Part | Who |
| --- | --- |
| APPROVAL.md and REGISTER.md | The student, pasted in the chat and committed as pasted (`1159d142`, `bae0670e`) |
| `tests/test_gate_student.py`, the gate test written before any gate code | The student (`1a0e3f5f`). The student's sign-off says they supplied it "with drafting help" |
| `tests/test_review_empty_board.py`, carried from JS2 | The student, in JS2: JS2's SOURCES.md records the answer "I wrote it myself" (`9c1db189`) |
| GATE-INTERFACE.md, the four functions that test calls | Claude Code, before any gate code |
| The failure prediction, `failure/PREDICTION.md` | The student (`7e6fbb72`) |
| The recovery review, `failure/RECOVERY.md` | The student: the first version committed as pasted (`a40fa584`); the revised text with the headings the student agreed to (`9b021024`). Claude Code checked each version's statements against the records, 21 and 17: all match, 3 of each only that a cited file exists; the records cannot show the check by hand itself ([first](evidence/failure/2026-12-11-recovery-facts.txt), [revised](evidence/failure/2026-12-11-recovery-facts-revised.txt)) |
| The audit predictions and the choice of reviewer, `packet/audit-note.md` | The student (`c19b2361`), committed before any review, with the paste's label and "Reviewer" set as headings |
| The confirmation of the changed brief | The student: "confirmed", at 18:07:19 EST ([as typed](evidence/packet/2026-12-11-brief-confirmation-as-typed.txt)) |
| The read-only review of REPORT.md, CLAIMS.md, README.md, SOURCES.md and the eight packet drafts | A fresh Claude subagent on Claude Opus 5.5, the model that drafted them, started by Claude Code at 17:43:21 EST with [a brief Claude Code wrote](evidence/packet/2026-12-11-review-brief.txt). Its report is in `packet/audit-note.md`, word for word. Claude Code checked that it changed no file in the folder and saw none of the predictions ([the check](evidence/packet/2026-12-11-review-integrity.txt)) |
| The transfer reflection with the decision, `packet/transfer-reflection.md`, and Frictional entries 2 to 5 | The student, pasted at 18:24:06 EST and committed with the words unchanged. Claude Code set the "My decision" line and each entry's first line as headings and added blank lines ([as pasted](evidence/packet/2026-12-11-reflection-frictional-as-pasted.txt)). Claude Code checked their 22 statements of fact and 4 commit citations against the records: all hold ([the check](evidence/packet/2026-12-11-reflection-frictional-facts.txt)) |
| The 12 eval labels | The student (`cc489cd7`). The 12 candidates were picked by `checks/select_eval_candidates.py`, Claude Code's script |
| The approvals of R1 to R6, and every gate decision | The student. Quoted in `approvals/APPROVALS.md`; the decisions are saved as pasted |
| The JS5 code, checks and tests other than the student's gate test, `failure/trigger.py`, the one-off scripts kept beside their logs in `evidence/`, and every log | Claude Code (Claude Opus 5.5), in the student's Claude Code session, 2026-12-10 to 2026-12-11 |
| REPORT.md v0, v1 and v2, CLAIMS.md and the claim graphs | Claude Code, which also chose every record |
| The packet's drafts: brief (changed as the student asked on 2026-12-11, then confirmed by the student), data-boundary, action-surface-map, plan, gates, pre-mortem, evidence, artifact, and `packet/links.json` | Claude Code |
| The JS5 design, approved by the student on 2026-12-10 | Claude Code, with the student. It is in the student's local notes, not in this folder |
| FRICTIONAL.md | The student |
| The rulings on the review's 14 findings, the Gap Account and the sign-off, in `packet/audit-note.md` | The student, pasted at 19:11:28 EST and committed as pasted ([as pasted](evidence/packet/2026-12-11-rulings-gap-signoff-as-pasted.txt)) |
| The fixes for the findings the student ruled genuine, and the checks after them | Claude Code ([the checks](evidence/packet/2026-12-11-checks-after-fixes.txt)) |

The approvals in the tests are simulated fixtures in temporary folders. Every live request used the student's own approval, given beforehand.

## Corrections

- **REPORT.md v0.** Tracing its claims found an orphan claim and seven others its records did not support as written. v1 removes the orphan and corrects the seven; [CLAIMS.md](CLAIMS.md) lists each.
- **PAUSE.** REGISTER.md's PAUSE was read only by the gate until `b4566bbd`; since then it also stops the two commands that make live requests (tests first, in `02a13c08`).
- **Claim C45 of REPORT.md v1.** In the first version of the v1 commit, "The recovery followed the student's prediction." rested on one record, the prediction's own words, and the check passed it at 16:28:11 EST: a phrase record does not test the claim's wording. Before the next commit, Claude Code added four records of the recovery itself (the deferral, the saved answer naming the planned posting, the lookup check's PASS, and the student's approval of the rebuilt proposal), ran the check again at 16:31:24 EST and amended the commit, now `d980a9d9`.
- **Claim C19's record.** The PAUSE rows added to the test-run index in `053a84f4` broke a v1 record that pinned the index; it now names the log the row described (`af11df41`). [CLAIMS.md](CLAIMS.md) gives the details, and why v0's check now finds 36 claims supported, not 37.
- **R5's end time in `approvals/APPROVALS.md`.** "11:27:38–11:27:46 EST" converts the trace's 2026-12-11T16:27:46Z by hand: R5's log has a start line only.
- **Commit messages.** Three were amended to match their logs before the next commit; [evidence/test-runs/README.md](evidence/test-runs/README.md) names them.
- **The reviewer's "nothing written".** Its report says it wrote nothing. Its transcript shows two commands that wrote three temporary files outside the folder, in Claude Code's scratch folder. No file in the folder changed ([the check](evidence/packet/2026-12-11-review-integrity.txt)).
- **The candidate sheet's "the filter has not run on these postings".** `eval/CANDIDATES.md`, written by Claude Code's script at 09:57:26 EST, says so. It holds for this run's v0.2 screen, which ran at 10:56:08, but JS3's audit (`audit/v0.1/audit.jsonl`, inherited in `54df5207`) already held the v0.1 filter's verdicts on 10 of the 12 candidates. The sheet is kept as the student saw it ([the cross-check](evidence/eval/2026-12-11-labels-vs-earlier-verdicts.txt)).
- **Two log lines that describe a command.** `evidence/live/2026-12-11-R6-plan.txt` line 8 and `evidence/failure/2026-12-11-rebuild.txt` line 19 show `python3 -I -c (…)`: a description of an inline script, which was not saved. README.md now gives a command that repeats the first, the comparison of R6's plan with R5's; the second printed the rebuilt proposal's evidence, which step 20's lookup check covers.
- **Redaction.** At the student's request (finding 13), Claude Code replaced the student's macOS user name and computer name in 24 files on 2026-12-11: home-folder paths now begin with `~`, and the shell prompt reads `<user>@<host>`. Among them are the two decision logs saved as pasted, the review's brief and report, and the report's copy in `packet/audit-note.md`, which are otherwise word for word. The integrity check of the review compared the brief and report before this change. Earlier commits of this branch still hold the names.
- **A cache file.** At 17:04:37 EST a script of Claude Code's imported `checks/claim_graph.py` without `-B`, which left `checks/__pycache__/claim_graph.cpython-312.pyc`. Git ignores it, so it was never committed. The reviewer noticed it, and Claude Code removed it after the review ([the log](evidence/packet/2026-12-11-packet-checks-after-review.txt)).
