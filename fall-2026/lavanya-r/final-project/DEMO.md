# Demo

**Recording:** [Lavanya R fills in] link · filename · SHA-256 · length · recorded on (date).
The MP4 is kept out of GitHub. Narrated by Lavanya R. Everything shown is a real run unless the screen says SEEDED.

## Shot list (≤ 5 minutes)

Record with QuickTime (File → New Screen Recording), terminal font large, one take. Start in the project folder:
`cd ~/info-7375-prompt-engineering-for-generative-ai/fall-2026/lavanya-r/final-project`

| Time | Show | Say (your own words) |
|---|---|---|
| 0:00–0:30 | this README's first paragraph | what it is and who it is for |
| 0:30–1:15 | `python3 -m checker plan fixtures/failure/f17-greeter-b --out out/demo` then scroll `out/demo/gate.md` | Claude lists the steps; the code checks each against its README line; point at permissions, network, limits and the code to type. **Tool + permission policy.** |
| 1:15–1:45 | `python3 -m checker decide out/demo`: type approve, the code, your name | **The human gate**: the code binds your yes to this exact screen. |
| 1:45–2:45 | `python3 -m checker run out/demo`, then open `out/demo/report.md` and `out/demo/trace.jsonl` | step 12 pass, step 13 fail with Claude's quote found in the receipt; the trace shows observe → act → decide → record → stop; **the loop and its budget**. Optional: run it again to show the approval cannot be reused. |
| 2:45–3:30 | `evidence/controlled-failure/README.md`, then `python3 -m checker.replay out/dev-2026-12-19-b/f16-greeter-a/receipts/step-01.json --quote-contains "ERROR:" --out /tmp/replay.json` | **the controlled failure** (say SEEDED): before recovery it was fail; now the network check overrides it to blocked; 6 real judgments all said blocked. |
| 3:30–4:15 | `eval/RESULTS.md` headline table | held-out 5 of 5, but the baseline also 5 of 5; the difference is on the outage, sudo and missing-output cases. |
| 4:15–5:00 | `packet/transfer-reflection.md` decision | your ship/narrow/defer/stop decision and why. |

Tested 2026-12-20: the `plan` command on f17 works and produces the screen above (a dry run in a scratch folder; no run, no approval).
After recording, delete `out/demo/` or keep it as evidence of the demo run (your choice; say which here).
