# Ground Truth SQL agent · INFO 7375 Final Project · Riya Kapadnis

A read-only **text-to-SQL agent** for the public Chinook music-store database, with an evaluation that grades answers
by **results** against a frozen answer key, an **independent plain-Python check**, a **controlled failure**, and a
**human gate**: the report card is published only after I approve exactly what I saw.

**Changed since my October pitch:** the pitch (films in `../final-project-film/`) was an offline *evaluation* of
Claude's SQL. This version is an *agent*: it runs its own queries in a loop under a permission policy, and a person
gates what gets published. Same database and same gold-answer method. Details: [packet/01-brief.md](packet/01-brief.md).

## Where the agentic parts live

| Required | Where | Proof |
|---|---|---|
| **Loop** observe → decide → act → record → check → stop, with exits and a budget | `gtsql/agent.py answer()`; 3 attempts per question, 150 model calls per run (`gtsql/model.py CallBudget`) | tests T4–T7; every event in `runs/<id>/log.jsonl` |
| **Tools** with a permission policy enforced in code | `gtsql/policy.py run_sql` (SQLite authorizer: read-only, 11 tables, one statement, ≤ 200 rows, 5 s) | tests T1–T3, T12; SEEDED policy runs |
| **State** | attempt history within a question is fed back to the next attempt; run log + card per run; **no memory across runs** (it would leak gold answers into the held-out run) | [CONTRACT.md §4](CONTRACT.md) |
| **Stop condition** that is not "the model said done" | own check: query ran, 1–200 rows (or `EMPTY_OK` declared first), not all NULL, no fan-out pattern | test `test_done_text_stops_nothing`; wrong version W2 caught |
| **Human gate** bound to what was seen | `gtsql/gate.py` + `runs/<id>/review.html`; fingerprint of card + log, 24 h, single use, exact approver | test T9; [packet/05-gates.md](packet/05-gates.md) |

## Results (what ran; full list in [packet/07-evidence.md](packet/07-evidence.md))

| | Result |
|---|---|
| Contract tests | 38 pass (35 written before the code + 3 added in the recovery); 6/6 wrong versions caught |
| Answer key | 30/30 gold answers agree with an independent plain-Python recompute; I hand-checked 8 against raw rows: 8/8 (not blind: the sheet showed the answer key; rows chosen by Claude's SQL; 3 of the 8 are one slice each; audit #7) |
| Live Claude (claude-opus-5-5) dev | 10/10 in 4 runs |
| **Live held-out (run once)** | **20/20 with 1 attempt and 20/20 with 3 attempts**: no retry was ever needed |
| Controlled failure (SEEDED fan-out) | own check passed, grader FAIL, independent check 4.62× too high; recovered (v1.1) and re-checked |
| Failure cases | 6/6 live; the SEEDED policy run found a real bug (F5) that is now fixed |

**The honest limit:** no held-out question could trigger the fan-out, and many say how to compute the answer (audit #1); the v1.1 fan-out check matches one way of writing the query (audit #2). Claude answered every question right, so my questions could not say no to Claude, and the retry
loop made no measurable difference (FINDINGS F9). What did say no was the grader and the independent check on SEEDED
failures. 20 held-out questions on one database support no general accuracy claim.

## Run it (fresh clone)

**Toolchain:** Python 3.9 or newer (tested on 3.13.7 and on macOS's built-in 3.9.6), standard library only, macOS or Linux. Live runs also need **Claude
Code** (`claude` CLI 2.1.x, logged in; NEU students get access through the university). Nothing else to install.

```bash
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/riya-k/final-project

# offline, no Claude needed (about 10 seconds)
python3 -m unittest discover -s tests -v          # 38 tests
python3 tools/check_wrong_versions.py              # 6/6 wrong versions caught
python3 eval/recompute.py                          # 30/30 gold answers agree
python3 -m gtsql.cli run --set dev --offline-gold --run-id my-offline-test   # whole pipeline, scripted (not Claude)
python3 -m gtsql.cli review --run my-offline-test  # writes runs/my-offline-test/review.html; open it in a browser

# the controlled failure, offline (SEEDED)
python3 tools/stage_failure.py my-fanout --as-v10              # original agent (v1.0): own check passes, graded FAIL fan-out
python3 tools/independent_check.py my-fanout                   # DISAGREES 4.62x (exit code 1 is expected)
python3 tools/stage_failure.py my-stubborn                     # current agent (v1.1): fan-out rejected 3x -> could_not_answer
python3 tools/stage_failure.py my-recovery --then-correct      # v1.1: rejected, retried, PASS
python3 tools/independent_check.py my-recovery                 # 0 disagreements

# live Claude (needs `claude` logged in; about 10 s and a few cents per call)
python3 -m gtsql.cli probe                                     # must print "passed": true
python3 -m gtsql.cli run --set dev --attempts 3 --run-id my-live-dev
```

The held-out set (`--set heldout`) is meant to be run once; the harness refuses it if `eval/heldout.json` changed.
To publish a report card: open `runs/<id>/review.html`, decide, download the decision record, then
`python3 -m gtsql.cli publish --run <id> --decision <file>`; only an exact approval by Riya Kapadnis writes
`published/<id>/REPORT.md`.

## The packet (10 documents)
[01 brief](packet/01-brief.md) · [02 data boundary](packet/02-data-boundary.md) ·
[03 action-surface map](packet/03-action-surface-map.md) · [04 plan](packet/04-plan.md) · [05 gates](packet/05-gates.md) ·
[06 premortem](packet/06-premortem.md) · [07 evidence](packet/07-evidence.md) · [08 artifact](packet/08-artifact.md) ·
[09 audit note](packet/09-audit-note.md) · [10 transfer reflection](packet/10-transfer-reflection.md)

Also: [CONTRACT.md](CONTRACT.md) · [FINDINGS.md](FINDINGS.md) · [CLAIMS.md](CLAIMS.md) ·
[controlled-failure/](controlled-failure/README.md) · [SIGNOFF.md](SIGNOFF.md) · [STRANGER-RUN.md](STRANGER-RUN.md) ·
[SOURCES.md](SOURCES.md) · [FRICTIONAL.md](FRICTIONAL.md)

## Demo
**File:** `Kapadnis_Riya_INFO7375_FinalProject_demo.mp4` · 2:59 · 1660×1080 H.264 + AAC · 13,276,615 bytes
**SHA-256:** `9b3f68f897d04a74bac0f36836ba1f98e7e4b0c3545d4101641672c9959fa35f`
**Where:** in the Canvas submission zip (MP4s are kept out of GitHub, as the brief asks).

Recorded 2026-12-20 by me, narrated in my own voice, while `bash tools/demo.sh` ran the real commands: the live
loop on one question (real Claude), the SEEDED policy run, the SEEDED controlled failure with the independent check
and the v1.1 recovery, and the gate refusing a reused approval. It uses fresh run ids (`runs/demo-*`), all committed: `211424` a dry run by Claude, `212053` an
accidental start before recording (stopped), `212317` a first take, `212849` the recorded take.
