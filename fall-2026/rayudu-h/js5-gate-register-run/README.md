# Job-Search Agent 5: the gate, the register, and the supervised run

**Hemanth Rayudu, INFO 7375, Fall 2026.** My agent's shortlist is now a **proposal**. Nothing reaches my tracker unless **I approve that exact list by its fingerprint**. A changed list, an expired list or a dead posting makes the yes stop counting. The persona is still the fictional **Priya Nair** (F-1 OPT, AI/ML or data engineering, Boston or remote).

**Submitted late.** It was due Dec 13; it was finished on Dec 16, when Canvas still accepted late submissions.

**Started from:** my JS4 (`../js4-plan-evidence-memory/`, submitted at `3a9fbd7`), copied unchanged as `97c620e`. That gives JS1–JS4's code, data and tests (108). Nothing new was taken from the Reallocation Engine. Madison wasn't used (its link was never confirmed).

| File | What it is |
|---|---|
| [`APPROVAL.md`](APPROVAL.md) | **The gate, written before the gate code** (draft `bd20b87` on Dec 11; D1–D6 accepted `384d45f` on Dec 16 at 12:04; gate code `ef73738` at 12:07): the proposal, the checks G0–G4, the predicate P1–P7, the fingerprint, refuse/defer/escalate, the eval set, the attention budget (10) |
| `js5/gate.py` | the checks, the proposal, the fingerprint, the append-only approvals, the predicate, the release-time liveness check, narrow |
| `js5/evalset.py`, `evals/` | the should-skip set (42 items: real and SEEDED) and its reports (the v1 report is kept) |
| [`REGISTER.md`](REGISTER.md) | the AI-use register: data, owners, never, people and consent, a deferral case |
| [`CONTROLLED-FAILURE.md`](CONTROLLED-FAILURE.md) | predicted (committed `235f144`), triggered, caught, recovered, re-approved |
| [`packet/`](packet/) | the ten documents of Chapter 15, linked to JS1–JS4 at their final commits. [`packet/graph.md`](packet/graph.md) is the claim-to-evidence graph |
| [`packet/audit-note.md`](packet/audit-note.md) | predictions, the review (10 findings), my verdict on each, the Gap Account |
| [`packet/transfer-reflection.md`](packet/transfer-reflection.md) | the decision (**narrow**) and the transfer reflection |
| `proposals/`, `approvals/`, `releases/`, `approved/` | the real records. `proposals-seeded/`, `approved-seeded/` and `memory-seeded/js5-controlled-failure/` are **SEEDED** |
| `review/` | the review prompt and Claude's raw review (date, model) |
| [`SOURCES.md`](SOURCES.md), [`FRICTIONAL.md`](FRICTIONAL.md) | what I used and what Claude contributed; my log |
| JS1–JS4 files (`js3/`, `js4/`, `jsagent/`, `PLAN.md`, `FILTER.md`, …) | unchanged from JS4, except `memory/` (the Dec 16 run wrote notes v5 and v6) |

## Language, toolchain, exact commands

- **Language:** Python 3.12.9 (standard library only) plus pytest 8.3.3.
- **Claude Code 2.1.330 (`claude -p`):** used for the review, and for JS4's claims step inside the live run. No API key.
- **Tested on:** macOS.

```bash
cd fall-2026/rayudu-h/js5-gate-register-run
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q                                   # 132 tests; no network, no Claude

# Recompute from committed records (no network)
.venv/bin/python -m js5 evalset runs-js4/2026-12-16T120454-live-js5-live    # the should-skip set
.venv/bin/python -m js5.packet graph                            # every claim against its record
.venv/bin/python -m js5.packet links                            # every packet link says what it claims (needs the git repo)

# The supervised run (network)
.venv/bin/python -m js4 run --mode live --label js5-live        # collect, diff, notes, recount
.venv/bin/python -m js5 propose runs-js4/<run>                  # the proposal and its fingerprint
.venv/bin/python -m js5 record proposals/<id>.json --decision approve --fp8 <8 hex> --quote "<Hemanth's words>"
.venv/bin/python -m js5 release proposals/<id>.json             # P1-P7, then release-time liveness
.venv/bin/python -m js5 change-one proposals/<id>.json          # SEEDED: one character changes after the yes
```

## What ran (Dec 16, 2026, EST)

| Time | What | Result |
|---|---|---|
| 12:04 PM | **live run** (JS4 pipeline) | 1,027 postings listed today (713 / 169 / 145); 138 new; 30 gone; notes 4 → 6 with a **stale write rejected and merged**; recount **ok** |
| 12:06 PM | **proposal** `cb7dd8eb` | 1,225 evaluated; **skip rate 93.3%** (1,119 by the filter, 24 by the gate); 69 deferred (56 over budget); **3 escalated** (2 to the DSO, 1 to a recruiter); queue 66; **10 proposed** |
| 12:18 PM | Hemanth: "approve cb7dd8eb, approve 12dc7534" | recorded verbatim in `approvals/approvals.jsonl` |
| 12:18 PM | **release** of `cb7dd8eb` | P1–P7 hold; **10/10 live**; **released** to `approved/` |
| 12:18 PM | **controlled failure** (SEEDED `12dc7534`) | the yes was valid, but item 1 returned **HTTP 404** at release, so the **whole release was refused** |
| 12:19 PM | **one-character change** (SEEDED) | **refused by P3** (`cb7dd8eb…` → `8d20954f…`) |
| 12:20 PM | **eval set** v1, then v2 after fixing my too-short fakes and a G0 bug | 42 items, **36 not proposed**; dead 13/13 and location 17/17 handled for the expected reason; **6 got through**: 3 of 5 keyword-only, 3 of 7 fakes. All 7 fake-posting predictions matched |
| 12:21 PM | **review** (a fresh `claude -p`, `claude-sonnet-5-5`) | 10 findings; Hemanth agreed with Claude's verdicts; F1, F3, F7 and F8 fixed (F8 was a real bug) |
| 12:27 PM | **recovery** `ef432942` | Hemanth approved the corrected list; **released**. It is identical to the real list |

## Sign-off: Job-Search Agent 5

```text
Sign-off — Job-Search Agent 5
Checked:      (1) the yes is bound to the exact list: tests/test_js5.py (one character changes
                  the fingerprint; P1-P7; narrow needs its own yes; refuse/defer honoured), and the
                  SEEDED one-character change was refused by P3 on Dec 16
              (2) a dead posting can't ride a valid yes: the test "one dead item refuses the whole
                  release", and the controlled failure (HTTP 404 at release, refused at 12:18;
                  recovery approved and released at 12:27)
              (3) what the agent skips: the eval set, 42 items, 36 not proposed, the 6 that got
                  through named in evals/should-skip-report.json; all 7 fake-posting predictions held
              (4) every number in this report: packet/graph.md, 16/16 claims supported by a record
                  (python -m js5.packet graph); every packet link checked (python -m js5.packet links)
How:          with Claude's help: Claude wrote all code, tests, the eval set and every document,
                  and ran every command; a fresh Claude session reviewed the gate; I judged each
                  finding ("agree" with Claude's recommended verdicts);
              by recomputation: the claim graph reads the saved records; the run's recount (S10);
              NOT by a test written before Claude's code: the JS5 tests came after gate.py
Cleared by:   Hemanth: D1-D6 (Dec 16), the real list cb7dd8eb (12:18), the SEEDED list 12dc7534
                  (12:18), the recovery ef432942 (12:27), the review verdicts, the decision (narrow);
              code: the release-time check refused 12dc7534; P3 refused the changed copy
Not checked:  relevance: 3 of 5 keyword-only postings and a sales-style fake passed every check,
                  and I approved #2 "GTM Engineer, Growth" and #6 "Business Systems Engineer" as proposed;
              location false friends ("Toronto, CA"; a field that contradicts the text): found, not fixed;
              authorization wording beyond the patterns: coverage never measured (F7 only partly fixed);
              who typed the approval: the log is written by Claude Code from my chat words (F4);
              the release-time check doesn't re-check the posting's text (F9); Ashby "live" means
                  present in the listing
Not claiming: that this list is right for a real person; that approving proves I read each posting;
              that the 3 escalations were answered (no DSO or recruiter was contacted);
              that SEEDED runs happened in the wild
Signed or withheld: ____________ (awaiting Hemanth)
```

## Driver's seat

| Part | What Claude did | What I did | Why it stays mine |
|---|---|---|---|
| The gate's rules | drafted APPROVAL.md with defaults | accepted D1–D6 before any gate code | a yes I can't explain is not a yes |
| Each approval | built the list, showed the fingerprint, recorded my words | typed `approve <fp8>` | the gate exists so that a person is accountable for acting on the list |
| The review | ran a fresh reviewer; recommended a verdict for each finding | judged them ("agree") | a reviewer from the same model family can be wrong in the same direction. F9's "unexplained change" was a false positive caused by Claude's own prompt |
| The decision | drafted the reasons | chose **narrow** | only I carry the cost of a wrong job list |
