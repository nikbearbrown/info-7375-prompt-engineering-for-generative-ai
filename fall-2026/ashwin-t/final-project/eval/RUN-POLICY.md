# Which run counts: the evaluation run manifest

**Policy RM-1. Written 2026-12-17, before the freeze and before any held-out run.**

## The problem this exists to stop

Until today the harness resolved more than one run per scenario by sorting the run ids and taking the
last one. On the state of this repository that rule chose, for `stale-cache-01`:

```
dev-stale-cache-01-live-02
```

which is the **preserved failed run** — 116 evidence records, a silently truncated prompt, no
proposal, `stop_reason: step_budget`. It was chosen because it sorts after `demo-integration` and
after `dev-stale-cache-01-live`. Meanwhile the run that actually reached a gate-ready proposal,
`dev-stale-cache-01-live-06`, carried a mistyped `scenario_id` and was **never matched to the
catalogue at all**.

So the harness was pointed at the worst run in the repository, could not see the best one, and said
so in a single line of PROBLEMS that was easy to read past. Nobody had decided any of that. It was
alphabetical order.

Raised by the supervisor, in these words:

> "The harness currently selects the lexicographically last run ID when multiple runs exist. Define an
> explicit evaluation run manifest and selection policy before freezing. Preserve every unsuccessful
> attempt separately."

**Alphabetical order is not a reason to prefer one experimental result over another.** Nothing about
the spelling of a run id says which run is the one being reported.

## The rule

1. **A reportable evaluation requires `eval/RUN-MANIFEST.json`.** Run the harness without
   `--run-manifest` and it still prints the three numbers, but it records that the selection was
   *inferred rather than declared* and the report is not a reportable evaluation.
2. **The manifest names exactly one run per (scenario, arm, experiment).** Written by a person.
3. **A named run that is not on disk is reported as "no run for this scenario."** It is never filled
   in from something else that happens to be lying about.
4. **Every run folder on disk must be either selected or explicitly excluded, with a reason.**
   Anything else is reported as unaccounted. A result nobody noticed was left out is the same failure
   as a result nobody noticed was included.
5. **An exclusion with no reason is a problem**, because an exclusion nobody justified cannot be told
   apart from one nobody noticed.
6. **An experiment label may be declared but not scored.** Experiment `P2` — the eleven
   `dev-<scenario>-p2` prompt-comparison runs — is declared here so rule 4 is satisfied, but the
   harness's `--experiment` accepts only `A` and `B` and no report is produced from `P2`. Declaring
   a run is how it is accounted for; it is not a claim that it was scored. The two must not be
   conflated: an undeclared run is a hole in the record, whereas an unscored one is a stated choice.
7. **No sorting. Ever.** With no manifest and more than one candidate, the harness marks the scenario
   `ambiguous` and excludes it from every clean aggregate rather than picking.

## Unsuccessful attempts are preserved, separately

Every failed run stays on disk, in full, and is listed in the manifest's `excluded` block with what
went wrong. They are development evidence, not mess to be tidied away — several of this project's
findings exist only because a failed run was kept:

| run | what it is |
|---|---|
| `demo-integration` | proposed `revert_deploy dp-0007` when only dp-0001..3 exist, with all four citations `verified`. The run that produced C-004. |
| `dev-stale-cache-01-live` | first live model run. Invented `service_name` and `tp-0001`, died on a tool error. |
| `dev-stale-cache-01-live-02` | 116 records, prompt silently truncated, 68 minutes, no proposal. The run that produced C-009, C-010 and C-011. |
| `dev-stale-cache-01-live-03` | first clean run. Spent all eight steps gathering and never concluded. |
| `dev-stale-cache-01-live-04` | step pressure added mid-prompt; changed nothing. Half of the measurement that showed position matters. |
| `dev-stale-cache-01-live-05` | concluded with an empty action. Correctly refused by the gate (C-008). |
| `dev-stale-cache-01-live-06` | reached a gate-ready proposal. **Retained as the gate demonstration artifact, not as an evaluation run.** |

## The `scenario_id` disagreement, declared rather than corrected

`dev-stale-cache-01-live-03` through `-live-06` record `scenario_id: "dev-stale-cache-01"`, which is
not a catalogue id — a typo in the commands that launched them. Their `run_dir` was
`faults/scenarios/stale-cache-01`, so which scenario they investigated is not in doubt.

**Those run folders have not been edited.** A preserved run's own record is evidence; rewriting it to
tidy up a label would make every other preserved record less trustworthy. The manifest is the
authority for scoring, the harness reports the disagreement whenever it assigns a run to a scenario
the run itself names differently, and none of those four runs is used as an evaluation run in any
case — the evaluation uses `dev-stale-cache-01-a1`, launched with the correct id.

## Verifying this yourself

```bash
python3 eval/harness.py --split dev --experiment A --run-manifest eval/RUN-MANIFEST.json
```

Read the PROBLEMS block. It should name no unaccounted runs. Then confirm the harness refuses to
choose without a manifest:

```bash
python3 eval/harness.py --split dev --experiment A
```

That one must say `NO RUN MANIFEST` and mark the contested scenarios ambiguous.
