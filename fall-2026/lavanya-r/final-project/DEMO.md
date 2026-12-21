# Demo

**Recording:** [Google Drive](https://drive.google.com/file/d/1hcMRrYPkuGnVBdtRRt04t21xCUnenOcs/view?usp=drive_link) · `Rajesh_Lavanya_FinalProject_Demo.mp4` · SHA-256 `b1c46d57058d88c410e485a1802fdc10905873fe4e84246db477c15a5d23642e` · 3:18 · 3840×2160 · made on 2026-12-20.
The MP4 is kept out of GitHub.

**How it was made**
- **Screen capture:** a silent QuickTime capture by Lavanya R of a real run on 2026-12-20 (plan, gate, approval, run, report, trace, refused reuse, replay). That run is kept in [out/demo/](out/demo/): its gate screen, approval, report and trace.
- **Narration:** the script is Lavanya R's own words; the opening and closing lines are reused from Lavanya R's October pitch film. It is read by a generated voice (Kokoro, Bella voice), not recorded in Lavanya R's voice. The film's opening screen says so.
- **Editing:** the film was assembled with Brutalist (the course's optional video tool) by Claude: the capture cut into 5 segments, each shown in a framed window with step labels and callouts; animated scenes (Manim, drawing kit from the October pitch film) for the intro, the October story, the results (numbers from [eval/RESULTS.md](eval/RESULTS.md)), the decision (from [the transfer reflection](packet/transfer-reflection.md)) and the outro.
- **Labels:** the replay segment carries an on-screen "SEEDED replay" banner. Everything else is the real run.

## Shot list the capture followed

Start in the project folder:
`cd ~/info-7375-prompt-engineering-for-generative-ai/fall-2026/lavanya-r/final-project`

| Time | Show | Say (your own words) |
|---|---|---|
| 0:00–0:30 | this README's first paragraph | what it is and who it is for |
| 0:30–1:15 | `python3 -m checker plan fixtures/failure/f17-greeter-b --out out/demo` then scroll `out/demo/gate.md` | Claude lists the steps; the code checks each against its README line; point at permissions, network, limits and the code to type. **Tool + permission policy.** |
| 1:15–1:45 | `python3 -m checker decide out/demo`: type approve, the code, your name | **The human gate**: the code binds your yes to this exact screen. |
| 1:45–2:45 | `python3 -m checker run out/demo`, then open `out/demo/report.md` and `out/demo/trace.jsonl` | step 12 pass, step 13 fail with Claude's quote found in the receipt; the trace shows observe → act → decide → record → stop; **the loop and its budget**. Optional: run it again to show the approval cannot be reused. |
| 2:45–3:30 | `evidence/controlled-failure/README.md`, then `python3 -m checker.replay out/dev-2026-12-19-b/f16-greeter-a/receipts/step-01.json --quote-contains "ERROR:" --out out/replay.json` | **the controlled failure** (say SEEDED): before recovery it was fail; now the network check overrides it to blocked; 6 real judgments all said blocked. |
| 3:30–4:15 | `eval/RESULTS.md` headline table | held-out 5 of 5, but the baseline also 5 of 5; the difference is on the outage, sudo and missing-output cases. |
| 4:15–5:00 | `packet/transfer-reflection.md` decision | your ship/narrow/defer/stop decision and why. |

Tested 2026-12-20: the `plan` command on f17 works and produces the screen above (a dry run in a scratch folder; no run, no approval).
`out/demo/` is kept as evidence of the demo run. The scratch output `out/replay.json` was deleted.
