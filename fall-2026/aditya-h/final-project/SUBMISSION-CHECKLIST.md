# Submission checklist (INFO 7375 final project, due Sun 2026-12-20, 11:59 pm ET)

Kept by Claude Code against the Canvas rubric Aditya pasted at the start (250 points: implementation and explanation 150, FRICTIONAL 25, GitHub posting 25, relative quartile 50). Updated 2026-12-20, after unblinding and the evaluation write-up (`evidence/evaluation-results-2026-12-20.md`). **Aditya** marks work that must be his own words, actions or decisions. Times are estimates.

---

## P0: mandatory, in working order (finish all of these before submitting)

| # | Item | Rubric line | Owner | Est. |
|---|---|---|---|---|
| 1 | [x] **Blind grading** of all 20 briefs in `eval/blind/grades.csv`, using `eval/GRADING-GUIDE.md`. No blanks, nothing excluded | Evaluation (30) | **Aditya** | 2–3 h |
| 2 | [x] **At least 5 failure cases** from held-out briefs in `eval/FAILURE-CASES.md` | Evaluation: "at least five deliberate failure cases" | **Aditya** | in 1 |
| 3 | [x] Commit the completed grades **before** unblinding; then Aditya runs `score`; then commit the key, checked against its hash `4a11ff37…` | Evaluation; honesty | Claude Code / **Aditya** (runs `score`) | 10 min |
| 4 | [x] Results against `packet/plan.md` §10, unchanged: held-out and all-20 views; partial runs reported; fill in the after-unblinding failure-case fields from the logs | Evaluation: "claims no stronger than the evidence" | Claude Code drafts, **Aditya** checks | 45 min |
| 5 | [x] **Audit predictions** (f0faab0), written *before* the review | Controlled failure and audit (20) | **Aditya** | 15 min |
| 6 | [x] Independent review (18 findings, `evidence/audit/reviewer-report.md`) by a fresh reviewer subagent that is not given those predictions | same | Claude Code | 30 min |
| 7 | [x] **Judge each finding** (genuine or false positive; all genuine or partly) and write the **Gap Account** (what a reviewer of that kind could never reach) | same | **Aditya** | 30–45 min |
| 8 | [x] `packet/audit-note.md`: predictions, findings with his judgements, failed cases, Gap Account | same, plus packet | Claude Code assembles, **Aditya's** judgements and words | 20 min |
| 9 | [x] (drafted 2026-12-20; Aditya to check) `packet/evidence.md`: exact commands and observed results, **separated into code inspection, fixture output, model output and human observation** | Packet | Claude Code drafts, **Aditya** checks | 45 min |
| 10 | [x] (drafted 2026-12-20; Aditya to check) `packet/artifact.md`: the working system and the exact way to run it | Packet | Claude Code drafts, **Aditya** checks | 20 min |
| 11 | [x] (signed by Aditya 2026-12-20, `SIGN-OFF.md`) **Sign-off**: what was checked and how, real **"Not checked"** entries, what is not claimed, signed or withheld. **Driver's seat**: what Claude did, what Aditya did, and why that part stays his | Packet integrity and decision (15) | Claude Code proposes a "not checked" list; **Aditya** writes and signs | 30 min |
| 12 | [x] (decision: **narrow**) `packet/transfer-reflection.md`: what he will hand to an agent, what he will keep practising, and the **ship / narrow / defer / stop** decision with reasons from the evidence | same | **Aditya** | 30 min |
| 13 | [x] (done 2026-12-20: outside tester on Linux, S01 through both gates, 8 difficulties; exports kept with checksums in `evidence/stranger-run-2026-12-20/`; README and ROADMAP S1–S6 updated) **Stranger run** and `STRANGER-RUN.md`: who, what they did, where they got stuck, what changed. If no one is available, the rubric allows saying so and describing a clean-clone test he did himself | Demo and stranger run (15) | **Aditya** (and the friend) | 30–60 min |
| 14 | [x] (06361e5) **`FRICTIONAL.md`**: specific attempts and what happened; what he checked, changed or learned, including what is unresolved; what he accepted, changed or rejected from Claude; links to commits, prompts and tests. Worth **25 points** | FRICTIONAL (25) | **Aditya** (Claude Code can list commit hashes to cite) | 45–60 min |
| 15 | [x] (contribution section, Other references and recording tools added 2026-12-20) `SOURCES.md`: add **what Aditya wrote and what Claude contributed** (required by the rubric), plus "Other references" | Submit list; AI use | Claude Code drafts the contribution list from `DECISIONS.md`, **Aditya** confirms; Other references: **Aditya** | 20 min |
| 16 | [x] (pitch-change line and recording details added 2026-12-20) `README.md`: one line on how the project changed since the October pitch (pointing to `packet/brief.md` §9); recording link, filename and SHA-256; final what ran / what did not | Submit list; "say so in your README" | Claude Code | 15 min |
| 17 | [x] **Link check** (all relative links resolve, rerun at the end on 2026-12-20): every link between documents opens and says what it claims | Packet integrity: "links hold" | Claude Code runs it, **Aditya** spot-checks | 20 min |
| 17b | [x] (frozen at 647b9b2, live and checked; built and tested by Claude Code 2026-12-20: 23 web tests, 67 backend tests, both freezes; `evidence/web-interface-2026-12-20.md`) **Web interface** at Aditya's request, after the evaluation: README, artifact, SOURCES, DECISIONS, ROADMAP and the demo script updated. **Aditya** to use and test it himself before submitting. Public mock-only demo: deployed by Aditya on Render (https://productlens-ai-demo.onrender.com/), checked by Claude Code on the live site | Implementation (presentation); honesty | Claude Code builds; **Aditya** tests and approves | 20 min |
| 18 | [x] (recorded by Aditya 2026-12-20, 4:38; MP4 out of git; SHA-256 `93c90462…` in README) **Demo**, 5 minutes or less, in his own voice, showing the system running and where the loop, tools and human gate are. MP4 kept out of git; upload it and get a link; record filename and SHA-256 | Demo (15); GitHub posting (7) | **Aditya** | 60 min |
| 19 | [x] **Course repo**: copy into `fall-2026/aditya-h/final-project/` (files, not history), commit and push, and note the commit hash | GitHub posting (25) | Claude Code copies; **Aditya** approves the push | 20 min |
| 20 | [x] **Zip** `Hasija_Aditya_INFO7375_FinalProject.zip`: the course folder plus the MP4, which the rubric lists under "what to submit" but keeps out of GitHub (no caches, credentials, `corpus_raw/`, `runs/` or `out/`) | Submit | Claude Code builds; **Aditya** checks | 10 min |
| 21 | [ ] **Canvas**: zip, GitHub folder link, exact commit hash, run instructions, recording link, filename and SHA-256 | GitHub posting | **Aditya** submits | 10 min |

**Critical path:** grading (1–4) → audit (5–8) → packet and sign-off (9–12). The stranger run (13), FRICTIONAL (14) and demo (18) can happen in parallel, for example while the reviewer subagent runs. Then 15–17 → 19–21.

## P1: commitments Aditya made (not rubric points, but must not be dropped)

- [ ] After submission, delete `corpus_raw/`: the temporary data-boundary exception (`DECISIONS.md`).
- [ ] The plain-language **final explanation document** Aditya asked for, covering: evolution and the 4 interview rounds, decisions, architecture, corpus and licensing, the source-permission mistake and history remediation, the number-check fix (50 → 56 → 67 tests), the mutation-testing correction, source caveats, controlled failures, evaluation results, limitations, lessons, roadmap, and how to present it in PM interviews. Do it after P0 if time is short. It can follow submission, because it is for Aditya, not the grader.

## Optional: do not start before the deadline

- Ask GitHub Support to purge the old pre-rewrite commits.
- Fix the known limitations: years and document numbers read as statistics, "percentage points", claim-id reuse, no progress output, Ctrl+C state, the single-revision limit. **Roadmap only; any code change now would void the freezes.**
- Approach B, repeat runs, another model family, HTML polish.

---

## Done

**Built system**
- [x] Loop with exits and a budget (`productlens/loop.py`, `budget.py`); tools with an enforced permission policy (`policy.py`); state that survives a restart (`state.py`); a stop condition that is not "the model said done" (`Run.success_problems`); human gates bound to a SHA-256 of what was seen (`gates.py`)
- [x] Contract tests T01–T50 plus 17 more (67 in all); mutation check 12/12; runs from a fresh clone (checked 2026-12-19 and 2026-12-20)
- [x] `CONTRACT.md` with Aditya's signed gate (a484362), signed 67 s before the first implementation file was written (`evidence/audit/contract-sequencing.md`)
- [x] Audit documentation corrections (`evidence/audit/corrections-2026-12-20.md`) and post-submission roadmap of code defects (`ROADMAP.md`)
- [x] Six packet documents in Aditya's words: brief, data-boundary, action-surface map, plan, gates, pre-mortem

**Evaluation**
- [x] Corpus and reference facts approved and frozen (`corpus/FREEZE.json`, tag `corpus-freeze-2026-12-19` → 2771a2d)
- [x] Controlled failures F9 and F3, run by Aditya: `evidence/controlled-failures.md`
- [x] Live planted-failure suite (code 24/36, evaluator 36/36, 0/4 false alarms each): `evidence/live-suite-2026-12-20.md`
- [x] Development A vs C, 12/12 runs recorded: `evidence/ab-development-2026-12-20.md`
- [x] Prompts and configuration frozen (tag `prompts-config-freeze-2026-12-20`)
- [x] Held-out A vs C, 8/8 runs recorded: `evidence/ab-held-out-2026-12-20.md`
- [x] Blind packet prepared, 20/20 briefs including the 3 partial runs: `evidence/blind-packet-2026-12-20.md`
- [x] Grading rules confirmed by Aditya (2026-12-20): `eval/GRADING-GUIDE.md`
- [x] Blind grading by Aditya, failure cases (3 A, 2 C) with root causes, unblinded results against every threshold: `evidence/evaluation-results-2026-12-20.md`. Actionability **not met** (C 3.5 against 4.0); per-scenario coverage not met (6/10); unsupported-claim reduction met as written (2 → 1), but 0% on held out

**Repository documents**
- [x] `DECISIONS.md` kept current; `SOURCES.md` corpus credits and licences; `README.md` kept current

Grading is finished and unblinded, so every file may now be opened.
