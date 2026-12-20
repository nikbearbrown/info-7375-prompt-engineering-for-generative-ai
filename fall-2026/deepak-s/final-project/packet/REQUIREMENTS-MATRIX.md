# Requirements matrix: Talking Tactile as the INFO 7375 Final Project

The assignment's requirements and the rubric's rows, each with the file that meets it, its evidence class and its status, as of Dec 20, 2026.
Row numbers cited inside this file are its line numbers. How this file was made and updated: [History of this file](#history-of-this-file), at the end.
The phases and the tracker "rev" numbers cited here are explained in the README ([Repository files](../README.md#repository-files)).
Section L is the Dec 17, 2026 mapping of the five elements to code, kept as written with dated notes.

Evidence classes: **CI** code inspection · **FX** fixture or mock output · **LM** live model
output (recorded, with its date) · **HO** human observation (who, when) · **none**.

Status is strict: **met** only with evidence that a reader can open today; otherwise
**partial** or **missing**. **met outside the repo**: done in the Canvas submission, which a
reader opens there, not in this repository.

## A. "What agentic means here" (assignment), mapped to the 40-point criterion

| Requirement | Where it lives today | Class | Status | What is needed |
|---|---|---|---|---|
| Loop: observes, decides, acts, records, stops | `services/api/app/pipeline/runner.py` `run()` :291 walks S1 to S5; S2's spill retry `services/api/app/pipeline/s2_points.py:227-254`; each step named with file:line in section L and `README.md:81-94`; steps and stop paths in [plan.md](plan.md) | CI | met | none. Stated limit: a bounded staged workflow; the model changes its course at three points only (section L) |
| Exits the author designed | S2: "no retry: the points are next to its own" (`s2_points.py:242`), retry call failed (:246); describe-only (`tests/test_runner.py:314`); refusals before a call: permission, `LIVE`, call cap, budget (`app/meta/live.py:242-253`); publish refusals (`app/figures.py:216`, `:227`, `:235`, `:272`); every stop per step in [plan.md](plan.md) "Steps, dependencies and stop paths"; held-out H-PB-1 to H-PB-8 | CI, FX | met | none |
| A budget | `LiveCaller._admit` refuses a live call whose worst case would pass `budget_usd` (150) before it is sent (`app/meta/live.py:253`, `app/meta/cost.py:74-93`); the meter starts from the ledger total (`app/meta/client.py:131`); tests `tests/test_budget_stop.py:103`, `:140`, `:176`, `:200`. Call caps: per job `s2_points.py:414` (test `tests/test_s2_points.py:319`), per run `live.py:249-252` (test `tests/test_live_ledger.py:153`), Fix outline `app/figures.py:384` (test `tests/test_fix_api.py:191`), questions `app/ask.py:287` (test `tests/test_ask.py:161`) | CI | met | none |
| Tools with a permission policy enforced in code | One table of allowed (caller, model id, endpoint), `app/meta/permissions.py:41-54`, checked first in `LiveCaller._admit` (`app/meta/live.py:242`), in mock replay too; tests `tests/test_allowlist.py` (a call sent as caller "ask" to SAM refused :139, in replay :152, no module reaches the API another way :430). Contributor model ids refused (`app/config.py`). Key, cross-site and outbound-host rows with their tests: [action-surface-map.md](action-surface-map.md) "Must never" | CI | met for calls through the live client | none in code for calls with the right caller name. Review F10 (Dec 19, Deepak: "Genuine", rev 631): the table does not stop the question path calling SAM through the client, since `segment` sends caller "s2" (`app/meta/live_client.py:318`); nothing calls it today; stated, not fixed. Stated gap: three of the four pre-event spike scripts in `spikes/` call the Meta API with their own httpx client (the fourth, `meta_common.py`, reads the key and makes no call) ([action-surface-map.md](action-surface-map.md)) |
| Memory or state | SQLite jobs and the append-only edit log (`app/pipeline/db.py:37`, `app/pipeline/edits.py`), stage cache (`app/pipeline/cache.py`), published versions never overwritten (`app/figures.py:129-160`), `regions.json`, `eval/live/ledger.jsonl`. Not kept: question audio and text (`tests/test_ask_retention.py:66`). Every store with retention: [data-boundary.md](data-boundary.md) | CI | met | none |
| Stop condition not "the model said done" | S5 ends the job; the describe-only verdict is a field code acts on (`tests/test_runner.py:314`); the budget stop and call caps (row 21); publish refused with 409 `not_ready`, `rules_unchecked`, `rules_violated`, `checks_stale`, `nothing_touchable` (`app/figures.py:216-272`); S2 retry cap 1 (`s2_points.py:227-254`) | CI | met | none |
| Human gate: approve, refuse, defer | [gates.md](gates.md): check a part (approve), delete or change it (refuse), leave it unchecked (defer: on the sheet, not touchable, named in Explore's intro); merge proposal; publish (`apps/web/src/author/Review.tsx:479-480`, `:523`, `:280`) | CI | met | none |
| Gate bound to what the approver saw | Since code change 1: a check stores the view it was made on and each named part's fingerprint (`app/figures.py:578-606`, `app/pipeline/edits.py:190-212`, `app/pipeline/approvals.py`); an edit or re-run that changes a checked part makes the check stale (`tests/test_gate_binding.py:97`, `:124`); publish refuses 409 `checks_stale` (`app/figures.py:272`); controlled failure run twice (`packet/evidence/raw/2026-12-18-5e61292-controlled-failure-run2.txt`). Stated limits: subject and line labels are spoken without approval ([gates.md](gates.md) "Stated limits") | CI, FX, HO | met | none. Deepak accepted the recovery ("I checked these and accept", rev 610), confirmed H-PB-4 (rev 611) and answered on H-PB-8 (rev 613), Dec 19 |
| Runs from a fresh clone | Dec 17: `make final-verify` from a fresh copy found and fixed a defect ([evidence.md](evidence.md) "Step 7"). Dec 19: record 2 in [STRANGER-RUN.md](../STRANGER-RUN.md) (`59aacbe`), a shell run by Claude Code from a fresh GitHub clone of `final/info7375` at `4dc30bb`: install, `make final-verify` (code steps pass), `make controlled-failure` and the mock-mode steps; three README gaps fixed (`f9a6a59`, `f1383e6`, `c4edc6d`). Record 1 not done by Deepak (rev 654). Dec 19 and 20: main and the tag `info7375-final` hold the work; `make final-verify` passed on clean trees ([evidence.md](evidence.md) "Phase 10"); `make install` and `make final-verify` also passed from inside the course folder (`git archive` of the tag at `730e552`, Dec 20: [evidence/raw/2026-12-20-course-folder-ac0ded13-run.txt](evidence/raw/2026-12-20-course-folder-ac0ded13-run.txt)) | FX | met | none for a fresh clone by Claude Code; a stranger run: row 74 |
| Tests | `make check` (pytest, vitest, ruff, eslint, mypy, tsc) passes in the pre-commit hook at every final-project commit; scripts tests `scripts/test_*.py`; tracking node tests; the four e2e scripts in `make final-verify`; clean-hash logs `evidence/raw/2026-12-19-46e42f0-final-verify-*.txt` (all pass) and the older runs ([evidence.md](evidence.md) "Phase 10") | FX | met | none |

## B. Evaluation (30)

| Requirement | Where today | Class | Status | What is needed |
|---|---|---|---|---|
| Held-out cases set aside before tuning | Frozen Dec 18 in `f1e4c39` with `eval/heldout/MANIFEST.sha256` before any run: 56 deterministic cases (`eval/heldout/deterministic-cases.md`) and 15 model questions (`eval/heldout/model-questions.md`). `make heldout`: 54 of 56 match; the 15 questions run live through the app, $0.117521 ([evidence.md](evidence.md) "Held-out set"). The development set is named in evidence.md "Development set" | CI, FX, LM, HO | met | none. B5: Deepak's reading, Dec 19 (rev 614) |
| At least 5 deliberate failure cases | [evidence.md](evidence.md) "Deliberate failure cases": each with input, expected, observed and command; held-out S0 refusals H-S0-1 to H-S0-13 and publish refusals H-PB-1 to H-PB-8 | CI, FX, LM | met | none |
| Honest statement of what the sample shows | [evidence.md](evidence.md) "Limits: what the samples do not show"; `README.md:262-289` (what ran and what did not) and `README.md:309` (Limitations) | CI | met | none |
| Claims no stronger than evidence | README "Results" numbers re-checked Dec 19 against `eval/*/RESULTS.md` and the ledger; five fact-checks of the packet drafts applied; Dec 19 claims audit of every number in README and packet and every link target opened, by three read-only agents, fixes `627206f` to `6a53a78`; Dec 20 TA-style review (tracker rev 689), fixes `2ad1bd5` to `16dab51`, then a second review pass and its fixes in the commit after | CI | met | none |

## C. Control (30)

| Requirement | Where today | Class | Status | What is needed |
|---|---|---|---|---|
| Gate bound to what the approver saw | see row 26 | CI, FX | met in code; reviewed (row 26) | see row 26 |
| Data boundary | [data-boundary.md](data-boundary.md): every source labeled, retention and deletion, how someone affected can contest a result; the People rows from Deepak's Dec 19 answers (revs 603, 604, 608); committed `40f51f9` | CI, HO | met | none |
| Action-surface map | [action-surface-map.md](action-surface-map.md): reads, writes, sends, model calls and authority; checked against the files Dec 19 (`1b36d91`) | CI | met | none |
| Ownership and things it must never do | Owner: [brief.md](brief.md) "Owner". Each "must never" with its enforcing code or marked policy: [action-surface-map.md](action-surface-map.md) "Must never" | CI | met | none |

## D. Controlled failure and audit (20)

| Requirement | Where today | Class | Status | What is needed |
|---|---|---|---|---|
| Failure predicted first (premortem commit) | [pre-mortem.md](pre-mortem.md) "Prediction", Deepak's words (tracker rev 575), committed alone in `83703b2` (Dec 18, 22:49) before the runs | HO, CI (git) | met | none |
| Triggered on purpose | `make controlled-failure` (`Makefile:63`); raw `packet/evidence/raw/2026-12-18-83703b2-controlled-failure.txt` and `2026-12-18-5e61292-controlled-failure-run2.txt` | FX | met | none |
| Caught by an independent check | publish refusal 409 `checks_stale` naming only r14 (run 2 raw :59), from `app/figures.py:272` | FX | met | none |
| Recovered with review | re-check, then publish 201 with r14 touchable (run 2 raw :72); Deepak's review: "I checked these and accept" (rev 610), in [pre-mortem.md](pre-mortem.md) (`119abfa`) | FX, HO | met | none |
| Audit note with predictions before critique | [audit-note.md](audit-note.md): predictions committed first (`f6a5a65`), the review verbatim (`8cf5b28`), Deepak's verdict on each of 25 findings (revs 622 to 646), the fixes, the sign-off (`cd98f7a`) | CI, HO | met | none. Of the predictions, 1 and 3 were "Skip" and "No prediction", and 2 is about the controlled failure (review F20); a text for 1 was added after the review, labeled by Deepak as not a true prediction (rev 672) |
| Gap Account | audit-note.md "Gap Account": Deepak's issue (the 242 unsaved answers of Oct 30, 2026), what would settle it and who stays accountable, verbatim (rev 673; first "Skip", rev 649) | none | met | none |

## E. Packet integrity and the decision (15)

| Requirement | Where today | Status | What is needed |
|---|---|---|---|
| Ten linked documents, links hold | All ten committed in `packet/` with the validator's names, none starting with the DRAFT line | met: the validator and the draft guard pass in `evidence/raw/2026-12-19-46e42f0-final-verify-summary.txt` | none |
| Sign-off with real "Not checked" | audit-note.md "Sign-off": what Deepak checked (rev 650), the documents he was not asked about, his approved "Not checked" list (rev 651), what he is not claiming (rev 674; first "Skip", rev 652), "Sign" (rev 653, given before revs 669 to 684) | met | none |
| Driver's seat | transfer-reflection.md: Deepak chose the record shown (rev 662) and said why his part stays his (rev 678) | met | none |
| Ship / narrow / defer / stop with reasons | transfer-reflection.md: "Narrow." (rev 677; recorded as "NARROW" with his reasons, rev 675), changed from "Ship" (rev 655); his reasons (rev 675) and what would change it (rev 676); only Deepak can revisit it (rev 657, given for Ship); the evidence shown: `packet/evidence/decision-evidence.md` | met | none |
| Gate device: contract and tests before implementation | [plan.md](plan.md) "Contracts written before the implementation": contracts 1 to 3 with their tests committed before the code; step 7 had no contract (decision "INFO 7375: step 7 has no contract", tracker rev 602). Product contracts from Oct 24 (`8cf10c9`). Written by Claude Code from Deepak's decisions ("Claude typed, I decided", rev 648) | met | none |

## F. Demo and stranger run (15)

| Requirement | Where today | Status | What is needed |
|---|---|---|---|
| Recording, 5:00 or less, shows loop, tools, gate | README "The recording" (`2c0b9f8`): `Talking_Tactile_draft_720p.MP4`, 2:51.7, SHA-256, link given by Deepak (rev 612), only Deepak in it (rev 604). Deepak: date filmed, voice and timestamps "Not verified" (revs 669 to 671). Found by Claude Code from video frames (one every 5 s), not confirmed by Deepak: the loop at 0:30 to 0:45 (Author, sped up, then a screenshot) and 1:10 to 1:50 (Explore touches), the tools at 0:40 (SAM), 1:55 to 2:00 (Voice and Spark, a text card marked "not filmed") and 2:15 to 2:30 (diagram), the gate at 0:50 to 1:05 (an earlier run, slowed, then a screenshot); the narration a synthetic voice, by the credits. The file is from Nov 4, 2026, before the Dec 17 gate binding (review F3) | partial | not shown: the gate as bound since Dec 17 and a question on camera; a new recording would need Deepak |
| README that survives a stranger | README in the final-project structure; record 2 followed it from a fresh clone and fixed three gaps; "No stranger run" stated | partial | none possible without a stranger |
| STRANGER-RUN.md | `STRANGER-RUN.md`: no stranger run, no one available (rev 538); Deepak's planned self-test (rev 540) not done: record 1 (rev 654, `c157f2f`); record 2 by Claude Code (`59aacbe`) | partial | as row 74 |

## G. Frictional (25)

| Line | Where today | Status | What is needed |
|---|---|---|---|
| Attempts and what happened (8) | [FRICTIONAL.md](../FRICTIONAL.md): five entries, Deepak's accounts verbatim (revs 679 to 683), each with the dated record from the tracker and git log | met | none |
| Checked, changed, learned, unresolved (8) | same: "What I did" and "What I understand now, or still don't" in each entry | met | none |
| Accepted, modified, rejected from Claude (5) | same: "From Claude, I accepted / changed / rejected" in each entry | met | none |
| Traceability (4) | same: each record names its commits, tracker revs and files | met | none |

## H. GitHub posting (25)

| Line | Status | What is needed |
|---|---|---|
| Source and docs posted in the folder (10) | met | Branch `contrib/2026fa-deepak-s-final-project`, PR https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/pull/88 (Dec 19, 2026): folder `fall-2026/deepak-s/final-project/` = `git archive` of the tag without `docs/review/ui/`, plus one README line, per Deepak's decisions (tracker, Dec 19, 2026: "INFO 7375: course folder without the UI screenshots" and "INFO 7375: course-folder README line wording"); checked file by file against the tag ([evidence/raw/2026-12-20-course-folder-ac0ded13-run.txt](evidence/raw/2026-12-20-course-folder-ac0ded13-run.txt) for the `730e552` build; each rebuild from a moved tag is checked the same way) |
| Canvas names exact commit and run instructions (8) | met outside the repo | Claude Code wrote the Canvas text (the course folder's commit, the tag and its commit, the one command, the recording) on Dec 20, 2026; Deepak submits it |
| Recording link, filename, checksum; submission matches posting (7) | met outside the repo | Filename, SHA-256 and link are in the README; the zip is built from the course folder's commit plus the MP4 and checked file by file against that commit by Claude Code before Deepak uploads it (the zip is not in this repository) |

## I. Relative Quartile (50)

Not a checklist. Evidence that would help: the hackathon-to-final diff (`git diff hackathon-submission..HEAD` at `4dc30bb`: 36 commits, 159 files), the gate-binding fix, the frozen held-out set, the controlled failure, the fresh-clone run.

## J. Other requirements in the assignment text

| Requirement | Status | Note |
|---|---|---|
| README: what it is, language, toolchain, exact commands, what ran, what did not | met | `README.md`: start-here block :12, assignment header :30, what it is and language :36, toolchain with versions :155, the one command :176, every command :203, what ran and what did not :262 |
| README says the project changed since the October pitch | met | `README.md:63-69`, Deepak's reason verbatim (tracker rev 545) |
| SOURCES.md | met | `SOURCES.md` (`82fe822`): licenses, Meta models, MediaPipe, liblouis, figures, the AI policy link, Claude Code's role, item 14 verbatim |
| Privacy: synthetic or public data, fictional personas | met | Figures public (`ATTRIBUTION.md`), voice clips synthetic, fictional personas in [brief.md](brief.md) "Personas (fictional)". Gate B touches: Deepak's own hand (rev 603); the recording: only Deepak (rev 604) |
| No messages or irreversible actions without a gate | met | The backend's only outbound host is the Meta API (`services/api/tests/test_allowlist.py:430`); publishing writes a read-only version only at the publish gate ([gates.md](gates.md) "Publish") |
| Canvas zip name | met | `Sudharsanan_Deepak_INFO7375_FinalProject.zip` (Dec 17 decision), built Dec 20, 2026 |
| MP4 out of GitHub | met | `.gitignore:33-35` ignores `*.mp4`, `*.mov` and `*.m4v` everywhere; `git ls-files` lists no MP4, MOV or M4V on Dec 19 |

Note added Dec 18, 2026 (tracker rev 587): the "Privacy" row above (line 105) said then "Gate B is
Deepak's own hand". The Gate B files (`eval/gate-b/`) do not record who made the touches. Deepak
will confirm it. Dec 19, 2026: "Yes" (rev 603).

## K. Course packet validator naming

`lessons/15-supervised-capstone/code/main.py` `ARTIFACTS` expects these files **at the root of
the packet folder**, no prefixes, each with at least 40 non-blank characters:

`brief.md`, `data-boundary.md`, `action-surface-map.md`, `plan.md`, `gates.md`,
**`pre-mortem.md`** (hyphen), `evidence.md`, `artifact.md`, `audit-note.md`,
`transfer-reflection.md`.

The assignment text writes "premortem" and "action-surface map". The working prompt's
fallback names (`01-brief.md` ... `10-transfer-reflection.md`) would fail the validator on all
ten. Recommendation: use the validator's names exactly.

## L. The five elements mapped to code (Phase 2, Dec 17, 2026, clone at 219bf15 + tracker edits)

All paths under `services/api/` unless they say otherwise. Class: code inspection, plus the
probe run (fixture output) where stated.

### 1. Loop (bounded agentic workflow, not an autonomous agent)

Outer loop, the author job, `app/pipeline/runner.py` `run()` :283-313:

| Step | Where |
|---|---|
| Observe | each stage reads the previous stage's cached output (`_Walk.value` :144; S1's `Understanding` read at :296) |
| Decide | S1 verdict `describe_only` ends the job (:297-299). S1's plan decides which parts get a SAM call and how many (`app/pipeline/s2_points.py`; per-job cap from the part count, :414). S2 spill check decides a retry (`s2_points.py` :227-254). Code checks in S3 to S5 |
| Act | Meta calls through `MetaClient` (`app/meta/client.py` :46), live via `LiveCaller.post_*` (`app/meta/live.py`) |
| Record | stage runs to SQLite (`_record` :563-567, `jobs.record_stage`), stage output to the content cache (`_step` :349), one ledger line per live call (`app/meta/live.py` `Ledger.append` :125, written in `_done` before the result is used), cache hits logged (`_hit` :327-331) |
| Stop | S5 done (:300); describe-only (:297-299); any failure recorded with a code (:301-312, codes :104-105); live call cap per job `min(60, 2 + 2 x parts)` (`app/meta/client.py` :28-31, applied `live_client.py` :253 and `s2_points.py` :414, refused in `live.py` `_admit` :213-216); `LIVE=1` required (`live.py` :212) |

Honest limit: the outer loop walks a fixed stage list (`for stage in STAGES[1:]`, :293). The
model changes its course at three points only: the describe-only verdict, the plan's part list
(how many SAM calls), and the S2 spill retry (inner loop, cap 1, not raised).

Explore (`apps/web/src/explore/`) is a perception-action loop with no model in it.

Tests: `tests/test_runner.py::test_describe_only_stops_before_segmenting` (:314),
`tests/test_runner_points.py::test_the_job_finishes_and_calls_sam_once_per_located_part_plus_the_retry` (:154),
`tests/test_live_ledger.py::test_the_run_stops_at_the_cap_before_sending` (:141),
`tests/test_live_client.py::test_each_job_counts_its_own_calls_and_shares_the_meter_and_ledger` (:162).

**Finding: the dollar budget is not enforced on live calls.** `CostMeter.check()`
(`app/meta/cost.py` :61-67) refuses a call past `budget_usd`, but nothing in `app/` calls it;
only `tests/test_meta.py::test_cost_meter_refuses_a_call_that_would_pass_the_budget` (:116)
does. The live path calls `meter.record()` after the response (`live.py` :249), which adds
the cost and logs a warning at 70 and 90 percent (`cost.py` :69-78). `runner.py` :105 maps
`BudgetExceededError` to "budget", but no live call raises it. The cost module's docstring
(`cost.py` :1-3) and `docs/SECURITY.md` :38 ("The budget stop counts per process") describe
a stop that does not run. What is enforced: call counts (per job, per run, fix cap 30 at
`app/figures.py` :302, questions per session `app/ask.py` `SessionCap` :287-299, rate limits).

Note, Dec 17, 2026 (INFO 7375 step 5): fixed in code. Each live call's worst case is held and checked before it is sent (`app/meta/live.py:227-243`, `app/meta/cost.py:69-88`), and the meter starts from the ledger's total (`app/meta/client.py:131`); tests in `tests/test_budget_stop.py`. The finding above is kept as written.

### 2. Tools and the permission policy

| Policy | Enforced where | Test |
|---|---|---|
| Standard models only, Contributor ids refused | `app/config.py` :166-175 (config load) | `tests/test_config.py::test_a_contributor_model_is_refused` (:219) |
| No live call without `LIVE=1`; LIVE never read from `.env` | `app/meta/live.py` :1-10, :64, :212 | `tests/test_live_gate.py` (:38, :44), network guard in `tests/conftest.py` |
| Per-job, per-run, fix and question caps | see above | see above |
| Key stays on the backend | `app/meta/live.py` `load_key`, `redact` :203 | `tests/test_live_ledger.py::test_an_error_is_logged_and_raised_with_the_key_redacted` (:185), `::test_load_key_never_puts_the_value_in_an_error` (:227) (test lines at the final commit; :169 and :199 at `219bf15`); no test checks the web bundle |
| Cross-site requests refused, rate limits | `docs/SECURITY.md`; middleware | `tests/test_cross_site.py`, `tests/test_rate_limit.py` |
| Answer may cite only this figure's part ids | per-figure JSON schema in `app/ask.py` | `tests/test_ask.py::test_code_keeps_two_sentences_known_ids_and_no_dashes` (:103), `::test_the_schema_makes_a_teacher_description_answer_name_a_described_part` (:230) |

**Gap:** no table of allowed (caller, model, endpoint). `LiveCaller.post_json`, `post_sse`
and `post_multipart` accept any `path`, `model` and `caller` string; `_admit` (:206-217)
checks only LIVE and the cap. The product calls are fixed by construction in
`app/meta/live_client.py` (s1 `/chat/completions` :224-227; s2 and fix `/responses`
:269-272, :300-303; ask `/asr/transcribe` :331-334 and `/chat/completions` :360-363). Four
dev tools call `LiveCaller` directly with their own caller names: `app/meta/smoke.py`
(`smoke`), `latency_spike.py`, `s2_bakeoff.py`, `sam_diagnostic.py`. `app/ask.py` receives a
full `MetaClient`, so nothing in code stops the question path from calling `segment`.

Note, Dec 17, 2026 (INFO 7375 step 6): fixed in code. One table of allowed (caller, model id, endpoint), `app/meta/permissions.py`, is checked first in `LiveCaller._admit` (`app/meta/live.py:242`); an unlisted call raises `PermissionRefusedError` before anything is sent. `app/ask.py` still receives a full `MetaClient`, but a `segment` call from the question path would be refused, since the table has no `ask` row for SAM. Tests in `tests/test_allowlist.py`. The gap above is kept as written. Correction, Dec 19, 2026 (review F10): a `segment` call from the question path would not be refused, since `segment` sends caller "s2" (`app/meta/live_client.py:318`); nothing in `app/ask.py` calls it.

### 3. Memory and state

SQLite jobs (`app/pipeline/jobs.py`, `db.py`); teacher edits as an append-only versioned log
(`app/pipeline/edits.py` :298-330); the stage cache keyed by content and pipeline version
(`app/pipeline/cache.py`, `runner.py` :226-240); published versions locked
(`app/figures.py` :115 refuses overwriting a version); `eval/live/ledger.jsonl`. Not kept:
question audio, transcript and text (`tests/test_ask_retention.py::test_a_question_leaves_no_audio_transcript_or_question_text_behind` :66);
camera frames stay in the browser.

### 4. Stop conditions not decided by the model saying it is done

S5 completes the job; describe-only is a verdict field the code acts on, not "done";
publish is refused on rule violations (409 `rules_violated`, `tests/test_api_figures.py` :674,
:712), on an unchecked rules report (409 `rules_unchecked` :730), and when nothing is
touchable (409 `nothing_touchable`, `app/figures.py` :170-181, test :988); call caps; S2 retry
cap 1. The dollar budget is not one of them today (see 1).

Note, Dec 17, 2026 (INFO 7375 step 5): the dollar budget is now one of them; see the note under 1.

### 5. Human gate

Approve: `check` edit (one or many parts), label, describe, accept a Fix outline, merge into,
add (`app/pipeline/edits.py` :1-23). Refuse: `delete`. Defer: leave a part unchecked; it is
raised on the sheet but not touchable, and Explore names it in the intro. Publish is the
sheet-level gate.

**Gap: the check is not bound to what the teacher saw.**
- `annotations()` (`edits.py` :162-180) builds `verified` by adding part ids from the edit
  log. Nothing removes an id, and nothing compares geometry.
- Part ids are positions in S2's list (`app/geometry/reconcile.py` :102, `r{i+1}`). A re-run
  that lists parts in another order would attach an old check to a different part (code
  inspection; not demonstrated).
- Probe B (fixture output, `packet/evidence/raw/2026-12-17-phase2-gate-probe.py` and `.txt`, run Dec 17): check r1 on a letter job,
  then a new job for the same figure on A4. r1's polygon changed (first point
  [73.99, 45.38] to [72.26, 57.54]) and r1 stayed touchable.
- Probe C (same run): the published `regions.json` carries `touchable` and
  `verified_by_teacher` per region and nothing about what was reviewed: no hash, no version
  shown, no time.
- Probe A (same run) did not show a gap: deleting r2 (r1's child) left r1's polygon the same
  (4402.5 mm2, 65 points). Recorded as inconclusive, not as a gap.
- Publish refuses only when no part is touchable; unchecked parts publish as untouchable.

## M. Still open on Dec 20, 2026

The Phase 10 and 11 items (the final checks, the merge and tag, the course folder and PR, the
zip and the Canvas text) are done: rows 27, 28, 37, 63, 90 to 92 and 107.

| Open item | Rows | Needs |
|---|---|---|
| Not done by Deepak: record 1. "Not verified" in Deepak's words: the recording's date filmed, voice and timestamps (the credits say the narration is synthetic; Claude Code read the times from the frames) | 75, 73 | Deepak |
| A permission gap stated, not fixed in code (review F10) | 22 | a code change, not planned |

## History of this file

The header this file carried until Dec 20, 2026, kept as written. Its row numbers are each one
less than the line they meant (55 and 56 meant 56 and 57, and so on), as were the row citations
fixed on Dec 20 in rows 24, 27, 43, 75, 110 and section M:

> Phase 0 survey, Dec 17, 2026, of `~/Downloads/talking-tactile` at `219bf15` (main, 1 commit after
> `hackathon-submission` = `6d81bf7`, which touches only `TODO.md` and `TRACKER.html`) and the course repo at `origin/main` `fa20c708`.
> Rows of A to J updated in place on Dec 19, 2026 to their status that evening, at `cd98f7a`, line numbers kept; rows 55, 56, 63 to 65, 72 and 80 to 83 and section M again later that evening, from Deepak's later answers (revs 669 to 684); rows 26, 27, 36, 62, 74, 89 to 91 and 106, section L's two "(to cite)" cells and section M again on Dec 20, 2026, after Phase 10 (the final checks on a clean tree) and Phase 11 (merge to main, tag `info7375-final`, course folder, zip, Canvas text); what is still open: section M.
> Moved into `packet/` after Phase 1 (decision "INFO 7375: packet layout"). Phase 2 mapping in section L, kept as written with dated notes.
