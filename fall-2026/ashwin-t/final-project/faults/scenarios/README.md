# SYNTHETIC EVIDENCE — read this before citing anything in here

Every byte in every `<scenario-id>/` folder beside this file was **written by
`faults/generate.py`**. None of it was emitted by a running service, observed in
production, or collected from a real incident.

The demo service in `service/` did not exist when these were written; another
workstream is building it. These folders stand in for it so that the agent, the
checker, the gate and the evaluation harness could be built and tested in
parallel, against the on-disk shapes fixed in `contracts/CONTRACT.md` §2.6.

## What that means for anyone using these folders

- **Do not describe them as observed or production evidence.** Any number a
  document in `packet/` takes from here must be labelled as coming from a
  synthetic scenario.
- **The shapes are real.** `logs/<service>.log`, `traces/<trace_id>.json` and
  `deploys/deploys.json` match CONTRACT §2.6 key for key, so the agent's three
  read-only tools consume them with no special casing. `tests/test_catalogue.py`
  checks this on every run.
- **The ground truth is real.** The `true_cause` for each scenario, in
  `faults/catalogue.json`, was written *before* any agent ran — and before the
  evidence here was generated. The evidence was then built to match the cause,
  not the other way round.
- **They stay useful after the service lands.** When the injectors are pointed
  at the real service, these folders remain deterministic regression and
  evaluation inputs: they are the only copies where the answer is certain.

## Folder shape

Each `<scenario-id>/` contains exactly the three directories CONTRACT §2.6
names, and nothing else:

```
<scenario-id>/
  logs/<service>.log        JSONL: {"ts","level","service","msg","fields":{}}
  traces/<trace_id>.json    {"trace_id","spans":[{"span_id","parent_id","name",
                                                  "start","duration_ms","attrs":{}}]}
  deploys/deploys.json      [{"deploy_id","ts","service","change","version"}]
```

This file is the only extra thing in `faults/scenarios/`, and it sits *beside*
the scenario folders rather than inside one, so that a run folder handed to the
agent still contains exactly what the contract says it contains.

## Regenerating

```bash
python3 faults/generate.py --all            # rewrite every folder
python3 faults/generate.py --all --check    # verify, write nothing
```

Output is byte-identical on every run and on both Python 3.9 and 3.12. Do not
hand-edit these files: the test suite fails if a folder has drifted from what
the generator produces, because an evaluation reading edited evidence would be
scoring against the wrong answer.
