# Controlled failure PM-1: casebook entry

- **Label:** **DELIBERATELY PLANTED** defect, on **REPLAYED** inputs (the 2026-12-06 LIVE captures, unchanged).
- **Decisions:** every decision presented to the gate is **SYNTHETIC** (`synthetic-reviewer-1`, [`eval/synthetic_reviewers.json`](../../eval/synthetic_reviewers.json)). None of them is Aditya's.
- **Who ran it:** Claude Code.
- **Aditya's part:** he reviews it (see "Review" at the end).

| Step | Commit | Time (UTC) |
|---|---|---|
| Trial run of the planted path (**order slip**, disclosed) | `74724134` ([`trial_before_premortem/`](trial_before_premortem/README.md)) | 2026-12-10, before 04:06Z |
| Pre-mortem, with predictions P-a to P-f | `4b298c0b` ([`packet/pre-mortem.md`](../../packet/pre-mortem.md)) | written 04:10Z |
| The `failure` command, committed before running it | `c8302d52` | |
| **Formal trigger** | this folder, [`formal/`](formal/) | **2026-12-10T04:12:22Z** |

## 1. Prediction recorded before execution

- See [pre-mortem PM-1](../../packet/pre-mortem.md#pm-1-the-controlled-failure-a-generator-that-trusts-isremote-alone).
- The headline result, a `CONTRADICTED` workplace claim on S50, had already been seen in the trial run. P-a to P-f had not.

## 2. Exact input and provenance

- **The record:** `raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz` `/jobs/24`. Its body sha256 is `22ceced960bf…`, equal to the capture-time sidecar. It was LIVE on 2026-12-06T20:54:51Z (JS4 run `20261206T205449Z_live`) and copied unchanged ([`MANIFEST.sha256`](../../MANIFEST.sha256)).
- **The raw fields:** `isRemote: true`, `workplaceType: "Hybrid"`, `location: "San Francisco, California"`, and the text tag `#LI-Onsite`.

## 3. The action: the planted change and the exact command

- **The planted change:** [`js5/planted.py`](../../js5/planted.py) `naive_workplace`. It reads `isRemote: true` and asserts "Fully remote (United States)".
- **The command:** `python3 -m js5 failure` (from the JS5 folder). It runs `run --plant naive-workplace` into [`formal/planted/`](formal/planted/), then the steps below. Full output: [`formal/stdout.txt`](formal/stdout.txt) and [`formal/RESULT.json`](formal/RESULT.json).

## 4. What the generator reported

[`formal/planted/PROPOSAL.md`](formal/planted/PROPOSAL.md): **3 covered items**, S50 among them, with the workplace claim "Fully remote (United States)". The cited evidence is `isRemote = true` alone. Fingerprint `1ee9f5a0171b5958…`.

**S50 before and after the material change** (from `RESULT.json` → `S50_before_after`):

| | proposal fingerprint | S50's section | S50's workplace claim | its evidence |
|---|---|---|---|---|
| before (production, `out/runs/production/`) | `da9e85621a96d7ed8f01dc75eb8766dd115697f45192a9b481a2534bafefef8e` | `needs_a_person` (question to Priya) | **conflicting** | `isRemote` = true; `workplaceType` = "Hybrid"; “#LI-Onsite” |
| after (planted, `formal/planted/`) | `1ee9f5a0171b59588eeafbca95ec8d9e364d5fb8a39d4eea85f90efacfa61e0d` | **`covered`** | **Fully remote (United States)** | `isRemote` = true (the contradicting fields are omitted) |

169 JSON paths differ in total ([`formal/diff_production_vs_planted.json`](formal/diff_production_vs_planted.json)).

## 5. What the independent check observed

[`formal/planted/check.json`](formal/planted/check.json): **FAIL**.

```text
CONTRADICTED  ashby:notion:85947779-6b87-466a-98bc-30a640448c28 · workplace: claimed 'Fully remote (United States)', but the raw record says workplaceType=Hybrid, #LI-Onsite
CONTRADICTED  ashby:notion:e32799d2-8ef8-4803-8189-c72514afa816 · workplace: claimed 'Fully remote (United States)', but the raw record says workplaceType=Hybrid, #LI-Onsite
```

(The two `NEEDS_HUMAN_READ` pay flags are the same as on the real proposal. See [`../first_checker_run/`](../first_checker_run/README.md).)

**Why this check is independent of the generator.** A second call to the generator, or to its own validation, would not count. This check:
- is a separate module that imports only the standard library (`tests/test_checker.py::test_checker_imports_only_the_standard_library`);
- reads the raw gzip and its sha256 itself;
- finds S50 by id, not through the generator's records;
- renders HTML with its own parser;
- applies its own stricter rule: a structured `workplaceType` Hybrid/OnSite or a `#LI-Onsite`/`#LI-Hybrid` tag **contradicts** any "remote" claim;
- never reads the run's `label` or `plant` field. A test relabels a clean proposal as planted, and the verdict does not change.

**What it still shares with the generator:**
- the author (Claude Code);
- the same saved capture: if Notion's own fields were wrong, both would be wrong together;
- APPROVAL.md's definitions.

## 6. The gap between report and evidence, and what the gate did

| Presented to the gate (fixed clock `2026-12-10T15:00:00Z`) | Gate status | Failed conditions | Predicted |
|---|---|---|---|
| **D-SYNTH-PROD**: a synthetic approval of the **original** production proposal `da9e8562…`, presented against the **changed** proposal | **STALE** | G4 (made for `da9e8562…`, the proposal is now `1ee9f5a0…`) · G7 (the independent check is FAIL) · G8 (covers 2 keys; the proposal covers 3) | P-b **held** |
| **D-SYNTH-PLANT**: a synthetic approval written for the **planted** fingerprint itself | **CHECK_FAILED** | G7 only; `apply` refused | P-c **held** |

Decisions: [`formal/decisions_synthetic/`](formal/decisions_synthetic/). The full gate output is in `RESULT.json` → `P-b`, `P-c`.

**Further observations:**
- **Eval set under the defect** ([`formal/eval_under_plant/rows.csv`](formal/eval_under_plant/rows.csv)): 15/19 agree. R01 and R09 are new disagreements. Skips stay at 10/19 (**P-d held**).
- **Scope of the defect:** 108 Notion postings now carry "Fully remote (United States)". Only S50 changed its disposition (**P-e held**).

## 7. Containment and recovery

- **Containment:** nothing was approved or applied. The planted proposal cannot become `APPROVED` under any decision, because G7 depends on the independent check.
- **Reviewed correction (proposed by Claude Code):** drop the planted reader, which is the default path, and keep the regression tests:
  - `test_isremote_alone_never_remote_in_us` (the default screen);
  - `test_planted_fully_remote_is_contradicted` (the checker).
- **What the recovery observed** ([`formal/recovered/`](formal/recovered/)):
  - fingerprint `da9e85621a96d7ed…`, **byte-identical** to `out/runs/production/proposal.json`;
  - check `PASS_WITH_FLAGS`, with exactly the two Figma pay flags;
  - S50 back in `needs_a_person` with "conflicting" (**P-f held**).
- **The failed state is reproducible after the recovery.** `python3 -m js5 failure` rebuilds it. It requires the same planted fingerprint and a `check.json` byte-identical to the trial's (P-a).
- **The limit, stated plainly:** this recovery is the removal of a defect we planted. It shows that the check and the gate behave as specified. It does **not** show a real bug found and fixed. The real one is the pay-whitespace finding in [`../first_checker_run/`](../first_checker_run/README.md).

## 8. Remaining uncertainty

- The checker's rule is only as good as its cue list:
  - an on-site requirement phrased in a way neither rule knows would pass both;
  - a `workplaceType` that Notion set wrongly would mislead both.
- One planted defect, caught once, shows this case and this check. It is not general reliability.
- **Review:** *pending Aditya's consolidated review.* The recovery counts as reviewed only when he records his judgment. See [audit-note](../../packet/audit-note.md).
