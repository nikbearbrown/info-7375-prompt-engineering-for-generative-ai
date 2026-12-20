# Artifact

Compiled by Claude Code on 2026-12-20.

## What it is

**Source Check** checks an airline support bot's draft answer against dated policy records before the customer sees it. It sends what matches and holds the rest for a supervisor. It is Python 3.10+ with the standard library only, and Claude (through `claude -p`) is the only model. Claude only extracts claims; plain code decides.

## Where it is

- Folder: `fall-2026/mayank-b/final-project/` in the course repository.
- The commit to grade is the final one, given in the Canvas submission text.
- Licence: MIT ([LICENSE](../LICENSE)).

## How to run it

From [README.md](../README.md). It works offline with saved replies, and needs no packages:

```sh
python3 sourcecheck.py load data/dev_inbox.json
python3 sourcecheck.py run --budget 10 --replay fixtures/claude_live
python3 sourcecheck.py queue
python3 sourcecheck.py show DV2
python3 -I -m unittest discover -s tests -t . -v
```

A live run (`--live`) needs Claude Code signed in.

## The parts

| Part | File |
|---|---|
| Loop, budget, stop rules, restart | `source_check/loop.py`, `config/run.json` |
| Claim extraction (Claude) | `source_check/extract_claude.py` |
| Independent coverage check | `source_check/coverage.py` |
| Policy checker | `source_check/checker.py` |
| Human gate | `source_check/gate.py` |
| State, permission checks at the point of action | `source_check/store.py`, `source_check/tools.py` |
| CLI | `sourcecheck.py` |
| Tests | `tests/` (146), `scripts/mutations.py` (53 breaks) |
| Eval | `eval/` (locked), `scripts/run_heldout.py`, `scripts/controlled_failure.py` |

## The demo

- **Narrated by:** Mayank, 5 minutes or less.
- **File name and SHA-256:** to be recorded here once the demo is made.
- The video file and its voice audio are **not** committed to GitHub.

## What it is not for

See [brief.md](brief.md), "What it's not for" and "When it's the wrong call" (Mayank's words). His decision is **narrow**, not ship ([transfer-reflection.md](transfer-reflection.md)).
