# Plan: the steps, what each produces, and when to stop

*Packet document 4 of 10. Its job: evidence-producing steps with dependencies, stop conditions, budgets and replanning triggers.*
- **Constrained by:** the [action-surface map](action-surface-map.md).
- **Invokes:** the [gates](gates.md).
- **Failure predictions:** the [pre-mortem](pre-mortem.md).

## What each earlier assignment contributes to this run

Every inherited file is unchanged, and its sha256 and source revision are in [`MANIFEST.sha256`](../MANIFEST.sha256). The local JS1–JS4 copies were compared with the posted trees and found identical ([FRICTIONAL entry 1](../FRICTIONAL.md#1-the-old-course-checkout-could-not-be-used-as-a-git-repository-claude--2026-12-10-034x-utc)).

| From | Specific artifact (path at revision) | Where it acts in the JS5 run |
|---|---|---|
| **JS1** (`fall-2026/aditya-r/js1-contract-and-watch/`, last change `693b7d3b`, tree `4ccb1e5a`) | the fictional persona `resume/priya-nair.resume.example.json` (sha256 `a4fdbc96…`, byte-identical in JS3 and JS4) | the persona input (`config/scope.json`). Its MS end date 2025-12 drives the graduation rule (APPROVAL.md §12). |
| | `CONTRACT.md` §2: the deterministic verdict is labeled `RECORD` and Claude's separate verdict `JUDGMENT`; §3 lists the refusals | the screen's outputs are records ("no statement found **by this screen**"). Every judgment (approve, the 14 decisions) is a person's. §3's refusal list is the start of the [REGISTER Never list](../REGISTER.md#3-never). |
| **JS2** (`…/js2-loop-tools-diff/`, last change `2927a321`, tree `e15a54ed`) | `GATE.md` §5: "Approval binds to that exact operation, destination, run ID, and content hash … The runtime may read approval records but cannot create or edit them." | the JS5 gate generalizes this: a fingerprint of the whole proposal, plus scope, expiry and coverage. The gate also only reads `decisions/`. |
| | `agent/policy.py` `ENDPOINTS` (GET only, two exact hosts) → the boards in JS4's `config/boards.json` | `config/boards.json` (copied from JS4) is JS5's allow-list at G3. The planted board fails it. |
| | the Greenhouse/Ashby parsers (`inherited/providers.py`, `board.py`, via JS3) | parse every capture (`js5/inputs.py`) |
| **JS3** (`…/js3-filter-tool-score/` at `a87097d7`, tree `46d8511f`) | `filters/v1.1.json` + `js3/filter.py` (threshold 6, frozen 2026-11-25) | screen step F. It gives 13 keep, 1 cannot_tell and 1,140 reject on 2026-12-06. |
| | Aditya's blind labels (`labels/dev_labels.csv`, `audit_a4_labels.csv`) | shown beside each item (`config/prior_labels.json`). They set three eval expectations: R07/R08 `yes` → INCLUDE; R09 `unsure` → DEFER. |
| | `shortlist/SHORTLIST.md`, 15 keeps (via JS4 `config/watchlist.json`) | carried forward: the 5 absent on 2026-12-06 are skipped as DEAD, and S50 is the running example |
| **JS4** (`…/js4-plan-evidence-memory/` at `936294af`, tree `6a84a0a2`) | the dated LIVE captures of 2026-12-06 + sidecars, and the two per-job 404 records | **the entire scope** (APPROVAL.md §3), checked byte for byte |
| | `js4/verify.py`, the independent verifier (own reader, broader authorization scan, workplace K6) | **the design**, not the code, of `js5/checker.py`. The JS5 checker was written separately and imports nothing. |
| | the churn record (`out/diff/DIFF.md`; memory v0006) | the 7-day expiry argument (APPROVAL.md §4) |
| | versioned memory (`memory/versions/seen.v0007.json`) | **not used by JS5 code.** Cited in the [brief](brief.md) for S50's history. |
| | `PLAN.md` / `review/VERDICT.md` (the reviewed plan; K6 and K8 counted as independent by Aditya on 2026-12-06) | precedent for the question of which check counts as independent. Here, too, Aditya decides. |

## Steps (as executed)

```mermaid
flowchart TD
  S0["S0 healthy checkout + inherited inputs<br>9396346d"] --> S1["S1 APPROVAL.md + frozen eval set<br>958505aa"]
  S1 --> S2["S2 screen, proposal, gate, checker, tests<br>74724134"]
  S2 --> S3["S3 pre-mortem + baseline run + eval<br>4b298c0b"]
  S3 --> S4["S4 trigger PM-1, then recover<br>c8302d52 → 4b98cc9b"]
  S2 --> S5["S5 REGISTER.md<br>2cce822b"]
  S4 --> S6["S6 draft report v0 → claim graph<br>d2169f24 → …"]
  S5 --> S6
  S6 --> S7["S7 audit predictions, then a separate review"]
  S7 --> S8["S8 Aditya's consolidated review"]
  S8 --> S8b["S8b X1 fix (S1.1), PM-2 predicted → triggered → recovered → reviewed"]
  S8b --> S9["S9 final packet, sign-off, ZIP from one commit"]
```

| Step | Input | Output (evidence) | Stop condition |
|---|---|---|---|
| S0 | posted JS1–JS4 trees | `MANIFEST.sha256`; capture sha256 = capture-time sidecar | a hash mismatch → stop (none occurred) |
| S1 | the raw records, read by hand | `APPROVAL.md`, `eval/EVAL_SET.json` (sha256 `3b86a974…`) | none. **No code is written before this commit.** |
| S2 | S1 | `js5/`, `tests/` | a test fails → fix the code, never the frozen expectations |
| S3 | S2 | `packet/pre-mortem.md`; `out/runs/production/`; `eval/results/` | the independent check FAILs on the real proposal → stop and find the root cause (**happened**, see below) |
| S4 | S3 | `evidence/controlled_failure/formal/` | any prediction does not hold → record it, do not re-run until it does |
| S5 | the inputs as actually inspected | `REGISTER.md` | — |
| S6 | draft v0 | `claims/` | an unsupported claim → remove it or narrow it (**happened**: C12 removed; C02, C03, C07, C10, C14 narrowed) |
| S7 | the frozen candidate packet | `review/` | — |
| S8 | the review card | Aditya's reply → `decisions/`, audit-note, transfer-reflection | he withholds or defers → finish with that outcome |
| S8b | Aditya's reply (2026-12-10T04:59:23Z) | `decisions/D-20261210-01.json`; `out/runs/corrected/`; PM-2: `61df12b7` (prediction) → `b80fe7d2`/`7dba1834` (code) → `f09ef227` (before-fix evidence) → `6dcf5e35` (recovery) | a PM-2 prediction fails → record it; run nothing before the prediction commit (held) |
| S9 | final commit | ZIP; clean-extraction log | a clean-extraction failure → fix, re-commit, rebuild |

## Budgets

| Budget | Limit | Used |
|---|---|---|
| network requests by JS5 | **0** | 0 (enforced by test) |
| model calls by JS5 at runtime | **0** | 0. There is no model in the runtime path. Claude Code wrote the code. |
| live board captures | 0 new; replay only | 0 |
| covered items per decision | 5 (APPROVAL.md §11) | 2 |
| review agents for the audit | 1 separate read-only review | see [audit-note](audit-note.md) |

## Replanning triggers, and the re-engagements that happened

1. **The independent check failed the real proposal** (S3, 2026-12-10; [`evidence/first_checker_run/`](../evidence/first_checker_run/README.md)). This reopened the checker's quote rule: whitespace-only matches are now `NEEDS_HUMAN_READ`. The failing output is preserved.
2. **The order slip**: the planted path ran before the pre-mortem ([FRICTIONAL entry 11](../FRICTIONAL.md#11-i-ran-the-planted-path-before-writing-the-premortem-process-slip-claude--2026-12-10-before-0406z)). This changed what the pre-mortem could honestly lock.
3. **The claim graph found an orphan and five overstatements** (S6). The final report was rewritten as v1.
4. **PM-2 reopened the input boundary.**
   - Provenance had been checked against a sidecar that the same edit could rewrite.
   - The first fix checked only paths under `raw/`, and the PM-2 technical review got two tamper variants past it (T1, T2).
   - **The revised fix:** every scoped capture and every inherited scope input must be listed in `MANIFEST.sha256` (the `raw/` lines are from checkpoint 0) and match it.
   - **Still open:** rewriting the manifest as well defeats it.
5. **Triggers that would reopen the gate itself:** Aditya changes any §14 default; a capture's bytes change; a reviewer finding he judges genuine changes the proposal. Each one gives a new fingerprint and a new decision.
