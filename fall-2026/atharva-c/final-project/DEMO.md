# DEMO (≤ 5 minutes)

*Not recorded yet. Atharva narrates in their own voice. Revised 2026-12-15 (by Claude) after the real gate decisions: it now shows the recorded decisions instead of making new ones in the real repository. About 4:30.*

**Before recording:** make a throwaway copy, so nothing done for the camera lands in the real `approvals/` or `out/`:

```bash
git clone -q --branch final-project ~/Projects/INFO7375 ~/Desktop/sf-demo && cd ~/Desktop/sf-demo/fall-2026/atharva-c/final-project && source ~/Projects/seeded-faults-sandbox/.venv/bin/activate
```

Zoom the terminal (Cmd-+ several times) so table rows are readable at 1080p. Delete `~/Desktop/sf-demo` afterwards.

1. **0:00–0:30 · What it is.** The README's first line. Why AI-written tests that pass on clean data are not evidence.
2. **0:30–1:15 · The loop.** `python -m sf.loop --proposer heuristic --run-id demo`. It ends `plateau` with exit code 1 (expected). Show `budget.json` (the budget, and `keep_redundant: true`, your recovery edit) and a few lines of `out/demo/trace.jsonl`: observe → decide → act → record → exit.
3. **1:15–1:45 · Tools and policy.** `python -m sf.failcases`: FC01–FC03 refused (SQL and file access), FC06–FC08 export refused, FC09 the one that breaks it.
   *Optional, about 20 s:* `python out/evidence/mcp_client_check.py "$(which python)" "$PWD"`: an MCP client sees exactly four dev-only tools, and its `approve` call is refused as an unknown tool. An agent can draft and score; only a person approves.
4. **1:45–3:00 · The human gate, your real decisions.**
   - `cat approvals/approvals.jsonl`: your **reject** of `91c1a3372056` and your **approve** of `c9f2b0532e8a`, each with its fingerprint and note.
   - `python -m sf.export out/run-20261214-heuristic-v2`: **REFUSED E1**, because your latest decision on it is reject.
   - Say why you rejected it: the pickup range pinned to Jan 1–10.
   - To show the prompts live: `python -m sf.propose out/demo`, then `python -m sf.approve out/demo --approver atharva`. Walk through two or three tests, then answer **defer**. This is the throwaway copy, so it changes nothing real.
5. **3:00–4:30 · The evaluation says no.**
   - `python -m sf.explain out/run-20261214-heuristic-v2 --fault D04`: one clean row, the faulted row, the check that fails.
   - `open out/run-20261214-heuristic-v2/eval/report.md` (saved, not re-run): **the seed spread table**, 1/8 on every one of 10 seeds; the pitch targets **NOT met**; your baseline **4/8** with 0 false alarms against the generated 1/8.
   - `open out/run-20261214-recovery-keep-r1/eval-reserve/report.md`: after your recovery, **5/8** on the reserve, 3/29 noisy, targets still NOT met. Say that no prediction was committed first, and your decision: **narrow**.

## Recording

- File: `LastName_FirstName_INFO7375_FinalProject_demo.mp4`. **Not in GitHub** (`*.mp4` is in `.gitignore`).
- Link: *TODO*
- SHA-256: *TODO* (`shasum -a 256 <file>`)
- Tool used: *TODO*
