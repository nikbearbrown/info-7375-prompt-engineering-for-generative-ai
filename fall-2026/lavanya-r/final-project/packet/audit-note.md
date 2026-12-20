# Audit note

> **[Lavanya R writes]** the judgments, responses, Gap Account and sign-off. Claude filled in only the facts:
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
| 1 | Results came from uncommitted code; README was stale | True when reviewed. The README was rewritten while the review ran; the code is committed at submission (commit below). Freeze evidence before the held-out run is file times plus your note, not a hash. | none | **[Lavanya R]** | **[Lavanya R]** |
| 2 | A Claude timeout or CLI error crashes the run after the approval is spent; the time budget doesn't cover Claude calls | True (`claude_call.py`, `loop.py`). Never happened: the longest fixture took 12.2 s. | none | **[Lavanya R]** | **[Lavanya R]** |
| 3 | The citation check is weak: any substring of the output counts; the path check is opt-in | True: the check proves the text exists, not that it shows the cause. | none known; every held-out quote is a whole line copied from the output (an error line, or for h10 the code line Python printed) | **[Lavanya R]** | **[Lavanya R]** |
| 4 | The gate fingerprint covers the README, not the project's other files, folder path or environment | True (`gate.py` `build_packet`). For the held-out run, the [seal](../eval/SEAL-heldout.txt) covers every fixture file and was unchanged. | none | **[Lavanya R]** | **[Lavanya R]** |
| 5 | A working fixture where nothing ran is scored "clean" | True (`score.py`). Every working fixture in the reported runs did run (all `pass`/`warning`). | none | **[Lavanya R]** | **[Lavanya R]** |
| 6 | Step listing merges multi-line commands; promised output can be any README text (h09); flag line depends on anchoring (h14) | True. h09's odd promised output was on the screen you approved; h09 failed earlier, so it did not matter. | none | **[Lavanya R]** | **[Lavanya R]** |
| 7 | `env sudo`, `$(sudo …)`, `bash -c "sudo …"` get past preflight | True for the pattern; inside the container they still run as root with `no-new-privileges`. | none (f20 uses plain `sudo`) | **[Lavanya R]** | **[Lavanya R]** |
| 8 | The outage phrases were tested only on the receipt they came from | True. Matches your prediction 2. | none | **[Lavanya R]** | **[Lavanya R]** |
| 9 | The seal ignores hidden files | True (`seal.py`); no held-out fixture has one. | none | **[Lavanya R]** | **[Lavanya R]** |

**Which predictions it reached, and which findings you did not predict:** **[Lavanya R writes]**

## 4. Failed cases (facts)

- First dev gate screen: prerequisite lines listed as steps; refused ([refused](../out/dev-2026-12-19/REFUSED.md)).
- First approved dev run (`out/dev-2026-12-19-b`): **d04 missed** (blocked: Claude could not see the files); **d05 missed** (pass: `DeprecationWarning` not on the list); the network check found **no signal** in the real outage receipt.
- Controlled failure: the seeded fail was confirmed as a README defect before recovery ([evidence](../evidence/controlled-failure/README.md)).
- Held-out: no misses, but the **baseline also scored 5 of 5**, so this set cannot show the checker is better ([results](../eval/RESULTS.md)).

## 5. Gap Account

**[Lavanya R writes]** For each gap: would a better prompt, a second run, a different reviewer, or more evidence close it (a *contingent miss*)? Or does it depend on what kind of reviewer this was (it read files; it was not in the room, has no stake, and did not decide what counts as a README defect)? Candidates to consider: whether the answer key's idea of "the README's fault" is right; whether the fixtures resemble real READMEs; what the approver actually read on the gate screen before typing the code.

## 6. Sign-off

```text
Sign-off — README Checker final packet
Checked:      [Lavanya R writes] which claims in packet/evidence.md, against which evidence
How:          [Lavanya R writes] by hand / tests written from my cases before the code / ...
Not checked:  [Lavanya R writes] each residual gap in packet/evidence.md; each Gap Account item; ...
Not claiming: [Lavanya R writes]
Cleared by:   [Lavanya R writes] a named person for each decision (owner, approver)
Verbs:        recorded, tested, inspected, reviewed
Signed or withheld: [Lavanya R writes] (name, date)
```
