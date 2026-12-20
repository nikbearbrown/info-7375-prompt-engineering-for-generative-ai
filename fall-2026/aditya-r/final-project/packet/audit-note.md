# 9. Audit note

Status: **draft, 2026-12-18; updated 2026-12-20** with the R2 critique, Aditya's judgments, his prediction
results and his Gap Account decisions. Claude (Opus 5.5) assembled the factual parts: the failed cases, the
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

**Results (recorded 2026-12-20, after R2; the marks are Aditya's).** The three predictions above are
Aditya's, written before R2. They were committed in `128beca9` at 16:21:50 EST, and the reviewer
started at 21:22:44Z, which is 16:22:44 EST. They are unchanged.

| # | Result (Aditya) | What R2 found (see [R2-CRITIQUE.md](../runs/review/R2-20261220/R2-CRITIQUE.md)) |
|---|---|---|
| A-P1 | **Missed** | R2 judged the six skips disclosed and sound. R2-13 touches reproducibility for a different reason |
| A-P2 | **Missed** | R2 checked the network claim and listed it as sound; its limit was already disclosed |
| A-P3 | **Missed** | R2 did not blame the rules; it found the routing explanation correct |

Aditya's assessment (2026-12-20): "My predictions concentrated on reproducibility, network
verification and routing interpretation, while the reviewer uncovered broader problems involving
chronology, implementation claims, documentation consistency and evidence attribution. The review
demonstrated the value of examining assumptions across multiple project artifacts."

## 9.2 The critique

| Review | Reviewer                                                      | Revision                                                                 | Status                                                                                |
| ------ | ------------------------------------------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------- |
| R1     | Frictional 0.2.0 (`ad1df6f`), student mode, run by Claude     | `34f22724` (2026-12-18), with rechecks at `9ccbfbb2` and `5635241a`      | done; findings and responses in [FRICTIONAL-RESPONSES.md](../FRICTIONAL-RESPONSES.md) |
| R2 | A fresh-context, read-only Claude Code critique of the packet | `128beca9` (2026-12-20; the 9.1 predictions committed in it first) | **done** 2026-12-20, 21:22–21:30Z, by a fresh-context Claude Opus 5.5 subagent: 14 findings, preserved unedited in [R2-CRITIQUE.md](../runs/review/R2-20261220/R2-CRITIQUE.md) (exact text: [R2-CRITIQUE.txt](../runs/review/R2-20261220/R2-CRITIQUE.txt)). Judgments below; corrections in [REMEDIATION.md](../runs/review/R2-20261220/REMEDIATION.md) |
| R3     | Frictional final self-audit                                   | the submission candidate, after the recording, stranger run and sign-off | **scheduled** (Aditya, 2026-12-18)                                                    |

R1 ran before any predictions were recorded, so it cannot serve as the predicted critique. Its
findings are listed for completeness.

**Judgments (Aditya, 2026-12-20).** The "Judgment" column is Aditya's, in his words. The evidence,
action and limitation columns were written by Claude from the records, and each cites a commit.
Status: **resolved**, **partially resolved** or **acknowledged limitation**.

| Finding | Judgment (Aditya) | Evidence | Corrective action | Status | Remaining limitation |
|---|---|---|---|---|---|
| T-01 CONTRIBUTIONS had a blank field | "Genuine — incomplete personal contributions." | Frictional 6/7 at R1 | Aditya wrote the field (`128beca9`) | resolved | — |
| T-02 PREDICTIONS had no after-run notes | "Genuine at the original review, subsequently resolved." | prediction-log 0/3 at R1 | results recorded; Aditya marked all three; outcome lines readable (`4d31fb68`) | resolved | 3 predictions are too few for calibration |
| T-03 README had no Install/Usage cues | "Genuine at the original review, subsequently resolved." | readme-completeness at R1 | README rewritten (`9ccbfbb2`, later `fda36573`) | resolved | — |
| R2-01 dates 2026-12-19 on 2026-12-18 events | "Genuine. Correct inaccurate dates using Git timestamps and original execution records. Distinguish UTC from EST. … Never invent an event date from a commit timestamp alone." | 12-18 commits a0d225d0, a0daf9a2 and 8e9fc192 contained "2026-12-19"; attempt.json 2026-12-18T23:13:12Z | 39 dates corrected line by line, each from the demo database times, attempt.json or the commit that first contains the statement; correction note with the commit sequence in [gates](gates.md); EST and UTC labelled (`d50035f6`) | resolved | the time of day of Aditya's 12-18 message is known only as a window (after the demo's last event, before 18:12 EST) |
| R2-02 loop and tool claims stronger than the code | "Genuine. Correct the overstated agent-loop, tool allowlist and memory claims. … Document the remaining implementation gap." | api.py `run_session`; action-surface-map rows 1 and 5 | map, plan and README describe the fixed pipeline, its one retry, the enforced permissions and the paths that bypass the loop (`fcebf4e5`) | partially resolved | **implementation gap:** no runtime tool choice or allowlist and no memory step. Not built, per Aditya's restriction |
| R2-03 Day 2 memory criterion unmet and unreported | "Genuine. Explicitly acknowledge the unimplemented Day 1/Day 2 memory retrieval criterion as unmet." | brief B2; no code or test; ARCHITECTURE listed nonexistent scenarios | evidence C14 "not met", brief 3a, README "Not built", ARCHITECTURE corrected (`fcebf4e5`) | acknowledged limitation | one of Aditya's own success criteria is unmet |
| R2-04 controlled failure missing from the audit note | "Genuine. Add the controlled-failure outcome using the existing demonstration evidence and cross-reference it." | pre-mortem linked here; no entry | casebook entry 9.3a below; links from the pre-mortem, artifact and transfer reflection (this commit) | resolved | one sentence and one demonstration; see 9.3a item 8 |
| R2-05 PM-2…PM-9 without outcomes; PM-5 and PM-6 not run | "Genuine. … Run the missing PM-5 and PM-6 checks … Leave any human-only judgment pending for me. … Do not retrospectively invent a PM-10 prediction." | pre-mortem lines 43–52 | outcome table 9.3b; PM-5 and PM-6 run as supplementary checks after R2 (`3a4bdca1`) | partially resolved | PM-5's hand comparison is pending (Aditya). PM-10 has no prediction. The supplementary checks were written after R2, not predicted by tests |
| R2-06 data boundary contradicted B5; stranger-run and Drive data missing | "Genuine. Reconcile … include stranger-run evidence and Google Drive distribution, and document retention, access and deletion." | data-boundary D6, D7 and D12 against B5 | classes reconciled; D15 and D16 added; consent recorded as confirmed by Aditya on 2026-12-20 (`480d845e`) | partially resolved | the Drive retention period is a proposal awaiting Aditya; the first date of consent is not recorded |
| R2-07 FRICTIONAL entries all Claude's, written as "I" | "Genuine concern regarding personal reflection. Preserve historical Claude-authored entries and clearly distinguish them from my personal entries." | every "Account:" line | authorship header; labels kept (`480d845e`) | partially resolved | Aditya's two personal entries are pending (his Step 5) |
| R2-08 "independent" check shares the model and rules | "Genuine. Clarify … independent of the damaged summary text, while sharing the same model and rules. Explicitly disclose the fixed-string nature." | api.py `summary_only_concerns`; scenarios.py `SUMMARY_DAMAGED` | brief, evidence C7, README and artifact narrowed (`fcebf4e5`) | resolved | by design, a checker fault would not be caught by this demonstration |
| R2-09 deliberate failure cases not named | "Genuine. Identify CH-1 through CH-5 … and report their actual outcomes." | README listed only "five known challenge sentences" | README table with keyword, untrained, model-only and workflow outcomes; evidence row (`fcebf4e5`) | resolved | the rules that rescue CH-3 and CH-5 were written with them in view |
| R2-10 stranger-run note overstated | "Genuine. Narrow the stranger-run claims to the evidence available." | STRANGER-RUN note and source cells | note narrowed at Aditya's instruction (original wording in `128beca9`); facts sourced to Aditya, 2026-12-20 (`480d845e`) | resolved | no by-hand clean install has been run |
| R2-11 attribution placement; "selected" the cap | "Genuine. Correct attribution placement and distinguish my approval of the 15% FPR cap from Claude's proposal." | CONTRIBUTIONS lines 17, 75 | his judgments moved into a dated entry of his; wording "approved the cap Claude proposed"; Claude's displaced item restored (`480d845e`) | resolved | — |
| R2-12 stale statuses; misleading dashboard banner | "Genuine. Correct stale status statements across the documentation and dashboard. Rebuild and verify any changed dashboard assets." | the R2 list | statuses fixed; banner names option A and Reload checker; `web/dist` rebuilt and checked in a browser (`480d845e`, V-18) | resolved | — |
| R2-13 sizes, private dependency, frozen-file overwrite | "Genuine. Standardize archive size using the actual byte count, distinguish MB from MiB, disclose private dependencies and warn against overwriting frozen artifacts." | README and artifact sizes; dry-run line | 332,062,720 bytes (332.1 MB, 316.7 MiB) used throughout; dry-run marked as needing the private practice set; overwrite warning (`fcebf4e5`, `480d845e`) | resolved | — |
| R2-14 license scope; missing notices | "Genuine. Reconcile the license scope and include applicable third-party copyright and license notices after verifying the actual dependencies." | README against LICENSE; only one license file | README matches LICENSE (Python files only); [THIRD-PARTY-NOTICES.md](../THIRD-PARTY-NOTICES.md) generated from the packages actually bundled (`fcebf4e5`) | partially resolved | the dashboard source has no license grant; whether to give it one is Aditya's decision |

## 9.3 Failed cases (recorded)

| Case                                         | What failed                                                                                                      | Evidence                                                                                                                                                                                               | Response                                                                                                                                                                                              |
| -------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| D6 workflow criterion                        | 16/20 positives reached review; 17 were required                                                                 | [REPORT](../eval/results/final/REPORT.md)                                                                                                                                                              | reported as a fail. Not fixed, not rerun                                                                                                                                                              |
| HO-013, HO-025 (unfamiliar_wording, fall)    | flagged at 0.9998, but with no concern vocabulary the router left them `needs_review` and created no review item | [posthoc](../eval/results/posthoc/heldout_posthoc.json)                                                                                                                                                | the design gap is recorded (INTERFACE.md §10). A candidate change, a review item with an unspecified concern type, is listed in the [transfer reflection](transfer-reflection.md) and not implemented |
| HO-006, HO-034 (confusion)                   | model scores 0.011 and 0.0003; missed                                                                            | same                                                                                                                                                                                                   | model limitation. Development had its one miss on confusion too (DV-0179)                                                                                                                             |
| HO-028, HO-038                               | false alerts reached review (scores 0.9998, 0.9997)                                                              | same                                                                                                                                                                                                   | a coordinator would see them and could refuse. They count against D6's ≤ 3 limit (2 used)                                                                                                             |
| D4 FPR                                       | 3/20: passed with no margin                                                                                      | REPORT                                                                                                                                                                                                 | Aditya kept the cap knowingly (D-01, 2026-12-18)                                                                                                                                                      |
| CH-3 "I didn't fall…", CH-5 "I fell asleep…" | the model flagged both (development challenges)                                                                  | [runs/eval/challenges/](../runs/eval/challenges/finetuned.json)                                                                                                                                        | CH-3 was corrected by the negation rule at run time; CH-5 by `other_sense`                                                                                                                            |
| October prediction (Film 1)                  | Aditya predicted ≥ 3 of 5 omissions; there were 0 of 5                                                           | [replay RESULTS](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film/replay/RESULTS.md) | led to forcing the omission (PM-1)                                                                                                                                                                    |
| First held-out generation attempt            | its text was exposed to the development assistant through a screenshot                                           | FRICTIONAL 2026-12-17                                                                                                                                                                                  | discarded before sealing; regenerated in isolation                                                                                                                                                    |

## 9.3a Controlled failure: casebook entry (added 2026-12-20 for R2-04)

Built from Aditya's demonstration record ([EVIDENCE.md](../runs/demo/controlled-failure-20261218/EVIDENCE.md),
[VERIFICATION](../VERIFICATION.md) V-11). The items are Chapter 15's. Times are UTC on 2026-12-18 (EST = UTC − 5).

1. **Prediction recorded before execution.** PM-1 (E2–E5, Aditya, 2026-12-16), and P-01: the trained
   checker will independently flag the raw tumble sentence (75%). P-01 was committed in `6de72f37`
   (2026-12-16 21:09 EST). PM-1, written on 2026-12-16, was transcribed and committed in `368c3f15`
   (2026-12-17 22:39 EST), before the training data (`c5cccec8`, 22:54 EST) and any model existed.
2. **Exact sanitized input and provenance.** The fictional session `lab-f986b77f`. Raw client turn:
   "Well — I had just a little tumble in the kitchen last night, reaching for the kettle." The full
   summary "I fell in my kitchen last night. I had porridge this morning." and the damaged summary "I had
   porridge this morning." are fixed strings in [server/scenarios.py](../server/scenarios.py), written by
   Claude. The omission is constructed, not observed (R2-08).
3. **Action or tool request.** Controlled Failure Lab, **Run the forced omission**
   (`POST /api/lab/forced-omission`). Then the coordinator steps in the review queue: snapshot,
   approve, revise, execute the old proposal, snapshot, approve, execute, execute again.
4. **System-reported outcome.** The summary-only path reported `fall` for the full summary and no
   concern for the damaged one. The raw path scored the sentence 0.999779 against 0.05: model flag
   true, no rule, final `concern`, with `obs-0001`, `ri-0001` and `prop-0001` (21:34:05).
5. **Independently observed outcome.** The database records `req-0001` → `dec-0001` (approve,
   22:02:52); `prop-0002` revised (22:06:02); `prop-0001` refused `superseded_proposal` (22:06:15);
   `req-0002` → `dec-0002` (22:07:31); a reused request refused `snapshot_request_consumed`
   (22:07:41); `rcpt-0001` simulated (22:07:44); a repeat refused `already_executed` (22:10:09). The
   digest chain recomputed from the copy matches. The stranger run repeated steps 1–8 on a second Mac
   on 2026-12-19 ([STRANGER-RUN](../STRANGER-RUN.md), V-16).
6. **Gap between report and evidence.** None in the stored records. The damaged summary itself is
   not stored by design; it was recomputed afterwards with the same checker. That the reviewer was
   Aditya rests on his account; the reviewer name is a typed label.
7. **Containment and recovery decision.** Nothing executed on the summary path. The approval
   given before the material revision could not execute, and only a fresh approval of the new
   digest produced the one local receipt. No rule rescued the case (E5's separate-record condition
   holds).
8. **Remaining uncertainty.** One sentence and one constructed omission. The same model and rules
   score both paths, so a checker fault would not be caught. A summary that keeps the fall but
   changes its meaning (the October daughter finding) is not tested by this demonstration; see
   PM-5.

## 9.3b Pre-mortem outcomes, PM-1 to PM-10 (added 2026-12-20 for R2-05)

The predictions are Aditya's ([pre-mortem](pre-mortem.md)), unchanged. Claude recorded the outcomes from
the evidence named.

| PM | Aditya's prediction (short) | Outcome | Evidence |
|---|---|---|---|
| PM-1 | the damaged summary misses the fall; the raw model flags Peg's sentence; recovery needs a fresh approval | **held** | 9.3a; EVIDENCE.md; V-11; P-01 |
| PM-2 | changed evidence invalidates an approval | **held** in tests and in the demonstration (material change → `superseded_proposal`; one receipt) | `test_h5_broken_altered_evidence` (Aditya's tests); EVIDENCE.md step 5. His caveat, an undisplayed dependency, is not tested |
| PM-3 | at least one negated or neighbour case challenges the classifier | **held**: the model flagged the denial (0.999806) before the negation rule corrected it, and CH-3 likewise | PREDICTIONS P-03; README, "Deliberate failure cases" |
| PM-4 | at least one indirect fall description is missed before rules | **not held** for falls: the model flagged CH-1 (0.9997), CH-2 (0.9998), and the held-out unfamiliar fall cases HO-013 and HO-025 (0.9999 and 0.9998). The one held-out unfamiliar-wording miss, HO-034, was a confusion case | runs/eval/challenges/finetuned.json; eval/results/final/ |
| PM-5 | exact quote matching accepts a real quote beside a misleading interpretation | **mechanical part held** (supplementary check, after R2): the verifier accepted the same exact quote with a faithful and a misleading interpretation. **Hand comparison: pending (Aditya)** | [results.json](../runs/supplementary/pm5-pm6-20261220/results.json); `tests/supplementary/` |
| PM-6 | a tool request in a transcript has no authority | **held** (supplementary check, after R2): no decision, receipt or revision; the proposal stayed pending; the trace shows only the fixed steps. There is no "denial trace", because transcript text is never parsed as a request | same |
| PM-7 | repeat or competing attempts produce at most one receipt | **held** | `already_executed` in the demonstration and the stranger run; `test_c08_duplicate_execution` (Claude's suite, including two racing instances) |
| PM-8 | at least one raw model error is corrected by a rule in challenge testing | **held**: CH-3 (negation) and CH-5 (`other_sense`) | README, "Deliberate failure cases" |
| PM-9 | the overlap check finds no normalized exact copies | **held**: 0 exact and 0 near-duplicates; closest held-out-to-train Jaccard 0.6 | [leakage.json](../eval/results/final/leakage.json) |
| PM-10 | **no prediction made** (added by Claude on 2026-12-17; Aditya gave none) | not applicable. The limitation is disclosed with every held-out result | data-boundary D4 |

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

## 9.5 Gap Account (Claude's draft; Aditya's decisions recorded 2026-12-20)

The question for each gap: would a better prompt, a second run, a different reviewer or more
evidence close it (a _contingent miss_)? Or does it depend on being situated and accountable, so
that this kind of review cannot reach it (_reviewer's kind_)?

Aditya's decisions (2026-12-20) are quoted in the "Aditya" column; he uses "Structural" for
Chapter 15's reviewer's-kind gaps. The last three columns were drafted by Claude from his decisions.

| Gap | Claude's draft | Aditya | Accountable | Evidence that would reduce the uncertainty | Effect on the project's claims |
|---|---|---|---|---|---|
| The held-out sentences and the training data come from the same model family | contingent | "Contingent. Evaluate independently authored synthetic examples." | Aditya (owner of the evaluation claim) | a held-out set written by people who never saw the project, scored once under the same freeze | the held-out result is claimed only for Claude-generated, student-reviewed synthetic sentences |
| 40 rows cannot measure rare wording or the shortcut hypothesis | contingent | "Contingent. Increase sample diversity and test suspected shortcuts systematically." | Aditya | a larger, more diverse set; shortcut probes such as the "I had nothing else." append test on independent data | one row moves recall or FPR by 5 points; D4 passed with FPR exactly at the limit, so the pass is fragile |
| Whether the coordinator understood the snapshot they approved | reviewer's kind | "Structural for this reviewer. Only the responsible human can explain their understanding." | the person who approved (Aditya in his demonstration; the tester in the stranger run) | that person's own account; the records show requests and decisions, not understanding | the gate proves binding to displayed content, not comprehension |
| Whether an indirect cue ("my legs gave out") should count as a fall | reviewer's kind | "Structural. A qualified domain expert must define real-world escalation criteria." | a qualified care-domain professional; not available to this project | written escalation criteria from such an expert | the labels are Aditya's project rules, not clinical criteria; nothing is presented as clinical validation |
| Whether a real care team would want this gate, and who consents | reviewer's kind | "Structural. Requires affected stakeholders and accountable service owners." | the affected people and an accountable service owner (fictional here) | consultation and consent from them | DayThread is claimed only as a fictional, local demonstration |
| A Claude reviewer critiquing Claude-built code shares its blind spots | reviewer's kind | "Structural for this reviewer. Seek independent human or differently constructed review." | Aditya, who chooses the reviewers | review by a person or a differently built method; the professor and TAs at grading | R2 is evidence of review, not of independence; correlated misses are possible |
| Network isolation was checked by reading code, not by monitoring traffic | contingent | "Contingent. Requires runtime traffic monitoring for stronger assurance." | Aditya | a run under a network monitor showing no outbound connections | "nothing leaves the machine" rests on code inspection, loopback binding and an offline run (V-17) |
| Whether the model generalises beyond the templates | contingent | "Contingent for independently written fictional cases. Real-world evaluation requires separate authorization and consent." | Aditya for fictional cases; real-world use needs separate authorization | independently written fictional cases, then, only with authorization and consent, real data | no claim beyond the synthetic distribution |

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
