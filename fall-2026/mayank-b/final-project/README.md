# Source Check for Support AI

**Purpose.** Source Check checks a support chatbot's policy answer against the company's current policy documents before the answer reaches the customer, and holds it for a human when it can't find support. The current brief is [packet/brief.md](packet/brief.md). (This purpose line is from my October brief, 2026-10-14, kept in my earlier folder `final-project-film/`.)

Mayank Bhadrasen · INFO 7375 Final Project · Python 3.9+, standard library only · Claude (through `claude -p`) is the only model.

## Why this project

In my own words, recorded in [notes/decisions-mayank.md](notes/decisions-mayank.md) (D1):

> "Source Check for Support AI, it's my own October pitch and I have reviewed the TA's feedback which i couldnt implement properly in the JS assignment, so I want to work in accordance with the feedback I received, deciding not choosing and working on my own"

Every design rule in this system traces to a dated decision in that file (D1–D14). The tests quote those decisions.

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
| Budget and stop conditions (not "the model said done") | [config/run.json](config/run.json), read once and logged at run start. Caps: 50 answers, 100 Claude calls, $15, 15 minutes (D8.1; the $15 is D15, correcting $10 in D14 #12). A cap ends the run normally, with no stop marker (D14 #12). Stops: first 6 answers all HOLD; from 10 answers, more than half HOLD (all so far, then the last 20) (D8.2); 3 system failures in a row; 25 or more open in the queue (D5.6) | `tests/test_d8_loop_rules.py`. A stopped run processes nothing new until an operator restarts it with a five-part note (D8.4). A bad date or missing field in the policy file freezes the run before it starts (D14 #8, #9). The review queue keeps working unless the stop touches the release path, which freezes everything (D8.3) |
| Independent check | [source_check/coverage.py](source_check/coverage.py): plain Python over the raw draft (D8.5) | `tests/test_coverage.py`, `tests/test_review_fixes.py`. It catches a claim whose fields contradict its own quote (number, unit, timing word, anchor, topic, negation), promise words no claim covers, and a quote that holds more than one claim can (D8.5, D14 #2, #5) |
| Tools and permission policy | Map in [source_check/tools.py](source_check/tools.py), enforced in [source_check/store.py](source_check/store.py) | `write_file()` refuses writes outside `state/`. Ticket and decision ids may only hold letters, digits and hyphens, and an inbox item with a bad id is moved to `state/quarantine/` (D14 #1). `send()` refuses without a logged PASS, a consumed human approval that matches a logged decision, or the fixed fallback |
| Memory and state | `state/`: inbox, queue, outbox, human_replies, decisions, consumed, `log.jsonl` | The log is written before every action (D5.5 rule 4) |
| Human gate bound to what the approver saw | [source_check/gate.py](source_check/gate.py) | `tests/test_gate_contract.py`, `tests/test_review_fixes.py`. Release trusts the log, not the decision file; only the latest decision on a ticket can be released; a defer, a refused release or an observed policy change voids an approval for good (D14 #3, #7) |

## Packet

The ten Chapter 15 documents are in [packet/](packet/README.md): brief, data boundary, action-surface map, plan, gates, premortem, evidence, artifact, audit note, and transfer reflection. The brief and the transfer reflection (the driver's seat and the decision: **narrow**) are in my own words.

## Demo

A demo of 5 minutes or less, narrated by me, is submitted on Canvas and shared on [Google Drive](https://drive.google.com/drive/folders/149OaaSblI59XMhU6g0gRNxlvA2C7jyj0?usp=sharing): `SourceCheck.mp4` (4:59.8), SHA-256 `a9db07648d2d1cd1054825e53ab0aadda69c6522a3f57a601681f72ca78c11d3`. It is not on GitHub. How it was made is in [packet/artifact.md](packet/artifact.md).

## Install

Needs Python 3.9 or newer. The full test suite passes on 3.9.6 (the macOS system Python) and 3.13.12, and the offline container run uses 3.12. There are no packages to install.

```sh
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/mayank-b/final-project
python3 --version
```

This clones the whole course repository, with every student's folder, not just this project. To download only this folder, use a sparse checkout instead:

```sh
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai
git sparse-checkout set fall-2026/mayank-b/final-project
cd fall-2026/mayank-b/final-project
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

`--budget 10` is the most answers this run will process. It replaces the 50-answer cap for this one run. The other caps in [config/run.json](config/run.json) still apply: 100 Claude calls, $15 and 15 minutes. The run ends at whichever comes first, or when the inbox is empty, as it does here with 8 drafts.

`--replay` uses real Claude replies saved on 2026-12-20, with no network. To call Claude now, use `run --budget 10 --live` instead. Each reply is saved to `fixtures/claude_live/` with its time and the cost `claude -p` reported. On 2026-12-20 that was 8 calls for $1.424, about $0.18 per call.

Reviewer commands. The reviewer id must be on [config/reviewers.json](config/reviewers.json). For this demo that means `sup-ana` (a synthetic supervisor) or `sup-mayank` (me). `claude`, `claude-code` and `support-bot` are always refused. Run `show` first and copy the confirm code from the screen.

```sh
python3 sourcecheck.py decide DV2 reject --as sup-ana --code <code from show DV2> --reason "after-travel claim is wrong"
python3 sourcecheck.py decide DV8 approve --as sup-ana --code <code from show DV8> --reason "booking date checked in the booking system"
python3 sourcecheck.py release <decision id printed by the approve>
```

- **reject** sends the fallback line ("A member of our team will follow up with you.") straight away and opens a human reply case. There is nothing to release afterwards; run `outbox` to see it.
- **approve** sends nothing by itself. `release` sends it, and `release` is only for approvals. It rebuilds the screen and sends only if nothing changed, within one hour, once.
- **Why DV8 is the approve example:** its text is correct ("within 90 days of purchase"). It was held only because the ticket record has no booking date. A supervisor who checks the booking date in the airline's own booking system can approve it. Approving DV2 or DV7 would send a wrong promise.
- **edit** (`--text "new draft"`) puts the new text back in the inbox for the next run. **defer** keeps it in the queue with a reason.

Two more commands:

```sh
python3 sourcecheck.py sweep
python3 sourcecheck.py restart --as sup-mayank --rule-fired "<the rule in the stop log>" --looked-at "..." --cause "... or unknown" --changed "..." --why-safe "..."
```

- **sweep** sends the fallback line for anything held longer than 24 hours, including an edited draft still waiting in the inbox. Run it on a schedule, for example hourly.
- **restart** is only needed after a stop rule fired (for example "first 6 answers all HOLD"). Only an operator on [config/operators.json](config/operators.json) can restart, which in this demo is `sup-mayank`. They must write the five-part note. Hitting a cap is not a stop and needs no restart.

To start again from an empty state, delete the `state/` folder.

## Examples

Run on the dev inbox, with replies replayed from the live run of 2026-12-20 ([evidence](evidence/)):

```text
     DV1  PASS
     DV2  HOLD  answer says 'after travel', policy says 'before travel'
     DV3  HOLD  quote has a condition the claim can't hold (up to): 'Cancellation is free up to 24 hours before departure'; answer says '24 hours before departure', policy says 'within 24 hours of booking'
     DV4  HOLD  matches an outdated version, not RFD-2026-01
     DV5  HOLD  quote has a condition the claim can't hold (as long as): 'Your first checked bag is free on every route, as long as you add it within 24 hours of booking.'; claim topic 'baggage fee' has no words the scanner knows; no policy for topic 'baggage fee'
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

- The tests were written from my decisions before the code they test. Commits 76726a46 (FP-CP2) and 7f0155df (FP-CP6) show them failing first; those runs are saved in `evidence/`. Every commit message carries a checkpoint label like FP-CP2; `git log --grep FP-CP2` finds it.
- `scripts/mutations.py` breaks the code 53 ways on purpose and expects the tests to catch every break. It runs the whole suite once per break, so it takes a minute or two, with a line printed per break (73 seconds on my Mac). When every break is caught, the last line is `53/53 mutations caught`. Where a rule has two layers, one mutation breaks both and its name says so.
- `tests/test_after_mutation.py` was written after the code, because two of those breaks first went unnoticed. The file says so.
- `tests/test_review_fixes.py` holds the tests for my verdicts on the independent review (D14), written before the fixes (d9dbe71c, FP-CP31). One test in it was added after the fix, because mutation M38 survived; the test says so. `scripts/test_targets.py` shows that the three tests the review flagged (#14) now fail on code that breaks their rule, and that the old versions did not.
- [SIGNOFF.md](SIGNOFF.md) lists what I ran myself, what I didn't check, and what I'm not claiming.

## Known limits

- **Batch design.** A run takes up to 15 minutes at about $0.18 per Claude call. That suits email support, not live chat, where customers expect an answer in seconds (D14 Gap Account).
- **One operator at a time** (D14 #4). Nothing locks a ticket. Two approvals released at the same instant could both send. This is the same concurrency limit as in D7; a real deployment would move the state to a database with locks.
- **Promises with no keyword pass** (D14 #11, predicted in D12). "Your second checked bag is free." has no word the coverage check looks for, and the extraction prompt only asks for time-limit promises. Fixing it means changing the prompt, which changes every extraction, so it needs a new dev run and a fresh held-out set. That is the first thing after submission.
- **Someone who can edit both the log and `state/`** can still forge a decision (D14 #7). Stopping that needs file permissions or signing outside this project.
- **A policy change that is undone before any command runs** can't be seen. Every run start, decision and release logs the policy file's hash, and an approval is voided if any logged hash differs (D14 #3).
- **Word lists are limited.** The written numbers, anchor words and topic words in `coverage.py` are Claude Code's lists, not mine, and they are short. A quote that names no known anchor or topic is held, which is the safe direction.
- **The held-out result is for the code at 113b737f.** The review fixes came after it, and the held-out set was not re-run, so that "run once" stays true (D14). The fixes were tested on dev cases and new fixture tests only.

## Data and privacy

All data is synthetic, for a fictional airline. The customer names, emails and card digits in `data/tickets.json` are invented. Nothing real about any person is used. `state/` is local and not committed.

## License

MIT. See [LICENSE](LICENSE).

## AI use

- Claude Code (Claude Opus 5.5) wrote the code, the tests and the fact tables, working from my decisions. It quotes each decision in the code and tests.
- Claude, through `claude -p`, extracts claims at run time. It never decides PASS or HOLD and never approves.
- I made the decisions in [notes/decisions-mayank.md](notes/decisions-mayank.md), recorded verbatim with UTC times, and I review held answers.
- [SOURCES.md](SOURCES.md) lists sources and contributions in detail.
