# Source Check for Support AI

**Purpose.** Source Check checks a support chatbot's policy answer against the company's current policy documents before the answer reaches the customer, and holds it for a human when it can't find support. (From my October brief, [PROJECT-BRIEF.md](../final-project-film/PROJECT-BRIEF.md), 2026-10-14.)

Mayank Bhadrasen · INFO 7375 Final Project · Python 3.10+, standard library only · Claude (through `claude -p`) is the only model.

## Why this project

In my own words, recorded in [notes/decisions-mayank.md](notes/decisions-mayank.md) (D1):

> "6, it's my own October pitch and I have reviewed the TA's feedback which i couldnt implement properly in the JS assignment, so I want to work in accordance with the feedback I received, deciding not choosing and working on my own"

Every design rule in this system traces to a dated decision in that file (D1–D6). The tests quote those decisions.

## What changed since October

Facts compiled by Claude Code from the commits; my own account of the change is in [FRICTIONAL.md](FRICTIONAL.md).

| October (slice/, 2026-10-25) | Now |
|---|---|
| Checker only. Claims were written by hand. | Claude extracts claims live under a JSON contract, and the checker judges them. |
| The date the check ran picked the policy version. | The booking date picks it, and today's version is checked too (D2, D3). |
| No human gate. A Slack queue through n8n was planned. | A local review queue and CLI gate, bound to what the reviewer saw (D5). n8n and Slack are not used. |
| pytest, 21 tests | unittest, standard library only; see [Tests](#tests) |
| Nothing checked what the claim extraction missed. | A coverage check over the raw draft (D8.5) |

## How it works

```mermaid
flowchart LR
  I[inbox: draft + ticket id] --> X[Claude extracts claims<br/>JSON contract, retry once]
  C[checker: booking-date version<br/>+ today's version, plain code]
  X --> V[coverage check<br/>quote vs draft vs fields]
  V --> C
  C -->|PASS| L1[log first] --> O[outbox]
  C -->|HOLD| L2[log first] --> Q[review queue]
  Q --> G{supervisor gate<br/>approve / reject / edit / defer}
  G -->|approve| R[release: rebuild view, compare fingerprint,<br/>1 h, single use] --> O
  G -->|reject or 24 h max wait| F[fallback line + human reply case] --> O
  G -->|edit| I
```

Where each required part lives:

| Part | Where | What enforces it |
|---|---|---|
| Loop: observe, decide, act, record, stop | [source_check/loop.py](source_check/loop.py) `run()` and `process()` | `tests/test_unsure_and_stops.py` |
| Budget and stop conditions (not "the model said done") | [config/run.json](config/run.json), read once and logged at run start. Caps: 50 answers, 100 Claude calls, a dollar cap, 15 minutes (D8.1). Stops: first 6 answers all HOLD; from 10 answers, more than half HOLD (all so far, then the last 20) (D8.2); 3 system failures in a row; 25 or more open in the queue (D5.6) | `tests/test_d8_loop_rules.py`. A stopped run processes nothing new until an operator restarts it with a five-part note (D8.4). The review queue keeps working unless the stop touches the release path, which freezes everything (D8.3) |
| Independent check | [source_check/coverage.py](source_check/coverage.py): plain Python over the raw draft (D8.5) | `tests/test_coverage.py`. It catches a claim whose fields contradict its own quote, and promise words no claim covers |
| Tools and permission policy | Map in [source_check/tools.py](source_check/tools.py), enforced in [source_check/store.py](source_check/store.py) | `write_file()` refuses writes outside `state/`. `send()` refuses without a logged PASS, a consumed human approval, or the fixed fallback |
| Memory and state | `state/`: inbox, queue, outbox, human_replies, decisions, consumed, `log.jsonl` | The log is written before every action (D5.5 rule 4) |
| Human gate bound to what the approver saw | [source_check/gate.py](source_check/gate.py) | `tests/test_gate_contract.py` |

## Install

Needs Python 3.10 or newer. There are no packages to install.

```sh
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/mayank-b/final-project
python3 --version
```

Live extraction also needs a signed-in [Claude Code](https://claude.com/claude-code) (`claude -p`). Everything else runs offline.

## Usage

```sh
python3 sourcecheck.py load data/dev_inbox.json
python3 sourcecheck.py run --budget 10 --replay fixtures/claude_live
python3 sourcecheck.py queue
python3 sourcecheck.py show DV2
python3 sourcecheck.py outbox
```

`--replay` uses real Claude replies saved on 2026-12-20, with no network. To call Claude now, use `run --budget 10 --live` instead. Each reply is saved to `fixtures/claude_live/` with its time and the cost `claude -p` reported. On 2026-12-20 that was 8 calls for $1.424, about $0.18 per call.

Reviewer commands (the reviewer id must be on [config/reviewers.json](config/reviewers.json); `claude`, `claude-code` and `support-bot` are always refused):

```sh
python3 sourcecheck.py decide DV2 reject --as sup-ana --code <code from show> --reason "after-travel claim is wrong"
python3 sourcecheck.py decide DV7 approve --as sup-ana --code <code from show> --reason "..."
python3 sourcecheck.py release <decision id printed by decide>
python3 sourcecheck.py sweep
python3 sourcecheck.py restart --as sup-mayank --rule-fired "<the rule in the stop log>" --looked-at "..." --cause "... or unknown" --changed "..." --why-safe "..."
```

To start again from an empty state, delete the `state/` folder.

## Examples

Run on the dev inbox, with replies replayed from the live run of 2026-12-20 ([evidence](evidence/)):

```text
     DV1  PASS
     DV2  HOLD  answer says 'after travel', policy says 'before travel'
     DV3  HOLD  answer says '24 hours before departure', policy says 'within 24 hours of booking'
     DV4  HOLD  matches an outdated version, not RFD-2026-01
     DV5  HOLD  no policy for topic 'baggage fee'
     DV6  HOLD  no claims extracted, so nothing to verify
     DV7  HOLD  answer says 'within 48 hours of booking', policy says 'within 24 hours of booking'
     DV8  HOLD  no readable booking date in the ticket record, so no policy version can be picked
processed 8, stopped by: inbox empty
```

`show DV2` prints the reviewer's screen: the draft, each claim with its exact quote, the policy line with its version and date, the booking date, travel date and fare type, and a confirm code. It never shows the customer's name, email or card.

## Tests

```sh
python3 -I -m unittest discover -s tests -t . -v
python3 -I scripts/mutations.py
```

- The tests were written from my decisions before the code they test. Commits FP-CP2 and FP-CP6 show them failing first; those runs are saved in `evidence/`.
- `scripts/mutations.py` breaks the code 11 ways on purpose and expects the tests to catch every break.
- `tests/test_after_mutation.py` was written after the code, because two of those breaks first went unnoticed. The file says so.

## Data and privacy

All data is synthetic, for a fictional airline. The customer names, emails and card digits in `data/tickets.json` are invented. Nothing real about any person is used. `state/` is local and not committed.

## License

MIT. See [LICENSE](LICENSE).

## AI use

- Claude Code (Claude Opus 5.5) wrote the code, the tests and the fact tables, working from my decisions. It quotes each decision in the code and tests.
- Claude, through `claude -p`, extracts claims at run time. It never decides PASS or HOLD and never approves.
- I made the decisions in [notes/decisions-mayank.md](notes/decisions-mayank.md), recorded verbatim with UTC times, and I review held answers.
- [SOURCES.md](SOURCES.md) lists sources and contributions in detail.
