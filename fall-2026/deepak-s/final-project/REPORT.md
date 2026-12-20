# Talking Tactile: project report

INFO 7375 Final Project, Fall 2026, "An Agentic System You Choose". Deepak Kumaran T S
(GitHub `DeepakKTS`). Dec 20, 2026.

- **Demo video (2:52):** https://www.youtube.com/watch?v=t0WsLi3jYXY
- **Project website:** https://deepakkts.github.io/talking-tactile/
- **Code:** https://github.com/DeepakKTS/talking-tactile, tag `info7375-final`

Written by Claude Code from the packet documents. Every number names the file it comes from,
and what was not measured says so. The full account is in the [README](README.md) and the ten
documents in [packet/](packet/).

## The problem

A raised-line drawing shows a blind student the shape of a heart, but not what each shape is.
Braille labels need room a figure rarely has, and a transcriber makes each sheet by hand.
Talking Tactile makes the sheet from the textbook figure and lets it talk: a phone in a stand
above the sheet names the part under the student's finger and answers questions from that
figure only, or sends the student to the teacher.

## What it does

![The teacher's upload, stages S0 to S5 with the Meta model at each, the printed sheet, and the phone's touch and question paths](docs/submission/architecture.svg)

- **The teacher (Author mode).** Uploads a figure. `muse-spark-1.3` lists its parts and plans
  each for touch; `sam-3.1` outlines each part from points Spark placed; code lays out the sheet
  in millimeters (gaps, textures, braille). The teacher checks each part, then publishes and
  prints.
- **The student (Explore mode, no screen needed).** Touches a part and hears a tone and its
  name, with no network. Holds the screen to ask a question: `muse-voice-transcribe-1.0` turns
  speech into text, and Spark answers from the figure and the teacher's notes under a schema
  that allows only that figure's part ids.

## Why it is agentic

A bounded workflow, not an autonomous agent: the model changes the course of a run at three
points only (the describe-only verdict, the part plan, and one retry of a spilled outline;
[REQUIREMENTS-MATRIX.md](packet/REQUIREMENTS-MATRIX.md), section L).

| Element | Where it lives |
|---|---|
| Loop: observe, decide, act, record, stop | the stage runner, `services/api/app/pipeline/runner.py`; steps and stop paths in [plan.md](packet/plan.md) |
| Tools under a permission policy in code | one table of allowed (caller, model, endpoint), `services/api/app/meta/permissions.py`, checked before every live call through the backend's client; [action-surface-map.md](packet/action-surface-map.md) |
| State | SQLite jobs and an append-only edit log, a stage cache, published versions never overwritten, a ledger line per live call; [data-boundary.md](packet/data-boundary.md) |
| Stops the model does not decide | the $150 budget stop, call caps per job, run and question, and publish refusals; [gates.md](packet/gates.md) |
| A human gate bound to what was seen | a teacher's check stores the exact view and each part's fingerprint; a later change makes it stale and publish is refused; [gates.md](packet/gates.md) |

## What the final project added to the hackathon build

The October pitch was CueGate; Deepak moved to this project (his reason is in the README). The
hackathon build ended Nov 4, 2026 at the tag `hackathon-submission`. From Dec 17 to 20, 2026 the
final project added three code changes, each with a contract and tests committed before the
code ([plan.md](packet/plan.md)): the check bound to what the teacher saw, the budget stop
(the dollar budget had been tested but never enforced on live calls), and the permission
allowlist. It also added one verification command, `make final-verify`, a frozen held-out set,
a controlled failure, a fresh-context review, and the packet.

## Evaluation

| What | Result | File |
|---|---|---|
| Held-out set, frozen with a SHA-256 manifest before anything ran on it | 54 of 56 deterministic cases matched; the 2 misses were wrong expectations written by Claude Code | [evidence.md](packet/evidence.md) |
| Held-out model questions, live, Dec 18, 2026 | 15 of 15 answered from the expected source, $0.117521 | [evidence.md](packet/evidence.md) |
| Deliberate failure cases | 9, all caught: bad uploads refused, publish refused on a rule break and on a stale check, a cited part outside the figure dropped, off-figure questions sent to the teacher, prompt injections answered only from the expected source | [evidence.md](packet/evidence.md) |
| Development questions, live (the prompt was tuned on these) | source right: heart 36 of 38, brain 35 of 35 | `eval/qa/RESULTS.md` |
| Fingertip error on the phone (Gate B, goal 4 mm) | mean 7.93 mm over 45 touches: **failed** | `eval/gate-b/RESULTS.md` |
| Question to first spoken word, Mac, live (budget 2.0 s) | p50 5.0 s over 12 runs (3 synthetic clips, 4 times each): **over budget** | `eval/qa/VOICE.md` |
| Tests | `make check`: 862 API tests and 405 web tests pass, with lint and types | `packet/evidence/raw/` |
| Meta credits spent | $5.53 of $150 | `eval/live/ledger.jsonl` |

What the samples cannot show: other figure types, run-to-run variation, real voices, other
phones and hands, and usefulness to blind students, since none has used it
([evidence.md](packet/evidence.md), "Limits").

## The controlled failure

Deepak's prediction, committed before the trigger ran ([pre-mortem.md](packet/pre-mortem.md)):
"I expect that changing a part after it has been checked will make that check stale."
`make controlled-failure` checks the left ventricle, changes its outline, then publishes. The
server refused with 409 `checks_stale`, naming that one part; checking it again let publish
succeed, and the published record holds the second check. Code caught it, not the model. It
runs offline with 0 outbound calls, and Deepak reviewed the raw lines and accepted the recovery.

## Review and audit

A fresh-context reviewer, given a fixed prompt and none of the session, found 25 issues after
Deepak's predictions were committed; he judged each one ([audit-note.md](packet/audit-note.md)).
One stays open by choice: the permission table does not stop the question path from calling
SAM under another caller's name (finding F10). Nothing uses that path today; it is stated in the
packet, not fixed in code.

## Limits and what did not happen

- No test with blind students, teachers or a certified braille transcriber.
- No stranger run; the README was run from a fresh clone by Claude Code, not by a person
  ([STRANGER-RUN.md](STRANGER-RUN.md)).
- Touch accuracy missed its goal, and phone latency was never measured.
- The demo video file dates from Nov 4, 2026, so it does not show the gate as changed on
  Dec 17; its narration is a synthetic voice.

## Decision: Narrow

In Deepak's words ([transfer-reflection.md](packet/transfer-reflection.md)): "I am therefore
narrowing the claim to a prototype demonstration with explicit limitations, rather than
presenting these capabilities as proven accessibility outcomes."

## Who did what

Claude Code wrote most of the code and drafted the packet from Deepak's decisions. Deepak made
the design decisions, approved changes, did the physical testing, and gave every quoted answer
([SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md)).

## Check it yourself

```
git clone --branch info7375-final https://github.com/DeepakKTS/talking-tactile.git
cd talking-tactile
make install
make final-verify     # macOS, offline, no key, no phone, $0; raw logs in packet/evidence/raw/
```
