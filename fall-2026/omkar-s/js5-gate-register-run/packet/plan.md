# 4. Plan

*Packet document 4 of 10. Previous: [action-surface-map](action-surface-map.md "says: Capability is what the code can do"). Next: [gates](gates.md "says: Gates"). Written by Claude Code, 2026-12-12.*

The watch-and-check plan is **JS4's plan v1, unchanged**. It was reviewed, revised and approved by Omkar on 2026-11-29 ([JS4 PLAN §11](../../js4-plan-evidence-memory/PLAN.md#11-approval "says: Plan approved to run by")). This folder carries a byte-identical copy ([PLAN.md](../PLAN.md "says: PLAN — Job-Search Agent 4")), because `js4.run` reads it. JS5 adds four steps after JS4's S10.

| step | does | input → output | stop condition | budget |
|---|---|---|---|---|
| S1–S10 (JS4) | preflight; two watchers collect, diff, look up, filter, ask Claude, check claims, write memory; report | boards → `runs/<run>/` | JS4's halt, defer and needs-review exits ([JS4 PLAN §5](../../js4-plan-evidence-memory/PLAN.md#5-stop-conditions-and-refusal-paths "says: A failed check is not an identical retry")) | JS4 budgets |
| **G1 build** | `js5.proposal build --run <run>` | the run's records → `proposals/<run>-<fp16>.json` | refuses an unknown plant; excludes kept postings from suspect boards | none (offline) |
| **G2 check** | `js5.gate check <p> --live` | proposal + decisions + a fresh recheck → a verdict | any rule from APPROVAL §4 | 40 recheck requests |
| **G3 decide** | `js5.gate decide <p> …` | **Omkar** at a terminal → one decision line | refused without a terminal or the typed fingerprint | — |
| **G4 release** | `js5.gate release <p>` | recheck again → `approved/…md` only if APPROVED | any verdict other than APPROVED writes nothing | 40 requests |

**Dependencies:** G1 needs a finished run. G2 needs G1. G4 needs G3 and repeats G2's recheck: a check from an hour ago is not trusted at release. **Re-plan triggers:** a builder code change makes old proposals fail A3, so they are rebuilt and not edited. A day-5 example is in [CONTROLLED-FAILURE.md Part D](../CONTROLLED-FAILURE.md#part-d-recovery-and-review "says: refused a8be… by A3").

**The order these were actually written and run in** (each frozen file has a hash; see [TIMELINE](../evidence/TIMELINE.md "says: APPROVAL.md v0 frozen, before any gate code")):
1. APPROVAL.md v0, before any gate code;
2. the controlled-failure prediction, before any run;
3. the gate code and tests;
4. the day-5 live run;
5. the failure, the recovery, the evaluation set and the demo.
