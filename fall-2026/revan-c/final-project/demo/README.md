# Reminx walkthrough

[Open the live Reminx dashboard](https://web-production-d45a6eaa.up.railway.app/) · The recording uses a dated price snapshot. Current quotes may differ.

| Recording | Details |
|---|---|
| File in Canvas ZIP | `final-project/demo/Reminx.mp4` |
| SHA-256 | `ddff1d6af724b857b967845fb6024d1fc9cf17c00a4eb50c0cf12c8b5817f9ec` |
| Duration | 3 min 23 s, 1920 × 1080, 30 fps |
| Narration | Synthetic voice, Kokoro am_onyx. [Timed script](narration.txt) |
| Access | [Watch the Microsoft-hosted recording](<https://northeastern-my.sharepoint.com/:v:/g/personal/chonnad_r_northeastern_edu/IQD_vhxGTfjJR7y9JmoOrqXKAZZ3H-qLzt_I0uyhwnYhHZQ>). Also included in the Canvas ZIP. |

## Where to look

- **00:00** · Comparison of $100 to Mexico. Dashboard snapshot from 20 December 2026 at 20:03 UTC. Provider quotes, bank estimates and stablecoin estimates have different assumptions.
- **01:09** · Web chat review. The screen sequence stops before submitting the question.
- **01:24** · Python agent, recorded tool sequence and Claude response excerpt. The [saved answer](../docs/final-project/evidence/runs/20261220T012511Z-heldout-claude-haiku-5-5-medium/results.jsonl) is case `ho-rank-id-50`, repetition 0, from 20 December 2026 UTC.
- **01:46** · [Loop limits](../agent/reminx_agent/loop.py) and [tool policy](../agent/reminx_agent/policy.py).
- **02:01** · [Human approval](../docs/final-project/packet/05-gates.md) in a seeded terminal run. Approval produces a local preview. No Telegram message was sent in the recording.
- **02:28** · Offline tests, held-out results and the India response (`ho-history-in-1000`, repetition 1). The [scripted recovery](../docs/final-project/controlled-failure.md) is separate from the original model response.

The edit uses dashboard captures, staged highlights, recorded CLI excerpts and recorded evaluation results. No fresh Claude call was made during capture. Keep the MP4 out of Git.
