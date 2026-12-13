# 03 Action-surface map

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries a quoted phrase, and scripts/link_check.py opened each target and found that phrase there (result in packet/LINKS.md). A pass shows the phrase is at the target. It does not by itself show that the sentence beside the link is true.

| Surface | What it can do | Who triggers it | Guard |
|---|---|---|---|
| `python -m jobwatch loop` | GET six board lists (five real, one deliberate 404) | me | allow-list, budgets, PAUSE file ([REGISTER.md](../REGISTER.md#owners) "Pause = a committed file") |
| `dataset`, `filter` | read raw bodies, write data/ | me | read and write dirs in jobwatch/policy.py |
| `propose` | write proposals/<id>.json and its fingerprint | me | attention budget 5 ([APPROVAL.md](../APPROVAL.md#6-attention-budget) "5 items per review") |
| `lookup`, `gate --fresh` | one GET per item: its own endpoint for Greenhouse and Lever; a new fetch of the board list for Ashby, which has no per-posting endpoint on the allow-list | me | allow-list; no retries; PAUSE |
| `approve`, `revoke` | append to approvals/approvals.json (compare-and-swap) | Claude Code, only from my AskUserQuestion answer | approver name in config/approvers.json; this is not authentication |
| `evaluate` | GET per evaluation item; write evaluation/ | me | as lookup |
| apply, email, message, log in | **nothing: there is no tool for it** | nobody | GET only ([JS2 GATE.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/GATE.md#5-permission-policy) "Method: GET only."), and a source scan of the package for smtplib and any POST, PUT, PATCH or DELETE, which passed in the full run ([test](../tests/js2/test_source_scan.py) "def test_no_non_get_method_or_smtplib_in_package"; [pytest](../evidence/phase4/pytest_full.txt) "889 passed"); rule in [REGISTER.md](../REGISTER.md#never) "The agent may never" |

The JS2 loop's exits still apply: [JS2 GATE.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/GATE.md#1-exits) "Every run ends in exactly one exit". jobwatch/loop.py is byte-identical to JS4's: [cmp record](../evidence/phase5/loop_cmp.txt) "cmp exit 0: identical". The PAUSE check (exit 5) is new and sits in jobwatch/cli.py before the loop starts: [cli.py](../jobwatch/cli.py) "nothing fetched".
