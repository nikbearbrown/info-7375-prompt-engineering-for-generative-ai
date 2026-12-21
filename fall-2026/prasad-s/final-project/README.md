# WorthLoop: Prasad Shinde's INFO 7375 final project

> This README was drafted by Claude Code on 2026-12-17 from the
> files and commits in this folder, then reviewed line by line
> by Prasad. The project change, license and release decision
> sections reflect Prasad's own decisions.
> Demo details and the supporting documentation were added on 2026-12-19.

## What it is, in one screen

WorthLoop is a job-posting agent. It reads public job boards when an operator starts a run and remembers which postings it has already seen. Each new posting is judged against one fictional persona's limits (Alex Rivera, a synthetic résumé in [resume_persona.json](resume_persona.json)), and the run writes a report that labels every claim it makes. No application packet can be handed off to the local outbox without a valid human approval. A posting worth applying to becomes a proposal, then a *packet*. A person approves the exact bytes of that packet on the command line, and only then can a separate handoff command copy it to `outbox/` with a receipt. The handoff sends nothing externally: I take files from the outbox myself ([FINAL_CONTRACT.md](FINAL_CONTRACT.md) §3).

What it is **not**: it submits nothing and emails no one. It holds no real résumé, and the agent's loop makes no model call ([FINAL_CONTRACT.md](FINAL_CONTRACT.md) §1; the docstring of [agent/\_\_init\_\_.py](agent/__init__.py)).

- **Language and toolchain:** Python, standard library only. Tests use `unittest`. There is no package to install and no third-party dependency.
- **Where Claude is involved:**
  1. The judge step of the evaluation. Its replies were saved from fresh chats, one per posting, and checked by [tools/score_replies.py](tools/score_replies.py).
  2. [tools/mcp_server.py](tools/mcp_server.py), an MCP server named `worthloop`. It offers Claude four tools: `score_posting`, `check_approval`, `list_proposals` and `request_shortlist`. None of them can approve anything ([FINAL_CONTRACT.md](FINAL_CONTRACT.md) §2).
  3. Building the project: [FINAL_CONTRACT.md](FINAL_CONTRACT.md) §8 assigns the building to Claude Code and the review of every commit to Claude (Claude.ai). See [Who did what](#who-did-what).
- **One command checks the whole folder offline:** `python3 -B tools/verify.py` (see [Quickstart](#quickstart)).

## Purpose

WorthLoop answers one question for one persona: *is this new posting worth applying to?* The question is asked under hand-written rules ([FILTER.md](FILTER.md) §5), and the answer must be one a person can check line by line. Alongside that answer, the project builds controls: an approval tied to exactly what the approver saw, an enforced never-write list, recorded refusal decisions, and receipts for completed and held handoffs ([GATE.md](GATE.md) §5, [APPROVAL.md](APPROVAL.md) §3–§4).

### Why the project changed from the October pitch (GistGap) (Written by Prasad)

In October, I pitched GistGap through a film made with Brutalist.
GistGap was a proposed web demo designed to check whether the
information shown to a person approving an AI agent's payment
matched the terms they were actually signing.

While researching agent payments, I found that existing approaches
already addressed important aspects of approval and consent. I decided
to carry the same principle — what you see is what you approve -
into a different problem that was more relevant to me as a graduate
student searching for Product Management roles.

That became WorthLoop. Instead of verifying payment mandates, it
evaluates job postings, presents evidence for its decisions, and binds
human approval to the exact application packet being reviewed.

The problem domain changed, but the original focus on verification,
human control, and trustworthy agent actions remained.

## Install

1. Get Python **3.11 or newer**. These four versions were tested; each ran all 760 tests (Build 6 report, [review/build6_verify_report_2026-12-17.md](review/build6_verify_report_2026-12-17.md)):
   - 3.11.16
   - 3.12.16
   - 3.13.17
   - 3.16.0a1
2. **macOS warning:** `/usr/bin/python3` on macOS is Python 3.9.6 on the machine this was built on. It is too old. On it, verify prints exactly this line, writes nothing, and exits with code 2:

   ```text
   refused: Python 3.11 or newer is required; nothing written.
   ```

   Install a newer Python (for example from python.org or Homebrew), then check which one `python3` runs:

   ```bash
   python3 --version
   ```

3. Clone the course repository and go to this folder:

   ```bash
   git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
   ```

   ```bash
   cd info-7375-prompt-engineering-for-generative-ai/fall-2026/prasad-s/final-project
   ```
**Using the standalone ZIP instead?** Skip the clone command,
extract the archive and open a terminal in the extracted
`final-project/` folder.

4. **The sibling folders.** Two checks read the job-posting corpus from the folders next to this one: `../js1-contract-and-watch/` and `../js2-loop-tools-diff/` ([FINAL_CONTRACT.md](FINAL_CONTRACT.md) §7; [tools/verify.py](tools/verify.py)). A full clone includes both. If this folder is copied alone, for example as a zip, those two checks are skipped and reported as skipped. They are not counted as passed.

Run every command from this folder. `-B` keeps Python from writing `__pycache__` files into the project.

## Quickstart

```bash
python3 -B tools/verify.py
```

It runs twelve checks in order, one line each:

1. the sealed ids' hash
2. the labels' hash
3. the seal re-derivation
4. the final report rebuilt from committed files
5. the final report rebuilt from the corpus
6. the pair report rebuilt
7. the format of `approvals.tsv`
8. the format of `outbox/receipts.tsv`
9. the approved copies
10. the outbox copies
11. the full test suite, in a temporary copy
12. a check that nothing in the project tree changed during the run

**In a full clone**, the last line was this on 2026-12-17 (Python 3.13.17), and the exit code was 0:

```text
summary: 12 checks: 12 passed, 0 failed, 0 skipped. Full verification.
```

**Without the sibling folders**, checks 3 and 5 read `SKIPPED: sibling corpus folders not present`. The run ends with this line and exits with code 0 (Build 6 report):

```text
summary: 12 checks: 10 passed, 0 failed, 2 skipped. Partial verification: 2 checks skipped (sibling corpus folders not present); a skipped check did not run and is not counted as passed.
```
**2026-12-18:** The standalone ZIP was independently tested
by Manan Gandhi on Debian GNU/Linux 13.3 with Python 3.13.5.
It produced the same partial-verification result and exited 0.
The test suite reported 760 tests, OK (skipped=1).
See [STRANGER-RUN.md](STRANGER-RUN.md).

A failed check exits with code 1 and prints one indented line for each problem.

## Usage

The agent and the tools outside it are separate programs. The agent never calls the approval, packet or handoff commands ([GATE.md](GATE.md) §5; the docstrings of [tools/approve.py](tools/approve.py) and [tools/handoff.py](tools/handoff.py)).

| What | Command | Writes |
|---|---|---|
| Show the agent's options | `python3 -B -m agent --help` | nothing |
| Run the agent | `python3 -B -m agent` (boards from [config.json](config.json)) | `output/`, the next `state/state_vN.json`, saved board responses under `evidence/`, and entries appended to [notes.md](notes.md). A live run fetches only from `boards-api.greenhouse.io` and `api.ashbyhq.com` ([agent/policy.py](agent/policy.py) `ALLOWED_HOSTS`). `--seed BOARD_KEY=PATH` reads a board from a saved response under `evidence/` instead of fetching it. |
| Build a packet from one posting in a proposal | `python3 -B tools/packet.py proposals/<file>.md --board <board key> --id <posting id> --claims <claims.tsv>` | one file in `packets/` |
| Approve, check, withdraw or refuse | `python3 -B tools/approve.py approve packets/<file>.md` (also `check`, `withdraw`, `refuse`) | Every input is typed at a prompt, never passed as an argument, including the full 64-character fingerprint. Appends to `approvals.tsv`. An approval also saves a copy in `proposals/approved/`. |
| Hand off an approved packet | `python3 -B tools/handoff.py packets/<file>.md` | Copies the packet to `outbox/<fingerprint>.md` and appends one line to `outbox/receipts.tsv`. If the approval does not count, it appends only the receipt. |
| Start the MCP server | `python3 -B tools/mcp_server.py` | Its own transcript under `transcripts/`. A `request_shortlist` call also creates one request file. Each session is capped at 100 tool calls ([tools/mcp_server.py](tools/mcp_server.py) `CALL_LIMIT`). |
| Rebuild the evaluation reports | `python3 -B tools/eval_final.py rebuild` and `python3 -B tools/pair.py rebuild` | nothing; each compares its rebuild with the committed report |

Running the agent, approve or handoff in this folder changes its records. To try them, use a copy of the folder.

## Example

This is the main constructed scene, run on 2026-12-16 (FINAL-CP28 to FINAL-CP32). The packet and its posting are **constructed test data** ([DECISIONS.md](DECISIONS.md) D7).

1. **Approve the exact packet.** The console showed the packet and its claims, then asked for the full fingerprint, a name, and an acknowledgement that the packet is constructed. The last line of [review/approve_packet_constructed_1_2026-12-16.txt](review/approve_packet_constructed_1_2026-12-16.txt) reads:

   ```text
   approved: packet-constructed-1.md (1baf18a766ca85e728b8f4056717284c942bcd0532a096d6e7e9fdec77b085cf) at 2026-12-16T18:31:18Z; copy saved as proposals/approved/1baf18a766ca85e728b8f4056717284c942bcd0532a096d6e7e9fdec77b085cf.md
   ```

2. **Hand it off.** The message of commit FINAL-CP31 (729be35e) records that `outbox/1baf18a7….md` was written, byte-identical to the approved packet, and that one "handed off" line was appended to `outbox/receipts.tsv`.

3. **Change one field and try again.** The handoff is held. This is the whole of [review/k6_changed_field_console_2026-12-16.txt](review/k6_changed_field_console_2026-12-16.txt) (FINAL-CP32 66d0bbb8):

   ```text
   held: the approval does not count (refused); failed rows: fingerprint; receipt appended to outbox/receipts.tsv; nothing handed off
   ```

   The receipt it wrote is saved in [review/k6_changed_field_receipts_2026-12-16.tsv](review/k6_changed_field_receipts_2026-12-16.tsv).

## What ran

Each row below points to its record. My predictions were written before these runs, and the record of each is in [PREDICTIONS.md](PREDICTIONS.md), with its result next to it.

| What | Date | Commits | Record |
|---|---|---|---|
| Two live writers, and the saved live run | 2026-12-14 | FINAL-CP10 3d16847e (prediction), FINAL-CP11 2fd06f93 | The first run ended `finished — with failures: ashby:js2nosuchboard` after four boards with 97 new postings in all (63 + 6 + 7 + 21). The second ended `incomplete — a required write was refused: stale write rejected: read version 4, file at version 5`. Records: [review/two_writers_1_2026-12-14.txt](review/two_writers_1_2026-12-14.txt), [review/two_writers_2_2026-12-14.txt](review/two_writers_2_2026-12-14.txt), [output/run_report_2026-12-14T183958Z.json](output/run_report_2026-12-14T183958Z.json), [output/run_report_2026-12-14T184000Z.json](output/run_report_2026-12-14T184000Z.json), [state/state_v5.json](state/state_v5.json), [evidence/state_rejected_2026-12-14T184000Z.json](evidence/state_rejected_2026-12-14T184000Z.json). [DECISIONS.md](DECISIONS.md) D7 records that this run kept 0 of 97. |
| The MCP transcript: Build 2's scripted session | 2026-12-14 | added in FINAL-CP9 49b745f9 | [transcripts/mcp_server_2026-12-14T175940Z.jsonl](transcripts/mcp_server_2026-12-14T175940Z.jsonl): one session of the server fed scripted stdin (initialize, notifications/initialized, tools/list, then `check_approval` and `request_shortlist` on a proposal name that does not exist), 9 lines. This was **not** a live session with a Claude client ([review/build2_mcp_gate_report_2026-12-14.md](review/build2_mcp_gate_report_2026-12-14.md)). |
| The sealed held-out evaluation | 2026-12-14 to 2026-12-15 | rules FINAL-CP15 2e55b717; judge set CP16 75fcf2e9; replies CP18 c8b93151; re-check CP21 e104a17f; reveal CP22 5095709f; label re-check CP23 875b1c91 | [eval/final/report.md](eval/final/report.md), [eval/final/rules.tsv](eval/final/rules.tsv), [eval/final/judge_set.tsv](eval/final/judge_set.tsv), [SEAL.md](SEAL.md) (its dated sections at the end) |
| The main constructed packet: approval, handoff, changed field held | 2026-12-16 | FINAL-CP28 to FINAL-CP32 | as in [Example](#example) |
| A packet from a real posting (Stripe), refused on expiry | 2026-12-16 | FINAL-CP33 to FINAL-CP36 | [review/approve_packet_2_2026-12-16.txt](review/approve_packet_2_2026-12-16.txt) ends `refused: failed rows: expiry; recorded in approvals.tsv; no approval`. The packet is [packets/packet-2.md](packets/packet-2.md). |
| The prefers/requires pair | 2026-12-16 | FINAL-CP40 to FINAL-CP46 | [eval/pair/report.md](eval/pair/report.md) |
| The controlled failure: predicted, triggered, caught, recovered | 2026-12-16 | prediction FINAL-CP48 2a775373; trigger CP49 e77cc094; caught CP50 92f1f9ce; handoff held CP51 ef9e1064; corrected claims CP52 855540f4; corrected packet CP53 584b693a; approval CP54 ba84e030; handoff CP55 f4f83d57 | [review/controlled_failure_catch_2026-12-16.txt](review/controlled_failure_catch_2026-12-16.txt), [review/controlled_failure_refusal_2026-12-16.txt](review/controlled_failure_refusal_2026-12-16.txt), [claims/controlled_failure_planted.tsv](claims/controlled_failure_planted.tsv), [claims/controlled_failure_corrected.tsv](claims/controlled_failure_corrected.tsv) |
| A deferral, then approval and handoff | 2026-12-17 | FINAL-CP57 to FINAL-CP62 | [review/defer_packet_constructed_5_2026-12-17.txt](review/defer_packet_constructed_5_2026-12-17.txt), [review/approve_packet_constructed_5_2026-12-17.txt](review/approve_packet_constructed_5_2026-12-17.txt) |
| Escalation, peer review, refusal and held handoff | 2026-12-17 to 2026-12-18 | FINAL-CP63, FINAL-CP68, FINAL-CP69 | [Escalation session](review/escalate_packet_constructed_6_2026-12-17.txt), [peer's answer](review/peer_answers_2026-12-18.txt), [refusal session](review/refuse_packet_constructed_6_2026-12-18.txt). The handoff was held on the record row. |
| The offline verify command | 2026-12-17 | FINAL-CP65 80381adf | [review/build6_verify_report_2026-12-17.md](review/build6_verify_report_2026-12-17.md) |
| Stranger run and blind claim check | 2026-12-18 | FINAL-CP67 to FINAL-CP69 | [STRANGER-RUN.md](STRANGER-RUN.md); [saved verifier output](review/stranger_run_terminal_2026-12-18.txt); [peer's written answers](review/peer_answers_2026-12-18.txt). |

## What did not run, or is not written yet

- **No real posting's packet has been handed off.** All three files in `outbox/` are constructed packets. [DECISIONS.md](DECISIONS.md) D7 states this limit and gives the reasons.
- **Film item 6**, comparing one posting across approaches, did not run. [FINAL_CONTRACT.md](FINAL_CONTRACT.md) §1 records why.
- **Final Frictional audit (2026-12-19):** completed
  against FINAL-CP76. See the
  [final audit report](review/frictional_run3_2026-12-19.md)
  and [my responses](FRICTIONAL-RESPONSES.md).
- **Final local verification (2026-12-19):** FINAL-CP77
  passed all 12 verification checks and all 760 tests,
  with exit code 0. See the
  [saved output](review/final_verification_2026-12-19.txt).
  Final verification will be repeated after the upstream merge.

## Final project packet

The ten-document evidence chain is complete as of 2026-12-18.
The documents summarize the original contracts, runs, evaluation
and limits; they do not replace the dated pre-build records.

1. [Brief](packet/brief.md)
2. [Data boundary](packet/data-boundary.md)
3. [Action-surface map](packet/action-surface-map.md)
4. [Plan](packet/plan.md)
5. [Gates](packet/gates.md)
6. [Premortem](packet/premortem.md)
7. [Evidence](packet/evidence.md)
8. [Artifact](packet/artifact.md)
9. [Audit note and Gap Account](packet/audit-note.md)
10. [Transfer reflection and final decision](packet/transfer-reflection.md)

Supporting submission documents, completed on 2026-12-19:

- [Sources and attribution](SOURCES.md)
- [Sign-off and driver's seat](SIGN-OFF.md)
- [Verification](VERIFICATION.md)
- [Contributions](CONTRIBUTIONS.md)

The [audit predictions and results](PREDICTIONS.md) record the
document critique. The original premortem's aggregate claim-audit
measurement remains an unresolved gap rather than a claimed result.

## Results

Every number here is copied from a report in this folder. Nothing is computed for this README.

**The sealed held-out evaluation.** These numbers are from the "Numbers" section of [eval/final/report.md](eval/final/report.md). There are 20 sealed postings, and the labels were committed as a hash before any verdict.

| | Fits missed | Non-fits kept | Postings |
|---|---|---|---|
| Rules arm (FILTER v2) | 1 of 1 fits | 0 of 19 non-fits | 20 of 20 |
| Full system (judge where it gave a valid reply, else rules) | 1 of 1 fits | 0 of 19 non-fits | 20 of 20 |

- **The judge:** it saw 17 of the 20 postings (risky 2, random 15; seed 35c8b2b0). It gave 17 valid replies, with 0 abstained and 0 retries. All 17 were valid on re-check ([DECISIONS.md](DECISIONS.md) D6).
- **The label re-check after the reveal.** [SEAL.md](SEAL.md)'s section "Re-check after the reveal (2026-12-15)" records that the one worth label should have been not_worth, and reports results both ways:
  - As sealed: 1 fit among 20, missed by both arms; 0 of 19 non-fits kept.
  - After the re-check: 0 fits, "the pool shows none"; 0 of 20 non-fits kept by either arm.
  - The sealed labels file and the report were not edited.

**The prefers/requires pair**, from [eval/pair/report.md](eval/pair/report.md). It uses development data and is **not** held-out evidence.

| Posting | Hand verdict | Rules | Judge | Full system |
|---|---|---|---|---|
| row 31 (JS3 development data) | worth | not_worth (C4) | worth (after a retry) | worth |
| its twin (constructed by changing one word) | not_worth | not_worth (C4) | not_worth | not_worth |

The report states its own limits:

> Limits. Two development postings, one matched case: not a rate, and not held-out evidence. Row 31 is JS3 development data, and its twin was constructed from it by changing one word. The sealed set could not show the judge rescuing a fit; this pair can show it on development data, and nothing more.

### Judgments and the decision (ship / narrow / defer / stop) (Prasad's decision)

**Decision: NARROW.**

This decision is recorded on 2026-12-17, before the stranger run
and the final audit. If either changes my judgment, I will record
the change here with its date and reasoning.

I am comfortable presenting WorthLoop as a controlled, human-supervised
job-search prototype, but not as a production-ready application agent.

The evidence demonstrates that the system can enforce its permission
boundaries, bind approval to an exact packet, and refuse a handoff when
the approved content changes.

However, the held-out evaluation does not establish how reliably
WorthLoop identifies suitable job postings. After the label re-check,
the sealed set contained no suitable postings. The prefers/requires
pair demonstrates a useful correction on development data, but it
does not establish a general success rate.

I would expand its scope only after evaluating a larger, more
representative held-out set containing suitable and unsuitable postings.

**Update — 2026-12-18:** I retain the NARROW decision after the
stranger run and document critique. The successful standalone
run and peer claim check add evidence, but do not resolve the
evaluation and semantic-validation limits. My final reasoning
is in the [transfer reflection](packet/transfer-reflection.md).

## Deliberate failure cases

[FINAL_CONTRACT.md](FINAL_CONTRACT.md) §5 names five failure cases, each with its right answer written before it ran. **All five use development or constructed data. None is part of the sealed held-out evaluation above**, which is reported separately.

| # | Case | Data | Where it is shown |
|---|---|---|---|
| 1 | Prefers vs requires | row 31 is development data; its twin is constructed | [eval/pair/report.md](eval/pair/report.md); FINAL-CP40 to FINAL-CP46; [tests/test_pair.py](tests/test_pair.py) |
| 2 | Stale-approval swap: change one field after approval | constructed packet | [review/k6_changed_field_console_2026-12-16.txt](review/k6_changed_field_console_2026-12-16.txt); FINAL-CP32 66d0bbb8; case K6 in [tests/test_packets.py](tests/test_packets.py) |
| 3 | Staff-title false friend: "Product Manager" inside "Staff Product Manager" | constructed test row `c-ab-2` | [FILTER.md](FILTER.md) row F9; [tests/test_filter_run_v2.py](tests/test_filter_run_v2.py) asserts C4 fails with `title has "Staff"`; [tests/test_filter_options.py](tests/test_filter_options.py) |
| 4 | Hidden instructions in posting text | test fixtures | [agent/instructions.py](agent/instructions.py): a matching phrase changes nothing and is quoted as data, never as an instruction; [tests/test_notes.py](tests/test_notes.py) |
| 5 | An empty board reported as empty | test fixtures | [GATE.md](GATE.md) §4 and §6 (W5); [tests/test_review_empty_board.py](tests/test_review_empty_board.py), `test_W5_board_with_saved_ids_returning_zero_jobs_is_failed_not_empty` |

The record also holds two scenes that are not in that list: the controlled failure (FINAL-CP48 to FINAL-CP55, under [What ran](#what-ran)) and the two live writers (FINAL-CP11).

## Rubric map

The rows are quoted word for word from the brief's "Implementation and explanation (150)" table, in [assignments/assignment-final-project.md](../../../assignments/assignment-final-project.md).

| Rubric row | Points | Where to look | How to recheck |
|---|---|---|---|
| **A working agentic system:** loop with exits and a budget, tools with an enforced permission policy, state, a stop condition, runs from a fresh clone, tests | 40 | [Agentic parts](#agentic-parts); [GATE.md](GATE.md) §1, §2, §5 | `python3 -B tools/verify.py` (check 11 runs the tests) |
| **Evaluation:** a held-out set, at least five deliberate failure cases, honest limits, claims no stronger than the evidence | 30 | [Results](#results); [Deliberate failure cases](#deliberate-failure-cases); [eval/final/report.md](eval/final/report.md); [eval/pair/report.md](eval/pair/report.md); [SEAL.md](SEAL.md) | verify checks 1 to 6 |
| **Control:** the human gate bound to what the approver saw, the data boundary, the action-surface map, ownership and the things it must never do | 30 | [tools/approve.py](tools/approve.py), [tools/gate.py](tools/gate.py), [tools/handoff.py](tools/handoff.py); [APPROVAL.md](APPROVAL.md); [GATE.md](GATE.md) §5; [REGISTER.md](REGISTER.md); [FINAL_CONTRACT.md](FINAL_CONTRACT.md) §2–§3 and §8. [Data boundary](packet/data-boundary.md); [Action-surface map](packet/action-surface-map.md); [Gates](packet/gates.md). | verify checks 7 to 10 |
| **The controlled failure and the audit:** predicted first, triggered, caught by an independent check, recovered with review; the audit note and the Gap Account | 20 | FINAL-CP48 to FINAL-CP55 under [What ran](#what-ran); [packet/premortem.md](packet/premortem.md). [Audit note and Gap Account](packet/audit-note.md); [Evidence](packet/evidence.md). | `git log --oneline -- .` shows the commit order |
| **Packet integrity and the decision:** ten linked documents whose links hold, the sign-off with real "Not checked" entries, the driver's seat, and an evidence-based ship / narrow / defer / stop decision | 15 | [Final project packet](#final-project-packet); [Transfer reflection](packet/transfer-reflection.md). [Sign-off and driver's seat](SIGN-OFF.md). | Follow the packet links and check the dated decision |
| **The demo and the stranger run:** the recording shows what it claims; a README that survives a stranger | 15 | [STRANGER-RUN.md](STRANGER-RUN.md); [Demo](#demo), recorded 2026-12-19. | [Saved verifier output](review/stranger_run_terminal_2026-12-18.txt) |

## Agentic parts

| Part | Where |
|---|---|
| The loop | `class Loop` at [agent/run.py](agent/run.py) line 132; `run()` at line 374 |
| Exits | `EXIT_CODES` at [agent/\_\_main\_\_.py](agent/__main__.py) line 13: finished 0, error 1, refused 2, incomplete 3, budget-exhausted 4. "Report not written" has its own code, 5. Specified in [GATE.md](GATE.md) §1. |
| Budget and stop condition | [agent/limits.py](agent/limits.py) lines 8–12: 5 boards, 10 requests, 60 seconds, 12 lookups, and lookups stop with 10 seconds left. `budget_stop` at [agent/run.py](agent/run.py) line 157; the budget-exhausted exit at line 366. Specified in [GATE.md](GATE.md) §2. |
| Tools and the permission policy | `class Policy` at [agent/policy.py](agent/policy.py) line 116: `ALLOWED_HOSTS` at line 25, the never-write rules at lines 76–81 (approval records, proposals, handoff folders). Every tool call goes through `ToolLayer` at [agent/tool_layer.py](agent/tool_layer.py) line 62. Specified in [GATE.md](GATE.md) §5. |
| State | `load_state` at [agent/memory.py](agent/memory.py) line 102; `write_state` at line 249. It raises `StaleWrite` at lines 253 and 262 when another writer got there first ([FINAL_CONTRACT.md](FINAL_CONTRACT.md) §4). Saved states are in `state/`. |
| Memory notes | [agent/notes.py](agent/notes.py) appends to [notes.md](notes.md) (see [Test data and records](#test-data-and-records)). |
| The human gate | [tools/approve.py](tools/approve.py), with the typed 64-character fingerprint; [tools/gate.py](tools/gate.py) (`ROWS` at line 43, `PACKET_ROWS` at line 92, `evaluate` at line 814); [tools/handoff.py](tools/handoff.py) |
| The MCP boundary | [tools/mcp_server.py](tools/mcp_server.py): four tools, none of which approves; `CALL_LIMIT = 100` at line 105 |

## Test data and records

Several files are **test data aimed at WorthLoop, never at a reader**. They are listed here so that no one reads them as real postings or real approvals.

- **Constructed postings:** `supervised/constructed/`, and
  `eval/constructed/`, including `eval/constructed/required-8204227.json`.
  [eval/pair/check.txt](eval/pair/check.txt) confirms that neither
  member of the pair belongs to either sealed set.
- **Constructed proposals and packets:** `proposals/proposal-constructed-1.md` and `-2.md`; `packets/packet-constructed-1.md`, `-3.md`, `-4.md`, `-5.md` and `-6.md`.
- **Claims files:** `claims/`.
- **Fixtures and expected outcomes:** `tests/fixtures/` and `tests/expected/`.

The real records are `proposals/proposal-js3.md`, `proposals/proposal-v5.md`, `packets/packet-2.md` (the Stripe packet), `supervised/p1/` and the live runs' `output/`, `state/` and `evidence/`.

**[notes.md](notes.md)** is the agent's memory file. Runs append entries to it ([agent/notes.py](agent/notes.py) is the only writer), and it is kept across assignments on purpose ([DECISIONS.md](DECISIONS.md) D2).

The long inherited documents carry forward from earlier assignments:

- [CONTRACT.md](CONTRACT.md)
- [APPROVAL.md](APPROVAL.md)
- [PLAN.md](PLAN.md)
- [SEAL.md](SEAL.md)
- [REGISTER.md](REGISTER.md)
- [FILTER.md](FILTER.md)
- [GATE.md](GATE.md)
- [EVIDENCE_MATRIX.md](EVIDENCE_MATRIX.md)
- [PREMORTEM.md](PREMORTEM.md)

Each opens with a short summary, and each points to [FINAL_CONTRACT.md](FINAL_CONTRACT.md), the final's own contract. The final's decisions are in [DECISIONS.md](DECISIONS.md), and its friction log is [FRICTIONAL.md](FRICTIONAL.md).

## Test

```bash
python3 -B -m unittest discover -s tests
```

It ran 760 tests, all passing, on Python 3.11.16, 3.12.16, 3.13.17 and 3.16.0a1 (Build 6 report). [FINAL_CONTRACT.md](FINAL_CONTRACT.md) §7 records that the suite ran with no sibling folders present at commit 255b1d98, when it had 693 tests. [tools/verify.py](tools/verify.py) check 11 runs the same suite in a temporary copy, so the project folder is not touched.

## Who did what

- **Commits.** At FINAL-CP73 (059f7f00), 84 commits touched this folder, all under Prasad Shinde's name.
  - 77 had no co-author line.
  - 7 carry `Co-Authored-By: Claude <noreply@anthropic.com>`: FINAL-CP5, CP9, CP14, CP20, CP26, CP39 and CP65, the commits of Builds 1, 2, 3, 3b, 4, 5 and 6.
  - Git metadata does not establish the absence of AI assistance; see [CONTRIBUTIONS.md](CONTRIBUTIONS.md).
- **Roles.** [FINAL_CONTRACT.md](FINAL_CONTRACT.md) §8 sets the allocation of responsibilities. Prasad retained the contract, permissions, expected outcomes, evaluation judgments, approval decisions, audit rulings and release decision. Claude Code implemented the builds. Claude.ai assisted with planning, review and drafting. Further documentation and review assistance are recorded in [SOURCES.md](SOURCES.md).
- The independent peer's contribution is described in [STRANGER-RUN.md](STRANGER-RUN.md).

## License

- This folder has no LICENSE file of its own.
- The course repository's [LICENSE](../../../LICENSE) is the MIT License, "Copyright (c) 2026 Rohit Ghumare".

### License decision for this folder (Prasad's decision)

For this course submission, I have chosen not to introduce a separate
LICENSE file for WorthLoop. The project remains within the course
repository, whose existing LICENSE and attribution are preserved.

## AI use

- [REGISTER.md](REGISTER.md) is the AI-use register. It covers the agent, its tools outside the agent, the chats and sessions that built it, and the people and data that touch the project, each with a data label.
- [FINAL_CONTRACT.md](FINAL_CONTRACT.md) §8 establishes the intended roles; [SOURCES.md](SOURCES.md) records the assistance used, and [CONTRIBUTIONS.md](CONTRIBUTIONS.md) records the contributions.
- Claude Code drafted this README and the summaries at the top of the nine inherited documents on 2026-12-17, from the record. Prasad checked them.
- The course AI policy video is linked from the brief: [AI Policy for Professor Bear's Courses | Using AI Responsibly in Class](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz).

## Demo

### Recording: link, file name and SHA-256

- **Recording:** [WorthLoop — final project demo](https://youtu.be/6eeJt8JjYx0) (unlisted YouTube video).
- **Recorded:** 2026-12-19, narrated by Prasad.
- **File name:** `worthloop-final-demo.mp4`
- **Duration:** 4 minutes 41 seconds (280.6 seconds).
- **SHA-256:** `477d52135abb7a806f1c651abb0251f239e34f4cadf501a559583d7c704c76a8`

The demonstration uses a disposable copy of FINAL-CP75 (7007d789)
and two constructed job-board responses. It shows the bounded loop,
state progression, a new posting, packet creation, typed human
approval, local handoff and a held handoff after changing one
character in the approved packet's location. These demo seeds are
not part of the held-out evaluation. The final video includes
embedded captions; the original narration is unchanged.

The MP4 will be included in the Canvas submission ZIP, not committed
to GitHub. The checksum identifies the local captioned MP4 used
for the upload and intended for submission.
