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
python3 -m js5 run                           # production proposal -> out/runs/production/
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
| `tests/test_boundaries.py` | no network module; a full run and an eval run with sockets disabled; no email or phone in the proposal; the injection is never INCLUDE; pause |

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

## 6. Human observations and decisions

[HUMAN] Aditya's review, his decisions and his own checks are recorded in the [audit-note](audit-note.md) after his reply. **Until then, nothing in this packet is a human observation from this assignment.** His JS3 labels (2026-11-25) and his JS4 sign-off (2026-12-06) are earlier human evidence, cited where they are used.

## 7. Model output

[MODEL]
- **The review:** one separate read-only Claude review of the frozen candidate packet. It is in `review/`, with its date and scope, and is summarized in the [audit-note](audit-note.md).
- **The API documentation:** the provider documentation was read by a web-fetch agent ([REGISTER §1](../REGISTER.md#endpoint-terms)).
- **None at runtime:** no other model output enters the packet as evidence. The runtime has no model.
