# Frictional

I am recording these episodes retrospectively on December 20, 2026, from the commit log, saved runs and project conversations. Times are EST.

### 2026-12-19 (time not recorded) — Staying with the rubric problem

- **I tried / expected:** I wanted to keep building when university Claude Code access was interrupted. I also considered changing the project to meeting-note fact checking.
- **What I did:** I stayed with the rubric problem to keep the corpus and the pitch question. I used Codex during the access outage and afterwards, at my direction, to edit my documents' wording and to run several checks (see Sources). I returned to Claude Code for implementation once access was re-approved.

### 2026-12-19 (before commit 73d370db3) — Contract missing from the worktree

- **I tried / expected:** I told Claude Code the contract was committed before I had saved the files into the worktree.
- **What happened:** It stopped instead of implementing against a missing contract.
- **Evidence and next step:** The checkpoint is `73d370db3`, followed by implementation at `fc120e5d9`. [Plan](packet/04-plan.md).

### 2026-12-19 about 21:19 EST — Preview attempt

- **I tried / expected:** I wanted to open the report and check it myself.
- **What Claude or another person contributed:** Claude Code acted on that instruction, created a launch config and tried to serve the report.
- **What happened:** macOS privacy settings blocked the preview.
- **What I understand now / still do not understand:** That attempt did not count as my browser review.
- **Evidence and next step:** [Sign-off](SIGN-OFF.md).

### 2026-12-20 05:46–05:49 EST — My fixture report and wrong-hash check

- **I tried / expected:** I opened the FIXTURE report myself at 05:46 and ran the wrong-hash command at 05:49.
- **What happened:** I saw the C4 card and `awaiting_human`. The wrong-hash command exited 2 and created no rubric version.
- **Evidence and next step:** [Sign-off](SIGN-OFF.md).

### 2026-12-20 05:58 EST — Live dev run produced no card

- **I tried / expected:** I expected the LIVE dev run to produce a card for the first approval.
- **What happened:** B flipped on C4, so the run stopped at `nothing_to_ask` without a card.
- **What I did:** I kept the observed result, as recorded in the 06:02 entry.
- **What I understand now / still do not understand:** One regrade shows the verdict changed. It does not distinguish noise from a borderline item.
- **Evidence and next step:** [Dev ledger, seq 130–131](out/dev-live-1/ledger.jsonl), `c7d3cec99`.

### 2026-12-20 about 06:02 EST — Kept the observed dev stop

- **I tried / expected:** I considered rerunning dev to find a card.
- **What I did:** I rejected that option, kept the observed result and moved the approval path to the first SEEDED card I approved.
- **Evidence and next step:** [Contract notes](CONTRACT-NOTES.md) · [Dev ledger](out/dev-live-1/ledger.jsonl).

### 2026-12-20 about 06:20 EST — Corrected the planted call budget

- **I tried / expected:** I expected the held-out reserve to leave 188 calls for planted scoring.
- **What Claude or another person contributed:** Claude.ai flagged the proposed 174.
- **What I did:** I asked Claude Code to confirm the arithmetic and approved `260 − 42 − 30 = 188`.
- **What happened:** The run used 188 as its ceiling.
- **Evidence and next step:** [Saved result](out/planted-dev/result.json), `6c03beaa0`.

### 2026-12-20 before 06:35 EST — Revised the plants and checked the baseline

- **I tried / expected:** I expected vague variants to produce observable splits.
- **What Claude or another person contributed:** Claude.ai pointed out that the early variants largely loosened the rules, flagged imperative wording and had described v0 as all-pass.
- **What I did:** I directed revisions before freezing.
- **What happened:** The baseline ledger showed C1 had eight agreeing **fails**, while C2, C3 and C5 each had eight passes.
- **What I understand now / still do not understand:** Agreement measures whether the judges match, regardless of the verdict.
- **Evidence and next step:** [Contract notes](CONTRACT-NOTES.md) · [Baseline ledger](out/dev-live-1/ledger.jsonl), `c7d3cec99`.

### 2026-12-20 about 06:44 EST — Vaguer C4 increased agreement

- **I tried / expected:** I expected the vaguer C4 plant to expose a disagreement.
- **What happened:** Agreement rose from 3/4 on the LIVE baseline to 4/4 on the LIVE, SEEDED variant.
- **What I understand now / still do not understand:** I still cannot explain why without another experiment.
- **Evidence and next step:** [Baseline ledger](out/dev-live-1/ledger.jsonl) · [C4 variant ledger](out/planted-dev/vague-C4/ledger.jsonl), `6c03beaa0`.

### 2026-12-20 by 07:34 EST — Clean-clone portability fixes

- **I tried / expected:** I expected the fixture workflow to behave the same in a clean clone.
- **What happened:** Clone testing exposed absolute paths in refusal messages and a live-attempt counter that depended on the working directory.
- **What Claude or another person contributed:** Claude Code fixed both in `cf8b158ab`.
- **Evidence and next step:** [Artifact](packet/08-artifact.md).

### 2026-12-20 08:04 EST — Bound gate approval to a reading

- **I tried / expected:** At about 06:49, I asked what answering B would write, following Claude.ai's suggestion.
- **What happened:** The old gate would write the analyst's A wording.
- **What I did:** I adopted the recorded-reading check and kept a human rewrite path at `b31df053b`. I approved `r0-C2-4` at 08:04:32 after two template-text rewrites that were never approved.
- **Evidence and next step:** [Gates](packet/05-gates.md), `b3cae0369`.

### 2026-12-20 about 08:13 EST — The approved rewrite reduced agreement

- **I tried / expected:** I expected the clarified C2 wording to raise agreement on held-out meetings.
- **What happened:** In the LIVE, SEEDED-base comparison, agreement fell from 6/6 to 4/6. Under v1, Opus changed to fail on ES2011b, and Sonnet changed to pass on ES2013d.
- **What I understand now / still do not understand:** “The turns directly before and after it” may still be read differently. That is a hypothesis from two meetings.
- **What I did:** I decided against shipping this rewrite as an improvement.
- **Evidence and next step:** [Ledger, seq 60–66](out/heldout-eval/ledger.jsonl) · [Result](out/heldout-eval/result.json), `16494d34a`.

### 2026-12-20 after held-out — The stop label contradicted the scores

- **I tried / expected:** I expected the stop label to describe the scoring outcome.
- **What happened:** I read the evaluator and confirmed that it leaves `all_clauses_agree` in place after normal completion, regardless of the scores.
- **What Claude or another person contributed:** Claude Code had already explained the label in the report index at `49bd9b87f`.
- **What I did:** I kept the evaluator unchanged for this revision. I report the saved agreement counts as the outcome and list the misleading label as a [known defect](README.md#what-ran-and-what-didnt).
- **Evidence and next step:** [Ledger, seq 76](out/heldout-eval/ledger.jsonl) · [Evaluator](readback/heldout.py) · [Report index](out/index.html).

### 2026-12-20 10:26 EST — Rejected the scripted recovery citation

- **I tried / expected:** I checked whether the retry's real quote actually supported C2.
- **What happened:** The INJECTED FIXTURE check caught and quarantined the fabricated quote at seq 36–37. The scripted B retry cited a real opening remark at 00:00:44. It did not support the C2 pass.
- **What I did:** I rejected the recovered pass and left the pair incomplete for review. This was separate from Codex's earlier relevance check of the same retry at 08:22:38 EST. The saved ledger still records the automatic pass.
- **What I understand now / still do not understand:** The independent audit also found that A cites the same opening remark at seq 33–34. After the stranger run I checked seq 33–34 myself and reached the same conclusion: it is grounded but does not support C2. A source match cannot establish relevance.
- **Evidence and next step:** [My sign-off](SIGN-OFF.md) · [Controlled-failure ledger](evidence/controlled-failure/injected/ledger.jsonl) · [Audit finding 5](evidence/audit/review-2026-12-20.md).

### 2026-12-20 10:36–10:41 EST — Froze the audit predictions

- **I tried / expected:** I wanted to judge my predictions against findings I had not seen.
- **What I did:** I recorded four predictions at 10:36, committed them at 10:41:08 as `ffd3ac858` and excluded the audit note from the reviewer's copy.
- **Evidence and next step:** [Audit predictions and comparison](packet/09-audit-note.md) · [Review setup](evidence/audit/review-2026-12-20.md).

### 2026-12-20 10:50–10:56 EST — Compared the independent review with my predictions

- **I tried / expected:** I expected the review to flag evaluation scope, the gate's human-review gap and the held-out stop label.
- **What happened:** I had not predicted the duplicate irrelevant citation and the missing human-rejection event (#5), the conflicting accounts of contributions (#6), the limits of retrospective timestamps (#7), scratch-only evidence (#10), or the missing map of the five agentic requirements (#12).
- **What I did:** I documented the recovery and timestamp limits, separated saved fixture evidence from scratch checks, and added the requirements map. After the second review I corrected the contribution record in Sources; my scratch ledgers stayed local, as disclosed.
- **Evidence and next step:** [Review](evidence/audit/review-2026-12-20.md) · [Findings and fixes](packet/09-audit-note.md) · [Requirements map](packet/08-artifact.md).

### 2026-12-20 11:43 EST — Ran the first Frictional audit

- **I tried / expected:** I expected the static report to recognise the existing log and quick start.
- **What happened:** Run 1 counted no dated entries and asked for three changes: dated template entries, a project license and an Install section. It also did not detect a filled prediction in `PREDICTIONS.md`.
- **What I did:** I converted the log to dated template entries and added explicit README headings. I agreed that the project needed its own license. The repository root had only the [inherited MIT license](../../../LICENSE), so I chose [MIT for Readback code and documentation](LICENSE) and kept [AMI under CC BY 4.0](data/ami/meetings/README.md). I could not confirm the course's preferred license before the deadline.
- **What I understand now / still do not understand:** I treat the prediction flag as a format false positive. The frozen forecast contains expected results and confidence ratings. The comparison with what happened is in the premortem appendix.
- **Evidence and next step:** [Run 1](evidence/audit/frictional-run1/report.md) · [Forecast](PREDICTIONS.md) · [Compared results](PREMORTEM.md#results-appended-december-20-2026). I will compare the next static report against those three requested changes.

### 2026-12-20 11:53 EST — Checked the Frictional formatting fixes

- **I tried / expected:** The second static scan checked whether the dated headings, README sections and project license resolved run 1's three main next steps.
- **What happened:** It counted 17 dated entries instead of zero, found the project license and recognized Install, Usage, Example, Tests, License and AI use. The heuristic still did not recognize the purpose heading or the filled predictions. It also reported missing optional fields in some log entries.
- **What I understand now / still do not understand:** The P1 dated-entry flag cleared. The remaining coverage counts show what the parser could recognize, so fields with no relevant evidence should stay blank instead of being invented.
- **Evidence and next step:** [Run 1](evidence/audit/frictional-run1/report.md) · [Run 2](evidence/audit/frictional-run2/report.md) · [Run 2 command and hashes](evidence/audit/frictional-run2/README.md). Run 2 was a static scan of the log before this entry was added.

### 2026-12-20 about 17:00–17:20 EST — Stranger run exposed a README gap

- **I tried / expected:** I asked Atharva Kadhe to follow the README at `64c62b90a` on his own MacBook Air.
- **What happened:** At about 17:11 he got stuck on opening the printed report path. After one intervention, he completed the FIXTURE report, both gate checks and all 81 tests.
- **What I did:** I gave him `open "$run/report.html"` in the same terminal. The README fix at `29e82286c` adds the macOS and Linux open commands, explains why the same terminal matters and warns about the 1.44 GiB clone transfer.
- **What I understand now / still do not understand:** Printing a report path does not tell a Terminal newcomer how to open it. Atharva completed the original workflow with help and did not repeat the revised instructions.
- **Evidence and next step:** [Stranger run](STRANGER-RUN.md) · [Redacted transcript](evidence/stranger-run/terminal-transcript.txt).
