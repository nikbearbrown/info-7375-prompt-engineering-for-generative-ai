# FRICTIONAL.md

## 2026-12-05
- Set up the environment and started from my JS3 code. The default `python3` was 3.9.6 and the course needs 3.11+. On 3.12, one inherited test (`test_runtime_imports_exclude_network_and_process_modules`) failed: it saw `urllib` imported. I checked whether `pathlib` loads `urllib.parse` on 3.12 (True) and on 3.14 (False), then used 3.14, and all 259 tests passed.
- Copying JS3 without its `out/` folder and top-level docs broke 7 tests, because they read `GATE.md` and the frozen Nov 10 snapshots. I restored only those.

## 2026-12-06
- Wrote PLAN.md and had it reviewed by Claude in a separate chat. It found 18 problems. I accepted most, rejected #14 with git evidence, and chose #9 as the counterexample: my v1 rule would have emptied memory in seeded mode and made the whole board look new.
- What surprised me most was #9. I thought "only write facts that passed a check" was the careful rule, but after the seeded run it would have made the whole board look new. A rule that sounds safe can still break the memory.
- Checking review point #6 taught me something. My code passes `--tools ""` to `claude -p`. One probe reply said its only tools were Claude Docs tools; a second printed text shaped like Write and Bash tool calls. No file was created, and Claude Code's startup record showed no tools and no MCP servers. I went with the startup record and added `--strict-mcp-config` anyway.
- I used to take Claude's description of its own tools at face value. The same command gave two different stories, and both were wrong, so now I check the startup record or the actual behavior instead.
- Saving the review to a file failed three times. Each time I copied a command to run, the review on my clipboard was replaced, so `pbpaste` saved nothing. I caught it with `wc -l` (2 lines, then 0) and fixed it before any run.
- Claude Code built JS4 in three stages. It stopped to flag five conflicts with my path policy, and I logged my decisions in PLAN.md section 7. Part of stages 4–7 ran in auto mode, and one edit was made without my approval. I reviewed that diff; it only added failure details.
- `python3 -m js4.demo_premortem --help` ran the demo instead of printing help. The results matched my premortem, so I kept them and noted the bug.
- Ran the SEEDED Nov 10 replay and the LIVE run, then checked them without my own code: jq gave the same 160 / 20 new / 29 gone, and Greenhouse's API returned 404 for a posting my memory had as live.
- All 28 live claims passed. I almost read that as "the checks work." Then I saw that the summary made no per-posting "new" claim, so C2 never ran on real data, and that the checks only cover the claims Claude chose to make.
- With another day, I would make the summary claim each new posting separately so C2 runs on real data, and compare Worker B's 10 verdicts with my own labels.
- Still unresolved: content changes on the same posting id, and whether Worker B's verdicts agree with my own labels.

## What I accepted, modified or rejected from Claude
- Accepted from Claude Code: moving notes to `out/state/notes.json` instead of widening the path policy; reading `CORPUS.sha256` read-only as JS3 does; writing demo output to `out/evidence/` so I copy what I submit.
- Modified: I kept C4/C7 strict but asked for a note when a quote would match after a second unescape. I kept JS4's Claude budgets in a new `config/js4_budgets.json` because a test ties `budgets.json` to GATE.md.
- Rejected: changing `agent/policy.py`; hard-coding the corpus hash; letting the demo write straight into `evidence/` outside the policy. From the plan review I rejected #14 (git showed the manifest predates JS4) and the temp-directory part of #6.
- Rejected from Claude chat: its first conclusion that MCP connectors still loaded under `--tools ""`. The startup record showed none, so I corrected PLAN.md and logged it in section 7.

## Traceability (commits, prompts, tests)
- Plan v1 as reviewed `5476ea8`; plan v2 + premortem `06fa3f7`; full review text `83b18f3`; build `8c77202`, `a2230fe`, `4bfcb99`; runs and evidence `9517050`; docs `79eaa09`. Full list: `evidence/git-timeline.txt`.
- Prompts: the plan-review prompt and response are in `reviews/`; the Claude prompt versions used in the live run (`js4-judge-b-v1`, `js4-summary-v1`) are recorded in the notes and the trace.
- Tests: the premortem case is `tests/test_js4_notes.py`; the planted error is in `tests/test_js4_checks.py`; the suite was 393/393 before each run commit.
