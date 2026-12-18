# examples/simulated: a replay that runs from the public files

SIMULATED. Everything in this folder and in [../../runs/simulated-1/](../../runs/simulated-1/) was made by [scripts/make_simulated_replay.py](../../scripts/make_simulated_replay.py), with no model and no network. It exists because the real replays need the evidence bundle, which is not in the public commit ([../../README.md](../../README.md), "Full replay needs the evidence bundle"). The student asked for it on 2026-12-17. Claude Code wrote the script, the fixture and this page that day.

## What it shows

A replay reads a run's saved replies instead of calling Claude. It rebuilds each prompt from the capture, the persona and the field rules, and checks the rebuilt prompt's SHA-256 against the one saved with the reply. Then the same code as a live run checks each reply's actions and decides the posting again. Last, it compares the new decisions with the original run's.

Here the original run is `runs/simulated-1`: three CONSTRUCTED postings, read with four CONSTRUCTED replies.

- **S1.** The first reply quotes "3 years of experience" where the posting says "2 years", so the record check refuses it ("quote not found"). The second reply quotes the line as it is. Decision: worth a look.
- **S2.** The reply records "Applicants must be US citizens." Alex is not a US citizen. Decision: ruled out.
- **S3.** The reply records "Strong experience with distributed systems." with no number of years. Under the fp-3 rule, "strong" asks for an amount without giving a number, so the posting goes to a person. Decision: needs a person.

It does not show how well Fine Print reads real postings. The replies were written to exercise the replay, and the labels are SIMULATED. The real held-out result is in [../../eval/REPORT.md](../../eval/REPORT.md).

## Run it

Run this from the folder that holds the project's README.md (`fall-2026/suketh-p/final-project/` in a clone). It needs no network, no Claude and no evidence bundle.

```bash
python3 -B -m fineprint run --split development --run-id simulated-replay-1 --replay runs/simulated-1 --sample examples/simulated/sample.json --labels examples/simulated/labels.tsv
```

It should print these five lines:

```text
run simulated-replay-1 (development, replay): finished: every posting of the split has a result
  postings: 3 in the split: 3 replayed
  decisions: worth a look 1, ruled out 1, needs a person 1
  replay of runs/simulated-1: same decisions: yes
  evidence: runs/simulated-replay-1/RESULTS.md, runs/simulated-replay-1/results.json, runs/simulated-replay-1/trace.jsonl
```

It writes only the new folder `runs/simulated-replay-1/`. To run it again, change the run ID, for example to `--run-id simulated-replay-2`. An existing run ID is refused, and nothing is read.

The new run's `results.json` names `claude-opus-5-5`, because the run code records that model for every run it writes. No model was called here. The replay used the SIMULATED replies saved in `runs/simulated-1/replies/`.

The replay does not copy the original decisions; it makes them again. [tests/test_simulated_replay.py](../../tests/test_simulated_replay.py) shows this: it changes S2's saved reply in a temporary copy, and the replay then reports `same decisions: no (S2 differ)`.

## What is in it

- `capture/`: `trace.json`, `raw/*.body.gz` and `results.md`, written by the capture code (`fineprint/collect.py`) with the fake board transport of `tests/fakes.py`. No request was sent. The addresses in `results.md` are the boards' API addresses with the board name "simulated", and nothing was fetched from them. The approval `simulated-capture:2` is a SIMULATED fixture, not the student's.
- `sample.json`: the three postings, all in the development split.
- `labels.tsv`: a SIMULATED label row for each posting. A run checks that every posting in its split has a complete row before it reads anything.
- [../../runs/simulated-1/](../../runs/simulated-1/): the original SIMULATED run. Its `README.md` explains its wording: "live", the approval `simulated-1:4` and "model calls".

## Check it

```bash
python3 -B -I scripts/make_simulated_replay.py --check
```

This builds the fixture again in a temporary folder and compares it with these files, byte for byte. This page is the only file it skips. The last line should be `simulated fixture: 17 of 17 files match what the script makes`.
