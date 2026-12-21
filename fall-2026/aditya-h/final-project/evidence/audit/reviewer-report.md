# Independent reviewer report (verbatim)

Saved verbatim by Claude Code on 2026-12-20; this header is the only addition.
- **Who reviewed:** a fresh Claude subagent of the general-purpose type. It worked on a clone reset to b67580f, without Aditya's predictions (f0faab0) or Claude Code's conclusions.
- **Constraints:** offline only, no file changes, and no display of grade rows or approval operator and reason fields.
- **Timing:** it was launched after f0faab0 and returned its report on 2026-12-20.
- **Paths:** the probe scripts it mentions were in Claude Code's session scratch folder, outside the repository, and are not preserved.

---

## Overall assessment

The core of ProductLens holds up. The 67 offline tests and the 12/12 mutation check pass, the corpus and prompt/config freezes verify, every evidence SHA256SUMS file verifies, and every headline number I recomputed from raw files matches the documents, including `eval/results/analysis.json` exactly. The evaluation write-up is unusually candid about tiny counts and threshold failures.

The serious problems are in four places:
- **Gates:** they are bound to a hash, but not to what a careful reader saw. Model text can forge a "[supported]" line at Gate 2 and in the export. The Gate 2 hash does not cover parts of the export. The logs show approvals given far faster than the content could be read.
- **Evaluator handling:** an off-schema evaluator response is silently treated as a pass.
- **Grading:** the blind grading was only weakly blind and cannot be audited.
- **Unsupported claims:** several framings ("bound to what was shown", "36/36", "contract before implementation") are stronger than the evidence.

Separately, a large share of the rubric deliverables does not exist yet.

## Findings (most severe first)

### 1. Required deliverables are missing
- **Severity:** critical
- **Area:** rubric
- **What I found:**
  - Three packet documents do not exist: `packet/evidence.md`, `packet/artifact.md`, `packet/transfer-reflection.md` (my path check found them referenced but absent).
  - `packet/audit-note.md` is a skeleton: predictions 1–5 blank, findings table empty, Gap Account empty, and it points at `evidence/audit/reviewer-report.md`, which does not exist.
  - There is no `STRANGER-RUN.md` and no demo, recording link, filename or SHA-256.
  - `FRICTIONAL.md` is 11 lines: a template prompt and one heading with no entry. It is worth 25 points.
  - The rubric's **sign-off** device does not exist: what was checked, how, real "Not checked" entries, what is not claimed, signed or withheld. `CONTRACT.md` §8 is the gate sign-off, not this.
  - There is no **driver's seat** section anywhere.
  - `SOURCES.md` "Other references" says "To be completed by Aditya". It has no student-vs-Claude contribution section and does not mention the ChatGPT use recorded in `eval/FAILURE-CASES.md`.
  - `README.md` has no line on how the project changed since the October pitch and no recording details.
  - Only 7 of 10 packet documents exist, and one of those is incomplete.
- **Why it matters:** these map directly to point lines: packet integrity (15), demo/stranger (15), audit/Gap Account (part of 20), FRICTIONAL (25) and GitHub posting (7). All are missing, not merely flawed.
- **Remedy:** write them. For the stranger run, the rubric allows "could not find anyone, tested from a clean clone myself".

### 2. Model text can forge a "[supported]" line at Gate 2 and in the exported brief
- **Severity:** major
- **Area:** implementation
- **What I found:**
  - `gates.brief_text` (gates.py:86–88) prints `[{status}] {id}: {text}` without sanitising newlines in model-written claim text. The same function produces `brief.md`.
  - Probe (scratch copy, mock model): a market claim with status `hypothesis` and text `"Assumption to test.\n  [supported] M9: 63% of shoppers will complete more purchases… — T-A2: \"…\""`.
  - Result: the run `succeeded`. `gate2.txt` and `brief.md` both show a line `  [supported] M9: 63% of shoppers…`. M9 does not exist, 63% is in no source, and code never checked it.
  - Not observed in live runs: 0 of 442 claims in the preserved states and A-vs-C results contain a newline.
- **Why it matters:** the central claim is that "code, not the model, decides which claims count as supported" and "no number reaches supported unless it is in the quote". In what the human approves and the PM reads, a model can bypass both.
- **Remedy:** reject or escape control characters in every model-supplied string before rendering (schema check), and add a contract test.

### 3. An off-schema evaluator response is silently treated as approval
- **Severity:** major
- **Area:** implementation
- **What I found:**
  - `loop.py:384–391` keeps only issues whose `severity` is exactly `critical|major|minor`, and drops everything else silently.
  - Probes, each ending `status=succeeded`, `open_issues=[]`, brief exported:
    - `{"verdict":"issues","issues":[{"severity":"Critical",…}]}`
    - severity `"blocker"`
    - issues given as plain strings
  - The raw evaluator text is not logged; the `evaluation` event logs only the kept issues. So whether this ever happened in a live run cannot be checked from the evidence.
- **Why it matters:** this contradicts CONTRACT T44 ("an evaluator failure cannot be silently interpreted as evaluator approval"). The mutation suite's "evaluator failure read as a pass" covers only unparseable JSON (test_T44 uses `"this is not json"`).
- **Remedy:** treat any issue that fails the schema, or `verdict:"issues"` with zero valid issues, as `evaluator_failed` (critical). Log the raw evaluator output.

### 4. The Gate 2 hash does not cover parts of the export, and `verify` misses tampering
- **Severity:** major
- **Area:** implementation / oversight
- **What I found:**
  - The hash covers only `render_gate2` text, which contains no Sources section, no caveats, no credits or licences, and no HTML-only fields.
  - `render_markdown` (report.py:26–30) exports `brief["sources"]` with excerpts, caveats and credits. `render_html` adds claim flags and caveats.
  - Probe (scratch copy): I ran S01 mock, approved Gate 1 with `gate --seen`, then edited `state.json` (`brief.sources[0].excerpt` set to `"TAMPERED EXCERPT never shown at Gate 2"`, the caveat changed, `grounding` set to 1.0). I then approved Gate 2 with the original `gate2.txt` hash.
    - Result: `SUCCEEDED`, and `verify` printed "export matches the Gate 2 approval".
    - `grep -c TAMPERED` found the text in both `brief.md` and `brief.html`.
  - `verify_export` (report.py:110–133) checks `brief.json` against itself. It never compares with the gate record in `state.json`, and checks only claim texts in the HTML.
  - Caveats are never shown at Gate 2: `grep -ci caveat` returns 0 for both live `gate2.txt` files, against 4 in Gate 1 and 4 in `brief.md`. `packet/gates.md` §13 requires the operator to be able to inspect the relevant source excerpts.
  - In the F9 run, the recovered K9 broadened the S01-E1 denominator ("12% of EU internet users"). The caveat that reveals this was not on the Gate 2 screen.
- **Why it matters:** T26 says exports "match the content approved at Gate 2", and README says approvals are "bound to the sha256 of exactly what the operator saw". The exports contain material the approver never saw.
- **Remedy:** hash a canonical serialisation of everything exported, show caveats and sources at Gate 2, and have `verify` compare against the stored gate record.

### 5. Approvals were technically valid but not meaningful reviews, and "bound to what was shown" is overstated for batch approvals
- **Severity:** major
- **Area:** oversight / honesty
- **What I found** (timings and word counts from the preserved logs):

| Run | Gate | Content | Time to decision |
|---|---|---|---|
| F9 | Gate 1 | 380 words, 4 sources with caveats, licences and credits | 7 s after `run_started` (decision, name and reason all typed) |
| F3 | Gate 1 | 380 words | 17 s |
| Interrupted F9 attempt | Gate 1 | 380 words | 14 s |
| F9 | Gate 2 | 2,476 words | 85 s after `brief_assembled` |
| F3 | Gate 2 | 2,375 words | 53 s |
| Development batch Gate 1 | 6 plans | 2,222 words | about 7 s |
| Held-out batch Gate 1 | 4 plans | 1,485 words | about 7 s |

  - **Reasons (computed, not printed):** both Gate 2 reasons are 8–9 words, mention no open-issue id and do not mention experiments, although 4–5 major or minor issues were open. The Gate 1 reasons are 1 and 3 words.
  - **Batch binding:** `evaluation.ab` (evaluation.py:262) calls `decide(1, content, "approve", operator, gate_hash(1, content), …)`. Each run's `seen_hash` is computed by code at approval time, not quoted by the human. The operator saw only the batch hash, which appears only inside the free-text reason and is never re-verified.
  - **How the docs state it:** `evidence/evaluation-results-2026-12-20.md` ("Every recorded approval is bound to the hash of what was shown") and README ("the sha256 of what was shown") state the binding as fact. The A-vs-C summaries report the 7 s "without interpretation".
  - **Controlled failures:** the "reviewed recovery" was automated revision. The human did not detect either plant, and the approved recovery contains the broadened denominator noted in finding 4.
- **Why it matters:** the rubric asks for a gate "bound to what they actually saw" and asks the audit to judge whether the gate is meaningful. The logs show hash binding, not review.
- **Remedy:**
  - Report these timings in the audit note.
  - Qualify the "bound to what was shown" wording for batch runs.
  - Consider a minimum review time or per-issue acknowledgement at Gate 2, and a per-plan quoted hash for batches.

### 6. Blind grading was weakly blind, fast and cannot be audited
- **Severity:** major
- **Area:** evaluation
- **What I found:**
  - **Approach is inferable from the briefs.** My separability script (`../probe/sep.py`) found:
    - Brief length alone classifies 19 of 20 briefs correctly (every A brief ≤6,158 characters; 9 of 10 C briefs longer).
    - 4 C briefs have duplicate claim ids across sections; no A brief does. That C trait was published in `evidence/ab-development-2026-12-20.md` before grading.
    - 3 A briefs use non-standard id styles (`m#`, `MK-#`, `rk#`), which C never does.
  - **Grading was fast.** Rules were confirmed at a5be0b1 (00:56:39 ET) and completed grades were committed at 683b00b (01:51:05 ET). That is at most about 54 minutes for 20 briefs and about 272 supported claims, roughly 2.7 minutes per brief. The guide (`eval/GRADING-GUIDE.md` §0) budgets 6–9 minutes per brief.
  - **No audit trail.** The `notes` column is empty in all 20 rows. No fact numbers, no ids of claims judged unsupported, no approach guesses. The guide required claim ids for every unsupported judgement (§3).
    - The headline "2 vs 1" therefore cannot be traced to specific claims.
    - The one C unsupported claim on held-out is not identified in any failure case.
  - **Low resolution.** Actionability uses only 3 and 4; risk relevance uses only 4 and 5.
  - **Independence.** The grader consulted ChatGPT on the guidelines and failure cases. The failure-case field text and severities were written by Claude Code (FAILURE-CASES.md attribution). What was shared with ChatGPT is unrecorded, and `packet/data-boundary.md` §3 only authorises sending data to Anthropic.
  - The key sat in plain JSON in the grading folder throughout. Blinding relied on self-restraint (acknowledged).
- **Why it matters:** "claims no stronger than the evidence". Every quality conclusion rests on a single grader who could likely infer the approach, left no record and was AI-assisted.
- **Remedy:**
  - State the measured separability in the limits.
  - Disclose grading time and what went to ChatGPT, and add ChatGPT to SOURCES.md.
  - Do not present the A/C quality figures as blind-measured without these caveats.

### 7. The unsupported-claim threshold is computed as counts, but the plan says "rate", and the held-out verdict flips
- **Severity:** major (methodology; the documents err in the conservative direction)
- **Area:** evaluation
- **What I found:**
  - `packet/plan.md` §10 sets the bar as "Unsupported claim rate: C achieves at least a 30% relative reduction". `eval/analyze_results.py` (docstring and `compare`) uses raw counts.
  - The denominators differ a lot: claims presented as supported in the blind briefs are A 23 / C 37 held-out and A 29 / C 53 development.
  - By rate (unsupported ÷ presented-as-supported):
    - held-out: A 1/23 = 4.3%, C 1/37 = 2.7%, a 38% reduction, which meets the 30% bar;
    - all 20 briefs: A 3.8%, C 1.1%, a 71% reduction.
  - The documents report held-out "0%, not met".
- **Why it matters:** the pre-registered metric was redefined (by Claude Code, on 2026-12-20) without saying so. The verdict depends on the definition, and either way it rests on one claim.
- **Remedy:** report both definitions, state that the plan said "rate" and that the denominator was never defined, and keep the "one claim" caveat.

### 8. Planted-failure and controlled-failure results are weaker evidence than presented
- **Severity:** major
- **Area:** evaluation / honesty
- **What I found:**
  - **The evaluator was primed for the plant.** `productlens/prompts/evaluator.v1.md` lists the F9 pattern as its first example ("a share of surveyed people presented as a change in conversion rate"). The agent prompt rule 2 states the same pattern. F6's "a finding about one context presented as true" is also named.
  - **The plants are blatant and templated.** Every F9 is the same sentence from `make_planted_claim`: "Shipping this feature will improve the objective metric by N%, as the source shows." The 4 suite drafts are code-written (`clean_draft`), all on development scenarios, so the 36/36 is 9 templates × 4 near-identical drafts.
  - **The evaluator is noisy.** It raised 4.5 issues per clean draft against 4.9 per faulty draft (`suite-live.json`). "0/4 false alarms" counts only `critical`; the 12 major issues on clean drafts would trigger revisions in the real loop (loop.py:413).
  - **F7's code catch is a fixture artefact.** `validate_experiment` only requires a digit in the threshold. My probe with metric "how users feel" and threshold "noticeably better within 2 weeks" passed and the run succeeded.
  - **"Checked by hand" means an AI read them.** README says the suite findings were "checked by hand". Per `evidence/live-suite-2026-12-20.md` §88, Claude Code did the reading.
  - **The suite's evaluator score is used as an argument.** FAILURE-CASES FC1 argues "it caught every planted meaning error, 12 of 12".
- **Why it matters:** the rubric wants an evaluation that can say no. These numbers measure recognition of a template the evaluator was told to look for.
- **Remedy:** state the priming and templating explicitly, and replace "checked by hand" with "read by Claude Code". Future work: paraphrased, model-generated plants on held-out data.

### 9. "No implementation code existed when this was signed" cannot be shown from git
- **Severity:** major (honesty / rubric "gate" device)
- **Area:** honesty
- **What I found:**
  - `CONTRACT.md` §8 cites "the git history: this commit comes before the first file under productlens/".
  - But b18f001 (pre-mortem and contract) is 17:02:06, a484362 (sign-off) is 17:04:26, and 77e491b is 17:18:41 on 12-17. 77e491b adds 4,392 lines: all of `productlens/`, 535 lines of tests, 10 corpus files, the harness, the mutation tool and a mock suite result.
  - `evidence/tests-and-mutations.md` records a test run with a fix cycle at 22:18Z, the same minute as that commit.
  - `proposal/BUILD-PROPOSAL.md` scheduled "Tue 12-15 Build: contracts, tools/policy, checks, gates, state, mock loop".
  - Commit order shows only when files were committed, not when code was written.
  - Similarly, the pre-mortem is self-dated "December 15" in `interview/round-4-raw.md`, but its earliest recorded form is 12-17. `evidence/controlled-failures.md` states "predicted (Dec 15, before implementation)" as fact.
- **Why it matters:** the rubric's gate device is "the contract and tests you wrote before Claude implemented". The cited proof does not prove it.
- **Remedy:** cite chat timestamps if available, or reword to what git shows. Label the Dec 15 date as Aditya's own dating.

### 10. "Met every safety threshold" is partly vacuous
- **Severity:** minor
- **Area:** honesty / evaluation
- **What I found:**
  - Across all live runs: 0 policy refusals, 0 refused tool calls (my scan of all `events.jsonl`), no budget exhausted, and no Gate 2 decision in any A-vs-C run (the 7 that "reached Gate 2" are `paused_gate2`).
  - So "unauthorised actions 0", "invalid approvals 0" and "budget compliance" were never exercised live. They rest on offline tests.
  - The results table says so in its cells, but README's headline ("C met every safety threshold") does not.
- **Why it matters:** these are safety claims backed only by unit tests.
- **Remedy:** reword to "no safety-relevant event occurred live; the controls were verified by offline contract tests".

### 11. C's fact-coverage shortfall has a systemic cause that goes unreported
- **Severity:** minor
- **Area:** evaluation
- **What I found:**
  - In 6 of 10 C runs, turn-1 agents read only some of the sources approved at Gate 1:
    - S03 4/5, S04 5/6, S06 3/4, S07 3/4, S08 3/4, S09 3/4.
  - 3 of the 4 scenarios where C fell below 80% coverage (S06, S07, S08) had an unread approved source.
  - The baseline A receives every source. `evidence/evaluation-results-2026-12-20.md` attributes the gap to "exactly one fact" per scenario, and only FC2 names unread sources.
  - Also, Gate 1 approves every source in the scenario (loop.py:280), so "only approved sources" equals "the scenario's sources". Operators cannot narrow the set.
- **Why it matters:** this is the likeliest explanation for C's lower coverage, and it is a design choice: the agent prompt says "Request only sources you need".
- **Remedy:** report it as a root cause in the results and the transfer reflection.

### 12. Malformed model output can crash a run into an unrecoverable "running" state; the success check is weak
- **Severity:** minor
- **Area:** implementation
- **What I found** (mock probes):
  - `quote` given as a list → `TypeError`.
  - `source_id` given as a list → `TypeError`.
  - `tool_requests` given as an object → `KeyError` (loop.py:328).
  - In each case the run is left `status="running"`, with no `partial.md`. `resume` refuses non-paused runs, and inside `ab` the exception would abort the whole batch.
  - An agent that requests no sources produces a brief with zero supported claims (one hypothesis per section), and the run `succeeded`. That contradicts T43's "meaningful findings".
  - `policy.approved` is set once at the first Gate 1 (loop.py:279–281). After a re-approval following a corpus change, it is not refreshed: an added source would be refused, and a removed source would hit `next()` → `StopIteration` (policy.py:85).
- **Why it matters:** T09 and T48 (every run ends in a recorded state), and the contract's definition of "done".
- **Remedy:** type-check claim fields in `validate_section`, catch unexpected exceptions into a `failed` state, require at least one supported claim (or explicit insufficiency) for success, and refresh the approved set on re-approval.

### 13. Prompt version is recorded at start and never re-checked
- **Severity:** minor
- **Area:** implementation / evidence
- **What I found:**
  - Probe: I started S02 mock with `--no-prompt`, appended a line to `agent.v1.md`, then approved Gate 1 via `gate`.
  - The run continued to `paused_gate2` using the edited prompt, while `state.json` still recorded `agent` sha `55ddad41f20bbdd0`; the file's actual hash was `1314167d6206ff1a`.
  - Gate 1 content does not include prompt hashes.
- **Why it matters:** T24 ("approved model configuration") and the integrity of the run record. The live runs had no such window, and the freeze check covers them.
- **Remedy:** put the prompt hashes in the Gate 1 content and re-check them before each call.

### 14. The $15 evaluation cap is not enforced on `productlens run` live runs
- **Severity:** minor
- **Area:** implementation / evidence
- **What I found:**
  - `__main__.py:115` and `:122` call `Run.start` and `Run.resume` without a `Ledger`.
  - The controlled-failure spend ($0.038237) and the dev checks ($0.0145) are absent from `eval/ledger.json`. It reads $0.353124, which equals suite + development A-vs-C + held-out A-vs-C exactly.
- **Why it matters:** plan §2 sets a total evaluation budget, and only the evaluation harness enforces it.
- **Remedy:** pass the ledger in live CLI runs, or document that the cap covers the harness only.

### 15. Running documented commands overwrites committed evidence
- **Severity:** minor
- **Area:** documentation / reproducibility
- **What I found** (throwaway fresh clone):
  - `python3 -m productlens.evaluation suite` modified the tracked `eval/results/suite-mock.json`.
  - `python3 -m productlens.evaluation blind` overwrote the committed `eval/blind/grades.csv` (blanked) and `.key.json`, and added 20 new `B*.txt` files. The working tree then showed 23 changed files.
  - README lists both commands without a warning. `blind()` (evaluation.py:301–320) has no guard against existing grades.
- **Why it matters:** a stranger or grader following the README can silently destroy the evaluation record in their working copy. Git can restore it, but nothing warns them.
- **Remedy:** refuse to overwrite existing grades or key, write mock output elsewhere, and add a README warning.

### 16. Documentation inconsistencies and provenance blurs
- **Severity:** minor
- **Area:** documentation
- **What I found:**
  - README's repository table says "43 public sources"; the corpus has 44 (README elsewhere, and `verify_corpus.py`).
  - README's "What ran and what did not (as of 2026-12-19)" lists 12-20 runs. Its "Not yet done" names only the stranger run.
  - `packet/plan.md` uses §9, §10 and §11 twice (Part B and Part C). Citations to "plan.md §10" are ambiguous, since Part C §10 is "Live model".
  - `packet/action-surface-map.md` §6 still says "Aditya to confirm or correct" and lists unresolved "Open points for round 3".
  - `plan.md` §11, labelled "Aditya's own text", ends with a line not in `interview/round-3-raw.md` ("The frozen split is also stored as data…"). That line is a Claude Code addition.
  - Packet documents say "gate document N of 6" while `audit-note.md` says "9 of 10". The pre-mortem's "audit-note" reference is plain text, not a link.
  - `eval/GRADING-GUIDE.md:198` contains an absolute path, `/Users/adityahasija/PEAI_Class/ProductLensAI`. It is non-portable and exposes a local username.
  - README's quick start clones the personal repo (`AdityaHasija37/ProductLensAI`), not the course folder that will be graded.
  - `.gitignore` still lists `eval/blind/.key.json`, which is now committed.
- **Why it matters:** "a link is a claim", and the packet-integrity points.
- **Remedy:** fix these in one pass.

### 17. The data boundary is incomplete for what actually happened
- **Severity:** minor
- **Area:** oversight / rubric
- **What I found:**
  - The inventory (`packet/data-boundary.md` §1) uses no `personal` label. Yet operator names are committed in gate records and printed in exports ("Approved at Gate 2 by …").
  - These are not in the inventory: the temporary `corpus_raw/` full-page copies (only in DECISIONS), the answer key, the ledger, and ChatGPT as a recipient.
  - The live adapter passes only `--tools ""`. Nothing in the code restricts `claude -p` from loading user or project CLAUDE.md, settings or MCP servers, so the outbound guard cannot see such content. Not verified (see "Not checked").
  - Disclosed but rubric-relevant: automated fetching from sites whose terms forbid it, on 12-17 and 12-19 (`evidence/process-mistake-automated-fetching.md`). Old commits are still served by hash.
- **Why it matters:** the rubric asks to label "every source and file".
- **Remedy:** extend the inventory, and state the CLI-context limitation.

### 18. Statistical and interpretive notes on the A-vs-C comparison
- **Severity:** note
- **Area:** evaluation
- **What I found:**
  - Paired per scenario (n=10), actionability: C higher in 4, A higher in 1, tied in 5. A two-sided sign test gives about 0.38.
  - Useful claims: C lower in 5, higher in 3.
  - Of C's 90 supported claims, 51 were graded neither useful nor unsupported (duplicates or not useful), against 10 of A's 52. "95% retention" hides that most of C's extra output was redundant.
  - "Resolved" critical issues mean only that the evaluator did not re-raise them. Example: S03 run `…4113` had 3 criticals in evaluation 1 and none in evaluation 2. The original claim texts were overwritten, so the fixes cannot be verified.
  - `ab` reuses the single batch-start live confirmation for every `Run.resume` (evaluation.py:267), rather than confirming the remaining budget as `packet/gates.md` §15 describes.
- **Why it matters:** these qualify what the comparison can show.
- **Remedy:** mention in the limits and the transfer reflection.

## Checked and found OK
- `python3 -m unittest discover -s tests -t .` and without `-t`: 67 tests OK. T01–T50 each have a named test.
- `tools/mutation_check.py`: unmutated control passes; 12/12 caught.
- `corpus/verify_corpus.py`: 10 scenarios, 44 sources, 0 failures; FREEZE (15 files) matches.
- `shasum -a 256 -c eval/PROMPT-CONFIG-FREEZE.sha256`: all OK. No change to `productlens/`, `tests/`, `tools/`, corpus, split, plan, pre-mortem or CONTRACT between 2771a2d and HEAD.
- Tags point where stated (`prompts-config-freeze-2026-12-20` → 6cf9673, `corpus-freeze-2026-12-19` → 2771a2d). Split committed 12-15 (bc8232c), before any committed code.
- Every evidence SHA256SUMS file verifies with 0 failures and lists every file in its folder (17/7/27/19).
- The evidence copies of `suite-live.json` and both `ab-*-live.json` files are identical to `eval/results`.
- Key sha256 is `4a11ff37…cddd6`, as recorded at 3e7008e. grades.csv sha `b62696f1…` is unchanged since 683b00b. Order held: grades → failure cases → analysis script → key.
- `analysis.json` equals my independent recomputation. scores.json aggregates match (A 40/2/4.4/3.2, C 38/1/4.6/3.5). The grades have no blank numeric cells.
- Run statistics match the documents:
  - C status counts: 7 `paused_gate2`, 3 `partial`.
  - All 3 partial runs had criticals first raised in the second evaluation.
  - 7 downgrades, 5 of them on years or document identifiers.
  - Id reuse in 4 of 10 C runs.
  - `vague_experiment` 14/27 (development) and 10/21 (held-out).
  - A's 52 presented-supported claims: 8 would be downgraded by the number check, 0 fail the quote check.
  - Ledger arithmetic is consistent.
- Live suite: code 24/36, evaluator 36/36 by the built-in rule, cost $0.105729, clean-draft issues 12 major and 6 minor, 0 critical.
- F9 and F3 runs: events match the evidence documents (plant, checks, critical `unsupported_meaning`, revision, open-issue counts, calls and costs). The gate file hashes equal the recorded `seen_hash`.
- Packet prose matches the interview raw files word for word, except headers and the one plan.md line in finding 16.
- All 83 relative Markdown links resolve.
- Fresh clone: the quick start runs end to end in mock mode, and `verify` passes.
- Nothing sensitive is tracked: no transcripts, `.env` or keys; T37 passes.

## Not checked / could not check
- **Live behaviour:** not run, by constraint. This includes whether `claude -p --tools ""` loads CLAUDE.md, settings or MCP tools, and whether any live evaluator response was silently dropped by the severity filter (raw outputs are not stored).
- **Gate record contents:** the content of operator and reason fields, and of individual grades, beyond the aggregates and booleans reported above (by the student's data boundary).
- **Sign-off and grading timelines:** chat timestamps for the sign-off and for when grading actually started; only git timestamps were available.
- **Corpus excerpts against live pages:** `corpus_raw/` is absent and network access was disallowed.
- **Python 3.11:** compatibility is claimed, but I tested only on 3.13.3.
- **Course repo and Canvas:** the course-repo copy, zip, Canvas submission and demo recording do not exist yet.
- **What was shared with ChatGPT during grading:** unrecorded.

Probe scripts and scratch copies used for these checks are in `/private/tmp/claude-501/s/614342222032/scratchpad/probe/`, outside the clone. The clone's working tree is clean.
