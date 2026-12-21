# FRICTIONAL — DayThread final project

**Authorship (added 2026-12-20, R2-07).** Every entry below, up to 2026-12-20, was written by Claude
(Opus 5.5) in the development session. In those entries the template's first-person prompts ("I tried",
"What I did (my response)", "What I understand now") mean **Claude**, not Aditya. Aditya's decisions
appear in them only as dated quotations. The field labels are kept so the Frictional tool can read the
log.

There are two kinds of entry, both kept:
- **Historical development record:** the entries dated 2026-12-16 to 2026-12-19, written by Claude as
  the work happened. They are evidence of how the project evolved and were not rewritten.
- **Aditya's retrospective entries:** the two entries dated 2026-12-20 at the end, headed
  "(Aditya's account; retrospective)". The first-person text is his. Claude placed it into the template
  fields, adding only what is marked "[Claude: …]" or "Written by Claude for attribution". Aditya
  reviewed both entries and committed them on 2026-12-20 (`4ee34e54`).

Dated log, kept as the work happens. Entries use the course template prompts
([prerequisites/frictional.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/prerequisites/frictional.md)). Each entry says whose account
it is. **Claude's observations** are what Claude (Opus 5.5, in Claude Code) did and saw. **Aditya's
account** is written by Aditya or quoted from him with the date. Retrospective entries are labelled.
Earlier logs: [Film 1](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film/FRICTIONAL.md) · [Film 2](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film-2/FRICTIONAL.md).

The template's "What I did:" prompt is written here as "What I did (my response):". The Frictional
tool's parser counts a response only under labels containing "my response", "did next" or "what I
changed" (`course_evidence.py`, Frictional @ ad1df6f). The wording is otherwise the template's.

External revisions in this log. Two identifiers here are not commits of this folder, so a history check
run on `fall-2026/aditya-r/final-project` does not find them. The course base is
`5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c`, the commit of the course repository's `origin/main`
(2026-12-16 14:20 −05:00) from which branch `aditya-r/final-project` starts
([course repository at that commit](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/tree/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c)). Links from this folder to the earlier
films and to course pages are pinned to it. The Frictional revision is
`ad1df6f110f1aa4a0853dd769cd9fefd281c1be4` (version 0.2.0), a commit of the separate Frictional
repository, used only as an external review tool ([nikbearbrown/frictional at that commit](https://github.com/nikbearbrown/frictional/tree/ad1df6f110f1aa4a0853dd769cd9fefd281c1be4)).
Every other hash in this log is a commit on branch `aditya-r/final-project`. That branch has
not been pushed yet, so those commits resolve only in a clone that has the branch.

---

## 2026-12-16 — Where the project stands after two films (retrospective, written 2026-12-16 from the saved records)

**Date and what I was working on:** 2026-12-16 (retrospective, written 2026-12-16) — summary of the October and November records, written before any final-project code. Account: Claude's reading of the saved records; Aditya has not reviewed this entry yet.

**I tried / expected:** In October Aditya predicted a summary told to focus on mood, meals and activities would drop Peg's "just a little tumble" in at least 3 of 5 trials ([PRE-RUN.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film/replay/PRE-RUN.md), written before the run).

**What happened:** It dropped it in 0 of 5. All 10 summaries kept the fall, and 9 of 10 turned "I don't want my daughter fussing about it" into a disclosure prohibition, by Aditya's review ([RESULTS.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film/replay/RESULTS.md)). Film 2 (2026-11-23) responded with a plan: force the omission, add a fine-tuned DistilRoBERTa checker and a delegation contract H1–H5 ([APPENDIX.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film-2/APPENDIX.md)).

**What I did (my response):** Claude rechecked today that the replay's inputs still match the hashes recorded before that run (VERIFICATION.md, V-01). This final project keeps the Film 2 commitments: Aditya's contract and tests before implementation, a student fine-tuned checker, and a forced omission.

**What Claude or another person contributed:** Claude read and summarized the records. The October prediction, review judgments and plan decisions are Aditya's, as recorded in those files.

**What I understand now / still do not understand:** Open, carried from October: a checker that flags concerning sentences does not judge whether a paraphrase kept the meaning. How the daughter case will be tested separately is not designed yet.

**Evidence and next step:** [replay RESULTS](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film/replay/RESULTS.md), [aditya_review.json](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film/replay/runs/20261025T135900/aditya_review.json). Next: Aditya's account of what he wants to change since Film 2.

---

## 2026-12-16 — Reading the requirements and course materials (Claude's observation)

**Date and what I was working on:** 2026-12-16 — source review before any build. Account: Claude's observation.

**I tried / expected:** Claude read the five-page final PDF, the instructor's Film 2 feedback, both film briefs, both submission folders, and the course pages it links. Claude expected course templates for all four process files.

**What happened:** The course repo, freshly cloned at `5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c`, has a FRICTIONAL template (`frictional/templates/FRICTIONAL-annotated.md`). It has no VERIFICATION.md or CONTRIBUTIONS.md template. The repo's contributor guide (AGENTS.md) says Claude is the only external model provider and implementations belong in `learning-artifacts/`. Both conflict with Film 2's fine-tuned Hugging Face checker and the final PDF's required folder.

**What I did (my response):** Took the VERIFICATION and CONTRIBUTIONS field labels from the Frictional tool's own parser. Treated the final PDF as governing the folder and stack, kept Film 2's checker commitment, and recorded the conflict here, to repeat in the README.

**What Claude or another person contributed:** Claude did the reading and found the conflict. Aditya's decision on it: pending.

**What I understand now / still do not understand:** Unresolved: whether the instructor expects AGENTS.md rules to apply to student final projects. The final PDF says "any programming language", and Film 2 says the professor asked for a custom-trained model.

**Evidence and next step:** course-repo `AGENTS.md`; `chapters/15-supervised-capstone.md`; next: ask Aditya to confirm the departure.

---

## 2026-12-16 — Frictional set up; first audit attempt failed (Claude's observation)

**Date and what I was working on:** 2026-12-16 — setting up the Frictional tool for the required self-audit. Account: Claude's observation.

**I tried / expected:** Cloned https://github.com/nikbearbrown/frictional at `ad1df6f110f1aa4a0853dd769cd9fefd281c1be4` (version 0.2.0) outside the project. Ran `./frictional audit examples/word-counter --mode student --deadline 2026-12-20T23:59:00-05:00 --out <new dir>/static`, expecting a report.

**What happened:** Exit 2, "Cannot access input/output or operation timed out." The tool hides the underlying OSError. `write_reports` creates only the last folder, and its docstring says "its parent must exist". The new parent folder did not exist.

**What I did (my response):** Created the parent first (`mkdir -m 700`), then reran. audit, validate and render all exited 0. Every later review must create `$REVIEW_DIR` before running.

**What Claude or another person contributed:** Claude diagnosed it by reading `frictional_cli.py` and `frictional_reporting.py`. No retry loop: one failure, one root cause, one rerun.

**What I understand now / still do not understand:** Also found: the course template's "What I did:" label is not counted as a response by `course_evidence.py`. Still unknown: whether the instructor's audit uses a profile other than the default full one.

**Evidence and next step:** VERIFICATION.md V-02. Next: Python environment check.

---

## 2026-12-16 — Machine check contradicted two earlier notes (Claude's observation)

**Date and what I was working on:** 2026-12-16 — checking the hardware and Python before planning the training environment. Account: Claude's observation.

**I tried / expected:** Film 2's log (2026-11-23) and Aditya's global Claude settings both say `/usr/local/bin/python3` is an Intel build. Claude expected to need a separate arm64 Python.

**What happened:** `file` shows a universal binary (x86_64 + arm64). `platform.machine()` reports `arm64` for Python 3.12.8. The machine is an Apple M3 Pro with 18 GiB (19,327,352,832 bytes) and about 103 GiB free disk.

**What I did (my response):** Recorded the contradiction rather than repeating the old note. The project will still use an isolated arm64 virtual environment with pinned packages, so it does not depend on the system install.

**What Claude or another person contributed:** Claude ran the checks. Earlier note authors: Film 2 log (Claude, 2026-11-23); global settings (Aditya).

**What I understand now / still do not understand:** Unknown until install: whether PyTorch MPS works on this macOS (27.2.1), or whether training falls back to CPU.

**Evidence and next step:** commands `file /usr/local/bin/python3`, `sysctl -n hw.memsize`. Next: environment setup after the gate.

---

## 2026-12-16 — Test scaffold and held-out sealing tool (Claude's observation)

**Date and what I was working on:** 2026-12-16 — the scaffolding Aditya needs to write his gate before any implementation. Account: Claude's observation.

**I tried / expected:** Wrote a stub interface (`daythread/api.py`, every method raises NotImplementedError), 16 blank acceptance tests with question prompts (`tests/acceptance/`), and a seal script that must never print held-out text.

**What happened:** `python3 -B -m unittest discover -s tests/acceptance -t . -v` ran 16 tests, all skipped as UNWRITTEN. The seal script, tested on throwaway dummy files outside the repo, rejected a bad file without echoing its text, sealed a good one, set it read-only (0440), returned MATCH, refused a path inside the repo, and returned MISMATCH after an appended line.

**What I did (my response):** Kept test bodies blank. The tests, contract, labels and pass marks are Aditya's. Claude's own tests will go in `tests/claude/`.

**What Claude or another person contributed:** Claude wrote the scaffold and the seal script. Aditya's acceptance, changes or rejection of the interface: pending.

**What I understand now / still do not understand:** Open: whether the interface can express everything Aditya's contract needs. The interface changes only with his agreement.

**Evidence and next step:** VERIFICATION.md V-03; `eval/heldout/SCHEMA.md`. Next: Aditya's worksheet answers and seal.

---

## 2026-12-16 21:08 EST — Aditya's decisions and predictions; the interface was too thin to write tests against

**Date and what I was working on:** 2026-12-16 21:08 EST — still at checkpoint 1, before writing acceptance tests. Account: Aditya's decisions and predictions quoted verbatim from his message; the gap analysis is Claude's observation.

**I tried / expected:** Aditya: "I have decided to keep the locally fine-tuned DistilRoBERTa checker and use MIT for my original code only." He confirmed three predictions with his own confidence: P-01 yes 75%, P-02 yes 55%, P-03 no 60% ([PREDICTIONS.md](PREDICTIONS.md)). Before writing his 16 tests he asked for one reference covering hashing, observation keys and rejection reasons, snapshot and receipt shapes, a valid target and payload, stale/expired/duplicate outcomes, the summary-only result, inspecting suppressed cases, and testing a never-displayed digest.

**What happened:** Claude checked `daythread/api.py` v0.1 against those eight questions. Seven gaps (G1–G7). The most important is G4: `decide()` took only a digest, so a test could compute the current digest without calling `review_snapshot()` and the approval would look "bound to what was displayed" when nothing was displayed.

**What I did (my response):** Predictions committed first, alone (6de72f37), before anything else. Claude wrote [daythread/INTERFACE.md](daythread/INTERFACE.md) as a proposal: all additive, no existing signature changed, `api.py` untouched until Aditya accepts. LICENSE added with Aditya's scope ("original code only").

**What Claude or another person contributed:** Claude drafted the reference and the license scope wording. The decisions (keep the checker, MIT for original code only), the three predictions and the request to keep implementation, training data and held-out access paused are Aditya's. Acceptance or rejection of G1–G7 and of the LICENSE scope wording: pending.

**What I understand now / still do not understand:** Claude's open question for Aditya: P-02 states a concrete bar (strictly higher F2, ≥17/20 positives, ≤3/20 false alerts). It has not been copied into gates.md §5.4 as the pass mark, because Aditya has not said it is the D4 pass mark. F2 is undefined when there are no true positives and nothing is flagged. How to report that case is not yet decided.

**Evidence and next step:** commit 6de72f37 (predictions); [LICENSE](LICENSE); [daythread/INTERFACE.md](daythread/INTERFACE.md). Next: Aditya accepts or rejects G1–G7, then writes his tests.

---

## 2026-12-16 — Interface accepted with Aditya's expiry and display rules; pass mark fixed

**Date and what I was working on:** 2026-12-16 (evening, after the 21:08 EST message) — finalising the interface before Aditya writes his 16 tests. Account: Aditya's decisions quoted from his message; the edits and the consequences noted below are Claude's.

**I tried / expected:** Claude's v0.2 proposal made approvals expire a fixed time after the *decision* (`decided_at + ttl`) and treated any recorded display as enough to decide on.

**What happened:** Aditya accepted G1–G7 but changed both. Expiry: "24 hours from proposal creation, with an absolute expiry timestamp included in the displayed snapshot and its digest. Approval, refresh and deferral must never extend that deadline. Reject execution at now >= expires_at." Display: "distinguish a recorded snapshot request from proof that a human actually viewed or understood the rendered page. Require a fresh display after deferral or material changes." He also fixed his formal pass mark: P-02's three conditions, all required before deterministic rule corrections, "A tie is not a win". He set F2 = 5TP/(5TP+4FN+FP), reported as 0 when TP=0 with a positive denominator and N/A only when the denominator is zero, and confirmed the MIT scope.

**What I did (my response):** v0.2's decided-at expiry was dropped. Interface v0.3: `approval_validity` (default 24 h), absolute `expires_at` inside the snapshot content, a new `display_not_fresh` code, and `request_id` / `snapshot_request_id` fields. The display concept was renamed "snapshot request" so it never claims a human looked. Stubs only; nothing implemented.

**What Claude or another person contributed:** Claude wrote the v0.3 edits and pointed out two consequences for Aditya to accept or change. (1) `revise_proposal` creates a new proposal with its own 24-hour deadline, which needs a fresh snapshot and decision. Claude treats this as not an extension, but it is a judgment call. (2) `decide(approve)` after the deadline is recorded but can never execute. The decisions themselves are Aditya's.

**What I understand now / still do not understand:** Still open: whether a deferred item re-queues or waits until its deadline. Per-case-type reporting, labeling rules, case types, split protocol and end-to-end criteria are not yet decided.

**Evidence and next step:** [daythread/INTERFACE.md](daythread/INTERFACE.md) v0.3; [daythread/api.py](daythread/api.py); [packet/gates.md](packet/gates.md) §5.2 and §5.4. Next: Aditya writes his acceptance tests against v0.3.

---

## 2026-12-16 22:35 EST — Aditya rejected one of Claude's rules and tightened the gate (interface v0.4)

**Date and what I was working on:** 2026-12-16 22:35 EST — the last interface decisions before Aditya writes his tests. Account: Aditya's decisions quoted from his message; the edits are Claude's.

**I tried / expected:** In v0.3 Claude had proposed two rules for Aditya to confirm. (1) Any `revise_proposal` creates a new proposal with a new 24-hour deadline. (2) `decide(approve)` after the deadline is recorded, and only `execute` refuses it.

**What happened:** Aditya accepted (1) "for a material revision only … A no-op must not reset the clock". He changed (2): "At now >= expires_at, decide(approve) must raise ContractViolation("approval_expired") without recording an approval. Keep the independent expiry check in execute() and write no receipt." He decided "Defer re-queues without extending expiry". He also closed a gap Claude had missed: v0.3 `decide` checked that *some* fresh request existed for the digest, so "another tab's refresh" could revive a stale page. He required the exact `snapshot_request_id` ("I approve this signature change").

**What I did (my response):** Interface v0.4. `decide(*, review_item_id, snapshot_request_id, displayed_digest, decision, reviewer, note="")` now has seven ordered failure codes (`snapshot_request_unknown`, `snapshot_request_wrong_item` and `approval_expired` are new). Material vs no-op is decided by canonical-JSON comparison of the resulting action, and a no-op returns the same proposal id. Defer sets status `deferred` (re-queued) and leaves `expires_at` unchanged. Stubs and decision records only.

**What Claude or another person contributed:** Claude wrote the edits and chose the no-op representation (return the same id, record nothing), plus the check order and code names. The rules are Aditya's. Claude's v0.3 rule (2) was rejected.

**What I understand now / still do not understand:** Claude's lesson: v0.3 validated "a request exists for this digest". Aditya's multi-tab case showed that is weaker than "this request is valid". Still open: whether one snapshot request may back more than one decision (for example approve, then refuse with the same request). v0.4 does not forbid it.

**Evidence and next step:** [daythread/INTERFACE.md](daythread/INTERFACE.md) §5 and §8; `daythread/api.py` (`decide`, `revise_proposal`); [packet/gates.md](packet/gates.md) §5.2. Next: Aditya writes his acceptance tests.

---

## 2026-12-17 — Practice set imported; excluded from every model and evaluation use

**Date and what I was working on:** 2026-12-17 — Aditya supplied 40 fictional labelled practice sentences in the Claude Code chat and asked for them to be stored, validated and kept apart from the model work. Account: Aditya's decisions quoted from his messages; the file handling, the check and the edits are Claude's.

**I tried / expected:** Claude saved the rows verbatim to a private file outside Git, created exclusively with owner-only permissions, and checked them with a standard-library script against the structure Aditya specified (40 unique IDs and normalized texts, 20/20 labels, 20 paired families, 3 direct + 2 indirect positives per concern type, 5 negatives per negative case type).

**What happened:** 0 discrepancies. SHA-256 `84a8c1c4450408a24e31c374831da5224a2ce175a4cdb1dbf09ba4d2fd97480a`. Claude raised two protocol gaps: the file had no data-boundary row, and D5 did not name it. It also raised one labeling question: `AI-DEMO-034` ("The movers confused the labels…") describes another person's action, but is tagged `near_match`. Aditya approved both documentation changes and decided: "For AI-DEMO-034, retain near_match. The movers confusing labels describes an ordinary logistical mistake. It does not establish that another person experienced the type of cognitive confusion DayThread is designed to detect."

**What I did (my response):** Added data-boundary row D13 (source, classification, permitted use, storage, retention and deletion). Added three rows to gates.md §5.4: the practice-set exclusion; the leakage checks (normalized exact match and word-set Jaccard ≥ 0.80, on every train/dev generation and once in the final evaluation, never against the sealed file before then); and the AI-DEMO-034 interpretation. Added matching attributed addenda under D2 and D5 of the private worksheet. Predictions, interface, pass thresholds and test bodies are unchanged.

**What Claude or another person contributed:** Claude did the storage, the validation script, the normalization and Jaccard definitions, and the wording of the edits. The exclusion, the use of the checks and the AI-DEMO-034 label are Aditya's decisions. Who wrote the practice sentences is not recorded in the rows.

**What I understand now / still do not understand:** Claude's note: because the development assistant has seen these sentences, they can never be the held-out set. Their remaining risk is leakage into the train/dev data that Claude will later generate. That is why the check runs before every training run, not only at the end.

**Evidence and next step:** [packet/data-boundary.md](packet/data-boundary.md) D13; [packet/gates.md](packet/gates.md) §5.4. Next: Aditya commits his acceptance tests and writes and seals the held-out set.

---

## 2026-12-17 — Held-out protocol changed to isolated generation, before any held-out row exists

**Date and what I was working on:** 2026-12-17. Aditya asked whether the course actually requires a hand-written held-out set, because typing 40 sentences is slow. Account: Aditya's decisions are quoted from his messages; the research, the edits and the checks are Claude's.

**I tried / expected:** Claude checked the requirements PDF, the AI policy, Chapter 15 and the professor's feedback. None of them requires the held-out set to be written by hand. They require cases set aside before tuning (PDF p.2), synthetic data (p.3), labelled simulations and no invented results (p.4), and AI contributions named in SOURCES.md (pp.3–4). The hand-written rule came from this project's own protocol. Claude proposed a separate Claude Code session in an empty folder, with label review by Aditya, honest `written_by` values and a disclosed same-model-family limit.

**What happened:** Aditya: "HELD-OUT: isolated. I approve the isolated synthetic held-out generation approach you proposed, with transparent AI attribution, independent generation, human label review and disclosure of the same-model-family limitation." Claude recorded the change in data-boundary D4 (new row D14 for the generation session), gates §5.4, plan, pre-mortem (PM-10), SCHEMA.md and the worksheet addenda, keeping the original wording in each place. It wrote GENERATION-PROMPT.md, which quotes Aditya's D1 and D2 and contains no example sentences. It also added a `validate` command to the seal script. Nothing was generated, sealed or trained.

**What I did (my response):** Kept the distribution, metrics, pass mark, predictions, leakage checks and the single final evaluation unchanged. Restricted `written_by` to three values, so generated wording cannot be recorded as Aditya's. Tested the validator on mechanical placeholder files only (V-04).

**What Claude or another person contributed:** Claude did the requirements reading, the proposal, the prompt, the validator and the edits. The family-pairing rule (20 `ho_` families, each with one positive and one negative, and all four negative types per topic) is Claude's specification, modelled on Aditya's practice set. The decision and the labeling rules are Aditya's.

**What I understand now / still do not understand:** Claude's note: independence is partial. The development assistant wrote the specification, so it shaped what kinds of sentences exist, though it never sees the sentences. The bigger threat is that one model family writes both the training and the held-out sentences, which can make the held-out score look better than it would on wording people actually use. That is why the limit is disclosed with every held-out result. Still open: whether Aditya hand-writes any rows, for example the 8 indirect positives.

**Evidence and next step:** [eval/heldout/SCHEMA.md](eval/heldout/SCHEMA.md), [eval/heldout/GENERATION-PROMPT.md](eval/heldout/GENERATION-PROMPT.md), [packet/gates.md](packet/gates.md) §5.4, [packet/data-boundary.md](packet/data-boundary.md) D4/D14, [VERIFICATION.md](VERIFICATION.md) V-04. Next: Aditya runs the isolated session, reviews, validates and seals.

---

## 2026-12-17 — Interface v0.5: unscored sentences, payload policy, loop budgets

**Date and what I was working on:** 2026-12-17. Before writing the nine missing acceptance tests, Aditya decided the three questions the test worksheet left to him. Account: his decisions are quoted in [daythread/INTERFACE.md](daythread/INTERFACE.md); the specification details, the stubs and the test double are Claude's.

**I tried / expected:** turn each decision into something a test can check exactly, without implementing DayThread or changing anything already agreed.

**What happened:** Claude wrote interface v0.5. §7: one table gives the status, reasons and sentence rows for each checker situation; an unscored row is `needs_review` with no score. §4: the exact five-key payload schema, `payload_not_allowed`, the check order (target first) and "a refusal changes nothing". §9: the `run_session` tool calls (record_turn, verify_raw, run_checks), the budget rule, the trace entry keys, `budget_remaining`, the single retry for `TransientCheckerError`, and a table of boundary cases. It also added the `FlakyChecker` double. The existing calls in Aditya's tests stay valid under v0.5: the forced-omission payload revision passes the schema, and the H3 broken-input statuses are unchanged. Discovery still gives 16 tests: 12 errors, all the pre-build stub, and 5 skips, all the missing model. Aditya's test files are byte-for-byte unchanged.

**What I did (my response):** changed only the interface documentation, the stub docstrings and constants, two defaults on `run_session`, and `daythread/testing.py`. No signature lost or renamed an argument.

**What Claude or another person contributed:** Aditya made the rules. Claude made these specification choices, each marked as Claude's in INTERFACE.md:
- the destination patterns blocked in `message`;
- `invalid_budget` and `no_turns`;
- deterministic rules still recorded on unscored rows;
- `run_checks` returning a stored `complete` report instead of re-running.

**What I understand now / still do not understand:** Open (Claude's question for Aditya): when the turn budget runs out, the turns not yet recorded are stored nowhere, because storing them would itself overrun the budget. A concern in turn 21 would therefore leave no raw trace, only a count in the notice. Still open from v0.4: whether one snapshot request may back more than one decision. Limit: the `message` filter catches common address forms, not a spelled-out address. Nothing is ever delivered, so it limits what a payload can carry; it does not prevent delivery.

**Evidence and next step:** [daythread/INTERFACE.md](daythread/INTERFACE.md) §4, §7, §9; `daythread/api.py`; `daythread/testing.py`; [packet/plan.md](packet/plan.md). Next: Aditya writes the nine tests and commits `tests/acceptance/` himself.

---

## 2026-12-17 — Interface v0.5.1 and Claude's AI-authored reference tests

**Date and what I was working on:** 2026-12-17. Aditya resolved the two open interface questions and asked Claude for executable reference tests covering the nine gaps, kept apart from his own tests. Account: his decisions are quoted in INTERFACE.md, gates §5.2 and plan.md; the tests are Claude's.

**I tried / expected:** v0.5.1 adds `snapshot_request_consumed` as decide check 6 and the strict turn budget. The reference tests were meant to cover every gap, with positive controls, exact rejection codes, state invariants and checks that nothing unauthorized happened. They had to run pre-build with only the expected stub errors and model skips.

**What happened:** Claude placed the consumed-request check *after* `display_not_fresh`. Aditya's H4 test reuses a request after a deferral and expects `display_not_fresh`, and putting the check earlier would have changed that code. Claude wrote 67 tests in `tests/claude/`. Discovery: the 11 interface and test-double checks pass. The 55 behaviour tests error at their first DayThread call with the pre-build stub (65 error entries, because subtests in two tests are reported one by one). One real-model test skips. There were no failures and no other errors. One defect was caught before the run: a helper named `run` would have overridden `unittest.TestCase.run`, so Claude renamed it and scanned every file for other collisions. Aditya's acceptance tests and `_example_support.py` are byte-for-byte unchanged and unstaged.

**What I did (my response):** labelled every file "AI-authored" and wrote [tests/claude/README.md](tests/claude/README.md), which says this suite is not the gate and not independent of the implementation. Added the test sentences to the list of acceptance examples that stay out of training.

**What Claude or another person contributed:** Claude wrote the tests and the v0.5.1 specification details: a rejected decision consumes nothing; the most recent accepted decision is the current one; nothing after execution can add a second receipt. The two rules are Aditya's.

**What I understand now / still do not understand:** Claude's note: before implementation, each behaviour test stops at its first stub call. Only linting and reading have checked the lines after it. Some assertions may turn out to be wrong once code exists. If so, each one will be judged against the interface text rather than loosened to pass, and the change recorded here. The student-authored gate is still Aditya's to write and commit.

**Evidence and next step:** [daythread/INTERFACE.md](daythread/INTERFACE.md) §8, §9; [tests/claude/](tests/claude/README.md); [VERIFICATION.md](VERIFICATION.md) V-05. Next: Aditya commits his acceptance tests and runs the isolated held-out generation.

---

## 2026-12-17 — First held-out generation attempt exposed to the development assistant; discarded before writing

**Date and what I was working on:** 2026-12-17, during the isolated held-out generation (step 3). Account: Claude's record of what it saw and advised.

**I tried / expected:** Aditya ran the generation prompt in a separate Claude Code session. Before approving the file write, he shared a screenshot of that session's permission prompt with the development session, to ask which option to choose.

**What happened:** the screenshot showed candidate rows HO-020 (partly) to HO-040, so the development assistant saw about half of that draft. Under the protocol, the development assistant must never see held-out sentences before the final evaluation. That draft therefore cannot become the held-out set. Claude did not copy the rows into any file or note.

**What I did (my response):** Claude advised answering "No" to the write, so the draft is never saved, then exiting that session and generating a fresh set in a new session from an empty folder. Claude also advised never sharing screenshots of that window again. The validator, seal and protocol are unchanged.

**What Claude or another person contributed:** Claude wrote this record and the advice. The decision to discard and regenerate is Aditya's to carry out.

**What I understand now / still do not understand:** Claude's note: a screenshot is a leakage route the protocol did not anticipate. The discarded draft stays only in that session's transcript, which remains excluded, and in the screenshot file Aditya's client saved. The held-out set is whatever the fresh session produces and Aditya seals.

**Evidence and next step:** this entry; [eval/heldout/SCHEMA.md](eval/heldout/SCHEMA.md). Next: a fresh generation, label review, then seal.

---

## 2026-12-17 — Phase 1: training data, baselines and training pipeline prepared (not trained)

**Date and what I was working on:** 2026-12-17, after checkpoint 1 closed. Aditya said "GO" and asked for data, baselines and a training pipeline, with training left for him to launch. Account: Claude's observation.

**I tried / expected:** Claude first copied Aditya's remaining worksheet answers (B, E, I) into the packet. It then generated training and development data from authored templates under his D1/D2 rules, split by family and template before expansion. The data was checked against every exclusion corpus. Claude also proposed a keyword baseline and prepared the fine-tuning pipeline, checked only with a dry run.

**What happened:**
- **Data:** 1,280 training rows (102 templates, 32 families) and 320 development rows (48 other templates, 8 other families). No family or template is shared between the two. Generation is byte-identical across runs.
- **Leakage checks:** 0 exact copies and 0 near-duplicates (word-set Jaccard ≥ 0.80) against the acceptance tests, Claude's reference tests, the challenges, 9,204 film sentences and the practice set. None between training and development either. A planted copy was caught, which showed the checker works.
- **Sample review:** reading the sample exposed generator defects ("some boiled egg", "walked round in circles on the bus", eye drops in a pill box, two other-person rows that did not say the other person missed a dose). Claude fixed and regenerated before handing over the sample.
- **Pipeline:** the dry run loaded the pinned base model on MPS, scored 8 rows and saved and reloaded identically, with 0 optimizer steps. The untrained head scores about 0.53 for every row, so at its fixed 0.5 threshold it flags everything. That is an honest property of that baseline.

**What I did (my response):** six template-level judgment calls are listed for Aditya (data/review/DECISIONS.md, now data/review/round1/DECISIONS.md). His 40-row sample, the five challenge labels and the unscored review group are in data/review/SAMPLE-40.md (now data/review/round1/SAMPLE-40.md). The keyword baseline is marked PROPOSED and will not be run on development data until he approves it.

**What Claude or another person contributed:** Claude wrote the templates, generator, checks, baseline, metrics and pipeline. Aditya's rules decide every label, and his review decides what is kept.

**What I understand now / still do not understand:** Claude's note: 1,280 rows from 102 templates is template-bound variety. The held-out set, written freely by another session, will show how far the model generalizes beyond these templates. Claude has seen the practice set and half of a discarded held-out draft. The templates were written from the rules, not from either, but this is disclosed rather than assumed harmless.

**Evidence and next step:** [data/STATS.md](data/STATS.md), [data/reports/leakage.json](data/reports/leakage.json), [data/review/](data/review/round1/SAMPLE-40.md), [eval/baselines/keyword.py](eval/baselines/keyword.py), [train/](train/config.json), [ARCHITECTURE.md](ARCHITECTURE.md), [VERIFICATION.md](VERIFICATION.md) V-06. Next: Aditya's review, keyword approval, then his training run.

---

## 2026-12-18 — Applying review round 1 moved the split; flagging everything beats the keyword F2

**Date and what I was working on:** 2026-12-18. Aditya approved the keyword baseline, chose the fixed 0.5 threshold for the untrained baseline and returned his review of the 40-row sample and the template decisions. Claude applied his decisions and regenerated the data. Account: Claude's observation.

**I tried / expected:** rewriting templates in place should change only the rows those templates produce. Every family and template should stay in the split Aditya reviewed.

**What happened:**
- **Split drift:** the first regeneration moved 4 families and 36 templates in the confusion and not-eating topics between train and dev. The leakage and duplicate checks all still passed, because they test overlap, not whether the split matches the reviewed one. The cause: one seeded random stream both drew the split and sampled rows. The rewritten medication templates expand to a different number of sentences, so they consumed a different number of random draws, which shifted the later topics' split.
- **Baseline scores:** the untrained baseline flags all 320 development rows, which gives F2 800/960 = 0.833. The frozen keyword baseline scores 500/832 = 0.601. At 50% prevalence, flagging every row beats the keyword baseline on F2 alone. The approved selection rule picks the threshold with maximum development F2, so a weak model could be saved at a near flag-everything threshold. A toy-model test of the pipeline did exactly that: threshold 0.45, with 15 of 16 negatives flagged.

**What I did (my response):** the split Aditya reviewed is now frozen in `data/SPLIT.json` and the generator never redraws it. A unit test checks every row against it. After the fix, 0 families and 0 templates differ from the reviewed split. For selection, the approved rule is unchanged and remains the default. `train/finetune.py` gained an optional `--max-dev-fpr` flag, so Aditya can choose at launch whether only thresholds within the D4 false-positive cap may compete. The run record names the rule used. The script also no longer writes "launched by Aditya" into the run record, because it cannot verify that. It records the operating-system user, whether a terminal was attached and the arguments.

**What Claude or another person contributed:** Aditya's decisions set every rewrite listed in [CHANGES-R1.md](data/review/CHANGES-R1.md). Claude extended 14 rewrites by analogy, and those are marked as Claude's. Claude found and fixed the drift and noticed the F2 property.

**What I understand now / still do not understand:** Claude's note: passing leakage checks does not show that the split is the one that was reviewed; a frozen split file does. F2 rewards recall heavily, so it cannot by itself separate a useful checker from one that flags everything. The FPR condition carries that weight in D4, and the same is true at the selection step.

**Evidence and next step:** [CHANGES-R1.md](data/review/CHANGES-R1.md), [data/SPLIT.json](data/SPLIT.json), [runs/eval/dev/](runs/eval/dev/), [eval/baselines/FROZEN.json](eval/baselines/FROZEN.json), [VERIFICATION.md](VERIFICATION.md) V-07. Next: Aditya chooses the selection rule and launches training.

---

## 2026-12-18 — The trained checker: strong development numbers, confident mistakes, shortcut signs (Claude's observation)

**Date and what I was working on:** 2026-12-18, verifying Aditya's training run `20261218T193357Z` and scoring it. Account: Claude's observation. Aditya's statement: "Training has finished successfully using --max-dev-fpr 0.15."

**I tried / expected:** Claude expected the selected threshold to sit mid-grid, and the saved model to reproduce the run's development scores.

**What happened:**
- **Selection:** epoch 2 at threshold 0.05, the lowest grid value. Development FPR was exactly at the cap (24/160), and `constraint_met` was true.
- **Reproduction:** rescored on CPU, the saved model reproduced the epoch-2 confusion matrix (159/24/136/1). The largest score difference from the MPS run was 1.3e-5.
- **Loss:** development loss was lowest after epoch 1 and rose afterwards.
- **Where the false positives are:** all 24 are negations and hard negatives, for example "I fell in the bathroom last year", "I worry that I could fall", "no falls at all" and "the pill box is empty, so I've had my pills". 19 of them score at or above 0.9.
- **Shortcut probes:** appending "I had nothing else." to 96 correctly cleared negatives from other topics flagged 36 of them.
- **Phrase lists:** in training, "box" and "I didn't" occur only in positive rows.
- **Challenges:** the model also flags CH-3 ("I didn't fall…") and CH-5 ("I fell asleep…").

**What I did (my response):**
- **Scorer:** ran the frozen scorer. The keyword and untrained result files were left as committed, because a CPU rescore differed only in the sixth decimal.
- **Diagnostics:** wrote a development-only diagnostic script that never reads the held-out set, the practice set or the challenges. It reports the probes as stress tests, not as error rates.
- **Prediction records:** recorded the P-01 and P-03 observed results, and left the outcome marks to Aditya.
- **Selection-rule change:** recorded in [packet/gates.md](packet/gates.md).
- **Not done:** retraining, and changing the threshold. Both are outside the instructions.

**What Claude or another person contributed:** Aditya ran the training, by his account, and approved the cap (2026-12-18). Claude did the verification, wrote the diagnostics and wrote this entry.

**What I understand now / still do not understand:**
- **What the development numbers do and don't show:** they look strong (F2 0.966 against the keyword baseline's 0.601), but the threshold was chosen on the same set, and the errors are confident, not borderline.
- **What is unknown:** whether the held-out set, written separately, contains the template wording the model may rely on.
- **Open question for Aditya (FRICTIONAL-RESPONSES D-01):** whether to keep a cap with no margin.

**Evidence and next step:** [runs/eval/dev/finetuned.json](runs/eval/dev/finetuned.json), [runs/eval/dev/shortcut_diagnostics.json](runs/eval/dev/shortcut_diagnostics.json), [VERIFICATION.md](VERIFICATION.md) V-09, commit `1ea8f945`. Next: Aditya's controlled-failure demonstration, then the freeze and the single held-out run.

---

## 2026-12-18 — Dark mode, a browser-found stale-page risk, and the first self-audit (Claude's observation)

**Date and what I was working on:** 2026-12-18, Aditya's dashboard theme requirements, a browser walkthrough with the trained model, and the first Frictional self-audit. Account: Claude's observation.

**I tried / expected:**
- **Theme:** one set of semantic tokens for both themes, checked by a script, not by eye.
- **Walkthrough:** both themes on all nine views, in an isolated browser profile with the OS set to dark.

**What happened:**
- **Contrast:** the first token draft failed 5 contrast pairs, all borders below 3:1 in dark mode. All passed after the fix.
- **Walkthrough defects:**
  - legend and tooltip items were sorted alphabetically, not in method order;
  - a light outline appeared on the chart hover band;
  - the "FPR (lower is better)" tick label disappeared at phone width;
  - value labels collided at phone width;
  - the scroll position carried over between views.
- **Stale page:** after a rebuild, the browser reused a cached `index.html` that pointed at a deleted bundle.
- **Self-audit:** Frictional found three items: a blank CONTRIBUTIONS field, no after-run notes in PREDICTIONS, and README sections it could not recognise.

**What I did (my response):**
- **Walkthrough defects:** fixed each and rebuilt.
- **Stale page:** made the server send the page with `Cache-Control: no-cache`.
- **State checks:** while a check-in request was running, switching theme did not interrupt it. A displayed review snapshot, a typed reviewer label and the simulator text all survived a switch, and the switch made 0 API calls.
- **Self-audit:** rewrote the README for a stranger and recorded observed prediction results. The Aditya-only fields were left open.
- **Validator:** documented the conflict with the brief, without editing or bypassing the validator.

**What Claude or another person contributed:** Aditya set the requirements and kept React ("Retain the React dashboard"). Claude wrote the theme, ran the browser checks and the audit, and wrote this entry.

**What I understand now / still do not understand:**
- **What a contrast check covers:** it shows the token pairs pass. It does not show every rendered element uses a token. That was checked by a hard-coded-colour search, which found none outside the theme files, and by screenshots.
- **What remains unknown:** whether the dashboard renders the same in Safari and Firefox. Only Chrome was used.

**Evidence and next step:** [VERIFICATION.md](VERIFICATION.md) V-10, [FRICTIONAL-RESPONSES.md](FRICTIONAL-RESPONSES.md), [docs/validator-conflict.md](docs/validator-conflict.md), commit `34f22724`. Next: Aditya's own review of the dashboard and his demonstration.

---

## 2026-12-18 — Recording Aditya's demonstration from the database, not from memory (Claude's observation)

**Date and what I was working on:** 2026-12-18 (records from 2026-12-18), capturing the controlled-failure demonstration Aditya ran in the dashboard. Account: Claude's observation. Aditya's statement: "I have completed my personal controlled-failure and reviewed recovery demonstration in the dashboard."

**I tried / expected:** to find each step he named (damaged summary, raw detection, original approval, material revision, superseded-proposal refusal, fresh approval, simulated receipt, duplicate-execution refusal) as a database record, without filling anything in.

**What happened:**
- **Found:** seven steps, events 1–14 with no gaps.
- **Not stored:** the damaged summary. The Lab endpoint returns it to the page and never stores it. Claude wrote that endpoint and had not noticed until now that the most visible part of the demonstration leaves no trace.
- **Unrequested event:** event 12, a second approve with an already-used snapshot request, refused with `snapshot_request_consumed`.
- **First copy:** made with SQLite's backup API, it had a different hash from the live file.

**What I did (my response):**
- **Copy:** replaced the backup copy with a byte-for-byte, read-only copy whose hash matches.
- **Extraction:** wrote a read-only extractor that works on a temporary copy.
- **The summary:** recorded it as "not stored", with a reproduction labelled as such. The endpoint was not changed after the fact to make the record look complete.
- **P-01:** Aditya had marked it "Yes, subject to verification". Claude checked it against his session `lab-f986b77f` (0.999779 ≥ 0.05) and recorded the check beside his mark.

**What Claude or another person contributed:** Aditya ran the demonstration and made the coordinator decisions, by his account. Claude extracted and checked the records and wrote this entry.

**What I understand now / still do not understand:**
- **What the database shows:** what the system did, and when.
- **What it cannot show:** that Aditya was the one clicking, or that he read each snapshot. The reviewer name is a typed label.
- **Open:** whether the Lab should store both summaries as part of the session. That is a design change for later, not a fix to the past record.

**Evidence and next step:** [runs/demo/controlled-failure-20261218/EVIDENCE.md](runs/demo/controlled-failure-20261218/EVIDENCE.md), [VERIFICATION.md](VERIFICATION.md) V-11, commit `a0d225d0`.

---

## 2026-12-18 — The single held-out run: D4 passed with no margin, D6 failed, and Claude's own label for the failure was wrong (Claude's observation)

**Date and what I was working on:** 2026-12-18 23:13 UTC = 18:13 EST (run), and the reading later the same evening (EST), the one authorized held-out evaluation. Account: Claude's observation. Aditya's authorization: "I authorize exactly ONE final held-out evaluation under the frozen protocol."

**I tried / expected:** before the run, Claude froze the code, model, thresholds, baselines, data hashes and a leakage stop rule (`c1149c92`), and dry-ran the pipeline on development data (`8c9f4291`). Claude recorded no outcome prediction of its own. Aditya's P-02 (55%) was the prediction on record.

**What happened:**
- **Preconditions:** seal `MATCH`; leakage 0 exact, 0 near-duplicates.
- **Model alone:** 18/3/17/2, F2 0.891 against the keyword baseline's 0.510. D4 passed, with FPR exactly 3/20.
- **Workflow:** 16/20 positives reached review, so D6 failed.
- **The two lost positives:** both scored 0.9998, but the frozen script labelled them "incorrect suppression". Reading the stored rows showed that no rule had fired. Their indirect fall wording contained no concern vocabulary, so the router left them `needs_review`, and `run_checks` creates review items only for `concern`.
- **Whose design:** Claude chose that routing on 2026-12-18 and documented it in INTERFACE.md §10. INTERFACE.md says such a sentence "stays visible in the report but is not sent to the coordinator as an action". In practice the coordinator's review queue never shows it.

**What I did (my response):**
- **Reported as produced:** the frozen results went into one commit and the post-hoc reading into a separate one.
- **Corrected the cause:** in that separate file only. The frozen output was not edited, and nothing was changed and rerun.
- **Dashboard and README:** both show the D6 fail and the corrected cause. A routing change for "narrow" is listed in the transfer reflection, as not implemented and needing a fresh held-out set.
- **Held-out shortcut probe:** the suspect phrases appear in too few held-out rows to test the hypothesis, and the reports say so.

**What Claude or another person contributed:** Aditya set D4, D6, D-01 and D-02 and authorized the run. Claude built and ran the pipeline, mislabelled the cause, found the mislabel and wrote this entry.

**What I understand now / still do not understand:**
- **About the rules:** "rules can only suppress" was true, and the held-out set confirmed it, with 0 suppressed positives. A routing step after the rules could still drop a true concern silently, and no development row ever reached it (0 `needs_review` rows in the dry run). Development data could not reveal it.
- **Unknown:** how often real indirect wording would fall into that gap.

**Evidence and next step:** [eval/results/final/REPORT.md](eval/results/final/REPORT.md), [eval/results/posthoc/heldout_posthoc.json](eval/results/posthoc/heldout_posthoc.json), [VERIFICATION.md](VERIFICATION.md) V-12, commits `25b6c787` and `dbb4601b`. Next: Aditya's mark for P-02 and his decision in the transfer reflection.

---

## 2026-12-19 — The stranger run passed, but an agent did the install, and the README hid four things a person would need (Claude's observation)

**Date and what I was working on:** 2026-12-19 — recording Kshitij's stranger run from the evidence Aditya supplied, and fixing what it found. Account: Claude's observation, in the development session. The run itself was done on Kshitij's machine, partly by a different Claude Code session.

**I tried / expected:** Claude expected the evidence to show a person following the README by hand. It actually shows two phases. In phase A, a separate Claude Code session installed the project, checked the model, ran the 122 tests and wrote the report; the tester "typed no installation or test commands themselves". In phase B, by Aditya's account, the tester did the controlled failure and the reviewed recovery in the dashboard.

**What happened:**
- **Everything passed:** 122/122 tests, the model checksum, the dashboard banner, and the full recovery sequence in the audit trail: `superseded_proposal`, `no_decision`, a fresh approval, `rcpt-0001`, then `already_executed`.
- **The run still found seven README gaps.** Three could have stopped a person: the archive's location, the install order, and how to get Python 3.12. The agent got past each one using knowledge the README does not give: it passed the full path, read `packet/artifact.md`, and used the Python 3.12 that uv already had.
- **The diagnostic block.** A block run at 13:18 EST from the tester's home folder, before any clone, printed "no such file", "not a git repository" and HTTP 000. Those outputs are expected there and are not app failures.
- **My own recheck failed twice before passing.**
  - It hit the same zsh `PIPESTATUS` slip the tester's agent had.
  - It found that the new `start.sh` warning pointed to the wrong README step.

**What I did (my response):**
- Copied the evidence unchanged and wrote STRANGER-RUN.md with the disclosure first. Left the facts the evidence does not show for Aditya.
- Rewrote the README install path in one order, with the archive passed by path, the Python 3.12 options, a resources section, when Hugging Face downloads happen, and the bundle/snapshot hashes.
- Made `start.sh` say when it reuses `.venv`, stop clearly when no Python 3.12 exists, and warn when no checker is installed.
- Fixed the wrong step reference.
- Tested the "option A downloads nothing" claim with an empty Hugging Face home in offline mode.

**What Claude or another person contributed:** Kshitij ran the stranger run (Aditya's account). A separate Claude Code session on his machine did the install, the tests and the report. Aditya supplied the evidence and the tester's identity. Claude (development session) indexed the evidence, wrote the record and made the fixes.

**What I understand now / still do not understand:**
- **What the run showed:** an agent with a warm cache gets through gaps that would stop a person, so "122/122" says more about the code than about the README.
- **Still unknown:** whether a person with no uv cache, following the corrected README by hand, would finish, and how long it would take.

**Evidence and next step:** [STRANGER-RUN.md](STRANGER-RUN.md), [runs/stranger-run/2026-12-19/INDEX.md](runs/stranger-run/2026-12-19/INDEX.md), [VERIFICATION.md](VERIFICATION.md) V-16 and V-17, commit `fda36573`. Next: Aditya states the open facts in STRANGER-RUN.md and writes his note.

---

## 2026-12-20 — A good model does not guarantee a good workflow (Aditya's account; retrospective)

**Date and what I was working on:** 2026-12-20 (retrospective, about the held-out evaluation run on 2026-12-18) — reading the single held-out result against my D4 and D6 criteria. Account: Aditya's, his text, reviewed by him on 2026-12-20.

**I tried / expected:** I initially expected that if my fine-tuned model performed well enough, the overall workflow would also meet its success criteria.

**What happened:** The held-out evaluation challenged that assumption. The model correctly identified 18 out of 20 positive cases, but only 16 reached the review queue. Two correctly flagged sentences were lost because the routing logic could not assign them a concern type.

**What I did (my response):** My response was to preserve the original evaluation results and acknowledge the workflow failure. Changing the routing logic after seeing the held-out results would have weakened the credibility of my evaluation.

**What Claude or another person contributed:** Written by Claude for attribution: Claude built the evaluation pipeline and the routing, including the choice that a flagged sentence with no concern type creates no review item (INTERFACE.md §10). It ran the single held-out evaluation that Aditya authorized, and it corrected its own mislabel of the two misses in a separate post-hoc file. Aditya set D4, D6, D-01 and D-02 and authorized exactly one run without retraining or rerunning.

**What I understand now / still do not understand:** What I understand now is that evaluating an AI model and evaluating the system built around it are two separate engineering responsibilities. A correct prediction has limited value if it never reaches the person responsible for acting on it.

**Evidence and next step:** [eval/results/final/REPORT.md](eval/results/final/REPORT.md) (commit `25b6c787`), [eval/results/posthoc/heldout_posthoc.json](eval/results/posthoc/heldout_posthoc.json) (`dbb4601b`), the freeze `c1149c92`, the gates rows for D-01 and D-02 (`a0d225d0`), [packet/audit-note.md](packet/audit-note.md) 9.3 (HO-013, HO-025). Next: my next improvement would be an unspecified-concern review queue, followed by evaluation on a fresh, independently authored dataset.

---

## 2026-12-20 — Reproducibility is more than passing tests (Aditya's account; retrospective)

**Date and what I was working on:** 2026-12-20 (retrospective, about the stranger run on 2026-12-19 and the fixes that followed) — finding out whether someone could run DayThread on another machine. Account: Aditya's, his text, reviewed by him on 2026-12-20.

**I tried / expected:** I wanted to determine whether someone could run DayThread on another machine using the documentation and packaged model I provided.

**What happened:** Kshitij's stranger run successfully passed all 122 tests and demonstrated the complete review workflow. However, the exercise also identified seven documentation gaps [Claude: six in the README and one in the startup script's behaviour]. The separate Claude Code session on his machine handled installation and testing, while Kshitij performed the dashboard walkthrough. His machine also had dependencies cached.

**What I did (my response):** I used this feedback to have the installation instructions and startup script corrected. The revised instructions were subsequently checked on a fresh extraction [Claude: by Claude, on Aditya's development machine with its caches (V-17), not by Kshitij].

**What Claude or another person contributed:** Written by Claude for attribution: Kshitij ran the stranger run and took the screenshots (Aditya's account). A separate Claude Code session on his machine ran the install and the tests and wrote the observations report. Claude, in the development session, rewrote the README install sections and `start.sh` and rechecked them. Aditya arranged the run, shared the files through Google Drive, supplied the evidence and decided what to change.

**What I understand now / still do not understand:** The biggest lesson for me was that a working application does not automatically mean a reproducible application. Someone unfamiliar with the project should be able to understand the installation order, model requirements and expected behavior without relying on assumptions that I made during development. An entirely manual installation on an uncached machine remains unverified.

**Evidence and next step:** [STRANGER-RUN.md](STRANGER-RUN.md), [runs/stranger-run/2026-12-19/INDEX.md](runs/stranger-run/2026-12-19/INDEX.md), the README and `start.sh` changes (`fda36573`), [VERIFICATION.md](VERIFICATION.md) V-16, V-17 (`25b187cd`) and V-19 (`3c334d8c`). Next: an entirely manual installation by a person on an uncached machine.

