# Evaluation sets

There are two sets of 10 postings each: `dev/` for development and `heldout/`
for the final measurement. Siddi designed them in D7 and confirmed the design
in D8 ([DECISIONS.md](../DECISIONS.md)).

Each set folder holds three files:
- `postings.json`: the postings. Each one is either real (copied unaltered
  from the agent's 2026-12-13 collection) or synthetic (written by Claude,
  starting "SYNTHETIC POSTING"). Every liveness value is a fixture.
- `LABELS.md`: Siddi's labels, keep or skip, each with a reason.
- `written-as.json`: what each posting was written or chosen to test.

`make_sets.py` built the sets once, on 2026-12-17.

The sets are frozen by `FROZEN.json`, which holds the SHA-256 of all six set
files. The freeze is committed after Siddi labels and before any
implementation.

## Limitation: Claude has seen the held-out set

Claude chose the real postings and wrote the synthetic ones in both sets, so
Claude had read every held-out posting before implementing anything. The
held-out set is therefore not hidden from Claude. It is protected by
procedure only. Siddi asked for this to be documented (D8: "Since you've
already seen the held-out set, please document that limitation and ensure no
tuning is based on its results.").

What keeps tuning off the held-out set:

1. **Development and tuning use `dev/` only.** The agent refuses to load
   `heldout/` for any purpose but `final`.
2. **Every final run is logged** to `evidence/evalset/heldout-runs.jsonl`,
   with the SHA-256 of the agent's configuration (filter, judge prompt,
   persona, gate settings). The log shows how many times the held-out set was
   used, and with which configuration.
3. **A final run after any configuration change is flagged.** Its result is
   marked as not a clean held-out measure and lists the changed files.
4. **Frozen files can't change unnoticed.** A changed set file stops the
   evaluation. The agent can't write into `eval/`.

What procedure can't rule out: Claude's general knowledge of the held-out
postings could shape choices it makes while implementing, even with no
held-out run. The packet's audit note carries this into its Gap Account.

## Labels

Labels say whether a role suits Jordan Lee (the fictional persona in
`data/persona_resume.json`) **if it is open**. Liveness is scored separately
(reading 9, confirmed in D8). That is why the label sheets don't show the
liveness fixture, and why `written-as.json` is kept out of them: the labels
are given without either one.
