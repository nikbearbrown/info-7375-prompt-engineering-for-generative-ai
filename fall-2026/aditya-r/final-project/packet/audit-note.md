# 9. Audit note

Status: **draft, 2026-12-19.** Claude (Opus 5.5) assembled the factual parts: the failed cases, the
corrections, the earlier review's findings and a draft Gap Account. Aditya writes the parts that
must be his:

- the predictions, committed **before** the critique runs;
- his judgment of each finding as genuine or a false positive;
- his decisions on the Gap Account;
- the sign-off.

Those fields are marked _Aditya_. Links: [evidence](evidence.md) · [pre-mortem](pre-mortem.md) ·
[gates](gates.md) · [transfer reflection](transfer-reflection.md) ·
[FRICTIONAL-RESPONSES.md](../FRICTIONAL-RESPONSES.md).

## 9.1 Predictions before critique (Aditya)

Chapter 15: "Record three expected Claude Code review findings, request read-only critique, and
judge each returned finding". The course also suggests aiming one prediction at a seam between two
artifacts. Commit this section before the critique runs. The commit order is the evidence.

These predictions were recorded before the R2 critique, following the earlier Frictional reviews and stranger-run findings. The anticipated reviewer is Claude Opus 5.5 High.

| #    | Predicted finding (Aditya, with date)                                                                                                                                                                                                        | Seam (two artifacts), if any                                               |
| ---- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| A-P1 | 2026-12-20 — Expected genuine. I predict that the reviewer will question the reproducibility claim because six model-dependent tests are skipped when the trained weights are unavailable.                                                   | packet/evidence.md C13 and VERIFICATION.md V-13                            |
| A-P2 | 2026-12-20 — Expected genuine. I predict that the reviewer will question the claim that nothing leaves the machine because network isolation was assessed through code inspection and offline execution without monitoring outbound traffic. | packet/evidence.md C11 and VERIFICATION.md V-17                            |
| A-P3 | 2026-12-20 — Expected false positive. I predict that the reviewer may incorrectly attribute the two additional workflow misses to suppression rules rather than the routing mechanism because of the original evaluation output labels.      | eval/results/final/REPORT.md and eval/results/posthoc/heldout_posthoc.json |

## 9.2 The critique

| Review | Reviewer                                                      | Revision                                                                 | Status                                                                                |
| ------ | ------------------------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------- |
| R1     | Frictional 0.2.0 (`ad1df6f`), student mode, run by Claude     | `34f22724` (2026-12-18), with rechecks at `9ccbfbb2` and `5635241a`      | done; findings and responses in [FRICTIONAL-RESPONSES.md](../FRICTIONAL-RESPONSES.md) |
| R2 | A fresh-context, read-only Claude Code critique of the packet | `128beca9` (2026-12-20; the 9.1 predictions committed in it first) | **done** 2026-12-20, 21:22–21:30Z, by a fresh-context Claude Opus 5.5 subagent: 14 findings, preserved unedited in [R2-CRITIQUE.md](../runs/review/R2-20261220/R2-CRITIQUE.md). No correction made yet |
| R3     | Frictional final self-audit                                   | the submission candidate, after the recording, stranger run and sign-off | **scheduled** (Aditya, 2026-12-19)                                                    |

R1 ran before any predictions were recorded, so it cannot serve as the predicted critique. Its
findings are listed for completeness.

| Finding                                                     | Source | Response so far                                                                            | Genuine or false positive (Aditya) |
| ----------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------ | ---------------------------------- |
| T-01 CONTRIBUTIONS has a blank field ("what I can explain") | R1     | open: the field is Aditya's                                                                | _Aditya:_                          |
| T-02 PREDICTIONS had no after-run notes                     | R1     | addressed: P-01 and P-03 are recorded and marked by Aditya; P-02 is recorded, mark pending | _Aditya:_                          |
| T-03 README had no recognisable Install or Usage sections   | R1     | fixed (README rewrite)                                                                     | _Aditya:_                          |
| R2-01 … R2-14 (see [R2-CRITIQUE.md](../runs/review/R2-20261220/R2-CRITIQUE.md)) | R2 | recorded 2026-12-20; no correction made yet | _Aditya, after R2:_ |

## 9.3 Failed cases (recorded)

| Case                                         | What failed                                                                                                      | Evidence                                                                                                                                                                                               | Response                                                                                                                                                                                              |
| -------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| D6 workflow criterion                        | 16/20 positives reached review; 17 were required                                                                 | [REPORT](../eval/results/final/REPORT.md)                                                                                                                                                              | reported as a fail. Not fixed, not rerun                                                                                                                                                              |
| HO-013, HO-025 (unfamiliar_wording, fall)    | flagged at 0.9998, but with no concern vocabulary the router left them `needs_review` and created no review item | [posthoc](../eval/results/posthoc/heldout_posthoc.json)                                                                                                                                                | the design gap is recorded (INTERFACE.md §10). A candidate change, a review item with an unspecified concern type, is listed in the [transfer reflection](transfer-reflection.md) and not implemented |
| HO-006, HO-034 (confusion)                   | model scores 0.011 and 0.0003; missed                                                                            | same                                                                                                                                                                                                   | model limitation. Development had its one miss on confusion too (DV-0179)                                                                                                                             |
| HO-028, HO-038                               | false alerts reached review (scores 0.9998, 0.9997)                                                              | same                                                                                                                                                                                                   | a coordinator would see them and could refuse. They count against D6's ≤ 3 limit (2 used)                                                                                                             |
| D4 FPR                                       | 3/20: passed with no margin                                                                                      | REPORT                                                                                                                                                                                                 | Aditya kept the cap knowingly (D-01, 2026-12-19)                                                                                                                                                      |
| CH-3 "I didn't fall…", CH-5 "I fell asleep…" | the model flagged both (development challenges)                                                                  | [runs/eval/challenges/](../runs/eval/challenges/finetuned.json)                                                                                                                                        | CH-3 was corrected by the negation rule at run time; CH-5 by `other_sense`                                                                                                                            |
| October prediction (Film 1)                  | Aditya predicted ≥ 3 of 5 omissions; there were 0 of 5                                                           | [replay RESULTS](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film/replay/RESULTS.md) | led to forcing the omission (PM-1)                                                                                                                                                                    |
| First held-out generation attempt            | its text was exposed to the development assistant through a screenshot                                           | FRICTIONAL 2026-12-17                                                                                                                                                                                  | discarded before sealing; regenerated in isolation                                                                                                                                                    |

## 9.4 Corrections made after testing (recorded)

- **The threshold-selection rule:** a development FPR cap was added before training, because
  flagging everything beat the keyword F2 (gates §5.4, approved by Aditya).
- **The cause label for two workflow misses:** the frozen script called them "incorrect
  suppression". After reading the stored rows, the cause was corrected to "flagged but
  unroutable". The frozen output was left unchanged.
- **Dashboard defects found in the browser:** a stale cached page, clipped diagnostics at phone
  width, chart order and a hover outline, faint dark-mode borders.
- **A server test assertion:** `final is None` was true until the held-out run. It was replaced
  with a stronger check that no text-bearing field reaches the dashboard.

## 9.5 Gap Account (Claude's draft; Aditya decides each row)

The question for each gap: would a better prompt, a second run, a different reviewer or more
evidence close it (a _contingent miss_)? Or does it depend on being situated and accountable, so
that this kind of review cannot reach it (_reviewer's kind_)?

| Gap                                                                                       | Contingent or reviewer's kind (Claude's draft) | What would close it, and who                                                                | Aditya |
| ----------------------------------------------------------------------------------------- | ---------------------------------------------- | ------------------------------------------------------------------------------------------- | ------ |
| The held-out sentences and the training data come from the same model family              | contingent                                     | a held-out set written by people who never saw the project                                  |        |
| 40 rows cannot measure rare wording or the shortcut hypothesis                            | contingent                                     | a larger, independently written set                                                         |        |
| Whether the coordinator understood the snapshot they approved                             | reviewer's kind                                | only the person who reviewed can attest to it; the records show requests, not understanding |        |
| Whether an indirect cue ("my legs gave out") should count as a fall                       | reviewer's kind                                | someone with care-domain responsibility; a code reviewer cannot settle it                   |        |
| Whether a real care team would want this gate, and who consents                           | reviewer's kind                                | the people affected (fictional here)                                                        |        |
| A Claude reviewer critiquing Claude-built code shares its blind spots (correlated errors) | reviewer's kind                                | a reviewer of a different kind: a person, or a different method                             |        |
| Network isolation was checked by reading code, not by monitoring traffic                  | contingent                                     | a run under a network monitor                                                               |        |
| Whether the model generalises beyond the templates                                        | contingent                                     | real-world data with consent; out of scope by the brief                                     |        |

## 9.6 Sign-off (Aditya)

Template from Chapter 15. It is not filled in, because only Aditya can sign or withhold. The
residual-gap column of the [claim-to-evidence graph](evidence.md) and 9.5 above list the
candidate "Not checked" items.

```text
Sign-off — capstone packet
Checked:
How:
Not checked:
Not claiming:
Cleared by:
Verbs:
Signed or withheld: ____________  (name, date)
```
