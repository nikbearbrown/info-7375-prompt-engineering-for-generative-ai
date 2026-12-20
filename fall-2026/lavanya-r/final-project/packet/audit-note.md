# Audit note

> **Written by Lavanya R:** the judgments, responses, predictions paragraph, Gap Account and sign-off. Claude filled in only the facts:
> the timing, the reviewer's findings (in short; full text in the [report](../evidence/audit/2026-12-20-reviewer-report.md)),
> Claude's check of each claim against the code, and the failed cases.

## 1. Predictions, before the critique

Written by Lavanya R and saved at 07:32:10 UTC on 2026-12-20, before the reviewer was launched; the reviewer was told not to read them:
[notes/2026-12-20-path-rule-freeze-audit-predictions.md](../notes/2026-12-20-path-rule-freeze-audit-predictions.md), item 3.

## 2. The review

A separate Claude Code subagent, read-only, given the code and outputs and asked for defects and over-claims ([report](../evidence/audit/2026-12-20-reviewer-report.md)).
It can comment; it cannot stop anything. The person who can stop the workflow is the approver at the gate (Lavanya R).

## 3. Findings

"Claude's check" is a fact check of the claim against the code, done after the review; it is not a judgment.
"Effect on results" says whether the finding changes any number in [RESULTS](../eval/RESULTS.md).

| # | Finding (short) | Claude's check | Effect on results | Genuine or false positive | Response: revise / defend / acknowledge |
|---|---|---|---|---|---|
| 1 | Results came from uncommitted code; README was stale | True when reviewed. The README was rewritten while the review ran; the code is committed at submission (commit below). Freeze evidence before the held-out run is file times plus your note, not a hash. | none | **Genuine** | **Acknowledge.** The reviewer found uncommitted changes and a stale README. Next time, commit and hash the evaluated code before the held-out run. The ZIP cannot independently establish the Git history. |
| 2 | A Claude timeout or CLI error crashes the run after the approval is spent; the time budget doesn't cover Claude calls | True (`claude_call.py`, `loop.py`). Never happened: the longest fixture took 12.2 s. | none | **Genuine** | **Acknowledge.** `claude_call.py` can raise a timeout that `loop.py` does not catch. Future work should enforce the remaining time budget on Claude calls and record CLI failures safely. |
| 3 | The citation check is weak: any substring of the output counts; the path check is opt-in | True: the check proves the text exists, not that it shows the cause. | none known; every held-out quote is a whole line copied from the output (an error line, or for h10 the code line Python printed) | **Genuine** | **Acknowledge.** `verdicts.py` accepts any nonempty matching substring. File checks are optional when Claude supplies no paths. Stronger evidence checks would be needed to establish causation. |
| 4 | The gate fingerprint covers the README, not the project's other files, folder path or environment | True (`gate.py` `build_packet`). For the held-out run, the [seal](../eval/SEAL-heldout.txt) covers every fixture file and was unchanged. | none | **Genuine** | **Acknowledge.** The gate hashes the README path, text, steps and settings. It does not bind all project files or the separate fixture-copy path. The held-out seal provides some protection, with the hidden-file limitation in finding 9. |
| 5 | A working fixture where nothing ran is scored "clean" | True (`score.py`). Every working fixture in the reported runs did run (all `pass`/`warning`). | none | **Genuine** | **Acknowledge.** `score.py` can mark a working fixture clean when all steps were not run. Require execution evidence before counting a fixture as clean. |
| 6 | Step listing merges multi-line commands; promised output can be any README text (h09); flag line depends on anchoring (h14) | True. h09's odd promised output was on the screen you approved; h09 failed earlier, so it did not matter. | none | **Genuine** | **Acknowledge.** `extraction.py` normalizes newlines and accepts promised output found anywhere in the README. Improve command boundaries and output matching. The held-out h09 error did not change the observed result. |
| 7 | `env sudo`, `$(sudo …)`, `bash -c "sudo …"` get past preflight | True for the pattern; inside the container they still run as root with `no-new-privileges`. | none (f20 uses plain `sudo`) | **Genuine** | **Acknowledge.** The `sudo` pattern misses indirect forms. Improve command restrictions. Bypassing preflight does not establish that `sudo` is installed or that privilege escalation succeeds inside Docker. |
| 8 | The outage phrases were tested only on the receipt they came from | True. Matches your prediction 2. | none | **Genuine** | **Acknowledge.** The new network phrases were validated against the same f16 outage receipt. Test independent outage receipts in a future evaluation. |
| 9 | The seal ignores hidden files | True (`seal.py`); no held-out fixture has one. | none | **Genuine** | **Acknowledge.** `seal.py` uses a glob that skips hidden files. Include hidden fixture files in a future seal. No hidden files were present in the held-out files I inspected. |

**Effect on results:** Keep the recorded results unchanged. These findings identify limitations and possible failures beyond the recorded evaluation.

**Which predictions it reached, and which findings I did not predict:** The reviewer directly reached **prediction 2** through finding 8 and **prediction 3** through finding 3. Prediction 1 was consistent with the six real Claude judgments, which all returned blocked. Predictions 4 and 5 were not directly raised as findings, although finding 8 supports the broader concern about limited evaluation coverage.

The reviewer also identified problems I had not predicted, including uncaught CLI timeouts, incomplete gate binding, incorrect scoring of unrun fixtures, indirect `sudo` commands, and hidden files escaping the seal.

## 4. Failed cases (facts)

- First dev gate screen: prerequisite lines listed as steps; refused ([refused](../out/dev-2026-12-19/REFUSED.md)).
- First approved dev run (`out/dev-2026-12-19-b`): **d04 missed** (blocked: Claude could not see the files); **d05 missed** (pass: `DeprecationWarning` not on the list); the network check found **no signal** in the real outage receipt.
- Controlled failure: the seeded fail was confirmed as a README defect before recovery ([evidence](../evidence/controlled-failure/README.md)).
- Held-out: no misses, but the **baseline also scored 5 of 5**, so this set cannot show the checker is better ([results](../eval/RESULTS.md)).

## 5. Gap Account

**Who decides what counts as a README defect?**
A reviewer can check whether the tool follows my answer key. It cannot establish whether my definition of a documentation defect matches what developers would consider a defect in practice. That requires judgment from the people who use and maintain the project.

**Do the fixtures represent real READMEs?**
More fixtures and different machines could reveal additional technical failures. My fixtures are small Python projects with planted problems. A reviewer reading the files cannot observe a new developer working through an unfamiliar real project, deciding what an instruction means, and getting stuck. That requires an actual user study or field test.

**What did the approver understand at the gate?**
The saved screen and approval record show which commands were presented and which decision was recorded. They cannot establish which details I read or understood before approving. My own account can explain that experience, but the transcript cannot independently verify my attention.

## 6. Sign-off

```text
Sign-off — README Checker final packet

Checked:
Reviewed the budget and stop rules against checker/loop.py and
the saved test results. Reviewed sandbox restrictions against
checker/sandbox.py and the Docker test records.

Reviewed gate binding and single-use approval against
checker/gate.py, checker/batch.py and the gate transcripts.

Reviewed citation and file-path checks against
checker/verdicts.py, the file-listing tests and saved receipts.

Reviewed network overrides against the seeded replay and real
Claude judgments. Compared held-out and baseline scores in
eval/RESULTS.md with the saved score reports.

Reviewed the held-out seal and the nine audit findings.

How:
I wrote the 13 verdict cases and the loop and gate rules before
implementation. Claude translated those into tests. The sandbox
safety tests came from my October brief. Claude designed the
reply-format tests itself.

I reviewed the code, saved results and audit findings, and
compared the recorded results with the answer key. The seal
check returned unchanged since the seal (25 files). The recorded
test output reports 126 tests passing.

Not checked:
I did not establish that real runs reach the budget limits, or that typed names authenticate approvers.

I did not prove that matching quotes establish causation.
Claude received file names, not file contents. I did not verify
whether the contents support Claude's interpretation.

I did not rerun all 126 tests, test another machine, or
establish that the sandbox is secure in every environment.

I did not test new outage messages, real-world READMEs, or
other languages. 

I did not independently verify what the approver understood
at each gate. The held-out descriptions were known during
planning, and row 9 is weaker evidence of independent tuning.

Not claiming:
The checker outperforms the baseline on the held-out set.
Both scored 5 of 5 with 0 of 5 false alarms.
The checker performed better on the four failure cases,
scoring 4 of 4 compared with the baseline's 1 of 4.

I am not claiming complete security, universal reliability,
or that Claude naturally made the seeded mistake.

Cleared by:
Lavanya R — project owner, verdict rules, answer key,
signal changes and tuning decisions.

Lavanya R — recorded human gate approvals.

Claude Code — advisory review and code assistance.
The reviewer had no approval authority.

Signed or withheld:
Signed - Lavanya R, 2026-12-20
```
