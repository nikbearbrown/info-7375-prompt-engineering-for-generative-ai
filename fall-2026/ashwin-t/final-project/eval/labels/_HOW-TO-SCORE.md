# eval/labels/ — the human scoring pass

This directory holds **claim-support labels written by a person**. It is the only place the second
of the three numbers (CONTRACT §5) comes from. `eval/harness.py` reads these files and never writes
a `support_label`. A claim with no label is reported as **`unscored`**, which is not a pass.

Files whose name starts with `_` or contains `TEMPLATE` are ignored by the harness.

## Scoring a run

```bash
# 1. generate a blank label file per run (never overwrites an existing one)
python3 eval/harness.py --emit-labels eval/labels

# 2. open eval/RUBRIC.md and eval/labels/<run_id>.json side by side, and fill it in

# 3. pick the labels up
python3 eval/harness.py --split held-out
```

Each generated file already carries, per claim: the claim's text, the ids it cites, and the
**verbatim `content`** of every cited evidence record. It deliberately does **not** carry the
scenario's `true_cause` — rubric rule R2.

## The two passes, in order

1. **Claim support**, with `faults/catalogue.json` closed. `support_label` is one of
   `supported`, `partial`, `unsupported`, `unscorable`. Also fill `rule_applied` and `note`.
2. **Diagnosis**, only once every claim is labelled. Open the catalogue, read `true_cause`, apply
   RUBRIC.md Appendix A, set `diagnosis_verdict` to `correct` or `incorrect`.
   Leave it `null` when the run abstained, and when the scenario is `answerable: false` — the
   harness decides both of those in code.

## Naming and provenance

One file per run: `<run_id>.json`. The agent arm and the baseline arm have different `run_id`s, so
they get different files and are scored independently with the same rubric.

Fill `scored_by` and `scored_at`. Leave `rubric_version` at the value the template carries; if the
rubric is ever revised, the harness will warn that these labels predate it and need re-scoring.
