# Sources, contributions and AI assistance

**TraceCase** — INFO 7375, final project. Ashwin Thankachan.
Work period: **2026-12-14 to 2026-12-20**. Over eighty commits touch this directory; the exact
figure moves with every commit, so it is not written here — re-derive it with
`git log --oneline -- fall-2026/ashwin-t/final-project | wc -l`; the figure below of 18 of 33 was true at an earlier checkpoint and is kept because the
point it makes — that the trailer undercounts — is unchanged.

This project is about whether a claim can be traced to its evidence. A disclosure
page that was vague about who did what would undercut the whole argument, so this
one is specific, including where it is unflattering.

---

## 1. AI assistance — scope and honesty

**An AI assistant (Claude, Anthropic) wrote the large majority of the code and
prose in this directory.** At an earlier checkpoint, 18 of 33 commits carried a
`Co-Authored-By: Claude` trailer; the assistant contributed to more than that,
and the trailer was added consistently only partway through. Treat the honest
figure as *most of the implementation and most of the written artifacts*, not
as the 18/33 the trailers imply.

Roughly 28,000 lines of Python and 6,100 lines of TypeScript are in this
directory. I did not type most of them.

### What the assistant produced

- The agent loop, gate, checker, fingerprinting, canonicalisation, policy and
  the three read-only tools (`agent/`).
- The evaluation harness, the single-prompt baseline, the MS-1 selection rule
  implementation (`eval/harness.py`, `eval/baseline.py`).
- The React console (`web/`) and the read-only API (`api/`).
- The test suite — **1,051 tests**.
- The scripts in `scripts/`, including the ones that check this project's own
  claims (`claimcheck.py`, `verify_suite.py`, `verify_freeze.py`,
  `citation_ladder.py`, `scoring_progress.py`).
- Most of the prose in `docs/`, `eval/` and `packet/`, including the contract
  change log and the write-ups of results.

### What I decided, and the assistant was instructed never to do

These were withheld from the assistant on purpose, and it was told repeatedly
not to simulate them. One attempt to write reflective entries in my voice was
blocked, correctly, and not repeated. I am responsible for everything below.

| | |
|---|---|
| **Every human gate decision** | the approval of `ap-0001`, the refusals, the controlled-failure recovery sequence I ran at my own terminal |
| **Claim support — 24 dev labels** | scored by me against `rubric-v1` with `faults/catalogue.json` closed, in batches of four, 2026-12-18 |
| **Claim support — the held-out pass** | 11 of 11 labelled before the held-out diagnosis pass |
| **Diagnosis verdicts** | 21 development and 9 held-out decisions recorded against the catalogue |
| **D6** | the decision that `P-1` stays the default |
| **The six audit rulings, and the Gap Account sign-off** | see `packet/audit-note.md` §2 and §5. The sign-off accepts six gaps, corrects one, qualifies another, and **adds a seventh — G7, human identity and approval provenance — which is his and not Claude's** |
| **`FRICTIONAL.md` reflections** | mine, written 2026-12-19. Claude Code added an evidence table beside each, labelled as not my words |
| **Confirming the packet's drafted judgements** | the brief's framing and withdrawal conditions ([packet/brief.md](packet/brief.md) §6.1), the premortem ([packet/premortem.md](packet/premortem.md) §6) and the Gap Account ([packet/audit-note.md](packet/audit-note.md) §5), all confirmed 2026-12-19 in my words, with the scope narrowed, the retrospective parts labelled as such, and a seventh gap added |
| **Ship / narrow / defer / stop, and the sign-off** | decided 2026-12-19: **NARROW** — [packet/transfer-reflection.md](packet/transfer-reflection.md) §3, with §4 and §5 in my words — and signed the same day with a restricted scope in [SIGNOFF.md](SIGNOFF.md), where I separate the commands I personally executed from everything the assistant verified |
| **Authorising the held-out run, and the freeze** | mine |

### Five kinds of assistance, kept apart

*Restructured 2026-12-19 from an earlier table titled "Three roles, kept apart," which ended
with the sentence "**No assessment of the agent's output in this repository originates anywhere
but with me.**" That sentence claimed more than this record can support and has been withdrawn.
What is below is the five categories separated, most-assistance first; the last row is the only
one with authority.*

| | Kind of assistance | What it produced | What it may **never** produce |
|---|---|---|---|
| 1 | **Implementation — Claude Code (Anthropic).** | the agent, the harness, the API, the console, the tests, most of the prose in `docs/`, `eval/` and `packet/` | a `support_label`, a `rule_applied` or a `diagnosis_verdict`; a reflection in Ashwin's voice; an approval |
| 2 | **Transcription — Claude Code.** | printed the claims and the cited bytes, waited, and wrote the reply into the label file unchanged | any of the three fields above, and any suggestion of one. It was instructed in those words and did not |
| 3 | **Independent review — an external AI-assisted acceptance review, 2026-12-19, from a separate clone; and Codex, which tested a separate copy.** | a patch, test observations, a verdict of "partial acceptance"; later, changes to the run instructions, the reporting labels, the local service setup, packaging and the verification notes | any scoring judgement. Its own document records the held-out human judgements as pending at the time it ran. **It is not the stranger run** and is recorded as such in [STRANGER-RUN.md](STRANGER-RUN.md) §3b, with its environment, what it could not reach, and its five usability findings |
| 4 | **~~Scoring suggestions — ChatGPT.~~ Asserted, and withdrawn as untrue.** | nothing. A row naming ChatGPT as a source of scoring classifications, rules and wording entered this file on 2026-12-19 in commit `6ba5799b`, carried in from an external review's patch, and it arrived with an unresolved note asking Ashwin to confirm it. That review ran against a separate clone and had no way to observe how the scoring was produced; it asserted the involvement rather than recording it. A second patch on 2026-12-20 (`99636c4c`) widened the claim before the note was ever answered. Asked directly on 2026-12-20, Ashwin answered that there was no AI assistance at all. **Ashwin states that no AI assistance was used for any claim label, rule application or diagnosis verdict, and none for the R1–R6 confirmations.** The row is withdrawn on his statement, and is left here struck through rather than deleted so the correction is visible. | Of 84 label files, the 32 containing judgments record `scored_by: "Ashwin"`. The other 52 contain no support label and no diagnosis verdict. That field names the rater; it cannot by itself establish who reached the judgement, which is why this row says who is asserting what |
| 4b | **Independent stranger run — Pavithra Prasad, a person, 2026-12-20.** She had not seen this project before. | running it from the README on her own Mac and writing down what happened: one real defect (the test suite stopped and waited for input), two environment failures, and three points where the documentation was unclear in her own words. Four of her findings changed the repository — [STRANGER-RUN.md](STRANGER-RUN.md) §4 and §5 | any code, any document, any judgement and any scoring. She wrote her own report; it is quoted, not edited. Her three screenshots are **not published**: consent has not been confirmed and nothing in the write-up depends on them |
| 5 | **Decision authority — Ashwin.** | every label, rule and note as accepted; every diagnosis verdict; every audit ruling; the gate approval at his own terminal; which of row 3's suggestions were adopted; the ship decision and the sign-off | — |

**Scoring limitation.** One rater, Ashwin, scored the claims and diagnoses.
There was no second independent human rating. The scorer field identifies the recorded
rater. It cannot establish who proposed each answer. Citation validity is checked
separately by `agent.checker.verify()`.

The initial technical review's recommendations were not adopted wholesale. Of its patch, four bug fixes, a structural
validator, a report selector and two environment overrides were taken; a set of wording changes
that softened the console's statements about what is unmeasured was refused; and one defect in
the patch itself — a status that would have read "reported" on scenario coverage alone, over an
arm that is not reportable — was found and fixed rather than carried. That adoption decision was
mine, on Claude Code's analysis, and the reasoning is in the commit message.

**Scoring protocol — what row 2 did, step by step.** This describes **only Claude Code's side**
of the exchange. It says nothing about how the replies were composed, which is row 4's subject
and is Ashwin's to confirm.

1. It read the run's label file and printed, for each claim, the claim text verbatim and the
   `content` of every evidence record the claim cited — sometimes grouping repetitive evidence,
   otherwise nothing else. No summary, no paraphrase, no ranking, no indication of which claims
   it thought were weak.
2. It printed the four label definitions and the ten decision rules from `eval/RUBRIC.md`,
   unaltered.
3. It stopped and waited. It was instructed, in those words, not to suggest a label and not to
   choose a rule, and it did not.
4. A label, a rule id and a note came back for each claim.
5. It wrote those three fields into the label file **unchanged**, set `scored_by: "Ashwin"`, and
   printed the written file back so that what landed on disk could be compared with what was
   sent.
6. It refused to overwrite a claim that already carried a label.

For the held-out pass it also kept `faults/catalogue.json` closed on its own side: it did not
read `true_cause` for any held-out scenario while the pass was open, including while writing
`docs/DELIBERATE-FAILURES.md`, which says so in its own text and left two of the five cases
deliberately incomplete until the pass closed.

The claim-support pass preceded the diagnosis comparison against the catalogue in each split.
The harness handles abstentions and unanswerable cases separately. All **35** mandatory claims
and **30** applicable verdicts have entries. The optional `P2` exercise is separate and nothing
on record depends on it.

**No program in this repository can write a `support_label`.** `eval/harness.py` reads them and
reports anything unlabelled as `unscored`, which is not a pass; every label file records
`scored_by` and `scored_at`; and `tests/test_report_correction.py` fails the build if the string
`support_label`, `diagnosis_verdict` or `eval/labels` ever appears in `eval/report_correction.py`.

### Errors I found in the assistant's work

Listed because "I supervised it" is a claim, and these are the evidence for it.
Each is recorded with its fix in `docs/CONTRACT-CHANGES.md`.

1. `eval/ANCHORING.md` reported **ten rollback actions**; there were nine plus
   one null action.
2. The anchoring analysis included `live-06`, a run excluded from the scored
   evaluation.
3. The dashboard counted **eight refusals** including three generated by tests
   (C-017.2).
4. Absolute home-directory paths appeared in reports and screenshots bound for
   submission (C-017.3).
5. The console showed a **spent approval as live** once I restored the planted
   evidence — a state nobody had produced before (C-018).
6. `eval/DEV-RESULTS.md` said the baseline **"cited nothing, in any run, not
   once."** All eleven baseline responses quote the evidence; what they lack is
   a resolvable record id. I raised this from the raw records (C-020.1).
7. Four baseline records carried a parse-failure reason the raw text beside it
   disproved (C-020.2).
8. `slow-query-01` had `prompt_truncated: true`, so experiment B's
   matched-evidence premise did not hold there and the comparison needed
   qualifying (C-020.3).

9. The held-out reports showed **108 and 102 live model calls**; the manifests totalled 42 and
   41. Development calls were being counted into held-out reporting (C-023).
10. Both agent arms contained a `tool_error` with no draft, yet both reports showed
    `no_answer = 0`: a missing diagnosis was being scored as a confident wrong one (C-023).
11. The correction for both of the above reached the top-level arms and not the nested reporting
    groups, so the corrected held-out B report still had subgroup totals that did not reconcile.
12. The canonicalisation work was described as consolidation; the three implementations still each
    call `json.dumps`. It is consistency enforced by tests, and now says so (C-024).
13. The claim that experiment A's diagnosis outcomes summed to six scenarios; the manifests show
    seven.
14. A withdrawn latency claim: 1022 seconds described as model inference latency when it was
    wall-clock divided by call count across a machine that was asleep for 93% of the run.

The assistant also found and fixed defects in its own work, including a
silently truncated baseline arm, a subset path bug, a run-selection rule
that would have let alphabetical order choose a result, and an API that chose
between a frozen report and its corrected companion by file modification time —
which would always have picked the correction and labelled it as the original.

### Review assistance from outside this pair

An **independent acceptance review** was carried out on 2026-12-19 from a separate clone, and
supplied a patch against `api/reader.py` and five frontend files plus an `ACCEPTANCE.md`. It
verified the eight report combinations, console navigation, evidence inspection and the responsive
evaluation layouts, and found a crash in the console's empty state. It could not run Playwright at
all (Chrome aborted on its machine), could not reach Docker, Redis or Spring Boot, and exercised
none of the five fault hooks.

The patch was **reviewed rather than applied wholesale**, and the record of which parts were taken
and which were refused is in the commit *"Integrate the independent review's reporting patch, minus
the softened wording"*. Taken: a structural validator for harness reports, the split/experiment/
version selector, environment overrides that make the Playwright suite runnable elsewhere, and
four genuine bug fixes. Refused: a set of wording changes that renamed the console's "Not measured"
section, dropped "unscored is not a pass" from two places, and replaced a concrete admission about
a truncated baseline with a vague instruction. One defect in the patch itself — a held-out status
that would have read "reported" on coverage alone, over a baseline arm that is not reportable —
was found and fixed rather than carried.

The remaining checks the review could not complete were then done here: the Playwright suite (68
passing) and the full live stack, which exposed three further defects in the demo service
([`docs/LIVE-SERVICE-VERIFICATION.md`](docs/LIVE-SERVICE-VERIFICATION.md)).

**None of this changes who decides.** The review suggested; the assistant implemented and refused;
the judgements about what this project may claim remain mine.

### What the assistant was not able to settle

Two different things, and only the first was ever in its gift.

**It cannot judge a diagnosis.** Whether a diagnosis is *correct* is a judgement against ground
truth, and the project is built so that no program can write it. The second and third of the
three numbers exist only because a person produced them.

**It cannot verify who produced them.** A label file records a decision and a `scored_by`. It
cannot establish who typed the response, or whether the rater reached it independently of the
suggestions in row 4. That limit is stated here rather than left for a reader to infer, and it
is the honest ceiling on every human-scored number in this repository.

---

## 2. The model under test

| | |
|---|---|
| model | `qwen2.5:7b`, served locally by [ollama](https://ollama.com) at `localhost:11434` |
| sampling | `temperature` 0.0, `seed` 0, `num_ctx` 8192 in A and 32768 in B, `num_predict` 1024 |
| other adapters | `replay` (offline default, used by the tests) and `anthropic` (present per CONTRACT §3.1, unused in every reported result) |
| network | none. No API key, no request leaves the machine |

**The model under test is not the assistant that wrote the code.** Every number
in this project describes `qwen2.5:7b`. None of them describes Claude.

---

## 3. Dependencies

**Python: the standard library only.** No third-party package is imported by
`agent/`, `eval/`, `api/` or `tests/`. Python 3.12 and 3.15; the suite is run
against both.

**TypeScript / web.** Node 26.12.0, npm 11.20.0. Every direct dependency, its installed version
and its licence, read from each package's own `package.json` on 2026-12-19:

| Package | Version | Licence |
|---|---|---|
| `react` · `react-dom` | 19.3.1 | MIT |
| `react-router` | 7.18.8 | MIT |
| `@tanstack/react-query` | 5.108.8 | MIT |
| `tailwindcss` · `@tailwindcss/vite` | 4.3.5 | MIT |
| `vite` · `@vitejs/plugin-react` | 7.3.8 · 5.2.0 | MIT |
| `@radix-ui/react-tooltip` | 1.5.0 | MIT |
| `lucide-react` | 0.544.0 | **ISC** |
| `@fontsource-variable/geist` · `-geist-mono` | 5.3.1 | **OFL-1.1** (SIL Open Font License) |
| `typescript` | 5.9.3 | **Apache-2.0** |
| `@playwright/test` | 1.66.0 | **Apache-2.0** |
| `vitest` | 3.2.7 | MIT |
| `jsdom` | 26.1.0 | MIT |
| `@testing-library/react` · `/jest-dom` | 16.3.3 · 6.9.1 | MIT |
| `@types/node` · `/react` · `/react-dom` | 26.6.12 · 19.3.4 · 19.3.0 | MIT |

Sixteen MIT, two Apache-2.0, one ISC, two OFL-1.1. All are permissive and none imposes a
copyleft obligation on this project. The two fonts are the only non-code dependency: OFL-1.1
permits redistribution and requires that the fonts not be sold on their own, which is not in
question here. **Transitive dependencies are not audited** — this table covers what
`web/package.json` names directly.

**Java / the demo service.** Spring Boot 3.3.5 (**Apache-2.0**) with the web, data-jpa,
data-redis, actuator and test starters; OpenTelemetry Java SDK 1.43.0 (**Apache-2.0**); the
PostgreSQL JDBC driver (**BSD-2-Clause**). Container images `postgres:16-alpine`
(**PostgreSQL License**) and `redis:7-alpine` (**RSALv2 / SSPLv1** since Redis 7.4 — relevant only
to redistributing Redis itself, which this project does not do; it pulls a public image at
runtime). Build via the Maven Wrapper, which is Apache-2.0.

**Nothing in the Python half.** `agent/`, `eval/`, `api/`, `scripts/` and `tests/` import only
the standard library, so the Python side carries no third-party licence obligation at all.

---

## 4. Data

**Every scenario in `faults/` is synthetic and written for this project.** The
logs, traces and deploy histories are generated by the injectors in `faults/`;
the service they describe does not exist. No real incident, no real production
log, no customer data, and no third-party dataset is used anywhere.

The 18 scenarios in `faults/catalogue.json` were authored with their
`true_cause` recorded **before** any agent ran against them. 11 are `dev`,
7 are `held-out`. Nothing in `faults/` is covered by the freeze, because the
scenarios are inputs rather than part of the system — and they were written
first, so the question of tuning them does not arise.

---

## 5. Prior work and ideas

The ideas this project leans on are standard and are not claimed as original:
the human-in-the-loop approval gate, citation checking against a frozen
evidence store, held-out evaluation, and pre-registration of a prediction before
running the cases it concerns. The specific combination — three numbers that are
never merged, approvals invalidated by a content fingerprint, and an
append-only log from which "spent" is derived rather than stored — was designed
for this project with the assistant.

No code was copied from a tutorial, a repository or a paper.

---

## 6. Verifying any of this

```bash
python3 scripts/verify_freeze.py
```

```bash
python3 scripts/claimcheck.py
```

```bash
python3 scripts/verify_suite.py
```

```bash
python3 scripts/scoring_progress.py
```

`claimcheck.py` checks this project's documents against the repository, and it
reads this file too.

---

*— Ashwin Thankachan, 2026-12-18*
