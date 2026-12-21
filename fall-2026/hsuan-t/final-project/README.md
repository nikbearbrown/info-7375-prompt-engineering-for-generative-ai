# Job-search agent: a daily morning list with a human gate

An agent that reads three company job boards once a day, keeps only the new postings that could
fit one job seeker, and writes a short morning list. Every card on the list shows quotes from the
posting that support it. A person approves, refuses or defers the exact cards shown. The agent
never applies, emails or logs in.

The job seeker here is **Aarav Patel, a fictional persona** (`personas/`). No real résumé is used.

- How it works and what it must never do: [GATE.md](GATE.md)
- How well it works: [EVAL_REPORT.md](EVAL_REPORT.md) (held-out precision **missed** its line)
- The ten-document packet, sign-off and driver's seat: [docs/README.md](docs/README.md)
- Where the code and text came from: [SOURCES.md](SOURCES.md)

## How one run works

```mermaid
flowchart TD
    A["1. Observe: fetch 3 job boards<br/>(Stripe, Cloudflare, OpenAI)"] --> B["2. Code prefilter, no AI<br/>step 1 title, step 2 US location"]
    B -->|cut| S1["skip"]
    B -->|passes| C["3. Claude reads the posting<br/>facts + a quote for each"]
    C --> D["4. Quote check, plain code<br/>is every quote in the posting?"]
    D -->|a quote is missing| N["needs_isaac"]
    D -->|all found| E["5. Code decides, steps 3-6<br/>sponsorship, salary, years, skills"]
    E --> F["6. Act: morning list<br/>at most 20 cards"]
    N --> F
    F --> G["7. Record and stop<br/>summary, trace, state; exit code"]
    G --> H{"8. Human gate<br/>Isaac, card by card"}
    H -->|approve| I["approved.md<br/>Isaac applies by hand"]
    H -->|refuse| J["never shown again"]
    H -->|defer| K["waits for the next list"]
    classDef ai fill:#ffe0b2,color:#1a1a1a
    classDef code fill:#c8e6c9,color:#1a1a1a
    classDef human fill:#bbdefb,color:#1a1a1a
    class C ai
    class A,B,D,E,F,G code
    class H,I,N human
```

Orange is the only AI step: Claude reads, it never decides. Green is fixed code. Blue is the
person. Budgets stop the loop: 3 boards, 10 requests, 40 Claude calls and 600 s of Claude time
per run; postings past the budget wait in `state/queue.json`.

## Toolchain

| Tool | Version used | Needed for |
|---|---|---|
| Python | 3.11.10 (3.11 or newer) | everything |
| pytest | 8.4.2 (`requirements-dev.txt`) | tests |
| anthropic | 2.3.0 (`requirements.txt`) | only the optional API line (`--claude-via api`) |
| Claude Code (`claude` command) | 2.1.353, logged in | the Claude steps (default line, `claude -p`) |
| git, a POSIX shell | any | clone; `audit/run_reviewer.sh` |

The rule parts, the tests and the rule-only baseline need no network and no Claude.

## Run it from a fresh clone

All commands run from this folder (`final-project/`).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

Expected: `178 passed`. No network, no Claude, no tokens.

```bash
.venv/bin/python -m agent run --seeded data/seeded --out /tmp/seeded-run
```

SEEDED run: the boards are read from saved files in `data/seeded/` (made-up postings), and real
`claude -p` calls are made (2 or 3 on this data; 3 on 2026-12-20 17:01 UTC, 2 on 20:28 UTC). Expected: a run folder under
`/tmp/seeded-run/runs/<time>/` with `list.md`, and exit code 0 (`finished`).

```bash
.venv/bin/python -m agent gate /tmp/seeded-run/runs/<time>
```

The human gate. It prints the cards and their fingerprint, then asks, by card number, which cards
to approve (`1,3,7` or `all`) and which to refuse; every other card is deferred and comes back on
the next list. Approved cards go to `approved.md` (apply by hand). Only a person at the terminal is
asked; piped input defers every card.

```bash
.venv/bin/python -m agent run          # LIVE: the three boards in data/boards.json
```

Live run: fetches the boards (at most 10 requests) and makes up to 40 `claude -p` calls. To stop
every later run, create `state/PAUSE`.

Exit codes: 0 finished / approve, 1 incomplete / refuse, 2 budget-exhausted / defer, 3 error /
escalate, 4 paused.

### Reproduce the evaluation

```bash
.venv/bin/python eval/recompute.py runs/eval-held_out-2026-12-20T195749Z   # no Claude; recomputes the numbers
.venv/bin/python eval/run_eval.py --side dev                                # real claude -p calls, ~14
.venv/bin/python eval/failure_cases/run_cases.py                            # 8 SEEDED traps, 8 calls
```

Do not run `--side held_out` again to tune anything: it was run once (EVAL_REPORT §4).

## Try it with your own résumé (stays on your machine)

The shipped persona is the fictional Aarav. To screen real postings for yourself, put your own two
files in a folder under `personal/`, which git ignores, so they are never committed:

```
mkdir -p personal/me
cp personas/aarav-patel.profile.json personal/me/profile.json   # then edit: roles, banned words, places, years, salary, sponsorship
cp personas/aarav-patel.resume.json  personal/me/resume.json    # then edit: your skills (the code reads skills[].keywords)
.venv/bin/python -m agent run --persona personal/me --out personal/me-runs
.venv/bin/python -m agent gate personal/me-runs/runs/<stamp>
```

The résumé never leaves the machine: Claude reads only the job posting; the code compares the
posting's facts with your skill list. One run asks Claude about at most 40 postings and shows at most
20 cards; the rest wait in `personal/me-runs/state/` for the next run.

## Demo recording

- File: `final-project-pitch.mp4`, 4 min 29 s, 77,877,549 bytes (kept out of GitHub)
- SHA-256: `b2d62d2c715d0fa014136a4861cdaae656cf6a1a672d71b8cec4c8e52f7f8fcb`
- Where: inside the Canvas zip, at `final-project-pitch.mp4` (same file, same SHA-256)
- What it shows: one SEEDED run of the loop (`data/seeded-demo/`, 8 made-up postings), the quote
  evidence on the cards, and Isaac answering the gate card by card (approve 1 and 3, refuse 2,
  defer 4). The run folder from the recording is kept in
  [runs/SEEDED-demo-recorded/](runs/SEEDED-demo-recorded/).

## What ran, and what did not

| Ran (past tense, with evidence) | Did not run |
|---|---|
| 178 tests passed, also on a clean copy (`evidence/clean-copy-pytest.txt`) | a live daily run on the real boards |
| Evaluation on 60 real postings from a saved 2026-12-19 capture: dev twice, held-out once (`runs/eval-*`) | a gate answer on a live run kept in GitHub (the person-answered gate in GitHub is the SEEDED demo, `runs/SEEDED-demo-recorded/`; Isaac's own live trial stays on his machine) |
| 8 SEEDED failure cases (`runs/SEEDED-failure-cases-*`) | the API line (`--claude-via api`), kept but not used (D20) |
| A controlled failure, caught by the quote check (`failure/`) | a run on several days in a row |
| One audit reviewer (`audit/`) | the stranger run: no one else ran it ([STRANGER-RUN.md](STRANGER-RUN.md)) |

## Where things live

| Part | File |
|---|---|
| Loop, exits, budget, pause | `agent/run.py`, `agent/budget.py` |
| Tools and permission policy | `agent/common/policy.py`, `agent/common/net.py`, `agent/boards/`, `agent/claude/` |
| State | `agent/state.py` |
| Claude extraction, quote check, decide rules | `agent/extract.py`, `agent/quote_check.py`, `agent/decide.py` |
| Morning list and gate | `agent/morning_list.py`, `agent/gate.py`, `agent/__main__.py` |
| Hand labels and the labelling rule | `labels/` |
| Evaluation | `eval/`, `runs/` |

## Changes since the October pitch

Isaac's reasons, from his own words on 2026-11-22 and 2026-11-23 (task log `DECISIONS.md` D1-D4),
translated by Claude; Isaac confirmed this text in chat on 2026-12-20.

| October pitch | Now |
|---|---|
| A sponsor lookup tool: find which companies sponsor visas | An agent that filters job postings by whether the résumé really meets the JD, built by levelling up job-search-agent |

Why it changed:

1. I want to build something I would really use. If it is not different, I would just use
   someone else's tool. (原話：「我還是希望我能做出一個我真的會用的東西」「如果沒有差異化，我就去用別人的工具就好了」)
2. Sponsor lookup is already covered by free tools, and I would not use mine. (原話：「已經有 jobright 了，我用這個工具的意義是什麼呢」)
3. A friend who uses Jobright told me it filters by job title, location and other options, not by
   the résumé, so you still read every JD yourself; and it pushes you to add skills you don't
   have. Many skills are missing from a résumé because you can't do them; even if adding them
   gets you an interview, your chance of getting in is low. So filtering by whether the résumé
   meets the JD is the difference. (原話：「很多你沒寫上去就是因為你不會，那就算補上去拿到面試，能進去的機率也不高」「所以我覺得針對 resume 跟 JD 符合與否去篩選就是差異化了」)

Note by Claude (a fact found on 2026-11-23, not Isaac's reason): Jobright also computes a
résumé-based match score. So the difference is not "uses the résumé at all" but: it cuts a job
only with a quoted reason, it never pads the résumé, and its accuracy is measured
([EVAL_REPORT.md](EVAL_REPORT.md)).
