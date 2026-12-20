# 08 · Artifact

**Previous:** [07 evidence](07-evidence.md) · **Next:** [09 audit-note](09-audit-note.md)

The working system is this folder. Exact commands, a fresh clone and the toolchain are in the
[README](../README.md#run-it-from-a-fresh-clone). Below: how to reproduce each result.

## Reproduce the evaluation
Live model runs need the `claude` CLI, logged in. Everything else needs only Python.
```bash
.venv/bin/python -m pytest -q                                              # 114 passed
.venv/bin/python -m citeline.run --split dev --model baseline              # no model needed
.venv/bin/python -m citeline.run --split dev                               # v1, 21 calls
.venv/bin/python -m citeline.run --split dev --version v2                  # v2, 21 calls
.venv/bin/python -m citeline.run --ids ho-06 ho-07 ho-08 ho-09 ho-10 abl-06 abl-07 abl-08 abl-09 abl-10 --label heldout2 --version v2
.venv/bin/python -m citeline.review results/<run-folder>                   # the human gate
```
New runs make new result folders; they do not overwrite the committed ones. Model answers vary between runs,
so a re-run checks the method, not the exact numbers.

## Reproduce the controlled failures (no model calls except D's recovery)
```bash
.venv/bin/python scripts/controlled_failure_tamper.py        # A
.venv/bin/python -m citeline.run --split dev --max-calls 5   # B (5 model calls)
.venv/bin/python scripts/controlled_failure_contract.py      # C
.venv/bin/python scripts/controlled_failure_premortem.py     # D, then review the folder it prints
```

## Rebuild the incidents (optional; needs Docker)
This **overwrites** the committed incident, so do it in a separate clone. The committed incidents are the ones
that were evaluated; a rebuilt one will differ in timestamps and in which requests fail.
```bash
python3 scripts/make_incidents.py dev-01
```
