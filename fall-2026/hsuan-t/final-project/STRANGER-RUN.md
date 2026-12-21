# Stranger run

Part of the packet ([index](README.md)). Written by Claude on 2026-12-20 from Isaac's answer.

## Result: not done

No one else ran the agent from the README before the deadline. Isaac's answer (2026-12-20):

> 原話：「沒有人跑過，就我拿自己的履歷跑過而已」
> (No one ran it. Only I ran it, with my own résumé.)

## What ran instead

These two runs are not a stranger run. They are listed so the gap is clear, not to replace it.

| Run | Who | What it shows | Evidence |
|---|---|---|---|
| Clean copy of the README steps | Claude | The tracked files alone are enough: a new venv, `pip install`, and `pytest` pass (178 tests). It does not show that a new person can follow the README. | [evidence/clean-copy-pytest.txt](evidence/clean-copy-pytest.txt) |
| Live run with Isaac's own résumé (`--persona`) | Isaac | The agent runs on a profile that is not the test persona. Isaac's view: the list matched what he filled in. The run is kept on his machine only (real résumé, not in GitHub). | [FRICTIONAL.md](FRICTIONAL.md) entry 11 |

## What is still unknown

- Whether a person who never saw the project can install and run it from the README alone.
- Which README steps a new person would get stuck on.
