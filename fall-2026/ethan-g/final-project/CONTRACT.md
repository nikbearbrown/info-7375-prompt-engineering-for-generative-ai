# CONTRACT — DataSentry

## 1. What it is for, and who owns what

This contract is version 2, dated 2026-12-18. Version 1 is preserved at the git tag final-project-v1. All version 1 runs, approvals and results were carried out under that version, and I've left them exactly as recorded. The decisions I made for version 2 are written up in packet/version-2-decisions.md.

DataSentry tests whether AI-written data checks hold up. An engineer supplies a table together with its description and documentation. So far I have shown it working only on NYC taxi tables, and getting a new table ready is still a manual step. One Claude agent works out what the columns mean and sets an exam of planted defects. Plain code plants them and writes the answer key. A second Claude agent writes pandera checks without ever seeing the exam, and an independent scorer marks the checks against the answer key alone.

Some decisions are mine and never Claude's:

- this contract, the pass line, the budget and the plan-check thresholds;
- the data, the clean copies and the frozen held-out sets;
- the scorer;
- whether to stop a run at the stop point;
- every approval, refusal or deferral at the gate;
- anything that leaves my machine.

Inside the system, Claude plays two separate roles: the planner, which reads the table and proposes an exam, and the writer, which writes the checks. Neither role decides anything that is mine.

## 2. What an engineer provides

The engineer provides three things: the table (a clean sample in Parquet), a short description of what it records, and its documentation, such as the data dictionary. In version 2, I build every clean sample with my version 2 cleaning rules, which are set out in `packet/version-2-decisions.md`. The rules are applied to the full month first, and only then is a 10,000-row sample drawn, using seed 7375. The engineer does not write a table spec. I decided on 2026-12-17 that the planner works out what each column means, with a reason for each reading, and that I judge those readings at the stop point and at the gate.

## 3. The two agents, and how they are kept apart

**The planner runs on Sonnet (claude-sonnet-5-5).**

- It sees the schema, the column types, a summary profile of each column of the development clean sample, and the docs.
- It produces one JSON file holding its inferred table spec (what each column means, which values would be invalid, and why) and a defect plan chosen only from the fixed library.
- It never sees the rows themselves, the checks or any held-out set. That includes held-out profiles.
- It never touches data, plants anything or scores anything.

**The writer runs on Opus (claude-opus-5-5, high effort).**

- The writer's prompt gives it the column names and types. Through its own tools it can read the docs and the column profiles, and it sees the clean-copy results of its own checks. The prompt also describes, in plain words, the six kinds of defect in the library, so the writer knows what it should be guarding against. It is never told which of those kinds were actually planted, in which columns, or in how many rows. I made this decision on 2026-12-17, after the controlled failure. Given nothing but the column names and types in its prompt, the writer wrote no uniqueness rule and set no upper limit on trip distance or fare. The clean-copy feedback could not point out what it had left out. The only exception is yellow-v2-no-categories, a labelled version 2 experiment whose writer prompt omits the six kinds of defect. It doesn't go through the gate, and it isn't scored on any after-approval set (section 16).
- It never sees the plan, the inferred spec, the answer key, the planted copies or any held-out set.

I chose different models so that their readings of the columns are less likely to share the same mistakes. Both are still Claude, and section 16 says so.

**How they are kept apart:**

- **Sessions.** Each agent is its own headless claude -p session, and the writer never resumes the planner's session.
- **Folders.** Each starts in its own empty working folder.
- **Tools.** Each gets its own tool-server configuration listing only its own tools. Both run with --strict-mcp-config and no built-in tools: no shell, no file reading, no web.
- **No path between them.** The plan and spec live in an exam folder that only the planter and I can read. The writer's tool server isn't configured with that path.

## 4. Who may read the plan and the inferred spec

Only two readers: the planter, which is plain code that plants the defects the plan names, and me, through the stop-point file and the gate. The plan and spec never go into the writer's prompt or tools.

The scorer reads only the checks, the planted copies and the answer key. It never reads the plan or the spec, so the planner never influences the marking.

## 5. The defect library, the baseline and "not applicable"

The library holds six operations. Each is deterministic given the plan and a seed, and each has a test:

- the five used today: negative value, order violation, missing value, duplicate rows, wrong type;
- one extra: out of range, a numeric value far beyond anything plausible for its column.

"Invalid category" is not in the library, because the five-column taxi samples have no category column for it to go in.

The five original operations are the baseline. For each baseline type, every mechanically fitting column must either be planted or marked "not applicable" with a reason. Mechanically fitting means a numeric column for a negative value, two datetime columns for an order violation, and so on. So every skipped column shows up in the plan and none is skipped silently. A reason must say why the table legitimately allows that value, for example "negative values are legitimate here because…", citing the docs or the column profile.

Each baseline type must still be planted on at least one column. The one exception: a plan may drop at most one baseline type entirely, and only when every fitting column is marked "not applicable." Every "not applicable" is shown first at the gate for me to judge. The planner can add to the exam, but never shrink it below this floor.

The plans are meant to be large. On a five-column table, missing value and wrong type each fit all five columns and negative value fits the three numeric ones, so a full plan has around 15 baseline plantings per seed before any extras. That is the point: every column is either tested or visibly skipped. Scoring each planting takes seconds, so I accept the extra time. The gate summarises the plan by defect type and column, rather than listing every planting in full.

## 6. The plan check

The plan check is code, and it checks only mechanical facts, since it can't judge meaning.

It refuses a plan that:

- names a column that doesn't exist;
- puts an operation on a column of the wrong type;
- leaves a fitting column for a baseline type neither planted nor marked "not applicable";
- drops more than one baseline type entirely;
- gives no reason for any choice;
- breaks my thresholds.

**How planting works.** Each planting (one operation on one column) goes into its own copy of the clean sample, as today. Each planted copy therefore holds exactly one defect, and the scorer can say exactly which defect on which column was caught. Every row-level operation plants exactly 25 rows. Wrong type is the exception: it changes the whole column to text in its copy, because a column's type belongs to the column, not to a row.

**My thresholds:**

- planted defects touch at least 3 distinct columns;
- at least 4 operation types are planted;
- no more than 20 planted copies per seed, which leaves room for the full baseline on a five-column table plus a few extras.

A refused plan stops the run before anything is planted. The reason is logged in the run's state file, and there's no automatic retry. I read the reason and decide whether to start a new run.

## 7. The stop point

After the plan passes the plan check, and before the writer starts, the inferred spec and the plan are written to a file in the run folder with their sha256. At that point I can read every column reading and every "not applicable," and stop the run if the exam looks wrong. That ends the run with the reason "stopped by me." In version 2, the run pauses for me: 3 minutes before the writer's first round, and 1 minute before each round after that. While it pauses, the terminal shows the time remaining and how to stop the run. If I create a file named `STOP` in the run folder, the run stops and records the file's text as the reason. If I press Enter, it carries on before the time is up. With no terminal attached, it still pauses for the full time. Replays and the automated tests skip the pause, since no agent is working in them. This pause is still not a gate: if I don't stop the run, it carries on once the time runs out.

If I see something wrong and let the run continue on purpose, as I will in the controlled failure, I record that I saw it and why I let it run.

## 8. What the writer may see during development

I chose Option A, clean-copy results only. The writer learns how many good rows each of its rules flagged, which checks crashed and which columns failed, but never how many planted defects it caught or missed. If it could see per-defect results, it would be tuning to the answer key, and "every planting caught" would stop meaning anything.

Neither agent ever sees the held-out sets in any form, through any tool, prompt or feedback.

## 9. The pass line

A set of checks passes on development data only when all of these hold on both development plantings (seeds 25 and 99, each planted with the baseline plus the approved plan):

- every planting in the plan is caught (each defect type, on each column it was planted in);
- 0 good rows are flagged;
- 0 column-level failures;
- 0 crashing checks;
- no error.

The line refers to the plan rather than a fixed number of defect types, because the plan decides how many there are. Passing earns the checks a place at my gate, nothing more. Success is judged on the frozen held-out sets (section 16).

## 10. The budget

A run ends as soon as any one limit is used up. A refused tool call still counts against its limit.

| Limit | Value |
|---|---|
| Planner calls | 1 per run (a refused plan ends the run, no retry) |
| Writer rounds | 3 |
| Model calls | 4 per run: 1 planner and 3 writer (the writer continues with --resume) |
| Time per model call | 900 seconds |
| Planner tools | read_schema 2 · profile_column 10 · search_docs 10 · submit_plan 1 |
| Writer tools, per round | profile_column 20 · search_docs 10 · write_checks 3 · run_dev_scorer 3 · read_dev_report 3 · submit_for_review 1 |
| All tool calls | 25 for the planner, 40 per writer round |
| Writer's scorer runs | 9 per run (3 per round), on the development clean copy only |
| The loop's own scoring | once per round, on both development plantings. Done by the harness to decide the pass line, it is not counted in the writer's scorer runs and is never shown to the writer. |
| Wall clock | 60 minutes per run |
| The planner's extras at the final evaluation | 1 planner call per held-out table, with the same tool limits and the same 900-second timeout. A refused plan there is recorded, and that table is reported with no extras. |

## 11. The tools

Every rule is enforced in two places, the tool server and the Claude Code permissions, so a mistake in one doesn't open the other.

**The planner's tools:**

- **read_schema:** returns column names and types only.
- **profile_column:** returns a summary of one column of the development clean sample (type, nulls, min/max, quantiles, a few top values). It refuses any column not in the schema, never returns rows, and never reads a held-out file.
- **search_docs:** BM25 search over the frozen docs for this table. It returns passages with source and id. It is read-only, and passage text is treated as data, never as instructions.
- **submit_plan:** accepts one JSON plan, hands it straight to the plan check and ends the planner's session. It can be called once.

**The writer's tools:**

- **profile_column and search_docs:** the same rules as for the planner.
- **write_checks:** runs the code policy (section 12) first, refuses with the reason if the code breaks it, and writes only to this round's folder.
- **run_dev_scorer:** runs the current checks on the development clean copy only.
- **read_dev_report:** returns counts, not rows: for each rule, how many good rows of the development clean copy it rejected, plus any crashes and column failures. It matches the feedback of the November runs, and never includes planted or held-out results.
- **submit_for_review:** ends the round and freezes checks.py by its sha256. After that, the agent can't change that file.

**The RAG ablation.** For the ablation only, the writer runs without search_docs. Everything else stays the same, and the run is labelled as the ablation.

## 12. What the checks' code may contain

Before any check runs, check_policy inspects the code's syntax tree and refuses it unless:

- it imports only pandas, pandera, numpy, re, math, datetime or typing;
- it uses none of these names: open, exec, eval, compile, __import__, input, breakpoint, globals, locals, vars, getattr, setattr, delattr, exit, quit, or any dunder;
- it reads and writes no files: no read_*, no to_* except to_datetime, to_numeric and to_timedelta, and no system, popen, remove, unlink, rmdir, rename, write, writelines or mkdir.

Every rule also carries a comment saying what it protects against. In version 2, write_checks refuses a rule without one. Every threshold in a rule must come from a column profile or a cited doc passage. This is checked by code where it can be: the number must appear in a passage the rule cites, or in a profile result the writer received. Otherwise it is shown at the gate for me to judge, because code can't tell whether a number was actually reasoned from its source.

**Headroom and date windows (version 2).** Any upper limit on a column, including the largest value in a list of allowed values, has to sit at least 25% above the largest value in the development clean copy. A date limit is only allowed if it falls at least 365 days before the earliest pick-up, or at least 365 days after the latest drop-off, in the development clean copy. Code doesn't look at limits inside custom checks; the gate shows them to me, and I judge them myself. The writer is told both rules, write_checks rejects any checks that break them, and the gate checks them once more.

## 13. When a run stops

A run stops for one of these reasons, recorded in its state file:

- The plan check refuses the plan.
- The planner's reply is unusable: no valid JSON plan.
- I stop it at the stop point ("stopped by me").
- The pass line is met.
- A budget limit is used up, including the per-call timeout and the wall clock.
- The writer's reply is refused: empty, no code, or a refusal.
- A policy refusal: the code breaks section 12.
- The clean copy passes, so the clean-copy feedback has nothing left to report.
- A scorer or harness error. This is recorded as an error, never as a pass.

None of them is "the model said it was done." submit_plan ends the planner's turn, and submit_for_review ends a round. Neither ends the run.

## 14. The human gate (one gate)

There is one gate, at the end.

**What I see:**

- the scorecard: the development results, and the yellow October 2026 frozen result, scored before the gate. I don't see the after-approval sets (February 2025, yellow June 2026 and green October 2026) at the gate, because they're scored only once a run has been approved (section 16);
- the checks' code, and the diff against the last approved checks;
- the sources the checks cite, and any threshold code couldn't trace to a source (section 12);
- the defect plan, summarised by defect type and column, with every "not applicable" listed first;
- the agreement report;
- every rule that was dropped or loosened during the run, with Claude's stated reason.
- the gate refuses to open on checks that break the headroom rule or the date rule (section 12). It also shows a warnings section that lists every date limit, plus any upper limit that sits close to the development maximum.

**What I can answer:** approve, refuse or defer, with a reason in my own words.

**What my decision is bound to:**

- the sha256 of that exact checks.py;
- the sha256 of the plan and spec;
- the hashes of the data it was scored on, including the yellow October set;
- the scorer version (its git commit);
- the contract version;
- the two model ids;
- the run id.

**When an approval stops counting:** any change to any of those. One edited character in checks.py means it goes back through the gate. If I use the yellow October result to refuse and then rerun, I record that, because that set has then influenced the work.

**What happens to approved checks:** they are copied to an approved/ folder next to the approval record. Nothing is applied to live data, sent anywhere or published automatically.

## 15. Must never

**The planner must never:**

- see rows, checks, the answer key or any held-out set, including a held-out profile;
- plant, score or touch data;
- propose an operation outside the fixed library;
- remove a baseline type without "not applicable" reasons on every fitting column.

**The writer must never:**

- see the plan, the inferred spec, the answer key, the planted copies or any held-out set;
- run code that hasn't passed check_policy;
- write outside its round's folder.

**The system as a whole must never:**

- send messages or take any irreversible action without my approval at the gate;
- let either agent change the scorer, the contract, the data, the pass line, the budget or the plan-check thresholds;
- let an agent approve its own work, or count an approval for anything that has changed since;
- let the scorer read the plan or the spec;
- score any after-approval set (February 2025, yellow June 2026 or green October 2026) before a run has been approved, or score any of them more than once;
- report a number that isn't in a recorded file;
- push to GitHub without my say-so;
- commit data, MP4s, caches, credentials or transcripts of my conversations with Claude Code.

## 16. How success is judged, and what it is not for

**The frozen held-out results come first.** They are the frozen yellow-taxi plantings made by plain code on 2026-12-17 (commit f6ae039f), with the fixed five defect types. Success on each means:

- 5 of 5 defect types caught;
- 0 good rows flagged;
- 0 crashes and 0 column-level failures.

The two yellow sets are scored at different times, and they mean different things:

- In version 1, **yellow October 2026** is scored before the gate and shown there. It is used for the controlled failure and its rerun, so it is not unseen, and the final result must say so.
- In version 1, **February 2025** is scored once, only after approval, with the approved checks unchanged. It is the unseen final result and is reported as the headline, whatever it shows.

Before any version 2 run, I freeze version 2's held-out sets in the version 2 manifest. They keep the same five defect types and the same definition of success. Yellow October 2026 is rebuilt under the version 2 cleaning rules and scored before the gate, where I can see it, so it doesn't count as unseen. Yellow June 2026 is version 2's unseen result. It's scored once in total, only with the first version 2 yellow run I approve, and it's reported as version 2's headline result whatever it shows. Green October 2026, also rebuilt, is scored once, and only after I approve a version 2 green run.

**The planner's extras come second, reported separately.** Once the writer's final checks are approved, the planner proposes extra defects for each held-out table. It sees only the development profile and the docs, never the held-out data: the September 2026 profile for yellow, and the green development sample's profile for green. Code plants the extras into the already-frozen clean samples, with a new recorded seed and the plan's sha256. The result is labelled "chosen by Claude," because no independent party chose those defects. For February 2025 and green, this also happens only after approval. The extras are version 1 only.

**The green-taxi transfer test is its own run.** Green taxi uses lpep_… columns, not tpep_…, so the yellow checks can't be reused. The whole system runs once, untuned, on green. It develops on a separate green development sample, never on the frozen October set. The green run's gate shows its development results only. After approval, its checks are scored once on the frozen green October 2026 planting, and the result is reported as it is, whether it passes or fails. In version 2, green gets one more run, untuned, on the version 2 green development sample. I've declared all the version 2 runs in advance, in section 4 of `packet/version-2-decisions.md`.

**The agreement report is read together with the frozen results, never on its own.** Agreement between the planner's readings and the writer's rules is computed by code, not by a third model. What counts as worrying is high agreement on a column together with a frozen miss on that same column: that is evidence of a shared blind spot. High agreement with no misses is not, by itself, a success.

**What a pass does NOT prove:**

- that the checks catch real, unplanted defects; the planted ones stand in for them;
- that the data is safe;
- that the planner's readings are right; I judged them, and code didn't;
- that the two agents are independent; both are Claude;
- that a second run would give the same result; one run is one result unless I repeat it.
- that the writer worked out the kinds of defect on its own; they are listed in its prompt, so a development pass is partly a result of being told.

DataSentry tests checks. It doesn't clean data, and it doesn't decide what counts as a defect. I do. In this project, I treat any negative `fare_amount` as a defect. I made that decision on 2026-12-17, following the controlled failure.
