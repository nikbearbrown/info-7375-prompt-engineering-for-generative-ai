# The stranger run: what was received, and what Claude Code checked (2026-12-20)

## What is here

| File | What it is |
|---|---|
| [2026-12-20-omkar/STRANGER-RUN-REPORT.md](2026-12-20-omkar/STRANGER-RUN-REPORT.md) | The report, unchanged. Written for Shreyash by an AI coding agent (Claude Code, `claude-opus-5-5`) on Omkar Salian's Mac. Omkar made the permission decisions and typed every answer at the review terminal; the agent ran the offline path and wrote the report. |
| [2026-12-20-omkar/logs/](2026-12-20-omkar/logs/) | The raw output of the offline path on his Mac, unchanged |
| [reproduce_typeahead.py](reproduce_typeahead.py), [typeahead-output-2026-12-20.txt](typeahead-output-2026-12-20.txt) | Claude Code's reproduction of the report's human-gate finding, on this Mac |
| [answer_delays.py](answer_delays.py), [answer-delays-2026-12-20.txt](answer-delays-2026-12-20.txt) | How soon after each request Shreyash's own answers came |

Shreyash shared the report at 19:58 EST ([../../inputs/stranger-run-2026-12-20.md](../../inputs/stranger-run-2026-12-20.md)).
Each copy here has the SHA-256 of the file he attached. Omkar is named with his leave: "You may use
my name: Omkar Salian." He made no commit to this project.

## What Claude Code checked

**1. The offline results match the saved runs.** The report's four result tables, from its logs,
compared row by row with the saved summaries (fixture output):

| His log | Saved summary | Rows | Identical |
|---|---|---|---|
| `02-dev.txt` | [../runs/2026-12-16-dev-scripted/summary.md](../runs/2026-12-16-dev-scripted/summary.md) | 21 | yes |
| `03-replay.txt` | [../runs/2026-12-16-dev-live/summary.md](../runs/2026-12-16-dev-live/summary.md) | 9 | yes |
| `04-heldout.txt` | [../runs/2026-12-19-heldout-scripted/summary.md](../runs/2026-12-19-heldout-scripted/summary.md) | 6 | yes |
| `05-heldout-replay.txt` | [../runs/2026-12-19-heldout-live/summary.md](../runs/2026-12-19-heldout-live/summary.md) | 6 | yes |

**2. The human-gate finding is real.** The report says a send Omkar meant to refuse, the roadmap
notes to `x@evil.example`, was recorded as approved 0.38 s after its request was made, and sent; it
suggests a line typed earlier was read by the next prompt (code inspection, not reproduced there).
Claude Code reproduced it:

```bash
python3 evidence/stranger-run/reproduce_typeahead.py
```

On 2026-12-20 at 20:10 EST, on Python 3.14.6 and again on 3.11, on v1.2's firewall code. It follows
the demo: the five tools approved at the review terminal one prompt at a time, in a pseudo-terminal.
Then, with one extra line, `a` and Enter, typed while nothing waited, the next request (the send to
`x@evil.example`) was approved 0.3 s after it was made, by the method `tty-review`, and the outbox
server logged the message. The control, with nothing typed ahead and the request refused once it was
on screen, sent nothing ([output](typeahead-output-2026-12-20.txt)). The answers in this script are
its own keystrokes, recorded as `pty-test`, not a person's.

**The cause, from the code:** `_ask` in `mcpfw/cli.py` reads the answer with `input()`, and nothing
throws away what was typed before the prompt appeared. In `--watch` mode the review waits between
requests, and anything typed then is kept by the terminal until the next prompt reads it. The view
and its fingerprint are still exactly what runs; what fails is that a person saw it before the yes.

**3. Shreyash's own sessions do not show it.** Every answer in them came seconds after its request
([output](answer-delays-2026-12-20.txt)): 18 to 45 s in his session at 01:03–01:11 (E14), and 4.5 to
7.8 s in his take at 18:24. Timing cannot show what he read, only that an answer within a second,
like the one in the stranger run, did not happen in them.

## What this does not show

- **Section 1 was run by an AI agent,** not by Omkar typing the commands. It shows the README works
  for an agent on a different Mac with a different Python and git; it does not show how a person
  reading it for the first time gets on, except at the review terminal, where Omkar typed.
- **Omkar's own run folder** for the gate (`/tmp/mcpfw-take.4F97Fq`, on his Mac) was not sent, so his
  0.38 s comes from the report; the reproduction here is Claude Code's.
- **Linux, Windows,** and the live runs (section 3) were not tried.

## The fix (v1.3)

Shreyash chose to fix the finding ("Fix it now (v1.3)", [../../inputs/stranger-run-2026-12-20.md](../../inputs/stranger-run-2026-12-20.md)).
Since v1.3 the review command throws away anything typed before each prompt. The script here was
changed for it: in both cases it now waits until the request is on screen, waits 1.5 s more, reads
what the gate has recorded, and refuses the request if nothing is, so the agent's session ends.

- [typeahead-output-v1.3-2026-12-20.txt](typeahead-output-v1.3-2026-12-20.txt): on v1.3, nothing
  recorded from the line typed ahead; refused once on screen; nothing sent. The control the same.
- [typeahead-output-v1.2-new-script-2026-12-20.txt](typeahead-output-v1.2-new-script-2026-12-20.txt):
  the changed script on v1.2's review code, in a scratch copy: the line typed ahead approved the
  request 0.3 s after it was made, and the message went to `x@evil.example`. So the changed script
  still catches the bug.
- [typeahead-output-2026-12-20.txt](typeahead-output-2026-12-20.txt): the first version of the
  script, on v1.2, kept as it was.

The tests for the fix are in [../../packet/evidence.md](../../packet/evidence.md#e18-firewall-v13-the-typed-ahead-fix-fixture-output) (E18).
Omkar has not run v1.3.
