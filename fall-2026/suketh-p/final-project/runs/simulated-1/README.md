# runs/simulated-1: a SIMULATED run

SIMULATED: no model was called. `scripts/make_simulated_replay.py` wrote everything in this folder
by running the real run code (`fineprint/run.py`) over three CONSTRUCTED postings
(`examples/simulated/`), with a stand-in for `claude -p` that returned CONSTRUCTED replies. It is the
original run of the SIMULATED replay fixture: the replay in `examples/simulated/README.md` reads it from the
public files, without the evidence bundle.

Read the words of `RESULTS.md` and `results.json` this way:

- "live" names the path through the run code that the script drove. A stand-in answered, not Claude.
- The approval `simulated-1:4` is a SIMULATED fixture that the script passes to the run code, as the
  tests do. It is not the student's approval, and none was needed: no model was called.
- "model calls" are calls to the stand-in. Each saved reply's `model`, and the run's, say
  "SIMULATED: no model was called", and each reply's `command` says that no command was run; the script wrote
  these over the model name and the `claude -p` command the run code records.
- "Written by `python3 -B -m fineprint run`" is the run code's fixed wording. Here the script
  called the same code.
- The times start at 2000-01-01T00:00:00Z on a fake clock.
