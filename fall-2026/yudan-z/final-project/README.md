# Job-search shortlist agent with a human gate

Yudan Zhou (@yudanzhou) · INFO 7375 · Final Project · 2026-12-20

## What it is

An agent that reads four public job boards (Pinterest, Databricks, Ramp, Palantir), removes postings its rules say are wrong for a fictional job seeker, and proposes at most ten. **A person approves, refuses, defers or escalates the proposal, with a passphrase only that person knows. The agent never applies, emails, messages or logs in.**

- The job seeker is **Mira**, a fictional persona (`persona/resume.json`). No real résumé, contact or tracker is in this folder.
- **Language:** Python 3.14.2, standard library only, on Windows 11. Nothing to install.
- **Built on:** my JS1–JS5 assignments. Their documents are unchanged in `history/`.

**What happened in this project (2026-12-19/20)**
- The plan, rules, evaluation sets, predicted failure and tests were committed **before** the code (`60ca89e` at 19:33; code `03e0d98` at 19:36). Commit times can be set by hand, and the failing test run at 19:33 was not saved, so this order is evidence, not proof (review finding 4).
- A separate Claude session reviewed the packet and found 21 problems. 7 were real bugs in the gate and loop (a hand-written record could pass as an approval); all 7 are fixed and tested.
- One live run read 1,372 postings and proposed 10. I **refused**, rejecting item 9, which requires a "U.S. Person". No rule caught that. I caught it in my review, though I first named the wrong item and Claude pointed me to item 9, and items 1–6 I had already read and judged in JS5 (2026-12-13), so I did not read them again.
- The next live run skipped item 9 from memory.
- The predicted failure was triggered, caught by the gate's check, and recovered.
- The evaluation's held-out set showed **no** benefit from the new rules, as I predicted.

**My decision for my own use: narrow** (`packet/10-transfer-reflection.md`).

## Changed since the October pitch

- The pitch promised an agent that finds postings *and drafts application material*.
- **I narrowed it to the shortlist and the gate**, and it drafts nothing. JS5 showed the shortlist itself was not yet trustworthy (`history/js5/DECISION.md`).

## Read this first

| File | For |
|---|---|
| `packet/01-brief.md` … `10-transfer-reflection.md` | the ten Chapter-15 documents, linked; every link is checked by `agent.linkcheck` |
| `FINAL-PLAN.md` | the gate contract, rules with examples, evaluation sets and predicted failure, all written before the code |
| `EVAL-FINAL.md` | what the evaluation shows and does not show |
| `STRANGER-RUN.md` | the clean-clone run |
| `DEMO.md` | the recording: filename, SHA-256, link |
| `SOURCES.md`, `FRICTIONAL.md` | what I used and what Claude contributed; the honest log |
| `history/` | JS3, JS4, JS5 documents as submitted (their internal links refer to the old layout) |

## Toolchain

- Python 3.14.2 (any Python ≥ 3.10 should work; only 3.14.2 was tested). Standard library only.
- Git (to clone).
- Network access to `boards-api.greenhouse.io`, `api.ashbyhq.com` and `api.lever.co`, for the live run only.
- Environment variables `PYTHONUTF8=1` and `PYTHONDONTWRITEBYTECODE=1`.
- For the review only: Claude Code CLI 2.1.314, model `claude-opus-5-5`. **Not needed to run the system.**

## Exact commands

Clone into any folder you can write to. Do not assume `Desktop`: on my machine `%USERPROFILE%\Desktop` does not exist (it is under OneDrive), and `git clone` from `C:\Windows` is refused. Then, from the cloned folder, in PowerShell:

```
$env:PYTHONUTF8="1"; $env:PYTHONDONTWRITEBYTECODE="1"
python -m unittest discover -s tests                                         # 192 tests, offline, ~6 s  (many ResourceWarning lines from the older JS2-JS4 tests are expected; look for "OK" at the end)
python -m agent.final run --run demo --fixture fixtures/demo                 # offline, SYNTHETIC boards
python -m agent.final check --run demo                                       # REFUSED: synthetic runs can never be approved (P4)
python -m agent.evalfinal                                                    # evaluation -> runs/eval-final/RESULT.md
python -m agent.linkcheck                                                    # every link in packet/ -> runs/terminal/linkcheck.txt
python -m agent.final run --run my-live-run                                  # NETWORK: 4 public boards, <= 12 requests + 15 lookups
```

The controlled failure (offline, seeded):

```
python -m agent.final run --run cf-trigger-v4 --fixture fixtures/controlled-failure --rules v4
python -m agent.final check --run cf-trigger-v4
python -m agent.final run --run cf-recovery-v5 --fixture fixtures/controlled-failure
```

The gate (the approver, in an interactive terminal):

```
python -m agent.final set-passphrase                     # once; stored as a salted hash in config/approver-secret.json (git-ignored)
python -m agent.final decide --run RUN --decision approve|refuse|defer|escalate --confirm FP12 [--reject-items 3,7] --note "..."
python -m agent.final check --run RUN
```

**To try the gate on your machine:**
1. Add your name to `config/approvers.json`.
2. Run `set-passphrase --as yourname`.
3. Run `decide ... --as yourname`.

My passphrase is not in this folder.

## What ran, and when (UTC; EST = UTC − 5)

| Time | What | Evidence | Commit |
|---|---|---|---|
| 12-20 00:33 | FINAL-PLAN, fixtures and tests committed; tests fail (no code) | `FINAL-PLAN.md`, `tests/test_final.py` | `60ca89e` |
| 00:36 | code committed; 184 tests OK | `agent/final.py`, `agent/rules5.py` | `03e0d98` |
| 00:37 | live run `final-live-20261219` | `runs/terminal/final-live-run.txt` | `0a13dba` |
| 00:38 | evaluation | `runs/eval-final/RESULT.md` | `6ec9373` |
| 00:38 | controlled failure: trigger, check, recovery | `runs/terminal/controlled-failure-final.txt` | `c4fa7bd` |
| 01:27 | **my decisions**, with my passphrase, in my terminal | `runs/approvals/final-live-…`, `cf-trigger-v4-…` | `883ab9a` |
| 01:28 | second live run: item 9 skipped from memory | `runs/terminal/final-live-run-2.txt` | `883ab9a` |
| 01:32 | review by a separate Claude session (predictions committed first, `da609cb`) | `review/final-review-claude-2026-12-20.md` | `4b83508` |
| 01:36 | 7 findings reproduced on temporary copies | `runs/audit-final/verify-before-fixes.txt` | `4b83508` |
| 01:40 | fixes and 8 new tests; 192 tests OK; all 7 gone | `runs/audit-final/verify-after-fixes.txt` | `aae8bf8` |

## What did not run

- The 180-second time limit was never reached live.
- `decide` refusing Claude from Claude's own shell was not run: the desktop app blocked Claude from even attempting it. That path rests on unit tests.
- The approve → APPROVED path on a real live proposal was not run, because I refused both proposals. It is now covered by a unit test with a faked network (`test_f3_approved_path_live_mode`); before the review, no test reached it (review finding 3).
- No second person labelled postings.
- No stranger ran it: I ran the clean clone myself (`STRANGER-RUN.md`).
- The demo is narrated in **on-screen text**, not by voice: I chose captions printed by `demo_walkthrough.py` (`DEMO.md`).

## Sign-off

| | |
|---|---|
| **Checked** | (1) The plan, rules, sets, predicted failure and tests come before the code: commit order `60ca89e` → `03e0d98`. (2) All 192 tests pass: 29 new tests written before the code, 8 written after the review, and the 155 old ones. I re-ran them myself in a clean clone (`STRANGER-RUN.md`). (3) The live run's numbers: `loop.jsonl` and `proposal.json`. (4) The controlled failure happened as predicted and the check caught it. (5) My rejection is remembered: run 2. (6) The packet's links: `agent.linkcheck`. |
| **How** | I ran `set-passphrase`, both `decide` commands and the review of the 10 live items myself. I read 7, 8 and 10 in `FULL-TEXT.md`. Items 1–6 I had read and judged in JS5 on 2026-12-13; I kept that judgement and did not read them again on 12-20. Item 9's "U.S. Person Required" I found myself, after Claude pointed out that the sentence I had in mind was in item 9, not item 10. Everything else Claude ran, and I checked it against the saved outputs. |
| **Cleared by** | the commit order (contract before code); my passphrase decisions (`runs/approvals/`); the gate's own check (P1–P7). |
| **Not checked** | (1) Whether any of the ~1,250 postings skipped per run is one I would want: only 30 random rejects were ever labelled. (2) Items 1–6 against the 12-20 text (I read them on 12-13). (3) The time limit live. (4) Whether the review sheet's keyword sentences miss deciding sentences in general (they missed nothing in 7, 8, 10; they were not compared for 1–6). (5) Robustness of R-DEADLINE / R-DEGREE beyond 11 synthetic and 71 labelled cases. (6) That nobody who can **read or write** `config/approver-secret.json` could forge an approval: with the hash, the proof can be computed. The gate cannot stop someone who can read and edit its files, including Claude on my machine. (7) The three JS5 rejections imported into memory without the gate. |
| **Not claiming** | That v5 is better than v4 on unseen postings: the held-out set shows no difference. That "proposable" means eligible. That the passphrase proves *who* typed it, beyond "someone who knows it, at this keyboard". That the agent learned anything: every rule is code that Claude wrote from my decisions. |
| **Signed or withheld** | **Signed**, Yudan Zhou, 2026-12-20. I re-ran the 192 tests in a clean clone, made both gate decisions with my passphrase, and recorded the demo myself; the gaps above are part of what I sign. |

## Driver's seat

| Part | Who | Why it stays mine (or not) |
|---|---|---|
| The rules R-DEADLINE, R-DEGREE, R-MEMORY | **my decisions** (JS5 refusal note) → Claude's wording and code | the judgement of what makes a posting wrong is mine; the regexes are Claude's |
| No years rule, no role rule | **me** (I accepted #2 and #3, #5, #6 in JS5) | — |
| Passphrase gate | Claude proposed; **I agreed and set the passphrase** | only I know it |
| Tests and fixtures | Claude, from the plan; **not written by me** | a stated gap: the brief asks for tests I wrote |
| Labels (71) | **me** (JS3, JS5) | the labels are the ground truth |
| Reviewing the 10 live items, both decisions | **me** | the gate exists so this stays mine |
| Code, documents, evaluation script, runs | Claude | I can explain each command; I asked Claude to keep every number generated |
| The review of this packet | a separate Claude session | see `packet/09-audit-note.md` |
| Ship / narrow / defer / stop; what I will hand to an agent | **me** | `packet/10-transfer-reflection.md` |
