# 10 · Transfer reflection and the decision

*Claude drafted the evidence summary below. **The decision and the reflection are Atharva's to write.** Claude has not filled them in.*

## What the evidence supports (Claude's summary; Atharva to check every line)

- **Supported.** The gate holds against the tampering tried:
  - no approval
  - edit after approval
  - data change after approval
  - simulated approval
  - model text that claims approval

  Sources: FC06–FC08, FC11, `ExportGate` tests.
- **Supported.** The loop stops on its own terms. Every run so far ended `plateau`, and an empty or prose reply never ended `complete` (FC04).
- **Supported.** The evaluation can say no. Held-out faults on held-out data: 1/8 for the heuristic suite.
- **Not supported.** That the generated suite is useful as is: 1/8 on held-out faults, and 3 noisy tests.
- **Supported, on one sample.** A person-written suite did better than the generated one: Atharva's 8 tests caught 4/8 held-out faults with 0 noisy tests (`c041d3c`).
- **Partly supported.** The reviewed recovery helped: the revised 29-test suite caught 5/8 held-out faults on the reserve slice, but 3/29 tests were noisy there and both pitch targets were still not met (`9059e83`). The 1/8 and 5/8 come from different slices, so this is not a controlled comparison, and no prediction was committed before the reserve run.
- **Not tested.** Whether a model proposer does better than the heuristic. No claude run yet.
- **Supported, by tests and a scripted client only.** The MCP server offers 4 dev-only tools and no route to approval or export (`out/evidence/mcp-e2e-20261217.txt`). Not yet used from Claude Desktop or Claude Code.
- **Stranger run (Dec 19), Claude Code–assisted.** A friend ran the README on his own Mac with Claude Code typing the commands and approved the suite himself; every step matched once he used a Python 3.10+, and his six findings were fixed in the README ([STRANGER-RUN.md](../STRANGER-RUN.md)). Before it, Claude's fresh-clone dry runs (Dec 15, 17) and two AI-only checks (Dec 18, 19) found and fixed other README problems.

## The decision: ship / narrow / defer / stop

*Claude's reading of the options, written before Atharva's decision, for Atharva to accept or reject:*

- **ship:** not supported. The only generated suite generalises to 1/8.
- **narrow:** use it as a **scorer** for suites a person writes (the evaluation and the gate work), not as a generator.
- **defer:** run the claude proposer and the recovery first, then decide on the reserve number.
- **stop:** not indicated. The scoring and gating parts did what they were built for.

### Atharva's decision

**Decision: narrow.**

I am choosing **narrow**—using Seeded Faults as an offline fault-injection scorer, detectability harness, and human-gated dbt exporter for **human-authored or human-revised test suites**, rather than shipping it as an autonomous test generator.

- **Why not `ship`:** The unrevised heuristic suite (`91c1a3372056`) caught only **1/8 (12.5%)** held-out faults with **3/7 (42.9%)** noisy tests because profiling copied Jan 1–10 min/max bounds and redundancy pruning dropped column-level rules. Even after recovery (`c9f2b0532e8a`, `9059e83`), the 29-test suite caught **5/8 (62.5%)** faults on the reserve slice with **3/29** noisy tests (`trip_distance_range`, `fare_amount_range`, and `improvement_surcharge_values`, 2 clean rows each), missing the project's **at least 7/8 (83.3%)** catch-rate target.
- **Why `narrow` fits the evidence:**
  - **The scoring and gating harness works:** Every tampering case (`FC06–FC08`, `FC11`, and `ExportGate` tests) was refused, the loop stopped cleanly on `plateau`, all 16 faults passed oracle detectability (`faults/oracles.json`), and `sf.explain` isolated clean-vs-faulted row diffs.
  - **Human domain rules outperform raw profiling:** My 8-test manual suite (`suites/atharva.json`, SHA-256 `6d2af6c56f12`) caught **4/8** held-out faults with **0** noisy tests—including `H08` via `fare_and_total_consistency` after investigating VendorID 1 surcharge double-counting on dev—and recovery only reached **5/8** on the reserve slice after I manually replaced dev min/max limits with NYC TLC data-dictionary domains.
  - **Known boundaries remain:** Single-column rules cannot see cross-column defects like shuffled fares (`FC09`) or swapped pickup/dropoff timestamps (`D03`), `H02` (`VendorID = 7`, Helix) is a valid 2024 TLC code and needs catalogue cleanup, no `claude` CLI model run has been executed yet, and the Stranger Run was done Dec 19 by Ethan G. (Claude Code–assisted).
- **Why not `defer` or `stop`:** The recovery (`3d5dc91`) and single reserve evaluation (`9059e83`) are already completed, so there is no pending run to defer on; stopping would discard a verified evaluation harness and export gate that already work reliably for human-authored suites.

## Transfer

*Atharva's own words:*

- **What I will hand to an agent more readily:**
  - **Deterministic enforcement and tests-first scaffolding:** Writing the DuckDB sandbox runner, SHA-256 approval fingerprinting (`sf.approve` / `sf.export`), SQL allow-list sanitizers, and unit/regression test suites (`65/65` tests) worked well with Claude when constrained by an explicit contract and failing tests committed before implementation (such as the unit tests committed in `29efd5a` before the code, which caught the table-reuse bug in `detectable()`, reported in `7e84694`).
  - **Diagnostic tooling and multi-seed sweeps:** Generating clean-vs-mutated row examples (`sf.explain`) and running multi-seed evaluations (`--seeds 10`) accelerated manual inspection and confirmed whether catch counts moved across seeds.
- **What I will keep practising myself:**
  - **Setting domain bounds, tolerances, and `error_if` thresholds:** Automated profiling treats sample coincidences (like Jan 1–10 timestamps or `trip_distance <= 57.2`) identically to true schema invariants. Investigating clean-data anomalies—such as widening `fare_and_total_consistency` to `<= 4.5` on dev—and replacing sample min/max bounds with official TLC dictionary limits stays my responsibility.
  - **Governance, pre-commit ordering, and independent audit rulings:** Writing an independent baseline (`suites/atharva.json`) before viewing the per-fault held-out results (`H01–H08`), ruling on audit findings firsthand (`AUDIT_NOTE.md`), and strictly committing predictions before running one-time evaluations (`--reserve`) are human responsibilities that an agent cannot validate for itself.
