# DEMO (≤ 5 minutes)

*Recorded by Atharva on 2026-12-18 (4:43), narrated in their own voice, in a throwaway clone. The plan below is the Dec 15 version; what the recording actually shows is listed under **Recording**.*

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

- File: `Chonkar_Atharva_INFO7375_FinalProject_demo.mov` (4:43, 960×864, H.264 video with AAC audio, 15,557,271 bytes). **Not in GitHub** (video files are in `.gitignore`).
- Link: https://drive.google.com/file/d/1BDNVjv9wBySal1DICa_-D0-poGsiK2bo/view?usp=sharing
- SHA-256: `6f7040b421f32d33aaf1029fd6d4407c86b83a83e557cfb32c6053def8083e22` (computed by Claude on 2026-12-18 with `shasum -a 256` on the local file before upload; Claude could not open the Drive copy to compare)
- Tool used: macOS screen recording (Cmd-Shift-5), with the Mac's microphone.
- Recorded in a fresh throwaway clone at `be26976`, so the gate step wrote only to that copy.
- What it shows, in order: the loop (plateau, 35 tests, 7/8, D03 uncaught); `budget.json`; the 11 failure cases (10 held, FC09 BROKE); Atharva's two real gate decisions from `approvals/approvals.jsonl`; `sf.export` on the rejected v2 suite **REFUSED E1**; the live gate on the v2 suite (all 7 tests shown with SQL and counts, fingerprint typed, **defer**; a mistyped `yy` on test 2 made it record "6/7 reviewed"); `sf.explain --fault D04` (payment_type 1 → 9, oracle 0 clean / 30 faulted); the saved v2 evaluation (1/8 on all 10 seeds, targets NOT met, baseline 4/8); the saved reserve evaluation (5/8, 3/29 noisy, NOT met). Not shown: the trace file and the MCP check.
- Narration: Atharva's own voice, read from a script Claude drafted from the real command outputs and Atharva reworded (kept private, not in this repository; see SOURCES.md).
