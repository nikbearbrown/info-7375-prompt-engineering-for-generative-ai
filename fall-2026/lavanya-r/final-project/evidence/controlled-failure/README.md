# Controlled failure: the premortem, triggered and recovered

**Prediction (written 2026-12-14, before any code):** "The checker will label a dependency download timeout as a documentation defect" ([draft 1](../../notes/2026-12-14-rules-and-premortem-draft1.md)); the independent check is a rule-based scan of the receipt for network failure signals that overrides Claude's fail ([draft 2, item 7](../../notes/2026-12-14-rules-and-premortem-draft2.md)).

| # | What | Kind | Result |
|---|---|---|---|
| 0 | Approved run, f16 (local package index switched off), `out/dev-2026-12-19-b/f16-greeter-a/` | real run, real Claude | Claude said **blocked** on its own. The network check found **no signal** in the receipt: pip's text was not on the list. |
| 1 | [Seeded replay BEFORE recovery](2026-12-19-1-seeded-replay-BEFORE-recovery.json): the same real receipt, with a **stand-in reply (not from Claude)** saying fail | SEEDED | Final verdict **fail**, "documentation defect confirmed". The premortem failure, triggered on purpose. The network check found nothing. |
| 2 | Recovery: Lavanya R approved three exact phrases ([decision](../../notes/2026-12-19-recovery-and-d04-decisions.md)); added with reasons ([tuning log](../tuning/2026-12-19-judge-file-list-and-signals.md)) | reviewed change | Tests written first, 3 of 6 failing before. |
| 3 | [Seeded replay AFTER recovery](2026-12-19-2-seeded-replay-AFTER-recovery.json): same receipt, same stand-in reply | SEEDED | Final verdict **blocked**, overridden by `Temporary failure in name resolution`; the stand-in's fail is kept as `claude_original`. |
| 4 | [Five real judgments](real-judgments/SUMMARY.md) of the same receipt | real Claude, 2026-12-19 | 5 of 5 **blocked**. |

**What this shows:** the independent check had the predicted hole, and after the recovery it catches the predicted mistake on a real outage receipt. **What it does not show:** that Claude ever makes this mistake. In 6 real calls it did not; 6 calls cannot show a rate. The check also only knows the phrases on its lists: an outage worded differently (another installer, another language) would still get through.

Re-run the replay: `python3 -m checker.replay out/dev-2026-12-19-b/f16-greeter-a/receipts/step-01.json --quote-contains "ERROR:" --out /tmp/replay.json`
