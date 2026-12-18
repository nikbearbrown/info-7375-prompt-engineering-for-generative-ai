# Frictional self-audit responses

- **Earlier audit (review 1):** 2026-12-18 21:04 UTC, run by Claude (Opus 5.5).
  - Tool: Frictional 0.2.0 at `ad1df6f`, student mode, deadline `2026-12-20T23:59:00-05:00`.
  - Snapshot: a clean clone of this folder at commit `34f22724`. That excludes `node_modules`, the
    model weights and the local database.
  - The report validated against the tool's schema. It is kept privately and not published, per
    the tool's guidance.
- **Rechecks (not the final review):** the same command at `9ccbfbb2` and at `5635241a`. Two next steps remain, both Aditya's: the CONTRIBUTIONS "can explain / remains unclear" field and the "Prediction held" marks.
- **Final submitted revision:** not yet. The final self-audit runs on the submission commit, after
  the held-out evaluation and the remaining packet documents.
- **Who answers what:**
  - Claude made the documentation and code changes below and labelled them.
  - Design rationales that are Aditya's decisions stay **open** until he writes them.
  - The tool's findings use the IDs T-xx. Questions raised by reading the code and evidence use
    D-xx (design) and V-xx (verification).

| Question and locator | Response | Decision or change and why | Evidence / recheck |
|---|---|---|---|
| **T-01** CONTRIBUTIONS.md has a blank template field (contributions-log, 6 of 7 filled) | Open, Aditya's | The blank field is "What I can explain / what remains unclear (Aditya)". It is Aditya's own account, and Claude does not write it. | Recheck at the final audit. |
| **T-02** PREDICTIONS.md: after-run notes 0 of 3 (prediction-log) | Partly addressed | Claude recorded the observed results for P-01 and P-03 from run output, labelled as Claude's. The outcome marks ("held: yes / partly / no") and reflections are Aditya's and stay pending. P-02 waits for the held-out run. | [PREDICTIONS.md](PREDICTIONS.md) After blocks, each under its Before block with the template labels; [VERIFICATION.md](VERIFICATION.md) V-09. Recheck at `5635241a`: the after-run gap is gone. The remaining step is the "Prediction held" marks, which are Aditya's. |
| **T-03** README has no recognised Install or Usage sections (readme-completeness: no heading cues) | Fixed | README rewritten for a stranger. Headings: Purpose: what it is; Language and toolchain; Install; The trained model; Usage; Tests; Data and evaluation; What ran and what did not; Stack note; License and sources; AI use. | [README.md](README.md). Recheck at `9ccbfbb2`: the install, usage, test, license and AI-use cues are recognised. At `5635241a`, the README is no longer listed as a next step. |
| **D-01** The threshold sits at the lowest grid value (0.05), with development FPR exactly at the cap (24/160) ([run.json](runs/training/20261218T193357Z/run.json)). With no margin on development, a held-out set of 20 negatives may exceed 3 false positives. Why a cap of 0.15 rather than a stricter one, such as 0.10, that would leave a margin? | Open, Aditya's rationale | Facts for the decision, from the shortcut diagnostics: 19 of the 24 development false positives score at or above 0.9. So no threshold on this grid removes them without losing recall: at 0.5, 20 false positives remain. The cap was approved and the run is final; retraining is out of scope. | [runs/eval/dev/shortcut_diagnostics.json](runs/eval/dev/shortcut_diagnostics.json), section `score_saturation`; [packet/gates.md](packet/gates.md) selection-rule row. |
| **D-02** The rules suppress false flags at run time, but D4 judges the model alone, before rule corrections. On development data the rules remove all 24 false positives. The rules were written with the templates in view, though. What will show whether they generalise? | Open, claim narrowed | Development data cannot answer this. The dashboard and README label the after-rules count "not evidence". The held-out run reports the model alone for D4. Whether it should also report the rules' effect, as a separate and clearly labelled number, is Aditya's call before the freeze. | [README.md](README.md) evaluation section; the Evaluation view, diagnostics section 6. |
| **V-01** Does the fine-tuned model rely on template wording? | Addressed, claim narrowed | Development-only probes. Removing a disclosed phrase from positives changed nothing (16 → 16, 8 → 8). Appending "I had nothing else." to 96 correctly cleared negatives from other topics flagged 36 of them, and "That was long after the dose was due." flagged 16 of 100. Fall-history and "pill box" negatives are confidently flagged. This is consistent with shortcut learning. It is reported as a limitation, and the held-out set is the real test. | [eval/diagnose_shortcuts.py](eval/diagnose_shortcuts.py), [runs/eval/dev/shortcut_diagnostics.json](runs/eval/dev/shortcut_diagnostics.json). |
| **V-02** A fresh clone has no model, because weights are not in Git. Can a reviewer reproduce the checker? | Fixed (documentation); one decision open | README now says how to train (`--max-dev-fpr 0.15`), how long the recorded run took and that MPS runs may differ in the last decimals. It also names the recorded run as the official one. Whether the weights travel in the Canvas ZIP is Aditya's decision: they are 328 MB, and the brief says to leave out caches. | [README.md](README.md), "The trained model (not in Git)". |
| **V-03** The course validator flags the React dashboard as non-Python | Addressed with rationale | The brief allows any language, while the contributor guide and its validator do not, and the instructor has not settled the question. Aditya kept React. The validator was not edited or bypassed, and a Python-only fallback is described but not built. | [docs/validator-conflict.md](docs/validator-conflict.md). |
| **V-04** After a rebuild, could a browser pair a cached `index.html` with a deleted bundle and show a blank page? Found in the browser walkthrough on 2026-12-18. | Fixed and rechecked | The server now sends `Cache-Control: no-cache` for the page; hashed assets are unaffected. Rechecked with `curl -D -`: `cache-control: no-cache`. | [server/app.py](server/app.py), commit `34f22724`. |

## Not checked by this audit

- Whether the tests are good. The tool counts test files; it does not read them.
- Whether FRICTIONAL.md entries are specific rather than vague. The tool counts rubric rows filled
  (15 of 15 for every row); judging quality is the reader's job.
- Running the project in a container (`--run`). Not used.
