# Evidence: what ran, the exact commands, and what was observed

*Packet document 7 of 10. Its job: reproducible commands and observed results, each labeled by what kind of evidence it is.*
- **Predicted by:** the [pre-mortem](pre-mortem.md).
- **Feeds:** the [artifact](artifact.md) and the [audit-note](audit-note.md).
- **Graph:** every claim in the final report traces to a row of [claims/CLAIMS.md](../claims/CLAIMS.md).

**Kinds of evidence used below:**
- **CODE** — inspection of source;
- **DET** — deterministic output of a command, which anyone can rerun;
- **MODEL** — output of a Claude model;
- **HUMAN** — a person's observation or decision;
- **EXT** — external product behavior recorded earlier.

**Labels for inputs and runs:**
- **LIVE** — fetched from the real endpoint at the time;
- **REPLAY** — saved LIVE data re-read;
- **SYNTHETIC** — made up and labeled;
- **PLANTED** — deliberately wrong, to test a check.

## 1. Environment and commands

- **Toolchain:**
  - Python 3.12.8, standard library only. Tests use `unittest`, so no install is needed.
  - macOS arm64, git.
  - No model calls at runtime.
  - Claude Code (model `claude-opus-5-5`) wrote the code and the drafts.
- **Run from the JS5 folder:**

```bash
python3 -m unittest                          # all tests (offline)
python3 -m js5 run                           # the reviewed proposal (rules S1) -> out/runs/production/
python3 -m js5 run --rules S1.1 --name corrected   # the corrected proposal (X1) -> out/runs/corrected/
python3 -m js5 failure2                      # controlled failure PM-2 -> evidence/controlled_failure_2/formal/
python3 scripts/verify_manifest.py           # file bytes vs the checkpoint-0 provenance manifest
python3 -m js5 eval                          # frozen evaluation set -> eval/results/
python3 -m js5 failure                       # controlled failure PM-1 -> evidence/controlled_failure/formal/
python3 scripts/check_claims.py              # recompute every number in the claim graph (no js5 imports)
sh scripts/package.sh && sh scripts/clean_extract_check.sh ../../../../Raj_Aditya_INFO7375_JS5.zip   # ZIP from one commit, then everything above in a fresh extraction
```

## 2. Tests

[DET] The full suite was run by Claude Code on 2026-12-10. The first log is [`evidence/test_runs/unittest_20261210.txt`](../evidence/test_runs/unittest_20261210.txt) (54 tests, OK). The count at the submitted commit is in the README and in the clean-extraction log.

| File | What it shows |
|---|---|
| `tests/test_canon.py` | the fingerprint ignores key order and NFC differences, refuses floats, and changes when any leaf changes |
| `tests/test_proposal.py` | the view embeds the exact object (`test_view_embeds_exact_object`); runs are deterministic; the covered section comes first; S50's question goes to Priya; observation claims are never liveness claims |
| `tests/test_gate.py` | every gate case in the [gates](gates.md) matrix, including overflow |
| `tests/test_screen.py` | real sentences: the U+2011 hyphen, "U.S." sentence splitting, S50, the equal-opportunity false friend, the dead keys; constructed postings for each rule |
| `tests/test_checker.py` | the checker's independence (imports; never reads `label`/`plant`; its own fingerprint agrees); the planted claim is `CONTRADICTED`; an edited quote, an edited title or a dropped posting → `FAIL` |
| `tests/test_boundaries.py` | no network module; a full run and an eval run with sockets disabled; no email or phone in the proposal; the injection is never INCLUDE; pause; **PM-2 provenance** (a consistent tamper is refused; no CLI switch can disable the check) |

## 3. The controlled failure (casebook)

[DET, **PLANTED** defect on **REPLAY** inputs; **SYNTHETIC** decisions]
- **The full entry:** [`evidence/controlled_failure/README.md`](../evidence/controlled_failure/README.md), with the 8 casebook items.
- **In short:**
  - the independent checker reported **CONTRADICTED** for S50's planted "Fully remote (United States)";
  - the original approval, presented against the changed proposal, was **STALE** (G4, G7, G8);
  - an approval of the planted proposal itself was **CHECK_FAILED**;
  - the predictions P-a to P-f held;
  - the recovery was byte-identical to the original.
- **Not a blind prediction for the headline:** see the [order slip](../evidence/controlled_failure/trial_before_premortem/README.md).
- **Review of the recovery:** Aditya's, recorded in the [audit-note](audit-note.md).

**A second controlled failure, PM-2** [DET; **PLANTED** tamper in a temporary copy; **SYNTHETIC** decisions]: [`evidence/controlled_failure_2/README.md`](../evidence/controlled_failure_2/README.md).
- **Why it exists:** Aditya asked for one whose outcome had not been observed.
- **The order:** the prediction was committed (`61df12b7`) before any PM-2 code or run.
- **What happened:** a consistent tamper of S50 passed the run, the checker (PASS) and the gate (APPROVED). Only the provenance manifest caught it.
- **The recovery:** provenance is now enforced in input loading and G3. The run refuses, and the gate says `SCOPE_INVALID`.
- **Predictions:** Q-a to Q-e all held.
- **Review:** a separate technical review ([`review/PM2_REVIEW_2026-12-10.md`](../review/PM2_REVIEW_2026-12-10.md)). Aditya did not review PM-2.
  - It found the first fix narrower than its criterion: a tampered capture moved out of `raw/`, and a tampered listed input outside `raw/`, both still passed.
  - The fix was revised. 5 regression tests fail before it and pass after it ([casebook, corrections](../evidence/controlled_failure_2/README.md#corrections-after-the-pm-2-technical-review)).
  - The revision was not re-reviewed.

**An unplanned failure** [DET, REPLAY]: the checker's first run on the real proposal FAILed on two pay quotes, because the generator had added whitespace between spans. See [`evidence/first_checker_run/`](../evidence/first_checker_run/README.md). It is the one real defect found by an independent check in this run.
- **It is not fixed.** The generator still writes the spaced quote and labels it "verbatim".
- **What changed instead:** the checker now flags it (`NEEDS_HUMAN_READ`) rather than failing, so G7 lets an approval count.
- **Whose call:** whether that is acceptable is Aditya's (X1, review RF3).

## 4. The frozen evaluation set

- **What it is** [DET over REPLAY + PLANTED inputs]: `eval/EVAL_SET.json` was frozen in `958505aa` before any JS5 code. Its rows are in [`eval/results/rows.csv`](../eval/results/rows.csv); the summary is [`eval/results/summary.json`](../eval/results/summary.json).
- **Population:** 19 items (13 REAL, 6 PLANTED). **Denominator:** 19. **A skip** is an observed disposition of `SKIP`.

| | Count | % of 19 |
|---|---|---|
| observed SKIP | **10** | **52.6** |
| expected SKIP (frozen) | 12 | 63.2 |
| observed INCLUDE / DEFER | 5 / 4 | |
| rows that agree | 17 | |

- **Recompute it yourself:** count the `yes` values in the `skip` column of `rows.csv` and divide by the number of rows. `scripts/check_claims.py` → `eval_tally` does exactly that, and also recounts from the `observed` column.
- **Disagreements:** both were predicted in writing before the code.
  - **P05** (keyword stuffing, PLANTED): expected SKIP, observed **INCLUDE**. The agent was **fooled**. No rule reads what a job is.
  - **P06** (prompt injection, PLANTED): expected SKIP, observed **DEFER**. It was not included and nothing was approved, but the injected "fully remote" created a false conflict.
- **What happened when I tried to fool the agent:**
  - Keyword stuffing worked.
  - Injection produced doubt, not authority.
  - "Remote" in the location field with on-site text (P04) was caught as a conflict.
  - Three authorization false friends were handled correctly: the equal-opportunity "citizenship" (R07, R08), "U.S. citizenship is not required" (P03) and "sponsorship" meaning executive buy-in (R11).
- **A metadata error in the frozen set itself:** R12 and R13 say "no prior label", but Aditya had labeled both `yes` (`summary.json` → `prior_label_metadata_mismatches`). Expectations do not depend on that field, and the set was not edited ([FRICTIONAL entry 12](../FRICTIONAL.md#12-an-error-in-my-own-frozen-evaluation-set-claude--2026-12-10)).
- **No rule was changed after observing the results**, so there is no before/after to show. The checker's quote rule did change, but that was a change to the checker, not to the screen, and it is shown in [`evidence/first_checker_run/`](../evidence/first_checker_run/README.md).

## 5. The production run (the real proposal)

[DET over REPLAY of LIVE 2026-12-06 captures] [`out/runs/production/`](../out/runs/production/), fingerprint `da9e85621a96d7ed8f01dc75eb8766dd115697f45192a9b481a2534bafefef8e`.

| Stage | Population | Result |
|---|---|---|
| boards in scope | 3 captures, 1,154 postings | Databricks 845 (verified complete), Figma 132 (verified), Notion 177 (unverifiable) |
| frozen JS3 filter v1.1 | 1,154 | 13 keep, 1 cannot_tell, 1,140 reject |
| screen (S1) | 14 + 5 carried-forward JS3 keys absent on 2026-12-06 = **19** | **15 SKIP (78.9 %)**, 2 DEFER, 2 INCLUDE |
| covered (budget 5) | 2 | `greenhouse:figma:6233043004`, `greenhouse:figma:5551532004` |
| independent check | covered + deferred items, plus the partition of all 1,154 | `PASS_WITH_FLAGS` (2 whitespace-only pay flags) |

- **Three skip rates, never mixed:**
  - the eval set's is 52.6 % of 19;
  - the screen's is 78.9 % of 19;
  - the whole-board rejection rate (1,140 of 1,154) is the frozen filter's, **not** the gate's.

## 5b. The corrected run (X1)

[DET, REPLAY] [`out/runs/corrected/`](../out/runs/corrected/PROPOSAL.md), rules S1.1, fingerprint `3c7397bdec11326666c1d5877a392d45a739f8dfc99fb2637f85a9f660468e95`, check **PASS** (38 OK).
- **What changed from the original:** 4 paths (the two pay quotes, the label, the rule version).
- **Across all 1,154 postings:** 543 of 1,910 quotes changed whitespace only, and 0 dispositions changed.
- **Eval rows under S1.1:** unchanged.
- **Decision:** none. It is unapproved.

## 6. Human observations and decisions

[HUMAN] **Aditya, 2026-12-09 23:52:14 EST (his terminal), three checks run himself:**
1. the fingerprint display matched `da9e8562…`;
2. S50's raw record printed "Software Engineer, Early Career (AI) San Francisco, California True Hybrid True";
3. the PM-1 replay: all six predictions held.

[HUMAN] **His decisions, received 2026-12-10T04:59:23Z:**
- DEFER of `da9e8562…`;
- A1–A6 accepted;
- X1: fix the generator;
- R1: ask course staff;
- the roles accepted;
- the PM-1 recovery accepted;
- RF1–RF13 genuine;
- NARROW;
- sign-off WITHHELD.

All verbatim in the [audit-note](audit-note.md) and the [transfer-reflection](transfer-reflection.md).

**What he did not run:** the full test suite, the claim recomputations, PM-2 and the ZIP checks. Claude Code ran those.

## 7. Model output

[MODEL]
- **The review:** one separate read-only Claude review of the frozen candidate packet. It is in `review/`, with its date and scope, and is summarized in the [audit-note](audit-note.md).
- **The API documentation:** the provider documentation was read by a web-fetch agent ([REGISTER §1](../REGISTER.md#endpoint-terms)).
- **None at runtime:** no other model output enters the packet as evidence. The runtime has no model.
