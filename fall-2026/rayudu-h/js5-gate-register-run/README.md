# Job-Search Agent 5: the gate, the register, and the supervised run

**Hemanth Rayudu, INFO 7375, Fall 2026.**

My agent's shortlist is now a **proposal**. Nothing reaches my tracker unless **I approve that exact list by its fingerprint**. The yes stops counting if the list changes, if it expires, or if a posting is dead at release. The persona is still the fictional **Priya Nair** (F-1 OPT, AI/ML or data engineering, Boston or remote).

**The final list is `9f042e1a`: 13 postings, approved by me and released at 1:19 PM on Dec 16, 2026** ([`packet/artifact.md`](packet/artifact.md)).

**Submitted late.** It was due Dec 13. It was finished on Dec 16, while Canvas still accepted late submissions.

**Redone after my JS4 grade.** The JS4 grade said my decisions there were Claude's defaults, and that my FRICTIONAL "records no experience of your own". So in this assignment:
- the rules, every list, the review verdicts, the decision and section 0 of FRICTIONAL are **my own choices and words**, quoted verbatim;
- where I accepted a Claude default, the document says so;
- **who wrote this README:** Claude Code, in the first person for me. My own words are always in quotes.

**Started from:** my JS4 (`../js4-plan-evidence-memory/`, submitted at `3a9fbd7`), copied unchanged as `97c620e`. That gives JS1–JS4's code, data and 108 tests. Nothing new was taken from the Reallocation Engine. Madison wasn't used, because its link was never confirmed.

| File | What it is |
|---|---|
| [`APPROVAL.md`](APPROVAL.md) | **The gate, written before the gate code.** The draft is `bd20b87` (Dec 11). The gate code is `ef73738` (Dec 16, 12:07). Section 10 has **my own D1–D6 answers** (12:53 and 12:54), including the attention budget, which I changed from 10 to 15. It covers the proposal, checks G0–G4, predicate P1–P7, the fingerprint, refuse/defer/escalate and the eval set |
| `js5/gate.py`, `js5/cli.py` | the checks, the proposal, the fingerprint, the append-only approvals, the predicate, the release-time liveness check, narrow |
| [`FILTER.md`](FILTER.md) | **v1.4.** v1.3 is my rule: R17 rejects 4+ years ("reject 4+ years, I don't have that much experience"). v1.4 is my request: catch "AppliedAI" and the Microsoft stack, plus number words like "four years" |
| `js5/evalset.py`, `evals/` | the should-skip set (42 items, real and SEEDED) and its reports: v1, v2, v1.3 and the current v1.4 |
| `js5/failures.py`, `evals/hemanth-predictions-report*.json` | **my predicted failures H1–H6**, triggered before any fix and again after it |
| [`REGISTER.md`](REGISTER.md) | the AI-use register: data, owners, never, people and consent, a deferral case |
| [`CONTROLLED-FAILURE.md`](CONTROLLED-FAILURE.md) | **Claude's prediction** (committed `235f144`), triggered, caught, recovered. Also **my predictions H1–H6** and their results |
| [`packet/`](packet/) | the ten documents of Chapter 15, linked to JS1–JS4 at their final commits. [`packet/graph.md`](packet/graph.md) is the claim-to-evidence graph (30/30). `filter-v13.md` and `filter-v14.md` hold my reviews of each list |
| [`packet/audit-note.md`](packet/audit-note.md) | predictions, the review (10 findings), Claude's verdicts, **my own verdicts**, the Gap Account |
| [`packet/transfer-reflection.md`](packet/transfer-reflection.md) | **my decision** ("I would rely on it partially", which means narrow), my reasons, and my transfer reflection |
| `review/` | the review prompt, Claude's raw review (date, model), and [my review of the first shortlist](review/hemanth-shortlist-review.md) |
| `proposals/`, `approvals/`, `releases/`, `approved/` | the real records. `proposals-seeded/`, `approved-seeded/` and `memory-seeded/js5-controlled-failure/` are **SEEDED** |
| [`SOURCES.md`](SOURCES.md), [`FRICTIONAL.md`](FRICTIONAL.md) | what I used, and what I accepted, changed or rejected from Claude. My log: section 0 is in my words |
| JS1–JS4 files (`js3/`, `js4/`, `jsagent/`, `PLAN.md`, …) | unchanged from JS4, with three exceptions: `js3/score.py` and `js3/audit.py` (FILTER v1.3/v1.4 and their version history), and `memory/` (the Dec 16 run wrote notes v5 and v6) |

## Language, toolchain, exact commands

- **Language:** Python 3.12.9 (standard library only), plus pytest 8.3.3.
- **Claude Code 2.1.330 (`claude -p`):** used for the review, and inside the live run for JS4's claims step. No API key.
- **Tested on:** macOS. A fresh copy was also tested on Python 3.9.6.

```bash
cd fall-2026/rayudu-h/js5-gate-register-run
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q                                   # 140 tests; no network, no Claude

# Recompute from committed records (no network)
.venv/bin/python -m js5 evalset runs-js4/2026-12-16T120454-live-js5-live    # the should-skip set
.venv/bin/python -m js5.failures after                          # H1-H6 against the current gate
.venv/bin/python -m js5.packet graph                            # every claim against its record
.venv/bin/python -m js5.packet links                            # every packet link says what it claims (needs the git repo)

# The supervised run (network)
.venv/bin/python -m js4 run --mode live --label js5-live        # collect, diff, notes, recount
.venv/bin/python -m js5 propose runs-js4/<run>                  # the proposal and its fingerprint
.venv/bin/python -m js5 record proposals/<id>.json --decision approve --fp8 <8 hex> --quote "<Hemanth's words>"
.venv/bin/python -m js5 narrow proposals/<id>.json --drop 1,2   # a new proposal, which needs its own yes
.venv/bin/python -m js5 release proposals/<id>.json             # P1-P7, then release-time liveness
.venv/bin/python -m js5 change-one proposals/<id>.json          # SEEDED: one character changes after the yes
```

## What ran (Dec 16, 2026, EST)

| Time | What | Result |
|---|---|---|
| 12:04 PM | **live run** (JS4 pipeline) | 1,027 postings listed (713 / 169 / 145); 138 new; 30 gone; notes 4 → 6, with a **stale write rejected and merged**; recount **ok** |
| 12:06 PM | **proposal** `cb7dd8eb` | 1,225 evaluated; **skip rate 93.3%**; 3 escalated (2 to the DSO, 1 to a recruiter); queue 66; **10 proposed** |
| 12:18 PM | I approved, then the list was released | "approve cb7dd8eb, approve 12dc7534"; P1–P7 hold; **10/10 live** |
| 12:18 PM | **controlled failure** (SEEDED `12dc7534`) | the yes was valid, but item 1 returned **HTTP 404** at release, so the **whole release was refused** |
| 12:19 PM | **one-character change** (SEEDED) | **refused by P3** (`cb7dd8eb…` → `8d20954f…`) |
| 12:20 PM | **eval set** v2 | 42 items; **36 not proposed**; 3 of 5 keyword-only and 3 of 7 fakes got through |
| 12:21 PM | **review** (a fresh `claude -p`, `claude-sonnet-5-5`) | 10 findings; F1, F3, F7 and F8 fixed (F8 was a real bug) |
| 12:27 PM | **recovery** `ef432942` | approved and released |
| 12:40 PM | **my review of the 10** | I dropped 5, all for "4+ years". Narrowed list `4a11541e` approved and released at 12:42 |
| 12:46 PM | **FILTER v1.3, my rule** | R17 rejects 4+ years; queue 66 → 48. On 5 postings I hadn't seen, I kept 5/5 (Wilson 57%–100%) |
| 12:50 PM | list `ad6476c6` | approved and released |
| 12:53 PM | **my D1–D6 answers** | "D1 keep, D2 keep, D3 15 per review, D4 any us location passes, D5 need F1-OPT sponsorship, D6 relevance is any AI Engineer role", clarified at 12:54 |
| 12:59 PM | **my predicted failures H1–H6** | committed, then triggered at 1:00. H1 was caught. Not caught: H2 (one naming me), H3, H4, H5, H6 |
| 1:04 PM | **recovery: FILTER v1.4** and the gate fixes | re-trigger: H3–H6 caught. H2 left as a known limit ("leave the signature limit, fix all the others"). Eval set **39/42** not proposed |
| 1:16 PM | **my review of the v1.4 list** `c0514566` (15 items, skip rate 94.8%) | dropped the 2 "3+ years" Applied AI Architect postings |
| 1:19 PM | **final list `9f042e1a`** | "approve 9f042e1a"; released, **13/13 live**. Claude Code then **released it a second time by mistake** (1:19:12), and the gate allowed it |
| 1:21 PM to 2:06 PM | **my verdicts, decision and FRICTIONAL** | in my words: "F2 real, F4 real, F8 real, F9 false alarm"; "I would rely on it partially"; FRICTIONAL section 0 |

## Sign-off: Job-Search Agent 5

```text
Sign-off — Job-Search Agent 5
Checked:      (1) the yes is bound to the exact list: tests/test_js5.py (one character changes the
                  fingerprint; P1-P7; narrow needs its own yes); the SEEDED one-character change was
                  refused by P3; my H1 (a yes reused after expiry, on another list, on another run) was
                  refused by P5, P3 and P6
              (2) a dead posting can't ride a valid yes: the controlled failure (HTTP 404 at release,
                  whole release refused at 12:18; recovery approved and released at 12:27)
              (3) what the agent skips: the eval set, 42 items. 36 were not proposed before my filter
                  changes and 39 after; the 3 that still get through are named in the report
              (4) my own predicted failures H1-H6, triggered before any fix and again after it:
                  H3-H6 caught after the fix (evals/hemanth-predictions-report-after.json)
              (5) my rule on postings it wasn't built from: 5 unseen postings, and I kept 5/5
              (6) every number in this report: packet/graph.md, 30/30 claims supported by a record;
                  every packet link checked; 140 tests pass
How:          by me: the rules (D1-D6, R17, the budget of 15, "AppliedAI" and the Microsoft stack),
                  every list (I read 20 postings and dropped 7), the H5-H6 predictions (H1-H4 were Claude's examples, which I pasted back), my review
                  verdicts, the decision;
              with Claude's help: Claude wrote all code, tests and documents, ran every command, and
                  recorded my chat words; a fresh Claude session reviewed the gate;
              by recomputation: the claim graph reads the saved records; the run's recount (S10);
              NOT by a test written before Claude's code: the JS5 tests came after gate.py
Cleared by:   me: D1-D6 (12:53, 12:54); lists cb7dd8eb (12:18), SEEDED 12dc7534 (12:18), ef432942
                  (12:27), 4a11541e (12:42), ad6476c6 (12:50), final 9f042e1a (13:19); my review
                  verdicts (13:21); the decision ("partially");
              code: the release-time check refused 12dc7534; P3 refused the changed copy; P5, P3 and
                  P6 refused my H1 attempts
Not checked:  relevance: 2 of 7 fakes (London written only in the text; a Solutions Engineer job full
                  of ML words) and 1 of 5 keyword-only postings still pass every check; Staff/Senior
                  titles with no stated years pass the filter (7 Microsoft-stack Staff roles were held
                  back only by the budget); I kept #1 GTM Engineer and #4 Business Systems Engineer;
              who typed the approval: a record naming me, written by Claude, is accepted (H2/F4);
                  I left this limit in place;
              releasing the same yes twice is not prevented (9f042e1a, 13:19:10 and 13:19:12);
              one approval record (13:16) has Claude's reading of my numbering inside the quote field,
                  in parentheses and labeled;
              the release-time check doesn't re-read the posting's text (F9); Ashby "live" means
                  present in the listing;
              authorization wording beyond the patterns: coverage never measured (F7 only partly fixed);
              R17 = 3 years: I dropped every 3+ posting, but the rule still says 4; not decided;
              the FILTER v1.3/v1.4 gains are in-sample, except the 5 unseen postings
Not claiming: that this list is right for a real person; that approving proves I read each posting;
              that any escalation was answered (no DSO or recruiter was contacted); that SEEDED
              runs happened in the wild; that the agent applied anywhere (it can't)
Signed or withheld: Signed — Hemanth Rayudu, Dec 16, 2026 ("Sign it: Hemanth Rayudu, Dec 16, 2026", typed in chat)
```

## Driver's seat

The last column contains only my own words from chat. Where I gave no reason, it says so.

| Part | What Claude did | What I did | Why it stays mine, in my words |
|---|---|---|---|
| The gate's rules | drafted APPROVAL.md with defaults | answered D1–D6 myself: the budget changed 10 → 15; any US location passes; I judge relevance at review | "D6 judge at review myself" |
| The filter | wrote the code for each rule | changed R17 to 4 years; asked for "AppliedAI" and the Microsoft stack | "reject 4+ years, I don't have that much experience" |
| Each list | built it, showed the fingerprint, recorded my words | read 20 postings, dropped 7, approved 6 lists by fingerprint | "because thre should be human in the loop so" |
| The failures | predicted the dead posting; listed possible failures | took all four of Claude's examples as H1–H4 (by pasting them) and added H5–H6 in my own words | "if the role says appliedAI, we should definitely catch it and if it is microsoft stack we should catch it for sure" |
| The review | ran a fresh reviewer; recommended verdicts | judged F2, F4, F8 and F9 myself, after triggering H2 and H4 | no reason given beyond "F2 real, F4 real, F8 real, F9 false alarm" |
| The decision | gathered the evidence | chose "partially" | "I would rely on it, but also apply on other job boards" |
