# Submission checklist — every requirement, its evidence, and its status

**Re-audited 2026-12-19, after the held-out run, the C-023 corrections and all six audit
rulings.** Audited against
[`assignments/assignment-final-project.md`](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/assignments/assignment-final-project.md)
and the four linked grading policies:
[ai-policy](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/ai-policy.md) ·
[frictional](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/frictional.md) ·
[github-submission](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/github-submission.md) ·
[relative-quartile](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/relative-quartile.md).

**Status key.** ✅ done and verifiable · ⚠️ partial, named below · ❌ absent ·
👤 **requires Ashwin personally** — Claude must not do it.

A note on the point values: the assignment's own table (25 / 25 / 50) scales the policy
pages, which are written as 10 / 10 / 20 out of 100. The policy pages also say
`fall-2025/`; the assignment says `fall-2026/first-name-last-initial/final-project/`, which
is what this folder is. Where the two disagree, the assignment governs.

---

## A. Implementation and explanation — 150 points

### A1. A working agentic system — 40 points

| Requirement | Evidence | Status |
|---|---|---|
| a **loop**: observes, decides, acts, records, stops | [`agent/loop.py`](../agent/loop.py); per-step journal in every `steps.json` | ✅ |
| **exits you designed** | `stop_reason` ∈ supported, insufficient_evidence, tool_error, step_budget, time_budget — **five**, and all five observed across the 61 preserved runs: 32 supported, 14 insufficient_evidence, 6 tool_error, 6 time_budget, 3 step_budget. **Corrected 2026-12-20:** this row said *"all six observed"* beside a list of five | ✅ |
| a **budget** | step budget 8, time budget 900 s, per-call deadline, prompt char budget against `input_token_ceiling()` | ✅ |
| **tools** | three read-only: `query_traces`, `read_deploys`, `read_logs` ([`agent/tools/`](../agent/tools)). **Corrected 2026-12-20:** this row said `read_traces`, which is not a tool name — `python3 -m agent tools` prints the real three, and a name off the list exits 2 | ✅ |
| **permission policy enforced in code** | [`agent/policy.py`](../agent/policy.py); a name off the list exits 2; `python3 -m agent tools` prints the allow-list | ✅ |
| **memory or state** | the run folder is the state: `evidence.json`, `claims.json`, `steps.json`, `manifest.json`, and the snapshot of `logs/ traces/ deploys/` | ✅ |
| a **stop condition that is not "the model said it was done"** | budgets and the checker; `supported` still requires every citation to resolve | ✅ |
| **runs from a fresh clone** | [`packet/artifact.md`](../packet/artifact.md) §3; and a `git archive` of the committed tree extracted into an empty directory with an empty `HOME` — the whole README block, the console build and `./mvnw package` from cold caches, recorded in [`STRANGER-RUN.md`](../STRANGER-RUN.md) appendix | ⚠️ **partly.** Fresh *checkout* and fresh *caches* are proven here; a **second machine** is now proven for the offline half only -- Pavithra Prasad ran the suite, claimcheck and the frontend from a zip of `f6673363` on her own Mac, 2026-12-20 ([`STRANGER-RUN.md`](../STRANGER-RUN.md) §4). Docker, the live service, Ollama and the gate have still run on exactly one machine. See F4 below and **Gap Account G6** in [`packet/audit-note.md`](../packet/audit-note.md), updated the same day |
| **tests** | **1,051**, `python3 -m unittest` (this row read **1,008** until 2026-12-20); floor checked externally by `scripts/verify_suite.py`; OK under Python **3.9.6 and 3.15.3**, both re-run 2026-12-20, and clean under `-W error::DeprecationWarning` | ✅ |

**Gaps:** *(as written before 2026-12-20: "the fresh-clone claim has only ever been exercised on this Mac, in a fresh extraction with an empty `HOME`. No second machine, and no second person.")* **Both halves of that are now out of date.** A second person ran it on a second machine on 2026-12-20 and the run is written up in [`STRANGER-RUN.md`](../STRANGER-RUN.md) §4. What is still gapped: she ran only the **offline** half -- the Python suite, claimcheck and the frontend. Docker, the live service, Ollama and the human gate remain single-machine, and that is what **Gap Account G6** still covers.

### A2. Evaluation — 30 points

| Requirement | Evidence | Status |
|---|---|---|
| **a held-out set** set aside before tuning | 7 of 18 scenarios, `split: held-out` in [`faults/catalogue.json`](../faults/catalogue.json), written before any run | ✅ |
| run **after** a freeze | `freeze-1-2026-12-18`, 19 files, [`eval/FREEZE.md`](../eval/FREEZE.md), `scripts/verify_freeze.py` | ✅ |
| held-out actually run | attempt 1 lost to system sleep ([`eval/HELD-OUT-ATTEMPT-1.md`](../eval/HELD-OUT-ATTEMPT-1.md), preserved in full); **attempt 2 clean — 0 s asleep, 42 live calls, 0 failed calls** — [`results/held-out-A.json`](../results/held-out-A.json), [`results/held-out-B.json`](../results/held-out-B.json) | ✅ both attempts reported separately |
| **at least five deliberate failure cases** | [`docs/DELIBERATE-FAILURES.md`](DELIBERATE-FAILURES.md) — each one's trap, expected behaviour, observed behaviour, evidence. **All five complete, 2026-12-19.** Six agent diagnoses scored across them, **all six `incorrect`, every citation verified**; two of the five decoys caught the agent; on `queue-backlog-02` the **baseline scored `correct` where the agent did not** | ✅ all five |
| **honest statement of what the sample can and cannot show** | [`eval/DEV-RESULTS.md`](../eval/DEV-RESULTS.md) limitations, 7 items | ✅ |
| **claims no stronger than the evidence** | three numbers never merged; `unscored` is 0 in every arm of every scored report; a test fails the build on a headline percentage | ✅ |
| **both human passes closed** | **35 of 35 applicable claims labelled, 30 of 30 applicable verdicts recorded**, by Ashwin against the frozen rubric; `python3 scripts/scoring_progress.py` prints it | ✅ |
| **the result, reported whatever it is** | [`eval/FINAL-RESULTS.md`](../eval/FINAL-RESULTS.md): citation validity **35 of 35 Claim records / 92 of 92 references**, claim support 2 of 11 on held-out, **diagnosis accuracy 0 of 14 on held-out** broken out by how each was decided; the experiment B baseline ends one ahead on each split — **one discordant scenario, exact McNemar p = 1.00**, reported as no demonstrated benefit rather than as baseline superiority | ✅ reported, not buried, and not overstated in either direction |

**Gaps:** two of the four reports are still **not reportable as clean**: dev A and held-out A,
because all 18 experiment A baseline runs truncated at the 8192 context ceiling and produced
parse failures. That is recorded in each report's own `not_cleanly_reportable` field rather than
hidden, and it means **experiment A has no baseline comparison in either split**. Scoring being
complete and a comparison being clean are different things, and the console reports held-out as
`partial` for exactly this reason.

**Three versions of every report** (C-027), never merged: the frozen original, its C-023
corrected companion, and a scored report regenerated against the completed labels. No model was
re-run to produce the third — `scripts/make_scored_reports.py` rebuilds from the preserved run
records with the frozen harness and then applies C-023, and hashes all eight preserved files
before and after to prove it wrote beside them. Two defects were caught building it: the
correction script writes a `-corrected` sibling rather than correcting in place, and the harness
echoes its `--labels` path into every `decided_by`, which put an absolute home-directory path
into a committed report that `privacy_check.py` is structurally unable to see (C-017.3 exempts
`results/`). Both pinned by `tests/test_scored_reports.py`.

**Two reporting defects Ashwin found in the frozen harness** (C-023) are corrected in separate
`*-corrected.json` companions, never in place: a missing diagnosis was being scored as a confident
wrong one (D4 applied before checking a draft existed), and dev model calls were being counted into
held-out totals (108/102 reported against 42/41 actual). The frozen originals are untouched and
20 regression tests pin both defects.

### A3. Control — 30 points

| Requirement | Evidence | Status |
|---|---|---|
| **human gate bound to what the approver saw** | `fingerprint = sha256(diagnosis + action + evidence_version + world_version)`; approval names the first 12 chars | ✅ |
| exercised by a person, not a fixture | Ashwin's live sequence: approve → `fingerprint_changed` → `approval_spent`, in `evidence/approvals/gate-log.jsonl` | ✅ |
| **data boundary** | [`packet/data-boundary.md`](../packet/data-boundary.md), [`docs/DATA-POLICY.md`](DATA-POLICY.md); all data synthetic | ✅ |
| **action-surface map** | [`packet/action-surface-map.md`](../packet/action-surface-map.md) | ✅ |
| **ownership and the things it must never do** | [`packet/brief.md`](../packet/brief.md) | ✅ |

### A4. The controlled failure and the audit — 20 points

| Requirement | Evidence | Status |
|---|---|---|
| **predicted first** | `contracts/CONTRACT.md` §6, written before any module | ⚠️ contract and first code landed in one commit; `packet/premortem.md` §1 says so |
| **triggered on purpose** | `python3 -m tracecase change-demo` | ✅ |
| **caught by an independent check** | release refused `fingerprint_changed`, then `approval_spent` on retry | ✅ |
| **recovered with review** | [`docs/CONTROLLED-FAILURE-RECOVERY.md`](CONTROLLED-FAILURE-RECOVERY.md); Ashwin performed the recovery himself | ✅ |
| **audit note** with findings judged by you | [`packet/audit-note.md`](../packet/audit-note.md) §2 | ✅ **all six ruled in your own words, 2026-12-19**; F6 classified a preventive correction |
| **Gap Account** | [`packet/audit-note.md`](../packet/audit-note.md) §4, items G1–G7 | ✅ signed off 2026-12-19 (§5): six accepted, one corrected, one qualified, **G7 added** |

### A5. Packet integrity and the decision — 15 points

| Requirement | Evidence | Status |
|---|---|---|
| **ten linked documents** | all ten in [`packet/`](../packet) | ✅ |
| **whose links hold** | `python3 scripts/claimcheck.py` — **643 links, 0 broken**; 91 checkable command paths all resolve | ✅ |
| **the sign-off with real "Not checked" entries** | [`SIGNOFF.md`](../SIGNOFF.md) | ✅ **SIGNED — NARROW**, 2026-12-19, with six "not checked" entries and five things not claimed |
| **the driver's seat** | [`SOURCES.md`](../SOURCES.md), [`MY-WORDS.md`](../MY-WORDS.md) | ✅ 14 errors Ashwin caught, listed; the scoring protocol stated step by step |
| **ship / narrow / defer / stop, evidence-based** | [`packet/transfer-reflection.md`](../packet/transfer-reflection.md) §3 | ✅ **NARROW**, 2026-12-19, with reasons and five conditions that would change it |

### A6. The demo and the stranger run — 15 points

| Requirement | Evidence | Status |
|---|---|---|
| **recording, ≤ 5 minutes**, narrated as yourself | **3:21**, recorded 2026-12-20 against `20cddd43`, narrated by Ashwin -- [`docs/RECORDING.md`](RECORDING.md) | ✅ |
| recording **shows what it claims** | checked frame by frame and, separately, against its audio. On screen: `verify_freeze` UNCHANGED; the replay run with `--evidence-root` so no 62nd folder is written on camera; `rm_rf` refused as not in the allow-list; the sandbox printing *“the real gate log is NOT the one being written”*; `approve` refused `not_a_tty`; the approver's own note calling `dp-0002` a temporary mitigation; gate-log entries 21/22/23; and the held-out reports including experiment A's *“NOT A CLEAN RESULT”* truncation caveats | ✅ |
| filename + SHA-256 in the repo, MP4 kept out of git | `Thankachan_Ashwin_INFO7375_FinalProject_demo.mp4`, 11,406,493 bytes, SHA-256 `cdbb54c054d63485393d323809daaaf36d5bfcab71e9bd1be2ca4f1381054ad8`, all three recorded in [`docs/RECORDING.md`](RECORDING.md). `.gitignore` excludes `*.mp4` and `*.mov`; `git ls-files` lists neither | ✅ |
| **`STRANGER-RUN.md`** | **performed 2026-12-20** — [`STRANGER-RUN.md`](../STRANGER-RUN.md) §4: Pavithra Prasad, her own Mac (macOS 26.5.2, Python 3.13.1, Node 22.23.5), commit `f6673363` from a zip. Who, what she ran, what happened, what confused her, where she used help, what she did not attempt. §5 is the seven changes with commits, §3b keeps the earlier automated review separate, and the appendix keeps the clean-clone self-check separate from both | ✅ |
| a README that **survives** a stranger | **tested, and it did not — then it was fixed.** She needed help at four points: which folder, what order, what to do at an unexpected `Your name:` prompt, and `./scripts/dev-ui.sh`. The README gained a Quick start; the prompt was a real defect (`162f529e`) | ✅ tested, honestly reported |
| the prediction, scored against the run | **P-R3 was wrong on the half it covered.** It predicted the offline parts would be straightforward and Docker would be the problem; the offline parts are where she got stuck, and she never reached Docker. [`STRANGER-RUN.md`](../STRANGER-RUN.md) §2 | ✅ compared, not quietly dropped |

**Both halves are now done.** *(This paragraph read, until 2026-12-20: "The stranger run is
complete and reported with its failures. The demonstration is not: no recording exists... the
honest reading is roughly half of the 15.")* The recording was made on 2026-12-20, runs 3:21
against a 5:00 ceiling, and its filename, byte count and SHA-256 are in
[`RECORDING.md`](RECORDING.md). **The link landed later the same day, so all six values are
final.** `scripts/package_canvas.py` parses that table, compares every cell to the file on disk,
and has built the Canvas ZIP from it -- which is the check the GitHub-posting criterion scores
when it asks for *"the recording's link, filename, and checksum."*

---

## B. Frictional — 25 points

**Refreshed 2026-12-19, after R5.** The five rows below are the generic Frictional rubric; the
final project scores this category on **four** criteria worth 8 / 8 / 5 / 4, and
[`FRICTIONAL.md`](../FRICTIONAL.md) carries an index mapping each of the four to where it is
answered.

| Criterion | Evidence | Status |
|---|---|---|
| your attempts (8) | [`FRICTIONAL.md`](../FRICTIONAL.md) — fifteen dated entries, 2026-12-14 to 2026-12-20 | ✅ every one an unsuccessful attempt or a correction |
| friction and response, not invented (part of 8) | same | ✅ the friction is dated and reproducible; nothing invented |
| human and AI contributions (5) | *What I took from Claude, and what I did not* + [`SOURCES.md`](../SOURCES.md) | ✅ written 2026-12-19 in Ashwin's words, six decisions with commits beside them |
| learning and uncertainty (part of 8) | *What I would do differently*, plus *What is still unresolved, as of 2026-12-19* | ✅ seven changes, each matched to done / retrofitted / not started |
| traceable to commits, prompts, tests (4) | dated entries; **27 commit hashes checked against `git log`** on 2026-12-20, all of which resolve (the five remaining hex strings are fingerprints, labelled as such), each one named beside the claim it supports; the directory's full history is `git log --oneline -- fall-2026/ashwin-t/final-project` — over eighty commits on 2026-12-20, and the total is deliberately not pinned in prose because it moves with every commit | ✅ |

**Claude did not write the two reflective sections.** An earlier attempt to draft first-person
entries in Ashwin's voice was blocked, correctly, and is recorded in `SOURCES.md`. What Claude
added beside them on 2026-12-19 is an evidence table and a done/not-done table, both labelled as
not his words.

---

## C. GitHub version posting — 25 points

| Criterion | Evidence | Status |
|---|---|---|
| correct location | `fall-2026/ashwin-t/final-project/` | ✅ |
| complete, organised; caches omitted | **1,227 tracked files** as of 2026-12-20 (**1,185** at commit `8f2379ff`); **0 tracked caches, `.pyc`, `node_modules` or `.DS_Store`** | ✅ |
| usable README | [`README.md`](../README.md) | ✅ **since 2026-12-19.** The gate walkthrough is `gate_sandbox.py show dev-stale-cache-01-live-06`; `demo-integration` appears only as a preserved refusal. The whole *Running it* block was executed top to bottom from a fresh extraction on 2026-12-20 |
| identifiable submitted revision, **pushed** | **pushed 2026-12-20** with his authorisation. `origin/main` was merged with an ordinary `--no-ff` merge -- 0 conflicts, upstream touching 0 files under `fall-2026/ashwin-t/` and his commits touching 0 files outside it -- and the merged project tree hashed identically to the pre-merge tree. First merge commit `1a87dfc11d7ca1a5d9d82841a5357c2468cb3794`; classmates pushed again twice while this was in flight, so the sequence was repeated -- each time re-checking that upstream touched 0 files under `fall-2026/ashwin-t/`, that the project tree hashed identically before and after, and that every prior commit stayed an ancestor. The documentation corrections of 2026-12-20 are pushed. The exact submitted revision is named in the Canvas text, not here, so this row cannot go stale against it | ✅ |
| Canvas names the exact commit + run instructions | not yet submitted | ❌ 👤 |
| recording link, filename, checksum | **all six values final** in [`docs/RECORDING.md`](RECORDING.md), link included, and the machine validator passes 11 of 11 checks against the file on disk; the MP4 stays out of git (`.gitignore` excludes `*.mp4` and `*.mov`) and ships in the Canvas ZIP | ✅ |
| no credentials, restricted data, private conversations | [`scripts/privacy_check.py`](../scripts/privacy_check.py) scans **`git ls-files` — what actually goes to GitHub — and the Canvas ZIP with `--zip`**: CLEAN over 1,227 tracked files as of 2026-12-20. Sanitising `presentation/` copies alone would not have prevented publishing the originals. | ✅ |
| machine-specific paths | deliberate per C-017.3; `presentation/` copies are clean | ✅ see below |

**The absolute-path finding, corrected.** My first reading of this called it an open issue. It
is not: **C-017.3 already decided it deliberately on 2026-12-17.** Files on disk keep their
absolute paths on purpose — *"the originals are the measurement record, and a record someone has
been through with a text editor is not evidence of anything"* — and three mechanisms carry the
submitted surface instead:

| mechanism | covers |
|---|---|
| `api/server.py` collapses the home prefix to `~` over the whole serialized body | every API response, at the one point they all pass through |
| `web/e2e/console.spec.ts` | asserts no screen renders a `/Users/` path |
| `scripts/sanitize_presentation.py` | writes sanitised **copies** under `presentation/`, with `--check` failing if one is stale |

What *was* genuinely wrong: the sanitiser's `SUBMITTED` list named `results/dev-A.json` by hand,
so `results/dev-B.json` and both held-out reports had no sanitised copy and the list stayed
correct-looking while three went missing. Fixed 2026-12-19 by building the list from the
directory, which cannot fall behind. `presentation/` now holds all four reports and all eleven
packet documents, and `grep -r "/Users/ashwinthankachan" presentation/` returns nothing.

Remaining, and genuinely a judgement call: the three pasted terminal lines in
`packet/artifact.md` (a Maven home and two Docker socket errors). The sanitised copy at
`presentation/packet/artifact.md` already redacts them; the original keeps them because it is
quoted output. Nothing further is needed unless you want the tracked original changed too.

## D. Relative Quartile — 50 points

Not a checklist: assigned by the instructor after reviewing the cohort. What it compares, and
where this project stands:

| What reviewers compare | Where it is strong | Where it is weak |
|---|---|---|
| specificity and contribution | **28** numbered contract changes, C-001 to C-028 (this row read **24** until 2026-12-20), each with the rejected alternative | — |
| execution and evidence | **1,051** tests (this row read **1,008** until 2026-12-20), a live 7B model, a human scoring pass, a freeze that verifies, **a held-out run after that freeze with the failed first attempt preserved** | n = 11 dev + 7 held-out, no variance, single rater |
| understanding and judgment | the three numbers never merged; the citation ladder | the agent's diagnosis accuracy is low and is reported as such |
| refinement and communication | ten linked documents, 0 broken links, a console, and a 3:21 recording that ends on the result rather than softening it | ✅ |
| honesty about verification | the withdrawn latency claim, the preserved failed attempt, the corrected audit note | — |

---

## E. Cross-cutting rules

| Rule | Status |
|---|---|
| **honesty rule** — past tense only for what ran | ✅ enforced; `sanitize_presentation.py --check` in CI-style use |
| every mock-up and seeded run labelled | ✅ the replay transcript says so in its own `note` |
| **no real data** — synthetic and a fictional persona | ✅ gate evidence uses "Priya Raman, on-call engineer" |
| able to explain any line | 👤 yours |
| `SOURCES.md` names what Claude contributed | ✅ three roles kept apart: Claude's transcription, the external AI-assisted review's recommendations, and Ashwin's decisions |
| third-party licences | ✅ [`SOURCES.md`](../SOURCES.md) §3 — every direct npm package with version and licence (16 MIT, 2 Apache-2.0, 1 ISC, 2 OFL-1.1), the Java side, the container images, and a note that transitive deps are not audited |
| **frontend/backend integration** | ✅ see §F — five findings, three now pinned by tests, two operational and documented in the README |
| **live service integration** | ✅ Docker, Postgres, Redis, Spring Boot, the worker and all five faults run 2026-12-19; three defects found and fixed — [`docs/LIVE-SERVICE-VERIFICATION.md`](LIVE-SERVICE-VERIFICATION.md) |
| **the service's test coverage is narrow** | ✅/⚠️ `service/src/test` held nothing until 2026-12-19; it now holds `LiveDefectRegressionTest` — **3 integration tests, 0 failures**, real Postgres and Redis via Testcontainers, mutation-checked against all three fixes ([`docs/LIVE-SERVICE-VERIFICATION.md`](LIVE-SERVICE-VERIFICATION.md)). They cover the three live defects only: no HTTP-layer test, no test for the other four faults. [`tests/test_service_live_defects.py`](../tests/test_service_live_defects.py) keeps the source-level guards, which run with no Docker and no JVM |

---

## F. Frontend and backend integration — the findings you raised

These are not rubric line items of their own; they feed A1 (a working system), A5 (packet
integrity) and A6 (a README that survives a stranger). Every one of them is a case where two
components each passed their own tests and failed when connected — the same shape as audit
finding F2, which is why they are collected here rather than scattered.

| # | Finding | How it was found | State |
|---|---|---|---|
| I1 | **The API chose which evaluation report to show by file modification time.** A corrected companion is always newer than the frozen original, so the console would have shown a corrected report labelled as the frozen one — silently, and in exactly the place the project's whole claim rests. | Ashwin, reviewing the C-023 correction | **Fixed.** [`api/reader.py`](../api/reader.py) now chooses the original **by rule, never by date**, and says so in the `chosen_because` field it returns. |
| I2 | **The frontend had no way to tell a frozen report from a corrected one.** Both were just rows. | same review | **Fixed.** [`web/src/pages/Evaluation.tsx`](../web/src/pages/Evaluation.tsx) derives `frozenReports` and `correctedCompanion` separately and renders an amber `correction-notice` banner: *"You are reading the frozen report, not the corrected one."* Pinned by a Playwright test, *the frozen report and its corrected companion are never confused*. |
| I3 | **`results/heldout-2-sleep-audit.json` was being served as a "frozen harness report."** The reader globbed `results/*.json` and trusted the directory. | caught while fixing I1 | **Fixed.** A row is a report only if it carries `harness_version`. |
| I4 | **The running API server kept serving stale code after `api/reader.py` changed.** The e2e suite saw `chosen_is_corrected: undefined` against source that plainly set it. | the e2e failure itself | **Fixed for this machine** (server restarted) and **it is a stranger-run hazard**: the README must say the API has no reload. **Written into the README on 2026-12-19** — [`README.md`](../README.md), *"The adapter does not reload."* This cell said *"Not yet written into the README"* until 2026-12-20. |
| I5 | **Vite binds IPv6 `localhost` only.** `curl 127.0.0.1:5173` returns `000` while `curl localhost:5173` returns `200`. | the first health check | **Understood, not a defect.** It will read as a broken install to a stranger who tries the dotted address. **In the README since 2026-12-19** — the `localhost`, **not** `127.0.0.1` note under *Running it*; also trap 1 in [`STRANGER-RUN.md`](../STRANGER-RUN.md). This cell said *"Belongs in the README's troubleshooting line"* until 2026-12-20. |

**What is still unguarded.** I1 through I3 are each pinned by a test now (6 API tests in
`ACorrectedReportIsNeverShownAsTheFrozenOne`, 1 Playwright test). I4 and I5 are *operational*
integration facts with no test that can catch them, because no test starts the servers the way a
stranger would. The clean-clone run in §H item 4 is the only thing that would.

---

## G. What is left, in order

> **Two different `G` series exist in this project and they are not the same list.**
> `packet/audit-note.md` §4 numbers the **Gap Account** G1–G6 — things nobody can rule out, and §5 adds G7. The
> open items below used to continue that numbering from G7, which read as if they were more Gap
> Account entries. They are not, so they are the **R** series ("remaining"), R1–R10 since
> 2026-12-19. Any `G<n>` anywhere in this
> repository means the Gap Account.

**Done since the last pass:**

| | Item | Evidence |
|---|---|---|
| ✅ | the `demo-integration` walkthrough replaced with a verified one | `README.md` § Running it; three commands, three exit codes |
| ✅ | README + packet reconciled with the implementation | commit *Reconcile the README and the packet…* |
| ✅ | clean-clone verification into a temp directory | [`STRANGER-RUN.md`](../STRANGER-RUN.md) Appendix |
| ✅ | five-minute demo plan | [`docs/DEMO-SCRIPT.md`](DEMO-SCRIPT.md) |
| ✅ | stranger-run handoff | [`STRANGER-RUN.md`](../STRANGER-RUN.md) §3a, with three traps deliberately withheld |
| ✅ | the independent review's patch, reviewed and integrated | commit *Integrate the independent review's reporting patch…* |
| ✅ | the live service: Docker, Postgres, Redis, Spring Boot, worker, five faults | [`docs/LIVE-SERVICE-VERIFICATION.md`](LIVE-SERVICE-VERIFICATION.md) |
| ✅ | the Playwright suite the review could not launch | **70 passed, 0 skipped** |
| ✅ | the five deliberate failure cases, individually | [`docs/DELIBERATE-FAILURES.md`](DELIBERATE-FAILURES.md) |
| ✅ | `SOURCES.md`: scoring protocol, review assistance, every licence | [`SOURCES.md`](../SOURCES.md) §1 and §3 |
| ✅ | **held-out claim support, all three batches** | **11 of 11 labelled**, transcribed verbatim and read back |
| ✅ | **held-out diagnosis verdicts** | **9 recorded** — 5 agent, 4 baseline — transcribed verbatim and read back |
| ✅ | **the four baseline diagnoses no tool reported as outstanding** | C-026; found by Ashwin reading the report, fixed in `scripts/scoring_progress.py` with 9 tests |
| ✅ | **the scored reports** | `results/*-scored.json` ×4, C-027, `make_scored_reports.py --check` |
| ✅ | **the two held-out deliberate-failure cases** | [`docs/DELIBERATE-FAILURES.md`](DELIBERATE-FAILURES.md) §4 and §5 |
| ✅ | **the final results write-up** | [`eval/FINAL-RESULTS.md`](../eval/FINAL-RESULTS.md) |
| ✅ | the gate-log contamination, annotated not deleted | C-025; `scripts/gate_sandbox.py` + 9 tripwire tests |
| ✅ | what changed since the October pitch | [`docs/PITCH-DELTA.md`](PITCH-DELTA.md) |
| ✅ | the Canvas packaging checklist | [`docs/PACKAGING.md`](PACKAGING.md) |

**Still open:**

**Expanded 2026-12-19 from seven rows to nine, each naming one file and one place in it.**
The old R1–R7 bundled several distinct confirmations under single labels — "the recording" hid
six values in a file that did not exist, and `brief.md` and `premortem.md` were not in the list
at all even though both carry a `DRAFT — needs Ashwin's confirmation` banner. A checklist that is
vaguer than the thing it tracks is the same failure as a packet index that understates its packet.

| # | Item | File and place | What is there now |
|---|---|---|---|
| ~~R1~~ | **The brief's framing and its judgement** | [`packet/brief.md`](../packet/brief.md) §1 *The need* and §6 *What would make it inappropriate* | ✅ **Confirmed by Ashwin, 2026-12-19, with one refinement**, recorded verbatim in [`packet/brief.md`](../packet/brief.md) §6.1: TraceCase is retained for supervised investigation, evidence collection and proposal review, and withdrawn from autonomous remediation or any setting where a wrong recommendation could be acted on without independent verification. Neither §1 nor §6 was rewritten; the refinement is added beside them. Does **not** pre-empt R4 |
| ~~R2~~ | **Premortem sign-off** | [`packet/premortem.md`](../packet/premortem.md) — the banner, plus §2 *Why I expected this* and §5 *Predictions I got wrong* | ✅ **Confirmed by Ashwin, 2026-12-19, with a clarification**, recorded verbatim in §6 of that file. §2 and §5 now open by stating they are **retrospective, written after implementation**; §1 keeps the exact git chronology and the three things git does not prove. The document does not claim to have existed before the code — **the prediction** is what is dated 62 days earlier |
| ~~R3~~ | **Gap Account sign-off** | [`packet/audit-note.md`](../packet/audit-note.md) §4, G1–G7 | ✅ **Signed off by Ashwin, 2026-12-19**, recorded verbatim in §5 of that file. All six accepted — G1 with a correction, G6 with a qualification — and **a seventh added: G7, human identity and approval provenance.** A terminal check establishes a terminal, not a person; the 19 unflagged gate-log entries are not 19 human reviews. His closing line: the sign-off **does not authorize production deployment or autonomous remediation** |
| ~~R4~~ | **Ship / narrow / defer / stop** | [`packet/transfer-reflection.md`](../packet/transfer-reflection.md) §3, plus §4 and §5 | ✅ **NARROW**, decided 2026-12-19. Retained for supervised investigation, evidence verification and proposal review in controlled environments; autonomous remediation and production decision-making excluded. Reasons, five conditions that would change it, and §4 and §5 all in his words. Every number in the decision is checked against the repository beside it |
| ~~R5~~ | **The two Frictional reflections** | [`FRICTIONAL.md`](../FRICTIONAL.md) — *What I took from Claude, and what I did not*, and *What I would do differently* | ✅ **Both written 2026-12-19 in his words.** Six accept/modify/reject decisions with commits beside them, and seven things he would do differently each matched to whether it is done, retrofitted or still open. An index maps all four Frictional criteria to where they are answered |
| ~~R6~~ | **`SIGNOFF.md`** | [`SIGNOFF.md`](../SIGNOFF.md) | ✅ **SIGNED — NARROW, 2026-12-19, Ashwin Sunil Thankachan.** Five checks he personally ran, each mapped to the file or log entry that records it; six things not checked; five things not claimed. Autonomous remediation and production deployment **withheld**. `package_canvas.py` no longer refuses on this file |
| ~~R7~~ | **The recording’s six values** | [`docs/RECORDING.md`](RECORDING.md) | ✅ **all six filled 2026-12-20** from the file itself: filename `Thankachan_Ashwin_INFO7375_FinalProject_demo.mp4`, 11,406,493 bytes, SHA-256 `cdbb54c0...`, duration 3:21, recorded against `20cddd43a47f3765d53d8487be4ad8d0a3f37c59`. **The link is the one value still blank** and `scripts/package_canvas.py` validates all six, so it must be filled and committed before R10 |
| ~~R8~~ | **The recording itself**, ≤ 5:00 | the file, [`docs/RECORDING.md`](RECORDING.md); plan in [`docs/RECORDING-PLAN.md`](RECORDING-PLAN.md), narrative in [`DEMO-SCRIPT.md`](DEMO-SCRIPT.md) | ✅ **made 2026-12-20, 3:21 against a 5:00 ceiling.** Narrated by Ashwin; reviewed independently against its audio, and here frame by frame. It shows the freeze check, the replay run with `--evidence-root`, the refused tool, the sandboxed gate refusing `not_a_tty`, the approver’s own note, gate-log entries 21/22/23, and both held-out experiments including experiment A’s truncation caveats. It ends on **0 of 14** without softening it |
| ~~R9~~ | **The stranger run** | [`STRANGER-RUN.md`](../STRANGER-RUN.md) §4 and §5 | ✅ **Performed 2026-12-20 by Pavithra Prasad**, on her own Mac, from a zip of commit `f6673363`. §4 is her account — environment, what she ran, what happened, what confused her in her own words, where she used help, and what she did not attempt. §5 is the seven changes with commits. One real defect: the suite stopped and waited for input. The fallback section was not needed |
| R10 | **The Canvas submission** (the push is done) | — | Commit hash (40 characters), repository URL and path, run instructions, the recording link + filename + SHA-256, and `Thankachan_Ashwin_INFO7375_FinalProject.zip` |

Ten rows, not nine: R8 and R10 are acts rather than documents, and they are listed because the
Frictional and GitHub-posting rubrics score them separately from the code.

---

## H. Points at risk, honestly

| Band | Points | At risk | Why |
|---|---|---|---|
| A1 working system | 40 | low | fresh-clone verified; **a second machine is now covered for the offline half** (Pavithra Prasad, 2026-12-20, `f6673363`). Docker, the live service, Ollama and the gate are still single-machine -- **Gap Account G6**, narrowed not closed |
| A2 evaluation | 30 | low | held-out ran clean, five deliberate failures written up, **both human passes closed (35/35, 30/30)**; the residual risk is that the **baseline arm** of `dev-A` and `held-out-A` is not `reportable_as_clean` — 11 and 7 scenarios truncated at the provider's input-token ceiling — so experiment A has no baseline comparison. The **agent** arm is `reportable_as_clean: true` in all four reports |
| A3 control | 30 | low | gate exercised live by you, logged, fingerprint-bound |
| A4 failure + audit | 20 | low | all six findings ruled and the Gap Account signed off 2026-12-19 (**R3**), with a seventh gap added. Nothing left |
| A5 packet + decision | 15 | low | **complete.** Ten documents, 0 broken links, the decision made (**NARROW**, R4) and the sign-off signed with a restricted scope (**R6**). `brief.md` (**R1**), `premortem.md` (**R2**) and the Gap Account (**R3**) all confirmed 2026-12-19 |
| A6 demo + stranger run | 15 | low | **both halves done.** Stranger run performed and reported with its failures (2026-12-20, Pavithra Prasad); recording made 2026-12-20, 3:21, verified against both its picture and its audio. What remains is clerical: the link, and the push |
| B Frictional | 25 | low | all four criteria answered; **R5 written 2026-12-19 in your voice**, and the 2026-12-17 unresolved list is preserved with a dated reconciliation beside it |
| C GitHub posting | 25 | **high** | nothing is pushed |
| D Relative quartile | 50 | n/a | instructor's judgment |

**Nothing on this checklist is now blocked on Claude.** Both scoring passes closed on
2026-12-19 and every item that was waiting on them is done: the scored reports (C-027), the two
held-out deliberate-failure cases, `eval/FINAL-RESULTS.md`, and the console and documents
reconciled to the final numbers.

**The decision is made.** [`SIGNOFF.md`](../SIGNOFF.md) reads **SIGNED -- NARROW**, with a
restricted scope and real "Not checked" entries. No document should describe the decision as
pending; `scripts/package_canvas.py` refuses to build while the word "pending" appears there, and
it does not.

**One consent item is outstanding and is not blocking.** Pavithra Prasad's three screenshots are
held privately and are **not** published; publishing them would need her explicit consent and a
personal-data check first (see [`STRANGER-RUN.md`](../STRANGER-RUN.md) §4). The default is that
they stay private, which costs nothing -- every claim that cites them is independently supported.

**R1 to R9 are closed.** R1 to R6 closed 2026-12-19; **R8, the recording, was made 2026-12-20**,
**R7, its six values, was completed from it the same day**, and **R9, the stranger run, closed
2026-12-20**. The merge and push happened on 2026-12-20 with his authorisation, and the Canvas ZIP
was built from the pushed commit.

**What is left is 👤 R10, the Canvas submission, which is his alone** -- plus one documentation
commit held locally for his review, after which the push and the ZIP are regenerated so the Canvas
ZIP and the GitHub folder agree about the recording, which the GitHub-posting rubric scores
directly.

**The push also has to cross 351 upstream commits.** `origin/main` has moved on with other
students' folders since the merge base `5a2d1cb1`. Upstream touches **0 files** under
`fall-2026/ashwin-t/`, our commits touch **nothing outside it**, and a dry-run merge in a
throwaway worktree was clean with **0 conflicts**. Merge, do not rebase: a rebase rewrites every
local hash and **35 real commit hashes are cited in these documents**, which the Frictional
traceability criterion scores.
