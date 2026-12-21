# Stringwatch — final project

**Weiting Wang** · INFO 7375 Prompt Engineering for Generative AI · Fall 2026 · Final Project
· `fall-2026/weiting-w/final-project`

## Purpose

Stringwatch is a command-line agent that checks the names Unity C# refers to only as
strings (animator parameters, shader properties, tags, layers, Input Actions) against the
names the project actually defines, and writes a report. It never edits the Unity project.
Optionally, Claude suggests what a wrong name was meant to be; every suggestion is checked
against the project's own names before it can appear.

Language: Python. License: MIT ([`LICENSE`](LICENSE)).

## Changed since the October pitch

The pitch film and brief are in [`../final-project-film/`](../final-project-film/). The pitch
was a one-pass script. This version is a loop with a budget, tools behind a permission
policy enforced in code, and two human gates. It is still report-only.

## Where each agentic part lives

| requirement | where |
|---|---|
| loop: observe, decide, act, record, stop; exits; budget | [`stringwatch/loop.py`](stringwatch/loop.py) (`Agent.decide`, `Agent.run`), [`config/budget.json`](config/budget.json) |
| a model deciding the next step | [`stringwatch/driver.py`](stringwatch/driver.py): with `--driver claude`, Claude picks from the legal moves the code lists; off-list picks and early stops are refused |
| tools and an enforced permission policy | tools in `Agent.tools`; policy in [`stringwatch/policy.py`](stringwatch/policy.py) |
| state | `State` in `loop.py`; every step in `out/trace.jsonl` |
| stop condition not decided by a model | `decide()` returns nothing when its own list of scripts is empty |
| human gate bound to what was seen | [`stringwatch/gate.py`](stringwatch/gate.py): G1 before sending code to Claude, G2 before the report is marked reviewed |

## Install

Needs Python 3.10 or newer and git. The tool itself uses only the standard library;
`pytest` is needed for the tests. An Anthropic API key is needed only for
`--driver claude` / `--suggester claude`.

Download only this folder of the course repository (faster, and avoids a Windows error
from very long file names in other students' folders):

```bash
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git sw
cd sw
git sparse-checkout set fall-2026/weiting-w/final-project
cd fall-2026/weiting-w/final-project
python3 -m pip install -r requirements-dev.txt
```

On Windows, use Git Bash. A stranger ran it there; see [`STRANGER-RUN.md`](STRANGER-RUN.md).

## Run it: tests, demo, evaluation

From the `final-project` folder:

```bash
# 1. tests
python3 -m pytest -q

# 2. run the agent on the demo project (rule mode, no network, no key)
python3 -m stringwatch check fixtures/demo_project --out out
cat out/report.md

# 3. gate G2: see what you are approving, then decide
python3 -m stringwatch show g2 --out out
python3 -m stringwatch decide g2 --out out --project fixtures/demo_project \
    --decision approve --approver "Your Name" --reason "checked each line" \
    --fingerprint <first 12 characters shown above>
python3 -m stringwatch review fixtures/demo_project --out out
cat out/report.md

# 4. evaluation
python3 eval/run_eval.py dev
python3 eval/run_eval.py heldout
python3 eval/run_eval.py heldout_mine
python3 eval/run_eval.py hard                     # renames and traps the rule cannot solve
python3 eval/run_eval.py audit                    # one case per fix made after the audit
python3 eval/real_project.py                      # two public Unity projects; needs github.com, about 2 minutes

# 5. the controlled failure: a suggester invents a name; the verifier rejects it
python3 -m stringwatch check fixtures/demo_project --out out-cf \
    --suggester replay --replay-file eval/replay/invented-fix.json
cat out-cf/report.md

# 6. packet link check
python3 -m packet.linkcheck
```

Optional, with your own key (never commit it). On macOS with the python.org installer,
run `/Applications/Python\ 3.*/Install\ Certificates.command` once first, or HTTPS calls
fail with `CERTIFICATE_VERIFY_FAILED`.
Without a key, everything above still runs; the live run is saved in `evidence/`.
With a key: `--driver claude` lets Claude choose each step;
`--suggester claude` asks Claude for fixes and stops at gate G1 first.

```bash
export ANTHROPIC_API_KEY=...
python3 -m stringwatch check fixtures/demo_project --out out-claude \
    --driver claude --suggester claude
python3 -m stringwatch show g1 --out out-claude
python3 -m stringwatch decide g1 --out out-claude --project fixtures/demo_project \
    --decision approve --approver "Your Name" --reason "..." --fingerprint <12 chars>
python3 -m stringwatch check fixtures/demo_project --out out-claude \
    --driver claude --suggester claude
grep '"tool": "driver"' out-claude/trace.jsonl   # each step Claude chose, and why
```

## What ran, and what did not

Details and raw outputs: [`packet/07-evidence.md`](packet/07-evidence.md).

| | result |
|---|---|
| tests | 78 passed on Linux / Python 3.13 and on macOS / Python 3.14 |
| dev cases (rule) | 22 / 22 |
| held-out cases (rule), run once | 15 / 15 |
| my own held-out cases (rule), run once | 8 / 8 |
| wrong checkers caught by the cases | 6 of 6 |
| controlled failure | predicted, triggered, caught by the verifier |
| live Claude driver and suggester (demo) | 5 legal choices, 0 refused; 3 fixes right, `Hut` left without a guess |
| held-out cases (Claude suggester), after G1 | 15 / 15, same answers as the rule |
| hard cases (renames and traps): rule / Claude | 6 / 15 (no wrong fix) and 15 / 15 |
| real projects, shipped code: Chop Chop, Boss Room | 0 false errors on 515 scripts |
| real projects, planted typos reported | 56 / 56 (37 with the right fix; Boss Room's tags are in Git LFS) |
| independent audit | 21 findings, none false; 9 fixed (each with a test), 1 held-out case found wrong and corrected |
| audit regression cases | 7 / 7 |
| gates used for real | G1 refused once (comments leaked the answer), fixed, approved; G2 approved |

**Not covered:** `Animator.Play` / `CrossFade` state names, and `StringToHash` used for
state names (gives a false error); shaders and input actions defined in `Packages/` or
built into Unity (not indexed); names in prefabs, scenes or Addressables; constants from
other files and calls on an object whose type cannot be read from the same file (both
listed in the report under "Calls not checked", not guessed); names are pooled across the
project, so a name valid in another controller passes; with `--driver claude` at most 30
scripts are read. The full list is in [`packet/09-audit-note.md`](packet/09-audit-note.md).

## License and AI use

MIT ([`LICENSE`](LICENSE)). AI use: Claude (Opus 5.5, in Claude Code) drafted the code,
tests and documents under my direction; what I wrote, decided, accepted and rejected is in
[`SOURCES.md`](SOURCES.md) and [`FRICTIONAL.md`](FRICTIONAL.md).

## Contents

| | |
|---|---|
| [`CONTRACT.md`](CONTRACT.md) | what the checker must do, committed before any checker code |
| [`packet/`](packet/) | the ten documents: [brief](packet/01-brief.md), [data boundary](packet/02-data-boundary.md), [action surface](packet/03-action-surface.md), [plan](packet/04-plan.md), [gates](packet/05-gates.md), [premortem](packet/06-premortem.md), [evidence](packet/07-evidence.md), [artifact](packet/08-artifact.md), [audit note](packet/09-audit-note.md), [transfer reflection](packet/10-transfer-reflection.md) |
| [`stringwatch/`](stringwatch/) | the agent |
| [`tests/`](tests/) | unit and behaviour tests |
| [`eval/`](eval/) | cases (dev, held-out, my own held-out), the runner, saved results |
| [`fixtures/`](fixtures/) | synthetic Unity projects |
| [`evidence/`](evidence/) | saved raw outputs |
| [`SIGNOFF.md`](SIGNOFF.md) | what I checked, what I did not, and whether I signed |
| [`STRANGER-RUN.md`](STRANGER-RUN.md) | someone else ran it from this README |
| [`SOURCES.md`](SOURCES.md) | what I wrote, what Claude contributed, what I used |
| [`FRICTIONAL.md`](FRICTIONAL.md) | what went wrong along the way |

## Demo recording

- File: `Wang_Weiting_INFO7375_FinalProject_demo.mp4` (4:58, 1080p)
- Link: https://youtu.be/bMyslQiH00g (YouTube, unlisted)
- SHA-256: `ad203cbf4ccb9b7bbde9592957c17c6933d2d14e6e0eb0a6231f2d21c6744e78`

The MP4 is not in GitHub. The hash is of the exact file that was uploaded; to check a copy, run
`shasum -a 256 Wang_Weiting_INFO7375_FinalProject_demo.mp4` (macOS) or
`sha256sum Wang_Weiting_INFO7375_FinalProject_demo.mp4` (Linux, Git Bash).
