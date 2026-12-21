# Documentation corrections after the independent audit (2026-12-20)

Made by Claude Code at Aditya's instruction: "Correct documentation inconsistencies with an explicit record of any clarification. Replace machine-specific paths with portable paths where appropriate. Do not silently rewrite historical evidence."

**What was not changed:**
- the implementation, prompts, corpus, grades, thresholds, split or signed contract;
- the frozen files: `packet/plan.md`, `packet/pre-mortem.md` and `CONTRACT.md` are in `corpus/FREEZE.json`, so the clarifications that concern them are recorded here only;
- the reviewer report.

**Check after the edits:**
- 67 tests OK;
- `shasum -a 256 -c eval/PROMPT-CONFIG-FREEZE.sha256`: all 25 OK;
- `corpus/verify_corpus.py`: 15/15 frozen files match, 44 sources, 0 failures.

**One slip, caught and undone:** Claude Code first edited `packet/plan.md` (to label one line) and `packet/pre-mortem.md` (to make a link). The corpus freeze check reported both as changed, and both edits were reverted before anything was committed.

## Changes made

| File | Finding | What changed | Why |
|---|---|---|---|
| `README.md` | 4, 5 | "bound to the sha256 of exactly what the operator saw" → "bound to the sha256 of the gate screen text", with a note that the Gate 2 hash does not cover exported sources and caveats | Overstated |
| `README.md` | 10 | "C met every safety threshold" (status line and results) → no safety-relevant event occurred live; the controls rest on offline contract tests | Partly vacuous |
| `README.md` | 8 | "Each finding was checked by hand" → "Claude Code (not a person) read each finding", plus a note on the evaluator priming and the templated plants | Misattributed |
| `README.md` | 9 | The contract tests "written before the code" → Aditya's test list was signed before any code; Claude Code wrote the test code during implementation | Overstated; see `contract-sequencing.md` |
| `README.md` | 7 | Rate figures added beside the count figures | Plan says "rate" |
| `README.md` | 14 | Per-run budgets distinguished from the evaluation-wide ledger | Ledger not used by `productlens run` |
| `README.md` | 15 | Warning above the command table, plus "Overwrites" notes on `suite` and `blind` | Commands overwrite committed evidence |
| `README.md` | 16 | "43 public sources" → 44. "as of 2026-12-19" → 2026-12-20. "Not yet done" points to the checklist. The quick start mentions the course-repo copy and the tested Python version (3.13) | Inconsistent or stale |
| `README.md` | all | New "Independent audit (2026-12-20)" section | Summary with links |
| `evidence/evaluation-results-2026-12-20.md` | 4–8, 10, 11, 18 | Addendum appended, plus a one-line pointer under the title. The original text is unchanged | Historical evidence kept intact |
| `evidence/controlled-failures.md` | 9 | "predicted (Dec 15, before implementation)" → dated December 15 by Aditya himself, first recorded in chat on 2026-12-17 before any implementation file was written | Self-reported date stated as fact |
| `packet/data-boundary.md` | 17 | New section 6 (Claude Code, labelled): omitted data categories, ChatGPT as a recipient, CLI configuration loading recorded as not checked. Sections 1–5 unchanged | Inventory incomplete |
| `packet/action-surface-map.md` | 16 | Note appended: the three "open points for round 3" were answered in `plan.md` §2–3; the section 6 summary table was not separately confirmed by Aditya | Unresolved-looking text |
| `SOURCES.md` | 6, 17 | ChatGPT use (Aditya's words) and the Claude reviewer subagent added under "Software and models" | AI use must be named |
| `eval/GRADING-GUIDE.md` | 16 | The absolute path in the unblinding command → `cd ProductLensAI   # your clone of the repository` | Machine-specific path showing a local username |
| `DECISIONS.md` | 8 | "Each hit was confirmed by hand" kept, with an inline bracketed correction: read by Claude Code, not by a person | Misattributed; corrected visibly, not rewritten |
| `evidence/evaluation-results-2026-12-20.md` (addendum) | 6 | Aditya's own statements from FRICTIONAL added to the blind-grading limits: he could tell the approaches apart, and found the subjective guidelines confusing. "Probably recognisable" became "he could recognise". No grade or result changed | The grader's account confirms the reviewer's separability finding |
| `.gitignore` | 16 | The `eval/blind/.key.json` ignore line removed, with a comment saying it is now committed (351d0a2) | Stale |

## Clarifications recorded here only (frozen or signed files)

- **`packet/plan.md` duplicate numbering (finding 16).** Part B and Part C both use §9–§11.
  - Throughout the evaluation documents, "plan.md §10" means **Part B §10, Pass/fail thresholds**.
  - Part C §10 is "Live model".
- **`packet/plan.md` Part B §11, last line (finding 16).** "The frozen split is also stored as data in ../eval/split.json, committed on 2026-12-15 before any prompt exists." This line was **added by Claude Code**. It is not in Aditya's interview answer (`interview/round-3-raw.md`), although the section is labelled as his text.
- **`packet/pre-mortem.md` header (finding 16).** "audit-note (after the build)" refers to [packet/audit-note.md](../../packet/audit-note.md). It is plain text, not a link, because the file is frozen.
- **`CONTRACT.md` §8 (finding 9).** "the git history: this commit comes before the first file under productlens/" is true of commit order, but commit order does not prove when code was written.
  - The transcript timestamps in [contract-sequencing.md](contract-sequencing.md) show the sign-off (22:03:24Z) came 67 seconds before the first implementation file was written.
  - They also show the test code was written by Claude Code after the implementation began. Aditya's test list was what preceded the code.
- **"Gate document N of 6" and "packet document 9 of 10" (finding 16).** Both are correct, and they count different things.
  - There are 6 gate documents, written before implementation: brief, data boundary, action-surface map, plan, gates, pre-mortem.
  - There are 10 packet documents in the rubric: those 6, plus evidence, artifact, audit note and transfer reflection.
