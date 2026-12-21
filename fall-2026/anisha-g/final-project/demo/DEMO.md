# Demo recording
*Facts by Claude Code, from the recording and the saved records.*

- **Link:** https://youtu.be/IrPAa-CcFCk (the SHA-256 is of the original MP4 in the Canvas zip; YouTube re-encodes)
- **File:** `Gaikar_Anisha_INFO7375_FinalProject_Demo.mp4` · **Length:** 4:50 · **SHA-256:** `e6ebdf54b9679b4910b8861f6b5f59f606fb9b217a99f62f32b8aec8ee7b03bd`
- **Recorded:** 2026-12-21, take 2, started 08:08 IST (screen, microphone off). Narration: [NARRATION.md](NARRATION.md), my words, synthetic voice (cough), notice on screen 0:00–0:10.

| Time | What is on screen | Where it lives |
|---|---|---|
| 0:00–0:30 | what the agent is (README) | [../README.md](../README.md) |
| 0:30–1:04 | **the loop**: its three STOP exits; **the budget** | [../js4/run.py](../js4/run.py), [../budgets.json](../budgets.json) |
| 1:04–1:32 | **tools and permission policy**: GET only, 2 hosts, never applies | [../js4/policy.py](../js4/policy.py) |
| 1:32–2:06 | **the human gate, live**: proposal shown, I type `APPROVE 669ce43c` → APPROVE (08:10:15) | [../js5/approve.py](../js5/approve.py), [../state/approvals.jsonl](../state/approvals.jsonl) |
| 2:06–3:12 | **controlled failure**: 1 contradiction caught, gate REFUSE, approval revoked; **recovery**: 0 contradictions but gate REFUSE (revoked); **fresh approval** → APPROVE (08:11:35) | [../tools/final_trigger.py](../tools/final_trigger.py), [../tools/final_recover.py](../tools/final_recover.py), [../state/revoked.jsonl](../state/revoked.jsonl) |
| 3:12–3:53 | held-out evaluation: 10/12, 1 wrong keep, 1 wrong skip | [../out/eval/heldout/result.md](../out/eval/heldout/result.md) |
| 3:53–4:50 | my decision: NARROW | [../packet/10-transfer-reflection.md](../packet/10-transfer-reflection.md) |

Times in the table are narration times; my typing ran a few seconds behind in places. The first seconds show `APPROVE 669ce43c,` typed at the shell prompt before the demo began (a stray practice line; it did nothing).
