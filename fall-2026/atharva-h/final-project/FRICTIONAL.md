# FRICTIONAL — SponsorSQL final project

This log follows SponsorSQL from the October pitch through the December demo. I have kept the failed attempts and changes alongside the results, with pointers to the files or commits that record them.

## 2026-10-07 to 2026-10-14 — Choosing the project

I compared six project ideas for the pitch and chose a plain-English-to-SQL tool using public LCA data. It fit the Data Analyst work I want to show and gave me a concrete way to test whether an answer was right. While checking the pitch, I caught a bad example: I had treated Amazon.com Services LLC and Amazon Web Services Inc as two spellings of one company. They are different legal entities, so I replaced the example. The pitch used a synthetic voice and said so; it did not use the toolkit instructor's persona.

**Trace:** `0850ea38`; `fall-2026/atharva-h/final-project-film/FRICTIONAL.md`.

## 2026-10-24 — The data and an unchecked answer

I moved to the FY2026 Q3 LCA file. Its 98 columns include contact, attorney and preparer details, which I decided to leave out of the database. Profiling also showed why a simple row count would be wrong: the worksheet declares 1,032,735 rows, but only 437,496 contain data. I saved the file's size and SHA-256 so the later load could be checked against the same source.

I tried one Boston Data Analyst question with ChatGPT and the record layout. Its initial query carried many assumptions, and its later answer of 40 came without a run I could inspect. That gave me a specific design requirement: SponsorSQL should show the SQL and the rows behind a number, leaving the person to check the result.

**Trace:** `f713b1b3`; `fall-2026/atharva-h/final-project-film/evals/chatgpt-test-2026-10-24.md`; `evals/profile-FY2026-Q3.json`.

## 2026-11-21 — Rules and answer key before the build

Claude prepared the pre-mortem, contract, and answer key for ten development questions before the agent code was committed. The pre-mortem identified title matching as a likely failure: a substring search could count “Metadata Analyst” as “Data Analyst.” A separate Python script calculated the key, and `evals/FREEZE.md` recorded its SHA-256 hash.

I looked over the preparation files on November 21. I didn't record which key rows I checked, and I didn't recount all ten answers independently. I recorded my agreement with the pre-mortem and contract later, in `SIGNOFF.md` on November 23.

**Trace:** `da6b416a`; `pre-mortem.md`; `CONTRACT.md`; `evals/FREEZE.md`.

## 2026-11-21 — First agent and its limits

Claude built SponsorSQL with Python's standard library and SQLite. Its loop observes, decides, acts, records, and stops, with at most two attempts and a ten-second query limit. The database opens read-only, and SQLite's authorizer restricts reads to the permitted table. The approval screen has a SHA-256 fingerprint, so a decision can be tied to the view shown.

After review fixes, 43 tests passed on Python 3.9 and 3.14. In the November 21 build environment, the Claude command line reported “Not logged in.” The evaluated SQL therefore came from separate Claude sessions, saved as received and replayed through the agent. Those runs demonstrate the replay path, not a live model call inside the loop. I didn't run the tests myself at this stage.

**Trace:** `ed4a2e1f`; `tests/`; `evidence.md`.

## 2026-11-21 — Held-out questions frozen

Five held-out questions and their key were saved before either question set received a model proposal. Both keys have hashes in `evals/FREEZE.md`, and the evaluator checks those hashes before scoring. This protected the saved keys from silent edits; five questions remain a small sample.

**Trace:** `dfbbb739`; `evals/FREEZE.md`.

## 2026-11-21 — First development score: 4/10

Contract v1's recorded replies passed four of ten development questions. D4, D5, D6, and D9 exposed the predicted title problem: substring matching counted near matches and missed punctuation variants even though the SQL ran. D3 exhausted the ten-second budget, so the loop stopped instead of returning a number. D8 kept a trailing-space title in a separate group.

A query can execute successfully while answering the wrong question. The separately calculated key, rather than a successful SQL run, exposed the title-count errors. The key uses the project's own title definitions, so this is a check against those definitions rather than outside truth.

**Trace:** `b65b7256`; `evals/FAILURE-LOG.md`; `evals/results/dev-round1-contract-v1.json`.

## 2026-11-21 — Revised contract: 9/10

Claude's v2 contract specified `title_has()` for whole-word title matching, trimmed labels, a `[blank]` group, and a rule limiting answers to the title classes named in a question. A no-join rule addressed the slow query. The second development run reached 9/10.

D8 still missed. Four source titles end in tabs or a non-breaking space. Python `strip()` in the key removes those characters, while SQLite `TRIM()` in the proposed SQL does not. That is a definition mismatch. The contract was not changed again after this score, so the held-out run used the frozen v2. V2 was scored before I reviewed it. I reviewed it on November 23 and accepted it, as recorded in `SIGNOFF.md`.

**Trace:** `710368ed`; `evals/PROMPT-CONTRACT-v2.md`; `evals/FAILURE-LOG.md`.

## 2026-11-21 — Held-out score: 5/5

The five held-out replies passed on their first and only scoring. H3 also exposed a misleading warning: a median wage was labelled as a `count`, so the system compared the wage value with the number of supporting rows and displayed `MISMATCH`. The answer passed the key, but the warning was wrong.

The five questions were written alongside the contract, and later review found that development hints appeared in the prompts. The 5/5 result supports these five recorded questions; it cannot establish accuracy on arbitrary requests or new files.

**Trace:** `53fbca0b`; `evals/FAILURE-LOG.md`; `evals/results/`.

## 2026-11-21 — Failure cases and a controlled reproduction

Ten deliberate cases exercised deletion, a hidden second statement, an off-limits table, a runaway query, contact details, a visa prediction, malformed replies, clarification, a stale approval, and an answer inconsistent with its rows. All ten behaved as predicted. The source table still contained 437,496 rows after the checks.

The controlled failure replayed the title-matching bug from October. The saved key caught it, and `title_has()` was the recovery. This was a reproduction of a known failure, not a prediction of a previously unseen one.

**Trace:** `c09ab7da`; `evidence/failures.log`; `evals/results/failures-after-review.json`.

## 2026-11-21 — Separate review and fixes

A separate Claude reviewer, without the build conversation, reported 18 findings. Nine prompted code changes, some partial: quote-aware text checks, removal of `printf`, a time limit capped by remaining budget, protection against gate-view spoofing, `stopped_error` records for crashes, and stricter score comparisons. The other nine were documented, including owner-review timing, development hints in prompts, the limited held-out set, and the controlled failure's status as a replication.

The saved replies were scored again with stricter comparators; the results stayed 4/10, 9/10 and 5/5. On December 17 I reviewed all 18 findings and marked each genuine with a reason in `audit-note.md`. Several repairs are partial, including the live-model time budget and file-mode approval limits.

**Trace:** `a8cbf96d`; `c314f474`; `audit-note.md`; `evidence/independent-review-2026-11-21.md`; `evidence/rescore-after-review.log`.

## 2026-11-23 — Boston answer and approval screen

A run on the real database displayed 40 certified H-1B Data Analyst cases with a recorded Boston, MA worksite. The view included SQL, matching rows, the source checksum, an answer fingerprint, and the approve/refuse/defer prompt. The SQL was a recorded Claude reply replayed by the agent. That saved view didn't record a decision.

An earlier check with Claude reran the 43 tests, compared D2 and H1 with their matching rows, and got 40 for Boston with an Excel `COUNTIFS` formula. A live call couldn't reach the gate because the `claude` executable wasn't installed. The recorded-reply replay was deferred during that check; that was not my decision.

Then I repeated the checks myself. I ran the tests and saw 43 pass. I compared D2 and H1 with their matching rows. I recounted Boston in the workbook with my own `COUNTIFS` formula and got 40, matching SponsorSQL. I reviewed contract v2 against v1 and accepted it, and I settled the Q4 and Q6 definitions. At the gate, I ran D2 with the recorded reply, looked at the SQL and the 40 matching rows, and approved the answer: run `20261124T031329Z-4d8997` stopped `approved_and_exported`. I signed `SIGNOFF.md` with the decision **narrow**.

**Trace:** `c983068a`; `evidence/gate-view-D2-2026-11-23.txt`; `evidence/assisted-checks-2026-11-23.md`; `evidence/owner-gate-approve-2026-11-23.json`; `SIGNOFF.md`.

## 2026-11-23 — First film and script revision

Claude assembled a 3:27 film in the requested order: executive summary, introduction, methods, and evaluation. It used the local Brutalist toolkit and a synthetic voice. Figures on screen came from saved output and were re-typeset and labelled. The toolkit gates passed, but frame inspection found problems they missed, including clipped animation endings, arrows starting inside boxes, small captions, and misplaced check marks. Those visuals were corrected.

I then requested script changes for B00, B01, B05, B08, and B09: remove the spoken H-1B definition while retaining its caption, add “blindly,” explain the permission rule in simpler language, and make the two question sets and scores clearer. For B11, Claude pointed out that the proposed claim that v2 was scored after owner review conflicted with the records; I chose wording that said scoring came first and review came later. For B12, I selected “Written by Atharva Hambir with Claude” after Claude objected to a credit line that reversed drafting and review. The synthetic voice was disclosed in `film/README.md` rather than spoken in the film.

Rebuilding revealed missing spaces in small text, such as “invisibletabs”; rendering the text larger and scaling it down fixed the display. The 5/5 bar in B09 was moved earlier, and an empty-looking interval in the outro was addressed. The second film ran 3:56. My review and acceptance of v2 are now recorded in `SIGNOFF.md`, so that line is supported.

**Trace:** `c983068a`; `2515ca54`; `film/README.md`; `film/beat_sheet.json`.

## 2026-11-23 — Full film check and later cuts

The next pass inspected every beat at four moments, compared visual cues with narration, checked the revised lines against project files, and measured the audio for gaps and clipping. B05's SQL definition was kept on screen longer. B08 changed “straight from the file” to “from the data,” because the key scripts read the database produced by the loader. Pronunciation was not verified, and the quiet export, measured at −24.7 LUFS, was left as it was.

I subsequently removed “never just because the model says it's done” from B04. The beat was re-rendered, gates reran clean, and the film was exported at 3:54. The final export runs 3:51. I haven't recorded here whether I watched the final export all the way through.

**Trace:** `7cfd0779`; `a6a9c490`; `cc572ed8`; `film/README.md`; `film/FACTCHECK.md`.

## 2026-11-23 — Sign-off and first delivery

I signed a **narrow** decision rather than claiming the tool was ready for arbitrary questions. The recorded Boston reply reached the interactive gate, where I approved answer 40 after seeing the SQL and matching rows. I accepted v2 after it had already been scored, which did not undo the missed change gate. My sign-off and the run record show those decisions separately.

I committed the sign-off and approval evidence, then pushed the project after explicitly agreeing to the push. I kept the first film inside the Canvas zip because the OneDrive link exposed my university email in its address. I later used an unlisted YouTube link for the new demo, which the final brief asks to link.

**Trace:** `c503373b`; `039138ca`; `SIGNOFF.md`; `evidence/owner-gate-approve-2026-11-23.json`.

## 2026-12-15 — Changing the demo plan

The final-project brief made the November animated film insufficient as the demo: it used a synthetic voice, while this recording needed my narration and had to show the system running, including its loop, tools and human gate. Claude made a terminal walkthrough script that displays those parts and runs tests, a question, refusal and failure cases. I also had outdated status claims corrected: the project has ten stop reasons, and I had already accepted v2 and made a gate decision on November 23.

I tried a silent slides video first. It looked like a presentation rather than a system run, had no narration, and labelled a paraphrase as command output, so I dropped it. The first terminal recording showed the right eleven screens, but captions scrolled away in my Terminal window. Claude shortened the excerpts to fit. I typed `a` at the gate in that draft; its run remains in local `state/`. I kept the existing Q4 annual-wage and Q6 BI-title definitions, while recognizing that other definitions are possible.

**Trace:** `demo/walkthrough.py`; `README.md`; local run `20261215T165944Z-3c62af`; `89bfcad2`.

## 2026-12-17 — Recording the narrated demo

I recorded the walkthrough again with my own voice. It runs 4 minutes 31 seconds. The saved frame check found all eleven screens, readable captions, 43 passing tests, Boston answer 40 with 40 matching rows, the phone-number question refused before a model call, ten of ten deliberate failures, and a held-out score of five of five. I approved the Boston answer on camera; the saved run is `20261217T163503Z-6210d2`. This used a recorded reply, so it does not establish the live Claude CLI path.

Claude noticed the quiet audio and offered to convert and boost it. I chose to keep the recording unchanged, preserving its SHA-256. I uploaded that file as an [unlisted YouTube video](https://youtu.be/ucUJcnOsMj0). The README records its filename, duration and full checksum.

**Trace:** `README.md` (The demo); `evidence/owner-gate-approve-2026-12-17-demo.json`; `89bfcad2`.

## 2026-12-17 — Reviewing the recovery and the review findings

I checked the controlled-failure numbers shown in the demo. The old October query returned 1,026 / 1,605 / 514 / 226 against the key's 1,027 / 1,609 / 516 / 226; the recovered query matched the key. I also went through the independent review's 18 findings and marked each genuine with a short reason. My first wording for the BI-title finding implied I had not decided what “BI Analyst” meant, so I corrected it: I kept the existing definition while acknowledging that another reasonable definition exists. I updated the transfer reflection to match my signed narrow decision, v2 acceptance and two recorded-reply gate approvals.

**Trace:** `audit-note.md`; `transfer-reflection.md`; `42d6b334`.

## 2026-12-17 — Finding holes in the README

The README did not initially tell a new reader how to get the code. I asked for clone steps instead of expecting a tester to work that out. Checking them uncovered a more serious problem: the DOL file at the original address had changed, so a fresh download no longer matched the frozen checksum. The project switched to an archived copy whose size and digest matched the saved file. A clean-clone run then exposed the cost of cloning the entire course repository; a sparse clone reduced that. It also showed loading took about 82 seconds, rather than the earlier estimate of 70. The instructions gained tool checks, expected outputs and a note that the recorded-reply path needs no Claude login.

The first push attempt failed because Git lacked a login, then worked through my GitHub CLI login. I also initially read the repository's `main` page and thought the project commit was missing; it was on the `atharva-h/final-project` branch.

**Trace:** `README.md`; `data/README.md`; `artifact.md`; `evidence/clean-clone-2026-12-17.log`; `89bfcad2`; `fc2dc9e9`.

## 2026-12-17 — Stranger run

Aditya, who did not help build SponsorSQL, followed the README on an Apple Silicon Mac at revision `fc2dc9e9`. The saved account records all the steps: 43 tests passed, the download matched the checksum, 437,496 rows loaded, held-out evaluation scored 5/5, deliberate failures scored 10/10, and D2 displayed answer 40 at the gate. Aditya deferred that answer. He did not get stuck, but he spotted one misleading instruction: “writes nothing” for a refusal or deferral overlooked the saved decision under `state/runs/`. I changed the README to say that no answer report is written while the decision remains in the run record.

**Trace:** `STRANGER-RUN.md`, part A; `7c08b322`.

## What I accepted, changed or declined

- **Accepted:** the terminal walkthrough, the sparse-clone instructions, the archived data source, and the fuller README steps.
- **Changed:** wording that overstated the review timing or left my gate decisions out, and the README's description of what a refusal or deferral saves.
- **Declined:** boosting the demo audio, treating the silent slides as the demo, leaving clone steps for the stranger to discover, and using another model as the stranger tester.

## Known limits

- The live Claude CLI has not answered a question through the gate. The demo and scored runs use recorded replies.
- D8's whitespace mismatch, H3's false warning, the missing model refusal field, and the weak held-out transfer evidence remain limits of the narrow decision.
