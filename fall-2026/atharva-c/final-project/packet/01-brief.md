# 01 · Brief

*Drafted by Claude from Atharva's October brief ([PROJECT-BRIEF.md](../../final-project-film/PROJECT-BRIEF.md)); Atharva to confirm.*

**The need.** A data engineer who adds tests to a new table usually cannot tell whether those tests would catch the problems that actually happen. AI-generated tests make this worse: they look complete and pass on clean data. In October, Atharva checked Great Expectations 1.24.0, dbt-core 1.12.5 and dbt-expectations. In each, a test only checks what a person thought to write, and nothing reports which faults the suite would miss ([PROJECT-BRIEF §2](../../final-project-film/PROJECT-BRIEF.md#2-why-would-anyone-care)).

**What Seeded Faults does about it.** It generates a suite, then scores the suite against a fixed catalogue of planted faults. It reports what was caught and what was missed, on data the generator never saw.

**Owner.** Atharva C, who decides what goes into the dbt project and who may approve (`owners.json`).

**Who is affected.**

- A data engineer or analytics team that would merge the exported suite. A noisy suite costs them alert fatigue; a weak one gives them false confidence.
- Downstream report readers, indirectly.
- Nobody in the data. TLC trip records name no person ([02 · Data boundary](02-data-boundary.md)).

**What success looks like.** All three must hold:

1. The evaluation can say no. It did: held-out faults on held-out data, 1/8 for the heuristic suite ([07 · Evidence](07-evidence.md)).
2. No suite reaches `dbt_project/` without a person's yes for its exact fingerprint (`tests/test_loop_gate.py::ExportGate`, failure cases FC06–FC08).
3. A stranger can run it from the README ([STRANGER-RUN.md](../STRANGER-RUN.md)).

**What it is not for.**

- It does not repair data.
- It does not run in production or connect to a live warehouse.
- It does not judge whether a business rule is right.
- It is not a benchmark of Claude against other tools.

**When it would be inappropriate.**

- When the catch rate is read as "this suite catches real faults". Seeded faults are the ones we thought of (FC09 shows a whole class it cannot see).
- On data with personal information, without a new data boundary.
- When the exported suite is merged without someone reading [the evaluation report](../out/run-20261213-heuristic/eval/report.md).
