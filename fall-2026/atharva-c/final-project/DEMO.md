# DEMO (≤ 5 minutes)

*Not recorded yet. Atharva narrates as himself. Suggested order, about 4:30:*

1. **0:00–0:30 · What it is.** The README's first line. Why AI-written tests that pass on clean data are not evidence.
2. **0:30–1:30 · The loop.** Run `python -m sf.loop --proposer heuristic --run-id demo`. Open `out/demo/trace.jsonl` and show `observe → decide → act → record → exit`, the `plateau` exit and the budget in `budget.json`.
3. **1:30–2:15 · Tools and policy.** `sf/policy.py`: the loop cannot read held-out data. Run `python -m sf.failcases`, show FC01–FC03 (SQL and file access refused) and FC09, the one that breaks it.
4. **2:15–3:30 · The human gate.** `python -m sf.propose out/demo`, then `python -m sf.approve out/demo --approver atharva`. Show the SQL, the counts and typing the fingerprint. Then `python -m sf.export out/demo`. For the refusal, edit one `error_if` in `proposal.json` and export again: REFUSED E2.
5. **3:30–4:30 · The evaluation says no.** `python -m sf.evaluate out/demo`: 1/8 on held-out faults, and the noisy pickup range. What you decided to do about it.

## Recording

- File: `LastName_FirstName_INFO7375_FinalProject_demo.mp4`. **Not in GitHub** (`*.mp4` is in `.gitignore`).
- Link: *TODO*
- SHA-256: *TODO* (`shasum -a 256 <file>`)
- Tool used: *TODO*
